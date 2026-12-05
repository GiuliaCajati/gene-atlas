"""Build the offline gene atlas with Python 3 and its standard library."""

import argparse
from html import escape
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from scripts.gene_detail_data import build_details
from scripts.protein_search import build_index
from scripts.reading_guide import render as render_guide
from scripts.source_catalog import generate as source_catalog
from scripts.study_pages import render_studies


def validate(record):
    gene = record["gene"]
    if not (1 <= gene["start"] <= gene["end"] <= gene["chrLength"]):
        raise ValueError("The inclusive gene interval must be on its chromosome.")
    if gene["strand"] not in {"+", "-"}:
        raise ValueError("Set the GRCh38 reference strand to + or -.")
    sources = record["sources"]
    for source in sources.values():
        if not source["name"] or not source["url"].startswith("https://"):
            raise ValueError("Give each source a name and a secure URL.")

    def check_refs(items):
        for item in items:
            if item not in sources:
                raise ValueError(f"Missing source {item!r}.")

    def walk(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "refs" or key.endswith("Refs"):
                    check_refs(item)
                else:
                    walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(record)
    for field in record["guides"]:
        check_refs([field["source"]])
    variant = record.get("variant")
    if variant:
        for group in [*variant["groups"], *variant.get("mapSamples", [])]:
            ac, an = group["ac"], group["an"]
            if type(ac) is not int or type(an) is not int or not (0 <= ac <= an and an > 0):
                raise ValueError(f"Invalid allele counts in {group.get('name', group.get('code'))}.")



def validate_panel(variant):
    """Reconcile source totals for the complete original Phase 3 panel."""
    samples = variant["mapSamples"]
    seen = set()
    group_sums = {}
    for sample in samples:
        code = sample["code"]
        if code in seen:
            raise ValueError(f"Duplicate study group: {code}")
        seen.add(code)
        if not (-90 <= sample["lat"] <= 90 and -180 <= sample["lon"] <= 180):
            raise ValueError(f"Invalid map coordinates for {code}")
        ac, an = group_sums.get(sample["group"], (0, 0))
        group_sums[sample["group"]] = ac + sample["ac"], an + sample["an"]

    expected = {g["code"]: (g["ac"], g["an"]) for g in variant["groups"]}
    if group_sums != expected or len(seen) != 26:
        raise ValueError("The original Phase 3 panel must reconcile to the five group totals.")
    if (sum(ac for ac, _ in expected.values()), sum(an for _, an in expected.values())) != (variant["ac"], variant["an"]):
        raise ValueError("The group totals differ from the panel-wide allele counts.")


def render_gad1_fallback(template, record, genome):
    """Keep the key measurements available in HTML readers that disable scripts."""
    tissues = record["bodyMap"]["tissues"]
    samples = record["variant"]["mapSamples"]
    brain = next(t for t in tissues if t["key"] == "brain")

    fields = {name: i for i, name in enumerate(genome["geneFields"])}
    chromosome = next(c for c in genome["chromosomes"] if c["id"] == record["gene"]["chromosome"])
    gene = next(row for row in chromosome["genes"] if row[fields["id"]] == record["gene"]["ensembl"])
    chart = {tissue["key"]: tissue for tissue in tissues}
    if chart.keys() != {tissue["key"] for tissue in genome["tissues"]} or len(tissues) != len(chart):
        raise ValueError("GAD1 guide and explorer tissue selections differ.")
    for i, dataset in enumerate(genome["tissues"]):
        tissue = chart[dataset["key"]]
        if (tissue["sample"] != dataset["sample"] or tissue["unit"] != dataset["unit"] or
                tissue["value"] != gene[fields["tissueValues"]][i] or
                bool(gene[fields["knownMask"]] & dataset["bit"]) != (tissue["value"] is not None)):
            raise ValueError(f"GAD1 guide and explorer disagree for {dataset['key']}.")
    nerve = chart["vagus"]
    study = next(t for t in genome["tissues"] if t["key"] == "vagus")
    if nerve["url"] != study["sourceUrl"]:
        raise ValueError("The vagus nerve reading must link to its data source.")
    nerve["sampleCount"] = study["sampleCount"]
    nerve["statistic"] = study["statistic"]
    nerve_method = (f"A separate study measured the nerve in {study['sampleCount']} postmortem samples from people who died of causes other than COVID-19. "
                    "Its middle (median) reading uses transcripts per million (TPM) on a different scale.")
    nerve["methodNote"] = nerve_method

    def reading(tissue):
        value = tissue["value"]
        if value is None:
            return "No matched reading"
        if tissue["unit"] == "nTPM":
            return f"{value:.1f} nTPM"
        return f"{value:.4g} {tissue['unit']}"

    def table(title, headings, rows):
        head = "".join(f"<th scope='col'>{escape(h)}</th>" for h in headings)
        body = "".join("<tr>" + "".join(f"<td>{escape(c)}</td>" for c in row) + "</tr>" for row in rows)
        return f"<details open><summary>{title}</summary><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></details>"

    colors = ["#fff8eb", "#9ce2d1", "#41ac99", "#086b66"]
    rules = []
    for tissue in tissues:
        key, value = tissue["key"], tissue["value"]
        if not re.fullmatch(r"[a-z-]+", key) or (value is not None and value < 0):
            raise ValueError("Invalid tissue map entry")
        if value is None:
            color = "#d4d3cd"
        elif key == "vagus":
            color = "#79579d" if value >= study["threshold"] else "#e2d7eb"
        else:
            color = colors[0 if value == 0 else 1 if value < 1 else 2 if value < 10 else 3]
        if key == "vagus":
            nerve_color = color
        rules.append(f'.map-svg [data-tissue="{key}"]' + "{--organ-color:" + color + "}")
    meaning = record["variant"].get("personalMeaning", {})
    meaning_fallback = ""
    if meaning:
        meaning_fallback = "".join(
            f"<p>{escape(meaning[key])}</p>" for key in ("short", "clinical") if meaning.get(key)
        )
    replacements = {
        "__MEANING_FALLBACK__": meaning_fallback,
        "__STATIC_COLORS__": "<style>" + "".join(rules) + "</style>",
        "__BRAIN_VALUE__": f'{brain["value"]:.1f}',
        "__BRAIN_COPY__": escape(brain["plain"]),
        "__NERVE_COLOR__": nerve_color,
        "__VAGUS_URL__": escape(nerve["url"], quote=True),
        "__VAGUS_MEASUREMENT__": escape(reading(nerve)),
        "__VAGUS_METHOD__": escape(nerve_method),
        "__VAGUS_RESULT__": (f"The median GAD1 RNA reading was {escape(reading(nerve))} in "
                             f"{study['sampleCount']} postmortem non-COVID-19 controls. {escape(nerve['plain'])}" if nerve["value"] is not None
                             else "The dataset has no matched GAD1 reading for this tissue."),
        "__BODY_FALLBACK__": table("GAD1 tissue measurements", ("Tissue", "GAD1 RNA", "Measurement"),
                                   [(t["sample"], reading(t), (f"Median of {study['sampleCount']} controls"
                                     if t["key"] == "vagus" else "HPA organ consensus")) for t in tissues]),
        "__POP_FALLBACK__": table(f"A frequencies in {len(samples)} study groups",
                                  ("Study group", "A copies / total", "Frequency"),
                                  [(f'{s.get("populationName", s["label"])} ({s["code"]})',
                                    f'{s["ac"]} / {s["an"]}', f'{100*s["ac"]/s["an"]:.1f}%') for s in samples]),
    }
    for name, value in replacements.items():
        template = template.replace(name, value)
    return template


def render_evidence_cards(records, locations, shared=False):
    groups = {}
    for gene_id, record in records.items():
        if gene_id not in locations or locations[gene_id][1] != record["symbol"]:
            raise ValueError(f"Unknown or mismatched gene {gene_id}: {record['symbol']}")
        chromosome, symbol = locations[gene_id]
        name = record.get("family") or symbol
        groups.setdefault(name, []).append((chromosome, symbol, record))

    cards = []
    for name, entries in groups.items():
        record = entries[0][2]
        chromosomes = ", ".join(dict.fromkeys(entry[0] for entry in entries))
        symbols = ", ".join(entry[1] for entry in entries)
        location = ("Chromosomes " if ", " in chromosomes else "Chromosome ") + chromosomes
        if symbols != name:
            location += " · " + symbols

        if shared or record.get("change") or record.get("effect"):
            paragraphs = []
            for field, label in (("change", "What changed"), ("effect", "What it does"), ("limit", "Still unknown")):
                if field == "limit" and not record.get(field):
                    continue
                value = record.get(field)
                if not value:
                    raise ValueError(f"Missing {field} for {name}")
                paragraphs.append(f"<p><strong>{label}</strong> · {escape(value)}</p>")
            body = "".join(paragraphs)
        else:
            body = f'<p>{escape(record["summary"])}</p>'

        studies = []
        for study in [record, *record.get("additionalSources", [])]:
            if not study["source"] or not study["url"].startswith("https://"):
                raise ValueError(f"Missing source for {name}")
            studies.append(f'<a href="{escape(study["url"], quote=True)}">{escape(study["source"])}</a>')
        cards.append(
            f'<details><summary>{escape(name)} · {escape(location)}</summary>'
            f'{body}<p>{" · ".join(studies)}</p></details>'
        )
    return "".join(cards)


def render_genome(template, genome, payload):
    source = Path(__file__).parent / "records" / "human-specific.json"
    evidence = json.loads(source.read_text(encoding="utf-8"))
    genes, shared = evidence["genes"], evidence["sharedChanges"]
    if genes.keys() & shared.keys():
        raise ValueError("A locus cannot be both a shared ancestral gene and a human-specific gene.")
    selected_ids = genes.keys() | shared.keys()
    locations = {
        row[0]: (chromosome["id"], row[1])
        for chromosome in genome["chromosomes"] for row in chromosome["genes"]
        if row[0] in selected_ids
    }
    human_cards = render_evidence_cards(genes, locations)
    shared_cards = render_evidence_cards(shared, locations, shared=True)
    rows = "".join(
        f'<tr><th scope="row">{escape(chromosome["id"])}</th><td>{len(chromosome["genes"]):,}</td></tr>'
        for chromosome in genome["chromosomes"]
    )
    total = sum(len(chromosome["genes"]) for chromosome in genome["chromosomes"])
    fallback = (
        "<style>#genome-browser,#g7-map,#atlas-organ-results,#atlas-empty,#species-tools,"
        ".bar,#export,#body .selwrap,#body label[for='organ-select']{display:none!important}"
        "#static-reference,.static-evidence{max-width:72ch;margin:1rem 0 2rem}"
        ".static-evidence details{border-top:1px solid #cedbd3;padding:.65rem 0}"
        ".static-evidence p{line-height:1.5;margin:.5rem 0}</style>"
        '<nav aria-label="Atlas contents"><a href="#static-reference">All genes</a> · '
        '<a href="#static-lineage">Human-lineage changes</a> · '
        '<a href="#static-studies">DNA and RNA studies</a> · '
        '<a href="#atlas-sources">Sources</a></nav>'
        f'<section id="static-reference"><h2>All genes</h2><p>The reference has {total:,} annotated '
        'gene locations across chromosomes 1–22, X, Y and mitochondrial DNA (MT). '
        'Enable JavaScript to search genes or select a tissue on the map.</p>'
        '<details><summary>Gene counts by chromosome · GENCODE v47</summary>'
        '<table><thead><tr><th scope="col">Chromosome</th><th scope="col">Annotated locations</th></tr></thead>'
        f'<tbody>{rows}</tbody></table></details></section>'
        '<section id="static-lineage" class="static-evidence"><h2>Human-lineage changes</h2>'
        '<h3 id="static-candidates">New genes and gene copies</h3>'
        f'<p>{escape(evidence["caption"])}</p>{human_cards}'
        '<h3 id="static-shared">Changes to shared genes</h3>'
        f'<p>{escape(evidence["sharedCaption"])}</p>{shared_cards}</section>'
    )
    return template.replace("__GENOME_JSON__", payload.replace("<", "\\u003c")).replace(
        "__GENOME_FALLBACK__", fallback
    )


def render_species(record):
    rows = []
    for organism in record["speciesComparison"]["species"]:
        links = " / ".join(
            f'<a href="{escape(g["url"], quote=True)}" target="_blank" rel="noopener">{escape(g["symbol"])}</a>'
            for g in organism["genes"]
        )
        rows.append(f'<span class="ga-organism"><b>{escape(organism["species"])}</b> {links}</span>')
    return "".join(rows)


def catalog_groups(root):
    groups = source_catalog(root)
    earlier = json.loads((root / "records" / "research-sources.json").read_text(encoding="utf-8"))
    indexed = {item["url"].rstrip("/"): item for group in groups for item in group["items"]}
    supplemental = []
    for item in earlier:
        key = item["url"].rstrip("/")
        if key in indexed:
            if item["use"] not in indexed[key]["use"]:
                indexed[key]["use"] += " " + item["use"]
        else:
            supplemental.append(item)
            indexed[key] = item
    if supplemental:
        groups.append({"title": "Earlier research and candidate checks", "items": supplemental})
    return groups


def source_group_html(group):
    rows = []
    for item in group["items"]:
        if not item["url"].startswith(("https://", "http://")):
            raise ValueError(f"Unsupported source link for {item['label']}")
        link = f'<a href="{escape(item["url"], quote=True)}" target="_blank" rel="noopener">{escape(item["label"])}</a>'
        rows.append(f'<li>{link}<p>{escape(item["use"])}</p></li>')
    title = escape(group["title"])
    return (f'<details class="source-group" data-title="{title}"><summary><span>{title}</span> '
            f'<small>{len(rows)}</small></summary><ul>{"".join(rows)}</ul></details>')


def source_markdown(groups):
    lines = ["# Gene Atlas sources", "",
             "Data, studies, comparison records and documented research checks used for this atlas."]
    for group in groups:
        lines.extend(["", "## " + group["title"], ""])
        for item in group["items"]:
            label = item["label"].replace("[", r"\[").replace("]", r"\]")
            lines.append(f'- [{label}](<{item["url"]}>) — {item["use"]}')
    return "\n".join(lines) + "\n"


def validate_featured(collection, genome, products):
    """Check the identifiers and memberships used by cards, selection URLs and both maps."""
    loci = {gene[0]: gene for chrom in genome["chromosomes"] for gene in chrom["genes"]}
    accessions = products["fields"].index("accession")
    used_genes, used_accessions, used_groups = set(), set(), set()
    for group in collection["groups"]:
        key = group["id"]
        if not key or key in used_groups or key == "all-coding":
            raise ValueError(f"Invalid or repeated protein group: {key!r}")
        used_groups.add(key)
        symbols = set()
        for protein in group["proteins"]:
            gid, symbol, accession = protein["id"], protein["symbol"], protein["accession"]
            locus = loci.get(gid)
            if locus is None or locus[1] != symbol or locus[5] != "protein_coding":
                raise ValueError(f"{symbol}: no matching protein-coding locus for {gid}")
            if accession not in {item[accessions] for item in products["genes"].get(gid, [])}:
                raise ValueError(f"{symbol}: {accession} is not a reviewed product of {gid}")
            if gid in used_genes or accession in used_accessions or symbol in symbols:
                raise ValueError(f"{symbol}: duplicate featured gene or protein accession")
            source = urlsplit(protein["url"])
            if source.scheme != "https" or not source.netloc:
                raise ValueError(f"{symbol}: invalid protein source URL")
            symbols.add(symbol)
            used_genes.add(gid)
            used_accessions.add(accession)
        covered, topics = set(), set()
        for topic in group["topics"]:
            tid = topic["id"]
            if not tid or tid in topics or tid == "all":
                raise ValueError(f"{key}: invalid or repeated topic {tid!r}")
            topics.add(tid)
            cards = [card["symbol"] for card in topic["cards"]]
            members = set(cards)
            if not cards or len(members) != len(cards) or not members <= symbols:
                raise ValueError(f"{key}/{tid}: invalid or repeated protein on a topic card")
            covered.update(members)
        if not symbols or symbols != covered:
            raise ValueError(f"{key}: every featured protein needs a topic card")


def build(record_path, output_path, sources_output=None, split_gene_data=False):
    root = Path(__file__).resolve().parent
    source = root / "src"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    validate(record)
    variant = record.get("variant") or {}
    if variant.get("panelId") == "1000GENOMES:phase_3":
        validate_panel(variant)

    def read(name):
        return (source / name).read_text(encoding="utf-8")

    def data(name):
        contents = (root / "records" / name).read_text(encoding="utf-8")
        json.loads(contents)
        return contents.replace("<", "\\u003c")

    if record["gene"]["symbol"] == "GAD1" and record.get("bodyMap", {}).get("tissues") and variant.get("mapSamples"):
        genome_payload = (root / "records" / "human-genome.json").read_text(encoding="utf-8")
        genome = json.loads(genome_payload)
        proteins_payload = data("featured-proteins.json")
        product_file = root / "records" / "gene-products.json"
        validate_featured(json.loads(proteins_payload), genome, json.loads(product_file.read_text(encoding="utf-8")))
        template = read("atlas.html")
        map_view = read("explorer-map.html").replace("__G7_BODY_PICKER__", read("tissue-picker.html"))
        groups = catalog_groups(root)
        if sources_output is not None:
            sources_output.parent.mkdir(parents=True, exist_ok=True)
            sources_output.write_text(source_markdown(groups), encoding="utf-8")
        project_about = read("project-about.html").strip()
        components = {
            "__WELCOME_ABOUT__": project_about,
            "__FOOTER_ABOUT__": project_about,
            "__READING_GUIDE__": render_guide(root / "Gene-Atlas-README.md"),
            "__STUDIES_MARKUP__": render_studies(root, genome, output_path, split_gene_data),
            "__SOURCE_DIRECTORY__": "".join(source_group_html(group) for group in groups),
            "__SOURCE_CSS__": read("source-directory.css"),
            "__SOURCE_JS__": read("source-directory.js"),
            "__ATLAS_CSS__": read("atlas.css"),
            "__TISSUE_LOGIC__": read("tissue-rankings.js"),
            "__SPECIES_LINKS__": read("species-links.js"),
            "__SPECIES_FILTER__": read("species-filter.js"),
            "__HUMAN_SPECIFIC__": data("human-specific.json"),
            "__APE_COMPARISON__": data("ape-comparison.json"),
            "__FEATURED_PROTEINS__": proteins_payload,
            "__PROTEIN_SEARCH_HTML__": read("protein-search.html").replace("__PROTEIN_SEARCH_INDEX__", build_index(root)),
            "__PROTEIN_SEARCH_JS__": read("protein-search.js"),
            "__G7_MAP__": map_view,
            "__G7_CHROM_PANEL__": read("chromosome-panel.html").replace(
                "__GENE_DETAIL_CSS__", read("gene-details.css")).replace("__GENE_DETAIL_JS__", read("gene-details.js")),
            "__GENE_DETAIL_RECORDS__": build_details(root, output_path, split_gene_data),
            "__GENE_DETAIL_LOADER__": read("gene-data-loader.js"),
            "__GENE_LIVE_VARIANTS__": read("gene-live-variants.js"),
            "__G7_TISSUE_RESULTS__": read("tissue-results.html"),
            "__GAD1_GUIDE__": read("gad1-guide.html"),
            "__GUIDE_JS__": read("gad1-guide.js"),
            "__G7_ROUTER__": read("explorer.js"),
            "__SELECTION_MODEL__": read("selection.js"),
            "__G7_OVERVIEWS__": data("chromosome-overviews.json"),
            "__G7_EXAMPLES__": data("tissue-examples.json"),
        }
        for marker, contents in components.items():
            if template.count(marker) != 1:
                raise ValueError(f"Expected one template marker {marker}")
            template = template.replace(marker, contents)
        template = render_gad1_fallback(template, record, genome)
        template = render_genome(template, genome, genome_payload)
        species = render_species(record) if record.get("speciesComparison") else ""
        template = template.replace("__GAD1_SPECIES__", species)
    else:
        template = read("template.html")
    if template.count("__ATLAS_JSON__") != 1:
        raise ValueError("Expected exactly one curated gene record")
    payload = json.dumps(record, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    page = template.replace("__ATLAS_JSON__", payload)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, nargs="?", default=root / "records" / "GAD1.json")
    parser.add_argument("output", type=Path, nargs="?", default=root / "dist" / "index.html")
    parser.add_argument("--sources-output", type=Path, help="Also write the full source list as Markdown.")
    parser.add_argument("--split-gene-data", action="store_true", help="Load local chromosome assets on demand for hosting.")
    args = parser.parse_args()
    build(args.record, args.output, args.sources_output, args.split_gene_data)
