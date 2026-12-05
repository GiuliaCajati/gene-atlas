"""Prepare validated gene links and illustrations for the DNA and RNA studies."""
import base64
from html import escape
import json
import math
import re
from shutil import copyfile


def render_studies(root, genome, output_path, split_assets):
    source = root / "src"
    catalog = json.loads((root / "records/exercise-studies.json").read_text(encoding="utf-8"))
    studies = catalog["studies"]
    used = {symbol for study in studies for symbol in study["genes"]}
    ncbi_ids = catalog["ncbiGeneIds"]
    if ncbi_ids.keys() != used:
        raise ValueError("Study gene symbols and the NCBI Gene index differ")
    refseq = json.loads((root / "records/refseq-overviews.json").read_text(encoding="utf-8"))
    id_column = refseq["fields"].index("ncbiGene")
    gene_ids = {}
    for chromosome in genome["chromosomes"]:
        for ensembl, symbol, _start, _end, _strand, biotype, *_ in chromosome["genes"]:
            if symbol in used and biotype == "protein_coding":
                record = refseq["genes"].get(ensembl)
                if not record or record[id_column] != ncbi_ids[symbol]:
                    continue
                if symbol in gene_ids:
                    raise ValueError(f"Ambiguous human gene in Studies: {symbol}")
                gene_ids[symbol] = ensembl
    if gene_ids.keys() != used:
        raise ValueError(f"Missing human study genes: {used - gene_ids.keys()}")
    catalog["geneIds"] = gene_ids
    seen = set()
    for study in studies:
        slug = study["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in seen:
            raise ValueError(f"Invalid or repeated study ID: {slug}")
        seen.add(slug)
        if not (study.get("implication", "").strip() and study.get("implicationContext", "").strip()):
            raise ValueError(f"Missing plain-language implication for {slug}")
        papers = [study["reference"], *study.get("references", [])]
        if len({paper["url"] for paper in papers}) != len(papers):
            raise ValueError(f"Repeated paper in {slug}")
        for paper in papers:
            if not (paper["url"].startswith("https://") and paper["title"].strip() and paper["where"].strip()):
                raise ValueError(f"Incomplete paper citation for {slug}")
        for row in study.get("evidence", []):
            if not (row["label"].strip() and row["text"].strip()):
                raise ValueError(f"Incomplete evidence row for {slug}")
        chart = study.get("chart")
        if chart and not (len(chart["points"]) >= 2 and chart["note"] and
                          all(math.isfinite(p["value"]) and p["value"] >= 0 and p["display"] for p in chart["points"]) and
                          any(p["value"] > 0 for p in chart["points"])):
            raise ValueError(f"Invalid chart for {slug}")
        filename = study["image"]
        if not re.fullmatch(r"[a-z0-9-]+\.webp", filename):
            raise ValueError(f"Unexpected study illustration: {filename}")
        original = root / "assets" / "studies" / filename
        if not study["imageAlt"].strip():
            raise ValueError(f"Missing image description for {slug}")
        if split_assets:
            destination = output_path.parent / "study-images" / filename
            destination.parent.mkdir(parents=True, exist_ok=True)
            copyfile(original, destination)
            study["image"] = destination.relative_to(output_path.parent).as_posix()
        else:
            study["image"] = "data:image/webp;base64," + base64.b64encode(original.read_bytes()).decode("ascii")
    payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    markup = (source / "studies.html").read_text(encoding="utf-8")
    for marker, value in [("__STUDIES_CSS__", (source / "studies.css").read_text(encoding="utf-8")),
                          ("__STUDY_RECORDS__", payload),
                          ("__STUDIES_JS__", (source / "studies.js").read_text(encoding="utf-8"))]:
        markup = markup.replace(marker, value)
    articles = []
    for study in studies:
        links = ' · '.join(f'<a href="{escape(paper["url"], quote=True)}">{escape(paper["title"])}</a>'
                           for paper in [study["reference"], *study.get("references", [])])
        articles.append(f'<li><details><summary>{escape(study["title"])}</summary>'
                        f'<p>{escape(study["subtitle"])}</p><p>{escape(study["finding"])}</p>'
                        f'<p><strong>Why it might matter</strong> {escape(study["implication"])}</p>'
                        f'<p>{escape(study["implicationContext"])}</p>'
                        f'<p><strong>What’s still open</strong> {escape(study["limit"])}</p>'
                        f'<p>{links}</p></details></li>')
    fallback = '<noscript><section id="static-studies"><h2>DNA and RNA studies</h2><ul>' + "".join(articles) + '</ul></section></noscript>'
    return markup + fallback
