"""Rebuild the atlas's chimpanzee/bonobo orthologue index from Ensembl 116.

python3 import_ape_orthologs.py records/human-genome.json records/ape-comparison.json
To use pre-downloaded exports, add --tables DIR with chimp.tsv and bonobo.tsv.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

RELEASE = 116
ARCHIVE = 'https://jun2026.archive.ensembl.org'
SPECIES = {
    'chimp': ('Chimpanzee', 'Pan troglodytes', 'ptroglodytes', 'ENSPTRG'),
    'bonobo': ('Bonobo', 'Pan paniscus', 'ppaniscus', 'ENSPPAG'),
}
ACCEPTED = {'ortholog_one2one', 'ortholog_one2many', 'ortholog_many2many'}


def export_url(prefix):
    columns = ['ensembl_gene_id'] + [prefix + '_homolog_' + field for field in (
        'ensembl_gene', 'associated_gene_name', 'orthology_type', 'orthology_confidence')]
    attributes = ''.join('<Attribute name="' + column + '"/>' for column in columns)
    query = ('<Query virtualSchemaName="default" formatter="TSV" header="1" uniqueRows="1" '
             'datasetConfigVersion="0.6" completionStamp="1"><Dataset name="hsapiens_gene_ensembl" '
             'interface="default">' + attributes + '</Dataset></Query>')
    return ARCHIVE + '/biomart/martservice?' + urllib.parse.urlencode({'query': query})


def parse_table(payload, label, target_prefix, atlas_ids):
    stream = io.StringIO(payload.decode('utf-8'))
    reader = csv.reader(stream, delimiter='\t')
    expected = ['Gene stable ID', label + ' gene stable ID', label + ' gene name',
                label + ' homology type', label + ' orthology confidence [0 low, 1 high]']
    if next(reader, None) != expected:
        raise ValueError('Unexpected ' + label + ' BioMart header')
    seen, partners = set(), {}
    confidence = Counter()
    complete = False
    for fields in reader:
        if fields == ['[success]']:
            complete = True
            break
        if len(fields) != 5 or not re.fullmatch(r'ENSG\d{11}', fields[0]):
            raise ValueError('Unexpected human gene ID or incomplete BioMart row')
        human, partner, name, kind, score = fields
        if human not in atlas_ids:
            continue
        seen.add(human)
        if not partner or kind not in ACCEPTED:
            continue
        if not re.fullmatch(target_prefix + r'\d{11}', partner) or score not in {'0', '1', ''}:
            raise ValueError('Unexpected counterpart ID or confidence flag')
        pairs = partners.setdefault(human, {})
        item = (name or partner, score)
        if partner in pairs and pairs[partner] != item:
            raise ValueError('Conflicting annotations for ' + human + ' and ' + partner)
        if partner not in pairs:
            confidence[score] += 1
        pairs[partner] = item
    if not complete or any(row for row in reader if row):
        raise ValueError('BioMart completion stamp missing or unexpected trailing rows')
    rows = {}
    for human, pairs in partners.items():
        matches = []
        for partner, (name, score) in pairs.items():
            pair = [name, partner]
            if score != '1':
                pair.append(0 if score == '0' else None)
            matches.append(pair)
        rows[human] = sorted(matches, key=lambda pair: (pair[0], pair[1]))
    return seen, rows, confidence


def merge(catalog, tables=None):
    ids = {row[0] for chromosome in catalog['chromosomes'] for row in chromosome['genes']}
    orthologs, source_species, coverage_sets = {}, [], []
    for key, (label, scientific, prefix, stable_prefix) in SPECIES.items():
        url = export_url(prefix)
        if tables:
            payload = (tables / (key + '.tsv')).read_bytes()
        else:
            with urllib.request.urlopen(url, timeout=180) as response:
                payload = response.read()
        seen, pairs, confidence = parse_table(payload, label, stable_prefix, ids)
        if not seen or not pairs:
            raise ValueError('Empty ' + label + ' export')
        coverage_sets.append(seen)
        for human, matches in pairs.items():
            orthologs.setdefault(human, {})[key] = matches
        source_species.append({'key': key, 'label': label, 'scientificName': scientific, 'query': url,
                               'rawSha256': hashlib.sha256(payload).hexdigest(),
                               'mappedHumanGenes': len(pairs), 'pairs': sum(confidence.values()),
                               'highConfidencePairs': confidence['1'],
                               'lowConfidencePairs': confidence['0'],
                               'unratedPairs': confidence['']})
    if coverage_sets[0] != coverage_sets[1]:
        raise ValueError('The complete human ID sets differ between species exports')
    source = {'name': 'Ensembl Compara', 'release': RELEASE, 'archive': ARCHIVE,
              'url': ARCHIVE + '/info/genome/compara/homology_types.html',
              'methods': ARCHIVE + '/info/genome/compara/homology_method.html',
              'comparison': 'One-to-one, one-to-many and many-to-many orthologues reported in the two BioMart exports. Both confidence levels are retained. Genes are joined to the atlas by exact human Ensembl stable ID.',
              'pairFields': ['display symbol or Ensembl ID', 'Ensembl stable gene ID', 'Ensembl orthology confidence: omitted = high, 0 = low, null = unreported'],
              'atlasHumanGenes': len(ids), 'representedAtlasGenes': len(coverage_sets[0]),
              'species': source_species}
    return {'source': source, 'unrepresented': sorted(ids - coverage_sets[0]),
            'orthologs': dict(sorted(orthologs.items()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--tables', type=Path)
    args = parser.parse_args()
    result = merge(json.loads(args.catalog.read_text()), args.tables)
    args.output.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
