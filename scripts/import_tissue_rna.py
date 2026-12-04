"""Rebuild the atlas RNA columns from the pinned HPA tissues and cervical vagus study.

First rebuild records/vagus-rna.json with its importer, then run:
    python scripts/import_tissue_rna.py --inputs /tmp/atlas-reference
The checked-in GENCODE reference supplies gene IDs, chromosome positions and gene types.
RNA is joined by exact Ensembl ID. Missing values and measured zeros stay distinct.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

from audit_tissue_source import ROOT, archive, rows_from_zip


# The order defines column indices and bit positions in saved gene records.
TISSUES = [
    ("brain", "Brain", "cerebral cortex"), ("lung", "Lung", "lung"),
    ("heart", "Heart", "heart muscle"), ("liver", "Liver", "liver"),
    ("pancreas", "Pancreas", "pancreas"), ("kidney", "Kidney", "kidney"),
    ("stomach", "Stomach", "stomach"), ("small-intestine", "Small intestine", "small intestine"),
    ("vagus", "Vagus nerve", "cervical vagus nerve"),
    ("adrenal", "Adrenal glands", "adrenal gland"), ("thyroid", "Thyroid", "thyroid gland"),
]


def hpa_readings(inputs):
    samples = {sample for key, _, sample in TISSUES if key != "vagus"}
    by_gene = {}
    for record in rows_from_zip(archive(inputs, "consensus.zip"), "rna_tissue_consensus.tsv"):
        sample = record["Tissue"]
        if sample not in samples:
            continue
        value = float(record["nTPM"])
        values = by_gene.setdefault(record["Gene"], {})
        if sample in values or not math.isfinite(value) or value < 0:
            raise ValueError(f"Invalid HPA reading for {record['Gene']} in {sample}")
        values[sample] = int(value) if value.is_integer() else value
    return by_gene


def update(inputs, genome_path, vagus_path):
    genome = json.loads(genome_path.read_text())
    nerve = json.loads(vagus_path.read_text())
    meta = nerve["meta"]
    if meta["threshold"] != 1 or meta["unit"] != "TPM" or meta["sampleCount"] != 5:
        raise ValueError("Unexpected vagus cohort, units or cutoff.")
    if any(not math.isfinite(value) or value < 0 for value in nerve["genes"].values()):
        raise ValueError("Vagus rows must contain finite, nonnegative TPM values.")
    hpa = hpa_readings(inputs)
    source = genome["expression"]["metadata"]
    hpa_method = {"sourceGroup": "hpa-consensus", "sourceUrl": source["source"], "unit": "nTPM",
                  "threshold": 1, "statistic": "Consensus nTPM"}
    nerve_method = {"sourceGroup": "human-vagus", "sourceUrl": meta["sourceUrl"], "unit": meta["unit"],
                    "threshold": meta["threshold"], "statistic": "Median TPM", "sampleCount": meta["sampleCount"]}
    tissues = []
    for index, (key, label, sample) in enumerate(TISSUES):
        method = nerve_method if key == "vagus" else hpa_method
        tissues.append({"key": key, "label": label, "sample": sample, "bit": 1 << index, **method})
    genome["tissues"] = tissues
    source["note"] = ("The HPA reference tissues use consensus RNA values from HPA and GTEx. "
                      "A missing Ensembl ID has no matched HPA measurement. Values below 1 nTPM can include "
                      "detectable RNA. These tissue samples contain a mixture of cell types.")
    genome["expression"]["vagus"] = meta

    fields = {name: index for index, name in enumerate(genome["geneFields"])}
    counts = Counter()
    for chromosome in genome["chromosomes"]:
        for row in chromosome["genes"]:
            gene = row[fields["id"]]
            tissue_data = hpa.get(gene, {})
            nerve_value = nerve["genes"].get(gene)
            values = [nerve_value if t["key"] == "vagus" else tissue_data.get(t["sample"]) for t in tissues]
            known_mask = active_mask = 0
            for tissue, value in zip(tissues, values):
                if value is not None:
                    known_mask |= tissue["bit"]
                    if value >= tissue["threshold"]:
                        active_mask |= tissue["bit"]
            row[fields["tissueValues"]] = values if known_mask else None
            row[fields["knownMask"]] = known_mask or None
            row[fields["activeMask"]] = active_mask if known_mask else None
            if tissue_data:
                counts["hpaMatched"] += 1
            if nerve_value is not None:
                counts["vagusMatched"] += 1
    genome["coverage"].update(counts)
    temp = genome_path.with_suffix(".rna.tmp")
    temp.write_text(json.dumps(genome, separators=(",", ":"), ensure_ascii=True) + "\n")
    temp.replace(genome_path)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path, help="Cache directory for the pinned HPA ZIP")
    parser.add_argument("--genome", default=ROOT / "records" / "human-genome.json", type=Path)
    parser.add_argument("--vagus", default=ROOT / "records" / "vagus-rna.json", type=Path)
    args = parser.parse_args()
    args.inputs.mkdir(parents=True, exist_ok=True)
    print(dict(update(args.inputs, args.genome, args.vagus)))
