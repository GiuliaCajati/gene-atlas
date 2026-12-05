"""Join public NCBI RefSeq summaries and ClinGen gene–disease evaluations to GENCODE.

Usage: python scripts/import_refseq_clingen.py human_gene_info.gz hgnc.tsv ncbiRefSeqLink.txt.gz clingen.csv
Supply the four downloaded snapshots listed in the records' metadata.
"""
import argparse
import csv
import gzip
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFSEQ = "https://hgdownload.soe.ucsc.edu/goldenPath/hg38/database/ncbiRefSeqLink.txt.gz"
NCBI = "https://ftp.ncbi.nlm.nih.gov/gene/DATA/GENE_INFO/Mammalia/Homo_sapiens.gene_info.gz"
CLINGEN = "https://search.clinicalgenome.org/kb/gene-validity/download"
CLASS_RANK = {"Definitive": 0, "Strong": 1, "Moderate": 2}
INHERITANCE = {"AD": "Autosomal dominant", "AR": "Autosomal recessive", "XL": "X-linked",
               "MT": "Mitochondrial", "SD": "Semidominant", "UD": "Undetermined"}


def index_ids(atlas_ids, gene_info, hgnc):
    gene_links, hgnc_links = defaultdict(set), defaultdict(set)
    with gzip.open(gene_info, "rt", encoding="utf-8") as infile:
        for row in csv.DictReader(infile, delimiter="\t"):
            if row["#tax_id"] == "9606":
                for ref in row["dbXrefs"].split("|"):
                    if ref.startswith("Ensembl:ENSG"):
                        gene_links[row["GeneID"]].add(ref.split(":")[1])
    with hgnc.open(encoding="utf-8") as infile:
        for row in csv.DictReader(infile, delimiter="\t"):
            ens = row["ensembl_gene_id"]
            if ens and row["status"] == "Approved":
                hgnc_links[row["hgnc_id"]].add(ens)
                if row["entrez_id"]:
                    gene_links[row["entrez_id"]].add(ens)
    def unambiguous(links):
        unique = {k: next(iter(values)) for k, values in links.items() if len(values) == 1}
        reverse = defaultdict(set)
        for key, value in unique.items():
            reverse[value].add(key)
        return {key: value for key, value in unique.items()
                if value in atlas_ids and len(reverse[value]) == 1}
    return unambiguous(gene_links), unambiguous(hgnc_links)


def excerpt(description):
    # Only RefSeq-authored summaries. Other credited descriptions and evidence
    # metadata can appear in the same free-text column.
    match = re.search(r'\[provided by RefSeq, [^\]]+\]', description)
    if not match:
        return ""
    clean = " ".join(description[:match.start()].split())
    if not clean or "[supplied by" in clean or "Publication Note:" in clean:
        return ""
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', clean)
    first = sentences[0]
    if len(sentences) > 1 and len(first) + len(sentences[1]) < 480:
        first += " " + sentences[1]
    return first if len(first) < 900 else ""


def write(filename, meta, fields, genes):
    obj = {"meta": meta, "fields": fields, "genes": dict(sorted(genes.items()))}
    (ROOT / "records" / filename).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"))+"\n")


def main(args):
    genome = json.loads((ROOT / "records/human-genome.json").read_text())
    loci = {g[0]: g[5] for c in genome["chromosomes"] for g in c["genes"]}
    ncbi, hgnc = index_ids(loci, args.ncbi, args.hgnc)
    genes = {ens: [int(key), "", ""] for key, ens in ncbi.items()}
    with gzip.open(args.refseq, "rt", encoding="utf-8") as infile:
        for line in infile:
            col = line.rstrip("\n").split("\t")
            ens = ncbi.get(col[6])
            if not ens or col[12] != "BestRefSeq" or col[10] == "true":
                continue
            if col[8] and hgnc.get("HGNC:" + col[8], ens) != ens:
                continue
            coding = loci[ens] == "protein_coding"
            if "pseudogene" in loci[ens] or coding != (col[13] == "protein_coding"):
                continue
            record = genes[ens]
            if not coding and not record[1] and col[0].startswith("NR_"):
                record[1] = re.sub(r", transcript variant [^,]*$", "", col[3])
            if not record[2]:
                record[2] = excerpt(col[17])
    def checksum(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    names = {NCBI:checksum(args.ncbi),genome["names"]["source"]:checksum(args.hgnc)}
    write("refseq-overviews.json", {"sources":{**names,REFSEQ:checksum(args.refseq)},
          "method":"Unambiguous NCBI Gene/HGNC Ensembl cross-references. RNA product names from curated NR transcripts. Summaries are opening complete sentences credited to RefSeq.",
          "namedRnas":sum(bool(x[1]) for x in genes.values()),"summaries":sum(bool(x[2]) for x in genes.values())},
          ["ncbiGene","rnaProduct","summary"], genes)
    validity = defaultdict(list)
    with args.clingen.open(encoding="utf-8-sig") as infile:
        date = None
        for row in csv.reader(infile):
            if row and row[0].startswith("FILE CREATED:"):
                date = row[0].split(":",1)[1].strip()
            if len(row) < 10 or row[6] not in CLASS_RANK or row[2].lower().startswith("obsolete "):
                continue
            ens = hgnc.get(row[1])
            if not ens:
                continue
            assert row[7].startswith("https://search.clinicalgenome.org/kb/gene-validity/")
            validity[ens].append([row[2], INHERITANCE[row[4]], row[6], row[7], row[8][:10]])
    if not date:
        raise ValueError("Missing ClinGen report date")
    for results in validity.values():
        results.sort(key=lambda r: (CLASS_RANK[r[2]],r[0].casefold(),r[1],r[4]))
    write("gene-disease-validity.json", {"created":date,"sources":{CLINGEN:checksum(args.clingen),genome["names"]["source"]:checksum(args.hgnc)},
          "method":"ClinGen gene-level evaluations marked Definitive, Strong or Moderate with an unambiguous HGNC cross-reference and a current condition label. Gene-level findings do not classify a particular allele."},
          ["condition","inheritance","classification","report","reviewDate"],validity)
    print(f"{len(genes):,} NCBI links, {sum(bool(x[1]) for x in genes.values()):,} RNA names, {sum(bool(x[2]) for x in genes.values()):,} RefSeq summaries, {sum(map(len,validity.values())):,} ClinGen evaluations across {len(validity):,} genes.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("ncbi","hgnc","refseq","clingen"):
        parser.add_argument(name,type=Path)
    main(parser.parse_args())
