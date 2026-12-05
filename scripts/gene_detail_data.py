"""Build per-chromosome gene detail datasets for the web and the portable page."""
import base64
import gzip
import hashlib
import json
from pathlib import Path

FILES = {
    "products": "gene-products.json", "refseq": "refseq-overviews.json",
    "population": "population-alleles.json", "clinical": "clinvar-alleles.json",
    "validity": "gene-disease-validity.json", "curated": "curated-overviews.json",
    "medline": "medline-overviews.json",
}


def build_details(root, output_path, split_files):
    records = root / "records"
    chroms = json.loads((records / "human-genome.json").read_text())["chromosomes"]
    locations = {gene[0]: c["id"] for c in chroms for gene in c["genes"]}
    shards = {c["id"]: {} for c in chroms}
    for source, filename in FILES.items():
        data = json.loads((records / filename).read_text())
        # Some sources make a second gene-indexed table (e.g., GENCODE translations).
        tables = [key for key, value in data.items()
                  if key == "genes" or (isinstance(value, dict) and
                     (key == "gencode" or any(str(k).startswith("ENSG") for k in value)))]
        if "genes" not in tables:
            raise ValueError(f"Missing gene records in {filename}")
        if not data["genes"]:
            raise ValueError(f"No gene records available in {filename}")
        for shard in shards.values():
            shard[source] = {k:v for k,v in data.items() if k not in tables}
            for key in tables:
                shard[source][key] = {}
        for key in tables:
            for gene, record in data[key].items():
                if gene not in locations:
                    raise ValueError(f"{filename} references an unknown GENCODE ID: {gene}")
                shards[locations[gene]][source][key][gene] = record

    manifest, blocks = {}, []
    directory = output_path.parent / "gene-records"
    if split_files:
        directory.mkdir(parents=True,exist_ok=True)
    for chrom, shard in shards.items():
        raw = json.dumps(shard, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        if split_files:
            # Couple the page to exactly the snapshot it was built from.
            digest = hashlib.sha256(raw).hexdigest()[:14]
            path = directory / f"chr{chrom}-{digest}.json"
            path.write_bytes(raw)
            manifest[chrom] = path.relative_to(output_path.parent).as_posix()
        else:
            compressed = base64.b64encode(gzip.compress(raw, compresslevel=6, mtime=0)).decode("ascii")
            blocks.append(f'<script id="gene-records-{chrom}" type="application/octet-stream">{compressed}</script>')
    if split_files:
        active = set(manifest.values())
        for path in directory.glob("chr*-*.json"):
            if path.relative_to(output_path.parent).as_posix() not in active:
                path.unlink()
    return ('<script type="application/json" id="gene-detail-manifest">' +
            json.dumps(manifest, separators=(",", ":")) + '</script>' + "".join(blocks))
