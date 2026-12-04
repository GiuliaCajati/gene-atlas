"""Build reviewed protein products and representative GENCODE translation fallbacks.

python scripts/import_gene_products.py records/human-genome.json records/gene-products.json --cache /tmp/atlas-products
The cache allows the exact source release to be reused independently of the live API.
"""

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import shutil
import tempfile
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

UNIPROT_RELEASE = '2026_04'
UNIPROT_FIELDS = 'accession,protein_name,length,cc_function,xref_ensembl,protein_existence'
UNIPROT_QUERY = 'reviewed:true AND organism_id:9606'
FIRST_PAGE = 'https://rest.uniprot.org/uniprotkb/search?' + urllib.parse.urlencode({
    'query': UNIPROT_QUERY, 'size': 500, 'format': 'json', 'fields': UNIPROT_FIELDS,
})
HGNC_ARCHIVE = 'hgnc_complete_set_2024-10-01.txt'
HGNC_URL = 'https://storage.googleapis.com/public-download-files/hgnc/archive/archive/quarterly/tsv/' + HGNC_ARCHIVE
HGNC_XREF_URL = 'https://rest.uniprot.org/uniprotkb/stream?' + urllib.parse.urlencode({
    'query': UNIPROT_QUERY, 'format': 'tsv', 'fields': 'accession,xref_hgnc', 'compressed': 'true',
})
UCSC = 'https://hgdownload.soe.ucsc.edu/goldenPath/hg38/database/'
ATTRS = 'wgEncodeGencodeAttrsV47.txt.gz'
TAGS = 'wgEncodeGencodeTagV47.txt.gz'
PEPTIDES = 'Homo_sapiens.GRCh38.pep.all.fa.gz'
FALLBACK_URLS = {
    ATTRS: UCSC + ATTRS,
    TAGS: UCSC + TAGS,
    PEPTIDES: 'https://ftp.ensembl.org/pub/release-113/fasta/homo_sapiens/pep/' + PEPTIDES,
}


def fetch(url, destination):
    partial = destination.with_suffix(destination.suffix + '.part')
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as response, partial.open('wb') as f:
                shutil.copyfileobj(response, f)
                headers = dict(response.headers.items())
            partial.replace(destination)
            return {k.lower(): v for k, v in headers.items()}
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def page_data(cache, number, url):
    payload = cache / f'{number}.json.gz'
    metadata = cache / f'{number}.headers.json'
    if not (payload.is_file() and metadata.is_file()):
        raw_file = cache / f'{number}.raw'
        headers = fetch(url, raw_file)
        raw = raw_file.read_bytes()
        while raw.startswith(b'\x1f\x8b'):
            raw = gzip.decompress(raw)
        json.loads(raw)  # Do not cache an incomplete or invalid response.
        payload.write_bytes(gzip.compress(raw, mtime=0))
        metadata.write_text(json.dumps(headers))
        raw_file.unlink()
    headers = {k.lower(): v for k, v in json.loads(metadata.read_text()).items()}
    return headers, gzip.decompress(payload.read_bytes())


def function_excerpt(entry):
    """Keep a complete general function sentence and any relevant evidence qualifier."""
    name = entry['proteinDescription']['recommendedName']['fullName']['value']
    comments = [c for c in entry.get('comments', []) if c['commentType'] == 'FUNCTION']
    general = [c for c in comments if not c.get('molecule')]
    named_product = [c for c in comments if c.get('molecule', '').casefold() == name.casefold()]
    for comment in general + named_product:
        for part in comment.get('texts', []):
            value = re.sub(r'\s*\(PubMed:\d+(?:,\s*PubMed:\d+)*\)', '', part['value']).strip()
            if not value:
                continue
            for end in re.finditer(r'(?<=[.!?])\s+(?=[A-Z])', value):
                start = value[:end.start()]
                if not re.search(r'\b(?:e\.g|i\.e|et al)\.$', start, re.I):
                    value = start
                    break
            value = value.rstrip('.')
            codes = {e['evidenceCode'] for e in part.get('evidences', [])}
            if codes == {'ECO:0000250'} and 'by similarity' not in value.lower():
                value += ' (inferred from similarity to another protein)'
            elif codes == {'ECO:0000255'} and 'predict' not in value.lower():
                value += ' (predicted from sequence)'
            return value + '.'
    return None


def hgnc_links(cache, coding, expected_release):
    archive = cache / HGNC_ARCHIVE
    if not archive.exists():
        fetch(HGNC_URL, archive)
    hgnc_gene, reciprocal = {}, defaultdict(set)
    with archive.open() as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            gene, identifier = row['ensembl_gene_id'], row['hgnc_id']
            if gene in coding and row['status'] == 'Approved':
                hgnc_gene[identifier] = gene
                for acc in filter(None, row['uniprot_ids'].split('|')):
                    reciprocal[acc].add(gene)
    xrefs = cache / 'uniprot-hgnc.tsv.gz'
    metadata = cache / 'uniprot-hgnc.headers.json'
    if not (xrefs.exists() and metadata.exists()):
        headers = fetch(HGNC_XREF_URL, xrefs)
        metadata.write_text(json.dumps(headers))
    headers = json.loads(metadata.read_text())
    if headers.get('x-uniprot-release') != expected_release:
        raise ValueError('HGNC cross-references come from a different UniProt release.')
    raw = xrefs.read_bytes()
    while raw.startswith(b'\x1f\x8b'):
        raw = gzip.decompress(raw)
    mapped = {}
    rows = csv.reader(io.StringIO(raw.decode()), delimiter='\t')
    if next(rows, None) != ['Entry', 'HGNC']:
        raise ValueError('Unexpected UniProt HGNC fields.')
    for acc, ids in rows:
        if acc in mapped:
            raise ValueError('Duplicate accession in UniProt HGNC table.')
        mapped[acc] = {hgnc_gene[h] for h in ids.split(';') if h in hgnc_gene}
    return mapped, reciprocal, {
        'hgncArchive': HGNC_URL, 'hgncArchiveSha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
        'hgncXrefQuery': HGNC_XREF_URL, 'hgncXrefSha256': hashlib.sha256(raw).hexdigest(),
    }


def eligible_links(entry, coding, hgnc, reciprocal):
    # Exact Ensembl links alone can name several near-identical paralogs. HGNC
    # accessions resolve such links (for example CCZ1 versus CCZ1B).
    direct = set()
    for ref in entry.get('uniProtKBCrossReferences', []):
        if ref['database'] == 'Ensembl':
            for prop in ref.get('properties', []):
                gene = prop['value'].split('.')[0]
                if prop['key'] == 'GeneId' and gene in coding:
                    direct.add(gene)
    if direct and hgnc:
        return direct & hgnc
    if hgnc:
        return hgnc & reciprocal
    if len(direct) > 1:
        return direct & reciprocal
    return direct


def reviewed_products(coding, cache, expected_release):
    hgnc, reciprocal, hgnc_stats = hgnc_links(cache, coding, expected_release)
    products = defaultdict(list)
    seen, digest = set(), hashlib.sha256()
    url, page = FIRST_PAGE, 0
    source_date, expected_total = None, None
    while url:
        headers, raw = page_data(cache, page, url)
        if headers.get('x-uniprot-release') != expected_release:
            raise ValueError('Unexpected UniProt release. Use a complete cache from the requested release.')
        release_date = headers['x-uniprot-release-date']
        total = int(headers['x-total-results'])
        if page and (source_date != release_date or expected_total != total):
            raise ValueError('Inconsistent UniProt result set across pages.')
        source_date, expected_total = release_date, total
        digest.update(raw)
        for entry in json.loads(raw)['results']:
            acc = entry['primaryAccession']
            if acc in seen or entry['entryType'] != 'UniProtKB reviewed (Swiss-Prot)':
                raise ValueError('Unexpected duplicate or unreviewed accession: ' + acc)
            seen.add(acc)
            level = int(entry['proteinExistence'].split(':')[0])
            if level == 5:
                continue
            if level not in {1, 2, 3, 4}:
                raise ValueError('Unexpected UniProt protein existence level.')
            links = eligible_links(entry, coding, hgnc[acc], reciprocal[acc])
            if not links:
                continue
            name = entry['proteinDescription'].get('recommendedName', {}).get('fullName', {}).get('value')
            length = entry.get('sequence', {}).get('length')
            if not name or not isinstance(length, int) or length < 1:
                continue
            product = [acc, name, length, function_excerpt(entry), level]
            for gene in links:
                products[gene].append(product)
        link = headers.get('link')
        url = None
        if link:
            match = re.search(r'<(https://rest\.uniprot\.org/uniprotkb/search\?[^>]+)>; rel="next"', link)
            if not match:
                raise ValueError('Unexpected pagination link.')
            url = match[1]
        page += 1
    if len(seen) != expected_total or seen != hgnc.keys():
        raise ValueError('Incomplete UniProt export.')
    stats = {'release': expected_release, 'releaseDate': source_date, 'sourceEntries': len(seen),
             'pages': page, 'rawPagesSha256': digest.hexdigest(), 'query': FIRST_PAGE, **hgnc_stats}
    return {gene: sorted(rows, key=lambda r: (r[4], not bool(r[3]), r[0])) for gene, rows in products.items()}, stats


def fallback_transcripts(needed, cache):
    """Match versioned ENST, ENSP and ENSG across GENCODE v47 / Ensembl 113."""
    for file, url in FALLBACK_URLS.items():
        if not (cache / file).exists():
            fetch(url, cache / file)
    candidates = {}
    with gzip.open(cache / ATTRS, 'rt') as stream:
        for row in csv.reader(stream, delimiter='\t'):
            if len(row) != 15:
                raise ValueError('Unexpected GENCODE attributes columns.')
            gene, transcript, protein = row[0], row[4], row[13]
            if gene.split('.')[0] in needed and row[2] == row[6] == 'protein_coding' and protein:
                if transcript in candidates:
                    raise ValueError('Duplicate GENCODE transcript: ' + transcript)
                candidates[transcript] = (gene, protein, int(row[14]))
    tags = defaultdict(set)
    with gzip.open(cache / TAGS, 'rt') as stream:
        for transcript, tag in csv.reader(stream, delimiter='\t'):
            if transcript in candidates:
                tags[transcript].add(tag)
    selected = {}
    record = None
    length = 0
    stops = 0
    terminal_stop = False

    def finish():
        if record is None or not length or stops > int(terminal_stop):
            return
        gene, transcript, protein, rank = record
        flags = tags[transcript]
        if 'cds_start_NF' in flags or 'cds_end_NF' in flags:
            preference, label = 4, 'Partial coding sequence'
        elif 'MANE_Select' in flags:
            preference, label = 0, 'MANE Select'
        elif 'Ensembl_canonical' in flags:
            preference, label = 1, 'Ensembl Canonical'
        elif any(tag.startswith('appris_principal') for tag in flags):
            preference, label = 2, 'APPRIS principal'
        else:
            preference, label = 3, 'Annotated coding transcript'
        key = gene.split('.')[0]
        order = (preference, rank if rank > 0 else 10**9, transcript)
        if key not in selected or order < selected[key][0]:
            selected[key] = (order, [protein, transcript, length - int(terminal_stop), label])

    with gzip.open(cache / PEPTIDES, 'rt') as stream:
        for line in stream:
            if line.startswith('>'):
                finish()
                record, length, stops, terminal_stop = None, 0, 0, False
                header = line[1:].split()
                protein = header[0]
                tokens = dict(token.split(':', 1) for token in header[1:] if ':' in token)
                transcript, gene = tokens['transcript'], tokens['gene']
                match = candidates.get(transcript)
                if match and match[:2] == (gene, protein):
                    record = (gene, transcript, protein, match[2])
            elif record is not None:
                residues = line.strip()
                length += len(residues)
                stops += residues.count('*')
                terminal_stop = residues.endswith('*')
        finish()
    return {gene: value for gene, (_, value) in selected.items()}


def build(catalog, cache, release):
    coding = {r[0] for c in catalog['chromosomes'] for r in c['genes'] if r[5] == 'protein_coding'}
    products, swiss = reviewed_products(coding, cache, release)
    fallback = fallback_transcripts(coding - products.keys(), cache)
    function_count = sum(any(p[3] for p in products[gene]) for gene in products)
    meta = {
        'source': 'UniProtKB/Swiss-Prot (reviewed human entries)', **swiss,
        'url': 'https://www.uniprot.org/help/uniprotkb',
        'license': 'CC BY 4.0', 'licenseUrl': 'https://creativecommons.org/licenses/by/4.0/',
        'mapping': 'GENCODE v47 protein_coding loci. Require agreement when both UniProt-to-Ensembl and UniProt-to-HGNC-to-Ensembl links exist. Without an HGNC cross-reference accept a unique direct Ensembl match, or resolve multiple direct matches only with the archived HGNC gene-to-accession link. Without a direct Ensembl match require reciprocal UniProt and archived HGNC accession links. No symbol-based joins. Exclude UniProt protein existence level 5 (uncertain).',
        'lengthDefinition': 'Amino-acid count of the UniProt canonical sequence. Spliced isoforms or mature chains can differ.',
        'functionDefinition': 'First complete general function statement from UniProtKB, or a statement explicitly scoped to the exact recommended protein name. Other chain- and isoform-specific notes are omitted. Inline PubMed IDs are omitted. Qualifiers for similarity-only and sequence-prediction-only evidence are retained or added.',
        'codingGenes': len(coding), 'reviewedGenes': len(products), 'reviewedGenesWithFunction': function_count,
        'reviewedEntries': len({p[0] for ps in products.values() for p in ps}),
        'genesWithMultipleReviewedEntries': sum(len(ps) > 1 for ps in products.values()),
        'gencodeGenes': len(fallback),
        'gencodePartialGenes': sum(p[3] == 'Partial coding sequence' for p in fallback.values()),
        'codingGenesWithoutMatch': len(coding) - len(products) - len(fallback),
        'gencodeSource': 'GENCODE v47 (UCSC GRCh38 tables) and Ensembl release 113 protein translations',
        'gencodeUrl': 'https://www.gencodegenes.org/human/release_47.html',
        'gencodeSources': [{'url': url, 'sha256': hashlib.sha256((cache / f).read_bytes()).hexdigest()}
                           for f, url in FALLBACK_URLS.items()],
        'gencodeSelection': 'For a coding locus lacking a reviewed match, show one coding transcript with matching versioned gene, transcript and protein IDs in both sources. Prefer MANE Select, then Ensembl Canonical, then APPRIS principal, then GENCODE transcript rank and transcript ID. Exclude internal stops. When only an incomplete coding transcript is available, explicitly flag the partial sequence and show only its fragment length. Length excludes a terminal stop.',
    }
    return {'meta': meta, 'fields': ['accession', 'name', 'length', 'function', 'proteinExistence'],
            'genes': dict(sorted(products.items())),
            'gencodeFields': ['protein', 'transcript', 'length', 'selection'], 'gencode': dict(sorted(fallback.items()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--uniprot-release', default=UNIPROT_RELEASE)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        cache = args.cache or Path(tmp)
        cache.mkdir(exist_ok=True, parents=True)
        data = build(json.loads(args.catalog.read_text()), cache, args.uniprot_release)
        out = args.output.with_suffix('.tmp')
        out.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
        out.replace(args.output)


if __name__ == '__main__':
    main()
