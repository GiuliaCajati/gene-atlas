"""Compare the atlas to GENCODE v47, HGNC 2024-10-01 and UCSC hg38 exports.

Run with existing downloaded files, in this order:
  python scripts/audit_reference_catalog.py gencode.v47.annotation.gtf.gz \
    hgnc_complete_set_2024-10-01.txt chromInfo.txt.gz cytoBandIdeo.txt.gz
As an alternative to the GTF, pass a directory containing UCSC hg38 exports
wgEncodeGencodeAttrsV47.txt.gz, wgEncodeGencodeCompV47.txt.gz and
wgEncodeGencodePseudoGeneV47.txt.gz in the first position.
All checks are read-only. Coordinates in the GTF and atlas are 1-based, inclusive.
"""
import argparse
import csv
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENE_FIELDS = re.compile(r'(?:^|; )(gene_id|gene_name|gene_type) "([^"]*)"')
STAINS = ("gneg", "gpos25", "gpos50", "gpos75", "gpos100", "acen", "stalk", "gvar")


def open_text(path):
    return gzip.open(path, "rt", encoding="utf-8") if path.suffix == ".gz" else path.open(encoding="utf-8")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_chromosome(name):
    return "chrM" if name == "MT" else "chr" + name


def stable_id(identifier):
    return re.sub(r"\.\d+(?=$|_PAR_Y$)", "", identifier)


def read_gtf(gtf_path, chromosomes):
    with open_text(gtf_path) as gtf:
        header = next(gtf)
        require("GRCh38" in header and "version 47" in header, "Expected GENCODE v47 GRCh38 GTF")
        for line in gtf:
            if line.startswith("#"):
                continue
            chrom, _, feature, start, end, _, strand, _, data = line.rstrip("\n").split("\t")
            if feature == "gene" and chrom in chromosomes:
                attrs = dict(GENE_FIELDS.findall(data))
                yield chrom, [stable_id(attrs["gene_id"]), attrs["gene_name"], int(start), int(end), strand, attrs["gene_type"]]


def read_ucsc(gencode_dir, chromosomes):
    def table(name):
        with gzip.open(gencode_dir / ("wgEncodeGencode" + name + "V47.txt.gz"), "rt") as stream:
            yield from csv.reader(stream, delimiter="\t")
    transcripts = {row[4]: (stable_id(row[0]), row[1], row[2]) for row in table("Attrs")}
    genes = {}
    for name in ("Comp", "PseudoGene"):
        for row in table(name):
            tx, chrom, strand = row[1:4]
            if chrom not in chromosomes:
                continue
            gene, symbol, biotype = transcripts[tx]
            start, end = int(row[4]) + 1, int(row[5])
            if gene in genes:
                old_chrom, record = genes[gene]
                require(old_chrom == chrom and [record[1], record[4], record[5]] == [symbol,strand,biotype],
                        f"Ambiguous UCSC mapping for {gene}")
                record[2] = min(record[2], start)
                record[3] = max(record[3], end)
            else:
                genes[gene] = (chrom, [gene, symbol, start, end, strand, biotype])
    yield from genes.values()


def audit(args):
    atlas = json.loads((ROOT / "records/human-genome.json").read_text())
    chromosomes = {source_chromosome(c["id"]): c for c in atlas["chromosomes"]}
    rows = {row[0]: (name, row) for name, c in chromosomes.items() for row in c["genes"]}
    require(len(rows) == sum(len(c["genes"]) for c in chromosomes.values()), "Duplicate atlas gene ID")
    found = set()
    source = read_ucsc if args.gtf.is_dir() else read_gtf
    for chrom, expected in source(args.gtf, chromosomes):
        gene = expected[0]
        require(gene not in found, f"Duplicate source gene {gene}")
        found.add(gene)
        require(gene in rows and rows[gene][0] == chrom and rows[gene][1][:6] == expected,
                f"Reference mismatch at {chrom} {gene}")
    require(found == rows.keys(), f"Atlas rows missing in source: {sorted(rows.keys()-found)[:10]}")

    names = defaultdict(set)
    with open_text(args.hgnc) as tsv:
        for r in csv.DictReader(tsv, delimiter="\t"):
            if r["status"] == "Approved" and r["name"]:
                names[r["ensembl_gene_id"]].add(r["name"])
    matched = 0
    for key, (_, row) in rows.items():
        source_names = names.get(key, set())
        name = next(iter(source_names)) if len(source_names) == 1 else None
        require(name == row[8], f"HGNC name mismatch for {key}")
        matched += name is not None

    with open_text(args.lengths) as lengths:
        by_name = {r[0]: int(r[1]) for r in csv.reader(lengths, delimiter="\t")}
    for name, chrom in chromosomes.items():
        require(chrom["length"] == by_name[name], f"Assembly length mismatch on {name}")

    source_bands = defaultdict(list)
    with open_text(args.bands) as bands:
        for name, start, end, _, stain in csv.reader(bands, delimiter="\t"):
            if name not in chromosomes or name == "chrM":
                continue
            prior = source_bands[name.removeprefix("chr")]
            require(int(start) == (prior[-1][0] if prior else 0), f"Noncontiguous UCSC bands on {name}")
            prior.append([int(end), STAINS.index(stain)])
    panel = (ROOT / "src/chromosome-panel.html").read_text()
    embedded = re.search(r"^const bands=(\{.+\});$", panel, flags=re.M)
    require(embedded and json.loads(embedded[1]) == dict(source_bands), "Cytogenetic band boundaries or stains differ")
    print(f"{len(rows):,} gene locations; {sum(r[5]=='protein_coding' for _, r in rows.values()):,} protein_coding; "
          f"{matched:,} HGNC names; {len(chromosomes)} sequence lengths; {sum(map(len, source_bands.values()))} nuclear bands. All matched.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ["gtf", "hgnc", "lengths", "bands"]:
        parser.add_argument(argument, type=Path)
    audit(parser.parse_args())
