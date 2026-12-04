"""Build the offline name index used by the full-atlas search.

To refresh aliases, pass the UniProt page cache from import_gene_products.py:
python scripts/protein_search.py --cache /tmp/atlas-products
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path


def read_aliases(products, cache):
    """Verify the exact Swiss-Prot release before extracting whole-protein names."""
    metadata = products["meta"]
    known = {entry[0]: entry[1] for entries in products["genes"].values() for entry in entries}
    digest = hashlib.sha256()
    aliases = {}
    matched = set()
    for page in range(metadata["pages"]):
        raw = gzip.decompress((cache / f"{page}.json.gz").read_bytes())
        digest.update(raw)
        for entry in json.loads(raw)["results"]:
            accession = entry["primaryAccession"]
            if accession not in known:
                continue
            description = entry["proteinDescription"]
            recommended = description["recommendedName"]
            if recommended["fullName"]["value"] != known[accession]:
                raise ValueError("Mismatched UniProt name for " + accession)
            matched.add(accession)
            names = [name["value"] for name in recommended.get("shortNames", [])]
            for alternate in description.get("alternativeNames", []):
                if alternate.get("fullName"):
                    names.append(alternate["fullName"]["value"])
                names.extend(name["value"] for name in alternate.get("shortNames", []))
            names = list(dict.fromkeys(name for name in names if name.casefold() != known[accession].casefold()))
            if names:
                aliases[accession] = names
    if digest.hexdigest() != metadata["rawPagesSha256"] or matched != set(known):
        raise ValueError("Protein search aliases must use the complete, release-matched UniProt source")
    return {"release": metadata["release"], "rawPagesSha256": digest.hexdigest(), "aliases": aliases}


def build_index(root):
    """Return inline-safe JSON of supplemental lookup terms for the existing gene index."""
    records = Path(root) / "records"
    products = json.loads((records / "gene-products.json").read_text())
    aliases = json.loads((records / "protein-search-aliases.json").read_text())
    if aliases["rawPagesSha256"] != products["meta"]["rawPagesSha256"]:
        raise ValueError("The protein product and alias snapshots are from different releases")
    terms = {}
    for gene, entries in products["genes"].items():
        names = []
        for accession, name, *_ in entries:
            names.extend([name, accession, *aliases["aliases"].get(accession, [])])
        terms[gene] = list(dict.fromkeys(names))
    for gene, (protein, transcript, *_) in products["gencode"].items():
        terms[gene] = [protein, transcript]
    curated = json.loads((records / "curated-overviews.json").read_text())
    for gene, entry in curated["genes"].items():
        if entry.get("product") and gene in terms and entry["product"] not in terms[gene]:
            terms[gene].append(entry["product"])
    return json.dumps(terms, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--records", type=Path, default=Path(__file__).resolve().parents[1] / "records")
    args = parser.parse_args()
    source = json.loads((args.records / "gene-products.json").read_text())
    output = read_aliases(source, args.cache)
    (args.records / "protein-search-aliases.json").write_text(
        json.dumps(output, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    )
