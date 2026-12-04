"""Index amino acids observed in the one reference protein displayed first on each gene card.

python scripts/build_amino_acids.py records/gene-products.json records/protein-amino-acids.json --cache /tmp/atlas-amino-acids
An existing peptide FASTA may be supplied with --ensembl-peptides. Keep the UniProt
FASTA with the matching release headers to reproduce this snapshot after an API update.
"""

import argparse
import gzip
import hashlib
import io
import json
import re
import tempfile
import urllib.parse
from itertools import chain
from pathlib import Path

from import_gene_products import FALLBACK_URLS, PEPTIDES, UNIPROT_QUERY, fetch

LETTERS = 'ACDEFGHIKLMNPQRSTVWYUO'
BITS = {letter: 1 << index for index, letter in enumerate(LETTERS)}
FASTA_URL = 'https://rest.uniprot.org/uniprotkb/stream?' + urllib.parse.urlencode({
    'query': UNIPROT_QUERY, 'format': 'fasta', 'compressed': 'true',
})


def fasta_records(lines):
    header = None
    sequence = []
    for line in lines:
        line = line.strip()
        if line.startswith('>'):
            if header is not None:
                yield header, ''.join(sequence)
            header = line[1:]
            sequence = []
        elif line:
            if header is None:
                raise ValueError('Sequence before FASTA header')
            sequence.append(line)
    if header is not None:
        yield header, ''.join(sequence)


def presence_mask(sequence):
    if not sequence or not re.fullmatch('[ACDEFGHIKLMNPQRSTVWYUOXBZJ]+', sequence):
        raise ValueError('Empty or invalid protein sequence')
    # X, B, Z and J leave the identity of a residue unresolved.
    return sum(BITS[letter] for letter in set(sequence) if letter in BITS)


def reviewed_sequences(cache, products, meta):
    fasta = cache / 'human-reviewed.fasta.gz'
    metadata = cache / 'human-reviewed.headers.json'
    if not (fasta.is_file() and metadata.is_file()):
        headers = fetch(FASTA_URL, fasta)
        metadata.write_text(json.dumps(headers))
    headers = json.loads(metadata.read_text())
    if headers.get('x-uniprot-release') != meta['release']:
        raise ValueError('UniProt release differs from the gene-products snapshot; use a matching cache.')
    raw = fasta.read_bytes()
    while raw.startswith(b'\x1f\x8b'):
        raw = gzip.decompress(raw)
    selected = {entries[0][0] for entries in products.values()}
    sequences = {}
    seen = set()
    for header, sequence in fasta_records(io.StringIO(raw.decode('ascii'))):
        match = re.match(r'^sp\|([^|]+)\|', header)
        if not match or ' OX=9606 ' not in header:
            raise ValueError('Unexpected organism or record type: ' + header)
        accession = match.group(1)
        if accession in seen:
            raise ValueError('Duplicate UniProt canonical accession: ' + accession)
        seen.add(accession)
        if accession in selected:
            sequences[accession] = sequence
    if len(seen) != meta['sourceEntries'] or set(sequences) != selected:
        raise ValueError('Incomplete reviewed human FASTA or missing displayed accession')
    return sequences, hashlib.sha256(raw).hexdigest()


def annotated_sequences(peptides, products, source):
    if not peptides.exists():
        fetch(source['url'], peptides)
    if hashlib.sha256(peptides.read_bytes()).hexdigest() != source['sha256']:
        raise ValueError('Peptide FASTA differs from the release used for the displayed products')
    selected = {record[0]: (gene, record[1]) for gene, record in products.items()}
    sequences = {}
    with gzip.open(peptides, 'rt') as stream:
        for header, sequence in fasta_records(stream):
            protein, *fields = header.split()
            if protein not in selected:
                continue
            attrs = dict(field.split(':', 1) for field in fields if ':' in field)
            if protein in sequences or selected[protein] != (attrs['gene'].split('.')[0], attrs['transcript']):
                raise ValueError('Mismatched or duplicated translation: ' + protein)
            sequences[protein] = sequence.removesuffix('*')
    if selected.keys() != sequences.keys():
        raise ValueError('Missing annotated protein sequence')
    return sequences


def build(products, cache, peptides):
    meta = products['meta']
    reviewed = products['genes']
    annotated = products['gencode']
    if reviewed.keys() & annotated.keys():
        raise ValueError('Reviewed and fallback gene sets overlap')
    reviewed_fasta, digest = reviewed_sequences(cache, reviewed, meta)
    source = next(item for item in meta['gencodeSources'] if item['url'] == FALLBACK_URLS[PEPTIDES])
    ensembl_fasta = annotated_sequences(peptides, annotated, source)
    genes = {}
    unknown = 0
    reviewed_rows = ((gene, rows[0], reviewed_fasta[rows[0][0]]) for gene, rows in reviewed.items())
    annotated_rows = ((gene, row, ensembl_fasta[row[0]]) for gene, row in annotated.items())
    for gene, record, sequence in chain(reviewed_rows, annotated_rows):
        if len(sequence) != record[2]:
            raise ValueError('Reference length differs from displayed product: ' + record[0])
        genes[gene] = presence_mask(sequence)
        unknown += int(any(letter in sequence for letter in 'XBZJ'))
    counts = {letter: sum(bool(bits & flag) for bits in genes.values()) for letter, flag in BITS.items()}
    if len(genes) + meta['codingGenesWithoutMatch'] != meta['codingGenes']:
        raise ValueError('Incomplete coding locus accounting')
    return {
        'letters': LETTERS,
        'meta': {
            'codingGenes': meta['codingGenes'], 'coveredGenes': len(genes),
            'reviewedGenes': len(reviewed), 'annotatedGenes': len(annotated),
            'partialTranslations': meta['gencodePartialGenes'], 'genesWithoutSequence': meta['codingGenesWithoutMatch'],
            'sequencesWithAmbiguousResidues': unknown, 'counts': counts,
            'uniprotRelease': meta['release'], 'uniprotUrl': FASTA_URL, 'uniprotFastaSha256': digest,
            'ensemblRelease': 113, 'ensemblUrl': source['url'], 'ensemblGzipSha256': source['sha256'],
            'method': 'Observed letters in the first displayed UniProt canonical sequence, or the displayed versioned Ensembl translation when a reviewed sequence is unavailable. A match means the residue occurs at least once in that sequence. Includes explicitly labelled fragments; excludes unresolved letters and terminal stop symbols. Genes without a matched reference protein have no entry.',
        },
        'genes': dict(sorted(genes.items())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('products', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--ensembl-peptides', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        cache = args.cache or Path(tmp)
        cache.mkdir(parents=True, exist_ok=True)
        data = build(json.loads(args.products.read_text()), cache, args.ensembl_peptides or cache / PEPTIDES)
        pending = args.output.with_suffix('.tmp')
        pending.write_text(json.dumps(data, separators=(',', ':')) + '\n')
        pending.replace(args.output)


if __name__ == '__main__':
    main()
