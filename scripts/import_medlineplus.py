"""Create short, attributed Normal Function excerpts from MedlinePlus Genetics.

Run from the project root. The optional --inputs directory caches the official
MedlinePlus XML and the HGNC edition used with the atlas's GENCODE v47 data.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
from urllib.request import urlopen
from xml.etree import ElementTree

XML = 'https://medlineplus.gov/download/ghr-summaries.xml'
HGNC = 'https://storage.googleapis.com/public-download-files/hgnc/archive/archive/monthly/tsv/hgnc_complete_set_2024-10-01.txt'
LICENSE = 'https://medlineplus.gov/about/using/usingcontent/'
DOCS = 'https://medlineplus.gov/about/developers/geneticsdatafilesapi/'
CREDIT = 'Courtesy of MedlinePlus from the National Library of Medicine'
# Only break at a sentence ending. Keep decimal values and short parenthetical
# abbreviations intact. Never truncate a sentence or splice disjoint passages.
SENTENCE = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9“(])')


def cache(directory, name, url):
    path = directory/name
    if not path.exists():
        partial = path.with_suffix('.part')
        with urlopen(url, timeout=120) as response, partial.open('wb') as output:
            shutil.copyfileobj(response, output)
        partial.replace(path)
    return path


def excerpt(element):
    sections = [t for t in element.findall('{*}text-list/{*}text') if t.findtext('{*}text-role') == 'function']
    if len(sections) != 1:
        return None
    sentences = []
    for paragraph in sections[0].findall('{*}html/{*}p'):
        text = ' '.join(''.join(paragraph.itertext()).split())
        if text:
            sentences.extend(SENTENCE.split(text))
        if len(sentences) >= 2:
            break
    if not sentences or not sentences[0].endswith(('.', '!', '?')):
        return None
    two = ' '.join(sentences[:2])
    if len(two) <= 475 and two.endswith(('.', '!', '?')):
        return two
    return sentences[0]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, default=Path('/tmp/atlas-medlineplus-inputs'))
    p.add_argument('--genome', type=Path, default=Path('records/human-genome.json'))
    p.add_argument('--out', type=Path, default=Path('records/medline-overviews.json'))
    args = p.parse_args()
    args.inputs.mkdir(parents=True, exist_ok=True)
    xml = cache(args.inputs, 'ghr-summaries.xml', XML)
    hgnc = cache(args.inputs, 'hgnc20241001.tsv', HGNC)
    atlas = {r[0]:r[1] for c in json.loads(args.genome.read_text())['chromosomes'] for r in c['genes']}
    identifiers = defaultdict(list)
    with hgnc.open() as rows:
        for row in csv.DictReader(rows, delimiter='\t'):
            if row['status'] == 'Approved' and row['entrez_id'] and row['ensembl_gene_id']:
                identifiers[row['entrez_id']].append((row['ensembl_gene_id'], row['symbol']))
    gene_pages = ElementTree.parse(xml).findall('{*}gene-summary')
    mapped = {}
    excluded = Counter()
    for page in gene_pages:
        ids = [item.findtext('{*}key') for item in page.findall('{*}db-key-list/{*}db-key')
               if item.findtext('{*}db') == 'NCBI Gene']
        if len(ids) != 1 or len(identifiers[ids[0]]) != 1:
            excluded['missing or ambiguous NCBI Gene/HGNC cross-reference'] += 1
            continue
        ensembl, symbol = identifiers[ids[0]][0]
        if page.findtext('{*}gene-symbol') != symbol or atlas.get(ensembl) != symbol:
            excluded['gene symbols differ across editions'] += 1
            continue
        if ensembl in mapped:
            raise ValueError('Multiple MedlinePlus pages for ' + ensembl)
        text = excerpt(page)
        url = page.findtext('{*}ghr-page', '')
        if not text or not url.startswith('https://medlineplus.gov/genetics/gene/'):
            excluded['missing complete Normal Function text or official page'] += 1
            continue
        mapped[ensembl] = [text, url, page.findtext('{*}reviewed')]
    meta = {
        'source': 'MedlinePlus Genetics', 'credit': CREDIT, 'documentation': DOCS, 'license': LICENSE,
        'sources': {XML:hashlib.sha256(xml.read_bytes()).hexdigest(), HGNC:hashlib.sha256(hgnc.read_bytes()).hexdigest()},
        'method': 'One or two opening complete Normal Function sentences. Each gene page has one NCBI Gene ID, mapped through a unique approved HGNC record to the atlas Ensembl accession, with matching gene symbols. The review date comes from the individual MedlinePlus page.',
        'sourceGenePages': len(gene_pages), 'genes': len(mapped), 'excluded': dict(excluded),
    }
    args.out.write_text(json.dumps({'meta':meta,'fields':['overview','url','reviewed'],'genes':dict(sorted(mapped.items()))},
                                   separators=(',', ':'), ensure_ascii=False) + '\n')
    print(len(mapped), dict(excluded))


if __name__ == '__main__':
    main()
