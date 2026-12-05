"""Reconcile the atlas with the versioned HPA downloads and the imported human vagus study.

    python scripts/audit_tissue_source.py --inputs /tmp/atlas-reference --check-browser-logic

The command downloads the two pinned ZIPs if missing. Existing files are
accepted only when their SHA-256 matches. The vagus importer pins the original
GEO count matrix and the cohort used to create its separate TPM dataset.
"""
import argparse
from collections import Counter
import csv
import hashlib
from io import TextIOWrapper
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://v25.proteinatlas.org/download/"
ARCHIVES = {
    "consensus.zip": (BASE + "tsv/rna_tissue_consensus.tsv.zip", "b001903da23f802c8dfbd1b6b3a8c20b831fedd4932f4bb721b06622d83ae60b"),
    "classes.zip": (BASE + "proteinatlas.tsv.zip", "ad401f8519ecdee5b67b0ad3bf28175d402d1ea0ad6c542b90fcab2bee39b470"),
}
TISSUES = {"brain": "cerebral cortex", "lung": "lung", "heart": "heart muscle",
           "liver": "liver", "pancreas": "pancreas", "kidney": "kidney",
           "stomach": "stomach", "small-intestine": "small intestine",
           "adrenal": "adrenal gland", "thyroid": "thyroid gland"}
CLASSES = {"enzyme": "Enzymes", "transport": "Transporters", "transcription": "Transcription factors",
           "gpcr": "G-protein coupled receptors", "channel": "Voltage-gated ion channels",
           "ribosome": "Ribosomal proteins"}
CHROMS = [str(i) for i in range(1, 23)] + ["X", "Y", "MT"]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def archive(directory, filename):
    path = directory / filename
    url, expected = ARCHIVES[filename]
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as target:
            tmp = Path(target.name)
            try:
                with urlopen(url, timeout=90) as response:
                    shutil.copyfileobj(response, target)
            except BaseException:
                tmp.unlink(missing_ok=True)
                raise
        if hashlib.sha256(tmp.read_bytes()).hexdigest() != expected:
            tmp.unlink()
            raise ValueError("Downloaded file does not match the pinned hash: " + url)
        tmp.replace(path)
    check(hashlib.sha256(path.read_bytes()).hexdigest() == expected, "Changed source file: " + str(path))
    return path


def rows_from_zip(path, member):
    with ZipFile(path) as zipped, zipped.open(member) as source:
        yield from csv.DictReader(TextIOWrapper(source, encoding="utf-8"), delimiter="\t")


def read_sources(directory):
    measurements = {}
    for row in rows_from_zip(archive(directory, "consensus.zip"), "rna_tissue_consensus.tsv"):
        if row["Tissue"] in TISSUES.values():
            readings = measurements.setdefault(row["Gene"], {})
            check(row["Tissue"] not in readings, "Repeated HPA gene/tissue row: " + str(row))
            readings[row["Tissue"]] = float(row["nTPM"])
    roles = {}
    for row in rows_from_zip(archive(directory, "classes.zip"), "proteinatlas.tsv"):
        values = {value.strip() for value in row["Protein class"].split(",")}
        check(row["Ensembl"] not in roles, "Repeated protein-class gene: " + row["Ensembl"])
        roles[row["Ensembl"]] = {name for name, label in CLASSES.items() if label in values}
    return measurements, roles


# Run exactly the two shipped modules which assemble tissue ranking and filtered lists.
# Compare IDs, thresholds and measured denominators against the upstream tables.
BROWSER = """
const fs = require('node:fs'), crypto = require('node:crypto');
global.window = global;
const sources = {'human-specific-data':'human-specific', 'featured-proteins-data':'featured-proteins'};
global.document = {getElementById(id) {
  return {textContent:fs.readFileSync('records/' + sources[id] + '.json', 'utf8')};
}};
require('./src/species-filter.js');
require('./src/tissue-rankings.js');
const atlas = JSON.parse(fs.readFileSync('records/human-genome.json'));
const app = createTissueExplorer(atlas), result = {};
const scopes = ['all','human-lineage','protein-coding'].map(name => [name, name, null]);
for (const group of atlasSpecies.featuredGroups.values()) {
  const species = 'protein-coding';
  for (const topic of ['all', ...group.topics.map(t => t.id)]) {
    const state = {species, group:group.id, topic};
    scopes.push([group.id + ':' + topic, species, atlasSpecies.geneSelection(state)]);
  }
  for (const item of group.proteins) {
    const state = {species, group:group.id, topic:'all', protein:item.id};
    scopes.push(['gene:' + item.id, species, atlasSpecies.geneSelection(state)]);
  }
}
for (const [scope, species, selection] of scopes) {
  for (const tissue of atlas.tissues) {
    const s = app.summary(tissue.key, species, selection);
    if (!selection) {
      const hash = rows => crypto.createHash('sha256').update(rows.map(g => g.id).join('\\n')).digest('hex');
      result[[scope,tissue.key,'rating'].join('/')] = [hash(s.genes), hash(s.distinctiveGenes), s.comparableTissues];
    }
    for (const c of s.chromosomes) {
      const ids = s.genes.filter(g=>g.chr===c.id).map(g=>g.id).sort();
      const hash = crypto.createHash('sha256').update(ids.join('\\n')).digest('hex');
      result[[scope,tissue.key,c.id].join('/')] = [c.total,c.measured,c.active,c.share,hash];
    }
  }
}
console.log(JSON.stringify(result));
"""


def verify(inputs, browser_logic):
    genome = json.loads((ROOT / "records/human-genome.json").read_text())
    lineage = json.loads((ROOT / "records/human-specific.json").read_text())
    selected = lineage["genes"].keys() | lineage["sharedChanges"].keys()
    fields = {name: index for index, name in enumerate(genome["geneFields"])}
    tissues = genome["tissues"]
    check({t["key"]: t["sample"] for t in tissues} == {**TISSUES, "vagus": "cervical vagus nerve"},
          "Unexpected key-to-source tissue mapping")
    check([t["bit"] for t in tissues] == [1 << index for index in range(len(tissues))], "Invalid bit assignment")
    check([t["key"] for t in tissues] == ["brain", "lung", "heart", "liver", "pancreas", "kidney", "stomach",
                                         "small-intestine", "vagus", "adrenal", "thyroid"],
          "Unexpected tissue column order")
    check([c["id"] for c in genome["chromosomes"]] == CHROMS, "Unexpected chromosome set")
    check({r["key"]: r["matchString"] for r in genome["roles"]} == CLASSES, "Unexpected HPA class mapping")
    check(all(t["unit"] == "nTPM" and t["threshold"] == 1 and t["sourceGroup"] == "hpa-consensus"
              for t in tissues if t["key"] in TISSUES), "Unexpected HPA units, source or threshold")
    nerve = json.loads((ROOT / "records/vagus-rna.json").read_text())
    vagus = next(t for t in tissues if t["key"] == "vagus")
    check(vagus["unit"] == nerve["meta"]["unit"] == "TPM" and
          vagus["threshold"] == nerve["meta"]["threshold"] == 1 and
          vagus["sampleCount"] == nerve["meta"]["sampleCount"] == 5 and
          vagus["sourceGroup"] == "human-vagus", "Unexpected vagus units, cohort or threshold")
    measurements, classes = read_sources(inputs)
    expected = {key: {sid: values[sample] for sid, values in measurements.items() if sample in values}
                for key, sample in TISSUES.items()}
    expected["vagus"] = nerve["genes"]
    guide = json.loads((ROOT / "records/GAD1.json").read_text())
    guide_values = {t["key"]: t["value"] for t in guide["bodyMap"]["tissues"]}
    check(guide_values == {key: values.get(guide["gene"]["ensembl"]) for key, values in expected.items()},
          "GAD1 guide differs from upstream values")
    protein_coding = {r[0] for c in genome["chromosomes"] for r in c["genes"] if r[5] == "protein_coding"}
    scopes = {"all": None, "human-lineage": selected, "protein-coding": protein_coding}
    for group in json.loads((ROOT / "records/featured-proteins.json").read_text())["groups"]:
        by_symbol = {p["symbol"]: p["id"] for p in group["proteins"]}
        scopes[group["id"] + ":all"] = set(by_symbol.values())
        for topic in group["topics"]:
            scopes[group["id"] + ":" + topic["id"]] = {by_symbol[p["symbol"]] for p in topic["cards"]}
        for gene in by_symbol.values():
            scopes["gene:" + gene] = {gene}
    all_ids = set()
    totals, role_totals, measured_counts = Counter(), Counter(), Counter()
    stats = {}
    for c in genome["chromosomes"]:
        counts = Counter()
        for row in c["genes"]:
            gene = row[fields["id"]]
            check(gene not in all_ids, "Duplicate atlas gene ID: " + gene)
            all_ids.add(gene)
            allowed = classes.get(gene)
            found = sum(role["bit"] for role in genome["roles"] if role["key"] in (allowed or set()))
            check(row[fields["roleMask"]] == (found if gene in classes else None), "Class assignment mismatch: " + gene)
            counts.update(allowed or set())
            source_values = [expected[t["key"]].get(gene) for t in tissues]
            known = sum(t["bit"] for t, v in zip(tissues, source_values) if v is not None)
            active = sum(t["bit"] for t, v in zip(tissues, source_values)
                         if v is not None and v >= t["threshold"])
            check(row[fields["tissueValues"]] == (source_values if known else None),
                  "Numerical tissue value mismatch: " + gene)
            check(row[fields["knownMask"]] == (known or None), "Known/missing mask mismatch: " + gene)
            check(row[fields["activeMask"]] == (active if known else None), "Threshold mask mismatch: " + gene)
            for tissue in tissues:
                if known & tissue["bit"]:
                    measured_counts[tissue["key"]] += 1
                if active & tissue["bit"]:
                    totals[tissue["key"]] += 1
        role_totals.update(counts)
        check(c["roleCounts"] == {role["key"]:counts[role["key"]] for role in genome["roles"]},
              "Chromosome class total mismatch: " + c["id"])
        for scope, eligible in scopes.items():
            ids = [r[0] for r in c["genes"] if eligible is None or r[0] in eligible]
            for tissue in tissues:
                key = tissue["key"]
                source = expected[key]
                measured = [gene for gene in ids if gene in source]
                at_cutoff = sorted(gene for gene in measured if source[gene] >= tissue["threshold"])
                fraction = len(at_cutoff)/len(measured) if measured else None
                digest = hashlib.sha256("\n".join(at_cutoff).encode()).hexdigest()
                stats[f"{scope}/{key}/{c['id']}"] = [len(ids), len(measured), len(at_cutoff), fraction, digest]
    symbols = {gene[0]: gene[1] for c in genome["chromosomes"] for gene in c["genes"]}
    for scope in ("all", "human-lineage", "protein-coding"):
        allowed = all_ids if scopes[scope] is None else scopes[scope]
        for key, source_values in expected.items():
            sorted_genes = sorted(
                (gene for gene in allowed if source_values.get(gene, 0) >= 1),
                key=lambda gene: (-source_values[gene], symbols[gene], gene))
            peers = [sample for sample in TISSUES if key in TISSUES and sample != key]
            distinctive = []
            if peers:
                for gene in sorted_genes:
                    if all(gene in expected[other] for other in peers):
                        maximum = max(1, *(expected[other][gene] for other in peers))
                        ratio = source_values[gene] / maximum
                        if ratio >= 4:
                            distinctive.append((-ratio, -source_values[gene], symbols[gene], gene))
            ranked = [item[3] for item in sorted(distinctive)]
            stats[f"{scope}/{key}/rating"] = [
                hashlib.sha256("\n".join(ids).encode()).hexdigest() for ids in (sorted_genes, ranked)
            ] + [len(peers)]
    matched = len(all_ids & measurements.keys())
    check(matched == genome["coverage"]["hpaMatched"], "Matched coverage mismatch")
    check(len(all_ids & nerve["genes"].keys()) == genome["coverage"]["vagusMatched"], "Vagus coverage mismatch")
    check(len(all_ids) == genome["coverage"]["loci"], "Locus count mismatch")
    class_genes = sum(bool(cl) for gene, cl in classes.items() if gene in all_ids)
    check(class_genes == genome["coverage"]["withFeaturedRole"], "Protein class coverage mismatch")
    print(f"HPA RNA: {len(measurements):,} source IDs; {matched:,} matching atlas locations; "
          f"{sum(measured_counts[key] for key in TISSUES):,} numeric readings; {len(all_ids)-matched:,} locations without an RNA match.")
    print("At or above 1 nTPM: " + ", ".join(f"{TISSUES[key]} {totals[key]:,}" for key in TISSUES))
    print(f"Cervical vagus: {measured_counts['vagus']:,} atlas genes with a measurement; "
          f"{totals['vagus']:,} at median TPM ≥1 in the {vagus['sampleCount']} included control samples.")
    print(f"HPA protein classes: {class_genes:,} locations in the six overlapping classes; "
          f"{sum(role_totals.values()):,} class memberships. All per-gene and per-chromosome counts agree.")
    if browser_logic:
        result = subprocess.run(["node", "-e", BROWSER], cwd=ROOT, check=True, capture_output=True, text=True)
        actual = json.loads(result.stdout)
        keys = stats.keys() | actual.keys()
        errors = [key for key in keys if stats.get(key) != actual.get(key)]
        check(not errors, f"App/source mismatch in {errors[:10]}")
        rankings = sum(key.endswith("/rating") for key in stats)
        print(f"Web app: {len(stats) - rankings} chromosome/tissue/filter intersections, plus {rankings} "
              "gene orderings and same-source distinctiveness rankings, match.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inputs", required=True, type=Path, help="Directory for the two pinned HPA files")
    parser.add_argument("--check-browser-logic", action="store_true", help="Compare shipped ranking code (requires Node.js)")
    args = parser.parse_args()
    args.inputs.mkdir(parents=True, exist_ok=True)
    verify(args.inputs, args.check_browser_logic)
