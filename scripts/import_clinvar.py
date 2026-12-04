"""Build the offline, condition-specific examples from public human ClinVar records.

Run from the project directory. Pass --inputs DIR to cache or reuse downloads.
This build uses the December 2026 archived variant summary for fixed coordinates
and class/condition pairings. Five teaching examples use their exact ClinVar RCV
classification and the GRCh38 position of their VCV, including multigene loci.
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
from urllib.request import urlopen
from xml.etree import ElementTree

SUMMARY = 'https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/archive/variant_summary_2026-12.txt.gz'
GENE_INFO = 'https://ftp.ncbi.nlm.nih.gov/gene/DATA/GENE_INFO/Mammalia/Homo_sapiens.gene_info.gz'
HGNC = 'https://storage.googleapis.com/public-download-files/hgnc/archive/archive/monthly/tsv/hgnc_complete_set_2024-10-01.txt'
EUTILS = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=clinvar&id={}&rettype=vcv&is_variationid=true'
EXAMPLES = [
    (15333, '3043', 'HBB', 'RCV000016574'),
    (5067, '93986', 'FOXP2', 'RCV000005371'),
    (7105, '1080', 'CFTR', 'RCV000007523'),
    (4683079, '2571', 'GAD1', 'RCV006436612'),
    (9589, '4567', 'MT-TL1', 'RCV000010206'),
]
FIELDS = ['variationID', 'rsID', 'pos', 'ref', 'alt', 'condition', 'classification', 'stars', 'rcv', 'lastEvaluated', 'clinvarName', 'reviewStatus']
REVIEWS = {
    'criteria provided, single submitter': 1,
    'criteria provided, conflicting classifications': 1,
    'criteria provided, multiple submitters, no conflicts': 2,
    'reviewed by expert panel': 3,
    'practice guideline': 4,
}
# Explicit classes only. Each group is sampled separately so a VUS cannot be
# promoted into the disease-causing or risk category.
CATEGORIES = {
    'disease': ['Pathogenic', 'Pathogenic/Likely pathogenic', 'Likely pathogenic',
                'Pathogenic, low penetrance', 'Likely pathogenic, low penetrance'],
    'risk': ['Established risk allele', 'Likely risk allele'],
    'benign': ['Benign', 'Benign/Likely benign', 'Likely benign'],
    'uncertain': ['Uncertain significance', 'Uncertain risk allele', 'Conflicting classifications of pathogenicity'],
}
CATEGORIES_BY_CLASS = {name: (key, i) for key, labels in CATEGORIES.items() for i, name in enumerate(labels)}
UNKNOWN = {'not specified', 'not provided', 'not applicable', 'see cases', 'allhighlypenetrant',
           'inborn genetic diseases', 'multiple conditions', 'rare genetic disorder', 'hereditary disease', '-'}
DNA = re.compile(r'[ACGT]{1,12}\Z')
RCV = re.compile(r'RCV\d{9}\Z')
CONDITION_COUNT = re.compile(r'\d+ conditions?\Z', re.IGNORECASE)
GENE_HGVS = re.compile(r'(NM_\d+\.\d+|NR_\d+\.\d+|NC_012920\.1)\(([^()]+)\):([cnm])\.\S+(?: \(p\.[^()]+\))?')


def gene_hgvs(name, symbol, chromosome):
    """Keep the source's exact gene-specific title, without inferring a transcript or a protein effect."""
    match = GENE_HGVS.fullmatch(name)
    if not match or match[2] != symbol:
        return None
    reference, _, notation = match.groups()
    if chromosome == 'MT':
        return name if reference == 'NC_012920.1' and notation == 'm' else None
    if (reference.startswith('NM_') and notation == 'c') or (reference.startswith('NR_') and notation == 'n'):
        return name
    return None


def cached(path, url):
    if not path.exists():
        partial = path.with_suffix(path.suffix + '.part')
        with urlopen(url, timeout=120) as response, partial.open('wb') as out:
            shutil.copyfileobj(response, out)
        partial.replace(path)
    return path


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def gene_map(genome, info_path, hgnc_path):
    atlas = {row[0]: (c['id'], row[2], row[3], row[1]) for c in genome['chromosomes'] for row in c['genes']}
    ids = defaultdict(set)
    with gzip.open(info_path, 'rt') as rows:
        for row in csv.DictReader(rows, delimiter='\t'):
            ids[row['GeneID']].update(s[8:] for s in row['dbXrefs'].split('|') if s.startswith('Ensembl:ENSG'))
    with hgnc_path.open() as rows:
        for row in csv.DictReader(rows, delimiter='\t'):
            if row['status'] == 'Approved' and row['entrez_id'] and row['ensembl_gene_id']:
                ids[row['entrez_id']].add(row['ensembl_gene_id'])
    unique = {k: next(iter(v)) for k,v in ids.items() if len(v) == 1}
    reverse = Counter(unique.values())
    return {k: (g, *atlas[g]) for k,g in unique.items() if g in atlas and reverse[g] == 1}


def within(gene, chrom, pos, ref, alt):
    return (gene and gene[1] == chrom and DNA.fullmatch(ref) and DNA.fullmatch(alt)
            and ref != alt and gene[2] <= pos and pos + len(ref) - 1 <= gene[3])


def read_summary(path, mapped):
    # Internally rows are keyed by significance category; lower score is better.
    selected = defaultdict(dict)
    eligible = 0
    with gzip.open(path, 'rt') as rows:
        cols = next(rows).strip().split('\t')
        names = ['Assembly', 'GeneID', 'ClinicalSignificance', 'RCVaccession', 'PhenotypeList',
                 'PhenotypeIDS', 'OriginSimple', 'ReviewStatus', 'Chromosome', 'PositionVCF',
                 'ReferenceAlleleVCF', 'AlternateAlleleVCF', 'VariationID', 'RS# (dbSNP)', 'LastEvaluated',
                 'ChromosomeAccession', 'SCVsForAggregateGermlineClassification', 'Name', 'GeneSymbol']
        (assembly, gid, sig, rcv, cond, pheno, origin, rev, chrom, pos, ref, alt, vid, rs,
         last, seq, scv, name, gene_symbol) = [cols.index(n) for n in names]
        for line in rows:
            row = line.rstrip('\n').split('\t')
            if row[assembly] != 'GRCh38' or row[gid] not in mapped or row[origin] != 'germline':
                continue
            category = CATEGORIES_BY_CLASS.get(row[sig])
            stars = REVIEWS.get(row[rev])
            condition = row[cond]
            if (not category or not stars or not row[scv].startswith('SCV')
                    or not RCV.fullmatch(row[rcv]) or not condition or condition.lower() in UNKNOWN
                    or CONDITION_COUNT.fullmatch(condition) or any(mark in condition for mark in ('|', ';'))
                    or ';' in row[pheno] or 'MedGen:CN169374' in row[pheno]
                    or 'MedGen:C3661900' in row[pheno] or not row[seq].startswith('NC_')):
                continue
            gene = mapped[row[gid]]
            reference, alternative = row[ref], row[alt]
            position = int(row[pos])
            if not within(gene, row[chrom], position, reference, alternative):
                continue
            eligible += 1
            variation = int(row[vid])
            rsid = int(row[rs]) if row[rs].isdigit() else None
            # Rank by review then strength and readability. The variation ID is
            # the final stable tie-breaker. Only a selected row needs date parsing.
            key, priority = category
            score = (-stars, priority, int(rsid is None), len(reference) + len(alternative), variation)
            previous = selected[gene[0]].get(key)
            if previous and previous[0] <= score:
                continue
            date = None if row[last] in ('-', '') else datetime.strptime(row[last], '%b %d, %Y').date().isoformat()
            title = gene_hgvs(row[name], gene[4], row[chrom]) if row[gene_symbol] == gene[4] else None
            entry = [variation, rsid, position, reference, alternative, condition, row[sig], stars, row[rcv], date, title, row[rev]]
            selected[gene[0]][key] = (score, entry)
    return selected, eligible


def teaching_example(path, spec, mapped):
    var, ncbi_id, symbol, accession = spec
    record = ElementTree.parse(path).find('.//VariationArchive')
    assert record is not None and record.get('VariationID') == str(var) and record.findtext('RecordStatus') == 'current'
    allele = record.find('./ClassifiedRecord/SimpleAllele')
    # The nominated variant has to have direct gene evidence beyond overlap.
    assert allele.find(f'./GeneList/Gene[@GeneID="{ncbi_id}"]') is not None
    assert f'({symbol}):' in record.get('VariationName')
    rcv = record.find(f'./ClassifiedRecord/RCVList/RCVAccession[@Accession="{accession}"]')
    conditions = rcv.findall('./ClassifiedConditionList/ClassifiedCondition')
    assert len(conditions) == 1
    germline = rcv.find('./RCVClassifications/GermlineClassification')
    desc = germline.find('Description')
    pos = allele.find('./Location/SequenceLocation[@Assembly="GRCh38"]')
    position, ref, alt = int(pos.get('positionVCF')), pos.get('referenceAlleleVCF'), pos.get('alternateAlleleVCF')
    gene = mapped[ncbi_id]
    assert within(gene, pos.get('Chr'), position, ref, alt)
    title = gene_hgvs(record.get('VariationName'), gene[4], gene[1])
    assert title
    rsid = allele.find('./XRefList/XRef[@DB="dbSNP"][@Type="rs"]')
    return gene[0], [var, int(rsid.get('ID')) if rsid is not None else None, position, ref, alt,
                     conditions[0].text, desc.text, REVIEWS[germline.findtext('ReviewStatus')],
                     accession, desc.get('DateLastEvaluated'), title, germline.findtext('ReviewStatus')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=Path('/tmp/atlas-clinvar-inputs'))
    parser.add_argument('--genome', type=Path, default=Path('records/human-genome.json'))
    parser.add_argument('--out', type=Path, default=Path('records/clinvar-alleles.json'))
    args = parser.parse_args()
    args.inputs.mkdir(parents=True, exist_ok=True)
    summary = cached(args.inputs/'variant_summary.txt.gz', SUMMARY)
    info = cached(args.inputs/'gene_info.gz', GENE_INFO)
    hgnc = cached(args.inputs/'hgnc20241001.tsv', HGNC)
    mapped = gene_map(json.loads(args.genome.read_text()), info, hgnc)
    selected, eligible = read_summary(summary, mapped)
    checksums = {SUMMARY: digest(summary), GENE_INFO: digest(info), HGNC: digest(hgnc)}
    for spec in EXAMPLES:
        url = EUTILS.format(spec[0])
        path = cached(args.inputs/f'{spec[0]}.xml', url)
        gene, entry = teaching_example(path, spec, mapped)
        selected[gene][CATEGORIES_BY_CLASS[entry[6]][0]] = ((), entry)
        checksums[url] = digest(path)
    ordered = {gene: [by_class[k][1] for k in CATEGORIES if k in by_class][:3] for gene,by_class in sorted(selected.items())}
    counts = {key: sum(key in groups for groups in selected.values()) for key in CATEGORIES}
    meta = {
        'source': 'NCBI ClinVar', 'release': 'December 2026 monthly archive (weekly release 2026-11-29)',
        'assembly': 'GRCh38', 'sources': [SUMMARY, GENE_INFO, HGNC],
        'help': ['https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/', 'https://www.ncbi.nlm.nih.gov/clinvar/docs/review_status/',
                 'https://www.ncbi.nlm.nih.gov/clinvar/docs/details/'],
        'sha256': checksums,
        'selection': 'Up to three examples per locus, prioritized by classification group (pathogenic/likely pathogenic, risk, benign/likely benign, uncertain/conflicting) and then review status within each group. Bulk examples require one named condition, exactly one RCV, an explicit germline classification, a germline origin, at least one review star, one NCBI Gene ID uniquely mapped to an Ensembl gene, and matching GRCh38 coordinates inside the gene. Displayed sequences are forward-reference VCF alleles of up to 12 bases. Five teaching examples use the actual RCV classification and a verified gene-specific HGVS name. Other alleles, conditions and clinical interpretations may exist.',
        'review': {'1': 'Criteria provided by one submitter or conflicting classifications', '2': 'Multiple submitters, no conflicts',
                   '3': 'Expert panel', '4': 'Practice guideline'},
        'bulkEligibleRows': eligible, 'genesWithExamples': len(ordered),
        'nameMethod': 'Exact ClinVar gene-specific name from the same archived record, including any reported protein notation. Requires an explicit match to the displayed gene symbol on a versioned RefSeq transcript or mitochondrial reference. Other records retain their genomic alleles and source link.',
        'examplesWithGeneSpecificName': sum(row[10] is not None for rows in ordered.values() for row in rows),
        'examples': sum(map(len, ordered.values())), 'genesByEligibleCategory': counts,
    }
    args.out.write_text(json.dumps({'meta':meta, 'fields': FIELDS, 'genes':ordered},
                                   separators=(',', ':'), ensure_ascii=False) + '\n')
    print(json.dumps({k:meta[k] for k in ('genesWithExamples','examples','bulkEligibleRows','genesByEligibleCategory')}))


if __name__ == '__main__':
    main()
