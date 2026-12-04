#!/usr/bin/env python3
"""Select examples from UCSC's GRCh38 dbSNP 155 Common release.

Download the bigBed from SOURCE and the official UCSC bigBedToBed executable
(https://hgdownload.soe.ucsc.edu/admin/exe/). From the repository root run
    python3 scripts/import_population_alleles.py path/to/dbSnp155Common.bb
"""
import argparse
import hashlib
import gzip
import io
import json
import subprocess
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://hgdownload.soe.ucsc.edu/gbdb/hg38/snp/dbSnp155Common.bb"
TRACK = "https://genome.ucsc.edu/cgi-bin/hgTrackUi?db=hg38&g=dbSnp155Composite"
SHA256 = "07ea9dc1be5f6107679ad9db4adc87163f03cb6bd45a757fa39d3746b62205e0"
PHASE3 = "https://ftp.1000genomes.ebi.ac.uk/vol1/ftp/release/20130502/"
MT_VCF = PHASE3 + "ALL.chrMT.phase3_callmom-v0_4.20130502.genotypes.vcf.gz"
MT_PANEL = PHASE3 + "integrated_call_samples_v3.20130502.ALL.panel"
MT_RSID = ("https://api.genome.ucsc.edu/getData/track?genome=hg38;track=dbSnp155;"
           "chrom=chrM;start=0;end=16569;maxItemsOutput=100000")
MT_VCF_SHA = "ab1a8264c49c15728905d60dd11c881697ffcfe88f0437cfe01ad07a4e74c726"
PANEL_SHA = "b4023dc6ee2d62ee89c8d4d347db4d348e65518d66d346574cdae7a4bbd76858"
MT_ROWS_SHA = "1df31c81e1f2eccbff9b1cac3763cbeacc19704fede610b3e3c816a3380365c8"
BASES = frozenset("ACGT")
EXCLUDE_NOTES = {
    "altIsAmbiguous", "classMismatch", "clusterError", "freqIncomplete",
    "freqIsAmbiguous", "freqNotMapped", "freqNotRefAlt", "multiMap",
    "otherMapErr", "refIsAmbiguous", "refIsSingleton", "refMismatch",
}


def variant(fields, position):
    """Require two unambiguous matching bases in the Phase 3 frequency report."""
    if fields[13] != "snv" or fields[5] != "1" or int(fields[2]) != position:
        return None
    ref = fields[4]
    alt = fields[6].rstrip(",")
    if ref not in BASES or alt not in BASES or ref == alt:
        return None
    if not EXCLUDE_NOTES.isdisjoint(fields[14].split(",")):
        return None
    rsid = fields[3]
    if not rsid.startswith("rs") or not rsid[2:].isdigit():
        raise ValueError(f"Unexpected dbSNP identifier: {rsid}")
    # The documented first frequency project is 1000Genomes for this build.
    major = fields[10].partition(",")[0]
    minor = fields[11].partition(",")[0]
    if {major, minor} != {ref, alt}:
        return None
    minority_frequency = float(fields[9].partition(",")[0])
    if not 0.01 <= minority_frequency <= 0.5:
        return None
    alt_frequency = minority_frequency if alt == minor else 1 - minority_frequency
    return [rsid, position, ref, alt, round(alt_frequency, 7)]


def chromosome_rows(reader, bigbed, chrom, length):
    # Bound the UCSC reader's peak memory. Non-SNVs spanning two windows can
    # appear in both windows and are never used.
    window = 10_000_000
    for start in range(0, length, window):
        stop = min(start + window, length)
        options = [f"-chrom={chrom}", f"-start={start}", f"-end={stop}"]
        command = [reader, *options, str(bigbed), "stdout"]
        with subprocess.Popen(command, stdout=subprocess.PIPE, text=True,
                              encoding="ascii") as reader_process:
            for line in reader_process.stdout:
                fields = line.rstrip("\n").split("\t")
                if len(fields) != 17 or fields[0] != chrom:
                    raise ValueError("Unexpected bigDbSnp schema or chromosome.")
                position = int(fields[1]) + 1
                if start < position <= stop:
                    yield position, fields
            if reader_process.wait():
                raise RuntimeError(f"bigBedToBed failed for {chrom}:{start}-{stop}")


def match_chromosome(genes, source_rows):
    """Sweep sorted 1-based inclusive gene intervals; overlaps may match both."""
    intervals = sorted((row[2], row[3], row[0]) for row in genes)
    pending = 0
    active = {}
    examples = {}
    last_position = 0
    for position, fields in source_rows:
        if position < last_position:
            raise ValueError("Source is not sorted by position.")
        last_position = position
        while pending < len(intervals) and intervals[pending][0] <= position:
            _, end, gene_id = intervals[pending]
            active[gene_id] = end
            pending += 1
        expired = [gene_id for gene_id, end in active.items() if end < position]
        for gene_id in expired:
            del active[gene_id]
        if not active:
            continue
        row = variant(fields, position)
        if row is None:
            continue
        for gene_id in active:
            matches = examples.get(gene_id)
            if matches is None:
                examples[gene_id] = [row]
            elif matches[-1][1] != position:
                # Preserve the first and last eligible distinct coordinates.
                if len(matches) == 1:
                    matches.append(row)
                else:
                    matches[1] = row
    return examples


def small_source(url, checksum=None, path=None):
    if path is None:
        with urlopen(url, timeout=60) as response:
            data = response.read()
    else:
        data = path.read_bytes()
    if checksum and hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError(f"Unexpected source checksum: {url}")
    return data


def mitochondrial_examples(genes, vcf, panel, dbsnp):
    """Match positions/bases to dbSNP; give every person one consensus call."""
    dbsnp_rows = sorted(
        (r["chromStart"] + 1, r["ref"], r["alts"].rstrip(","), r["name"])
        for r in dbsnp["dbSnp155"]
        if r["class"] == "snv" and r["altCount"] == 1
        and r["chromStart"] + 1 == r["chromEnd"] and r["chrom"] == "chrM"
        and r["ref"] in BASES and r["alts"].rstrip(",") in BASES
        and EXCLUDE_NOTES.isdisjoint(r["ucscNotes"].split(","))
    )
    # UCSC's API adds a new timestamp on each request. Pin relevant data fields.
    digest = hashlib.sha256(json.dumps(dbsnp_rows, separators=(",", ":")).encode())
    if dbsnp["genome"] != "hg38" or digest.hexdigest() != MT_ROWS_SHA:
        raise ValueError("Unexpected GRCh38 mitochondrial dbSNP release.")
    rsids = {}
    for pos, ref, alt, rsid in dbsnp_rows:
        rsids.setdefault((pos, ref, alt), []).append(rsid)
    members = {line.split()[0] for line in panel.decode().splitlines()[1:]}
    if len(members) != 2504:
        raise ValueError("Unexpected number of Phase 3 panel individuals.")
    sites = {}
    with gzip.open(io.BytesIO(vcf), "rt") as rows:
        reference_verified = False
        for line in rows:
            if line.startswith("##reference="):
                reference_verified = "|NC_012920.1|" in line
            if line.startswith("#CHROM"):
                sample_names = line.rstrip().split("\t")[9:]
                break
        else:
            raise ValueError("Missing mitochondrial VCF header.")
        columns = [i + 9 for i, name in enumerate(sample_names) if name in members]
        if not reference_verified or len(columns) != 2503:
            raise ValueError("Unexpected mitochondrial reference or panel overlap.")
        for line in rows:
            fields = line.rstrip().split("\t")
            pos, ref, alt = int(fields[1]), fields[3], fields[4]
            matches = rsids.get((pos, ref, alt), [])
            # fa = genotype called from the consensus FASTA, as documented in VCF.
            if len(matches) != 1 or fields[0] != "MT" or fields[6] != "fa" or fields[8] != "GT":
                continue
            calls = [fields[index] for index in columns]
            if not set(calls) <= {"0", "1"}:
                raise ValueError("Expected one consensus base per matched person.")
            alt_count = calls.count("1")
            minor_count = min(alt_count, len(calls) - alt_count)
            if minor_count < 2:
                continue
            if pos in sites:
                raise ValueError("Ambiguous mitochondrial coordinate.")
            row = [matches[0], pos, ref, alt, round(alt_count / len(calls), 7)]
            sites[pos] = (minor_count, row)

    examples = {}
    for gene_id, _, start, end, *_ in genes:
        eligible = [item for pos, item in sites.items() if start <= pos <= end]
        # Keep the two best-observed minor alleles, using position to break ties.
        eligible.sort(key=lambda item: (-item[0], item[1][1]))
        if eligible:
            examples[gene_id] = sorted((row for _, row in eligible[:2]), key=lambda row: row[1])
    return examples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bigbed", type=Path)
    parser.add_argument("--reader", default="bigBedToBed")
    parser.add_argument("--genome", type=Path, default=ROOT / "records/human-genome.json")
    parser.add_argument("--output", type=Path, default=ROOT / "records/population-alleles.json")
    parser.add_argument("--mt-vcf", type=Path, help="Use a local copy of the pinned mitochondrial VCF.")
    parser.add_argument("--mt-panel", type=Path, help="Use the local Phase 3 sample panel.")
    parser.add_argument("--mt-dbsnp", type=Path, help="Use local UCSC dbSNP 155 chrM API JSON.")
    args = parser.parse_args()
    with args.bigbed.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != SHA256:
            raise ValueError("Input differs from the pinned UCSC GRCh38 dbSNP 155 Common file.")
    catalog = json.loads(args.genome.read_text())
    if "GRCh38" not in str(catalog["assembly"]) or catalog["coordinates"] != "1-based inclusive":
        raise ValueError("Expected 1-based inclusive GRCh38 atlas catalog.")
    examples = {}
    for chromosome in catalog["chromosomes"]:
        name = chromosome["id"]
        chrom = "chrM" if name == "MT" else "chr" + name
        if name == "MT":
            vcf = small_source(MT_VCF, MT_VCF_SHA, args.mt_vcf)
            panel = small_source(MT_PANEL, PANEL_SHA, args.mt_panel)
            dbsnp = json.loads(small_source(MT_RSID, path=args.mt_dbsnp))
            found = mitochondrial_examples(chromosome["genes"], vcf, panel, dbsnp)
        else:
            source_rows = chromosome_rows(args.reader, args.bigbed, chrom, chromosome["length"])
            found = match_chromosome(chromosome["genes"], source_rows)
        if not found and name not in {"MT", "Y"}:
            raise ValueError(f"Unexpected empty common-SNP result on {chrom}.")
        examples.update(found)
        print(f"{chrom}: {len(found):,} loci with examples", flush=True)

    record = {
        "meta": {
            "source": "1000 Genomes Phase 3; UCSC dbSNP 155 (hg38)",
            "url": SOURCE, "documentation": TRACK, "sourceSha256": SHA256,
            "assembly": "GRCh38", "position": "1-based, GRCh38 forward strand",
            "frequency": "Nuclear chromosomes: ALT fraction of sampled allele copies in the pooled 1000 Genomes Phase 3 panel; minor allele frequency at least 1%.",
            "mitochondria": {
                "source": "1000 Genomes Phase 3 mitochondrial consensus calls",
                "methods": PHASE3 + "README_chrMT_phase3_callmom.md",
                "vcf": MT_VCF, "samplePanel": MT_PANEL, "rsidCrosswalk": MT_RSID,
                "reference": "NC_012920.1", "matchedIndividuals": 2503,
                "selection": "The two highest minor allele counts among qualifying biallelic SNVs for each locus. Each base was observed in at least two people. Same GRCh38 coordinate and alleles matched to one dbSNP rsID.",
                "frequency": "Fraction of matched panel participants with the alternate consensus base, one call per person. This frequency does not measure heteroplasmy within a person.",
            },
            "selection": "Nuclear chromosomes: first and last eligible distinct biallelic SNV coordinates within each GENCODE gene span, including introns. Mapping and allele anomalies are excluded. Physical overlap alone does not establish a gene effect or a disease link.",
            "genesWithExamples": len(examples),
            "exampleCountAcrossGenes": sum(map(len, examples.values())),
        },
        "fields": ["rsid", "position", "ref", "alt", "altFrequency"],
        "genes": examples,
    }
    temporary = args.output.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, separators=(",", ":")) + "\n")
    temporary.replace(args.output)


if __name__ == "__main__":
    main()
