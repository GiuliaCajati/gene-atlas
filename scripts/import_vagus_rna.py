"""Build the control-only human cervical vagus nerve record from GEO GSE233732.

Run from any directory: python3 scripts/import_vagus_rna.py --inputs /tmp/atlas-vagus
"""
import argparse
import csv
import gzip
import hashlib
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SERIES = "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE233732"
DOWNLOAD = "https://www.ncbi.nlm.nih.gov/geo/download/?acc=GSE233732&type=rnaseq_counts"
STUDY = "https://doi.org/10.1007/s00401-023-02612-x"
PIPELINE = "https://www.ncbi.nlm.nih.gov/geo/info/rnaseqcounts.html"
FTP = "https://ftp.ncbi.nlm.nih.gov/geo/"
COUNTS = FTP + "rnaseq_counts/GSE233nnn/GSE233732_"
FILES = {
    "samples.gz": (FTP + "series/GSE233nnn/GSE233732/matrix/GSE233732_series_matrix.txt.gz",
                   "e3f72d3449270d27f6d8c878454fbc4be8ebc12a7ebd4814c41d61ebfdb6efa8"),
    "ncbi-tpm.gz": (COUNTS + "norm_counts_TPM_GRCh38.p13_NCBI.tsv.gz",
                    "2729b2a99b9a9bf9f7c3ead63868f98f42f37456f4d8e85c6bc455d7c0506184"),
    "ncbi-raw.gz": (COUNTS + "raw_counts_GRCh38.p13_NCBI.tsv.gz",
                    "3d5b8b5a3926394b1eddef19e418b067d86e7c671aeab14cdb767933498b8641"),
    "ncbi-annot.gz": (FTP + "rnaseq_counts/annot/Human.GRCh38.p13.annot.tsv.gz",
                      "a0b6ff49b0851334c709edbd52ae9c80ae998d66d9a30185de364ffb4a59efea"),
    "hgnc20241001.tsv": (
        "https://storage.googleapis.com/public-download-files/hgnc/archive/archive/quarterly/tsv/hgnc_complete_set_2024-10-01.txt",
        "517a9f4e3dff5a2d5b4fe806f955a2714797a2877b43efd0a6baa0ac4f1ecb6e"),
}
THRESHOLD = 1
CONTROLS = {f"s{i + 23}": f"GSM{7433354 + i}" for i in range(5)}
GENE_ID = re.compile(r"ENSG\d{11}")
REF_CHR = {f"NC_{i:06d}": str(i) for i in range(1, 23)}
REF_CHR.update(NC_000023="X", NC_000024="Y", NC_012920="MT")


def checked_source(directory, name):
    url, checksum = FILES[name]
    path = directory / name
    if path.exists():
        content = path.read_bytes()
    else:
        with urlopen(url, timeout=90) as response:
            content = response.read()
    if hashlib.sha256(content).hexdigest() != checksum:
        raise ValueError(f"Source checksum mismatch: {url}")
    if not path.exists():
        path.write_bytes(content)
    return path


def read_rows(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def study_controls(path):
    fields = {}
    with gzip.open(path, "rt") as stream:
        for row in csv.reader(stream, delimiter="\t"):
            if not row:
                continue
            if row[0] == "!Sample_characteristics_ch1":
                if row[1].startswith("disease: "):
                    fields["disease"] = row[1:]
            elif row[0].startswith("!Sample_"):
                fields[row[0][8:]] = row[1:]
    all_samples = fields["geo_accession"]
    if len(all_samples) != 32 or len(set(all_samples)) != 32:
        raise ValueError("Unexpected set of GEO samples")
    if set(fields["organism_ch1"]) != {"Homo sapiens"} or set(fields["source_name_ch1"]) != {"vagus nerve"}:
        raise ValueError("Unexpected species or tissue")
    controls = {}
    for library, condition, title, accession in zip(
            fields["description"], fields["disease"], fields["title"], all_samples, strict=True):
        if condition == "disease: Ctrl" and re.fullmatch("Ctrl_[1-5]", title):
            controls[library] = accession
        elif condition != "disease: SARS-CoV-2" or not title.startswith("SARS-CoV-2_"):
            raise ValueError(f"Unexpected sample metadata for {accession}")
    if controls != CONTROLS:
        raise ValueError("The control libraries do not match the pinned cohort")
    return all_samples, list(controls.values())


def atlas_loci(genome):
    return {g[0]: (c["id"], g[1], g[2], g[3], g[4])
            for c in genome["chromosomes"] for g in c["genes"]}


def match_loci(annotations, hgnc, genome):
    # RefSeq GeneID is the key in both NCBI matrices. Use identifiers in the
    # frozen NCBI and HGNC tables; a symbol alone never assigns a measurement.
    ids = defaultdict(set)
    names = defaultdict(set)
    for row in read_rows(hgnc):
        if row["status"] != "Approved" or not row["entrez_id"]:
            continue
        gene = row["entrez_id"]
        if GENE_ID.fullmatch(row["ensembl_gene_id"]):
            ids[gene].add(row["ensembl_gene_id"])
        names[gene].add(row["symbol"])
        names[gene].update(s for col in ("prev_symbol", "alias_symbol")
                           for s in row[col].split("|") if s)
    for gene, a in annotations.items():
        if a["EnsemblGeneID"]:
            ids[gene].add(a["EnsemblGeneID"])
    sources_per_id = Counter(ens for gene in annotations for ens in ids[gene])
    loci = atlas_loci(genome)
    matched, excluded = {}, Counter()
    for gene, a in annotations.items():
        if a["Status"] != "active":
            excluded["inactiveNcbiGene"] += 1
            continue
        if len(ids[gene]) != 1:
            excluded["missingOrAmbiguousCrossReference"] += 1
            continue
        ens = next(iter(ids[gene]))
        if ens not in loci or sources_per_id[ens] != 1:
            excluded["absentOrNonUniqueAtlasId"] += 1
            continue
        chrom, symbol, start, stop, strand = loci[ens]
        source_chrom = REF_CHR.get(a["ChrAcc"].split(".")[0]) if ";" not in a["ChrAcc"] else None
        if source_chrom != chrom or a["Orientation"] != {"+": "positive", "-": "negative"}[strand]:
            excluded["chromosomeOrStrandMismatch"] += 1
            continue
        if int(a["ChrStart"]) > stop or int(a["ChrStop"]) < start:
            excluded["noCoordinateOverlap"] += 1
            continue
        if symbol != a["Symbol"] and not {symbol, a["Symbol"]} <= names[gene]:
            excluded["unconfirmedSymbolChange"] += 1
            continue
        matched[gene] = ens
    return matched, dict(excluded)


def build(directory, genome):
    paths = {name: checked_source(directory, name) for name in FILES}
    samples, controls = study_controls(paths["samples.gz"])
    annotations = {}
    for row in read_rows(paths["ncbi-annot.gz"]):
        if row["GeneID"] in annotations:
            raise ValueError("Duplicate GeneID in the NCBI annotation")
        annotations[row["GeneID"]] = row
    matched, excluded = match_loci(annotations, paths["hgnc20241001.tsv"], genome)
    expected = {"GeneID", *samples}
    expressed_chroms = {s: set() for s in controls}
    positive_counts, total_counts, tpm_sums = Counter(), Counter(), Counter()
    seen = set()
    genes = {}
    for count, tpm in zip(read_rows(paths["ncbi-raw.gz"]), read_rows(paths["ncbi-tpm.gz"]), strict=True):
        gene = count["GeneID"]
        if (gene in seen or gene != tpm["GeneID"] or gene not in annotations
                or set(count) != expected or set(tpm) != expected):
            raise ValueError(f"Gene or sample mismatch in NCBI matrices at {gene}")
        seen.add(gene)
        chrom = REF_CHR.get(annotations[gene]["ChrAcc"].partition(".")[0])
        values = []
        for sample in controls:
            n, value = int(count[sample]), float(tpm[sample])
            if n < 0 or value < 0 or not math.isfinite(value) or (n > 0) != (value > 0):
                raise ValueError(f"Invalid count/TPM for {gene} in {sample}")
            if n:
                expressed_chroms[sample].add(chrom)
                positive_counts[sample] += 1
            total_counts[sample] += n
            tpm_sums[sample] += value
            values.append(value)
        if gene in matched:
            genes[matched[gene]] = statistics.median(values)
    if seen != set(annotations):
        raise ValueError("NCBI raw-count and TPM gene sets differ from the annotation")
    autosomes = {str(i) for i in range(1, 23)}
    for sample in controls:
        if not autosomes <= expressed_chroms[sample] or not math.isclose(tpm_sums[sample], 1e6, rel_tol=0.001):
            raise ValueError(f"Incomplete autosome coverage or TPM scaling in {sample}")
    meta = {
        "label": "Vagus nerve", "sample": "cervical vagus nerve",
        "sourceLabel": "NCBI GEO GSE233732", "sourceUrl": DOWNLOAD, "studyUrl": STUDY,
        "seriesUrl": SERIES, "methodsUrl": PIPELINE,
        "study": "Woo et al. (2023), Vagus nerve inflammation contributes to dysautonomia in COVID-19",
        "description": "Postmortem bulk RNA from the cervical vagus nerve below the sensory ganglia. The five controls died of other causes and did not have COVID-19.",
        "sampleCount": len(controls), "sampleAccessions": controls,
        "excludedCaseSamples": len(samples) - len(controls),
        "unit": "TPM", "statistic": "median", "threshold": THRESHOLD,
        "normalization": "Median of the five TPM values in NCBI GEO’s uniformly processed, GRCh38.p13-normalized matrix. TPM already accounts for gene length and sample sequencing depth. The atlas does not recalculate TPM or round before filtering.",
        "detection": "A median of at least 1 TPM means that at least three of five controls reached 1 TPM.",
        "zero": "A median of zero means at least three controls had no assigned counts for this gene. RNA may have been observed in the other controls.",
        "missing": "No eligible GEO gene measurement matched the GENCODE v47 locus. Required a unique stable ID and corresponding reference chromosome, strand and gene span.",
        "limitations": "RNA can originate in nerve fibers, supporting cells or other cells in these mixed samples. The nerve data have a different sampling and normalization method from HPA tissue consensus nTPM. One control had nonzero counts for substantially fewer genes than the others.",
        "annotation": "NCBI GRCh38.p13 GeneIDs and the October 2024 HGNC cross-reference mapped to a single GENCODE v47 Ensembl ID in both directions. Required active NCBI record, agreeing chromosome and strand, overlapping coordinates and matching symbols or HGNC-confirmed aliases.",
        "qc": {"nonzeroGeneCounts": dict(positive_counts), "assignedCounts": dict(total_counts),
               "autosomesWithAssignedCountsPerControl": 22,
               "sourceChoice": "The NCBI-generated counts have signal on every autosome for all five controls. In the separate submitter-supplied count file two controls have multiple entire autosomes with no counts."},
        "sourceGeneCount": len(seen), "mappedGenes": len(genes), "excludedSourceGenes": excluded,
        "activeGenes": sum(value >= THRESHOLD for value in genes.values()),
        "zeroMedianGenes": sum(value == 0 for value in genes.values()),
        "sources": {url: checksum for url, checksum in FILES.values()},
    }
    return {"meta": meta, "genes": dict(sorted(genes.items()))}


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--inputs", type=Path, default=Path("/tmp/atlas-vagus"))
    arg.add_argument("--genome", type=Path, default=ROOT / "records/human-genome.json")
    arg.add_argument("--output", type=Path, default=ROOT / "records/vagus-rna.json")
    args = arg.parse_args()
    args.inputs.mkdir(parents=True, exist_ok=True)
    record = build(args.inputs, json.loads(args.genome.read_text()))
    tmp = args.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")
    tmp.replace(args.output)
    print(json.dumps({k: record["meta"][k] for k in
                      ("sourceGeneCount", "mappedGenes", "excludedSourceGenes", "activeGenes", "zeroMedianGenes")}))


if __name__ == "__main__":
    main()
