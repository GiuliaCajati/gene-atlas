# Gene Atlas

A human genome explorer with linked chromosome and body maps, searchable gene records, and an illustrated collection of DNA and RNA studies. The two maps share a selection. Click either one first, then choose a chromosome or organ on the other to explore their intersection. The atlas opens in **All genes** on the chromosome 2 overview. **Human-lineage changes** brings together new genes and gene copies with documented changes to shared genes. Choose a gene to read its evidence.

The [atlas reading guide](Gene-Atlas-README.md) explains what each color, number and clinical label means, with source versions and verification scope. It is also available under **Sources** in the atlas.

## Publish on GitHub Pages

The repository has one branch, `main`. Every push to it runs the tests and builds the site from the data in `records/`. GitHub Pages serves the result.

1. In GitHub Desktop, choose **File → Add Local Repository**, select the extracted `gene-atlas` folder and click **Publish repository**. Use `gene-atlas` as the name and uncheck **Keep this code private** to publish publicly. The folder already contains the commits.
2. On GitHub, open the repository’s **Settings → Pages** and choose **GitHub Actions** as the source.
3. For the first deployment, go to **Actions → Publish Gene Atlas → Run workflow** and choose `main`. When it finishes, **Settings → Pages → Visit site** opens the atlas. Future pushes publish automatically.

## Run the project

The offline build uses Python 3.8 or later and the standard library. Use Python 3.11 or later to refresh the optional data imports.

```sh
python3 build.py
python3 -m http.server 8000 --directory dist
```

Visit `http://localhost:8000` or open `dist/index.html` directly in a browser. The maps, charts, searches, and gene records run offline. Study links open their original sources online. “Find more DNA sites online” runs an optional Ensembl lookup when you choose it. With JavaScript disabled, the page includes chromosome totals, the grouped evolutionary evidence, a complete source directory, and the GAD1 tissue and population tables.

To rebuild a custom application filename, run `python3 build.py records/GAD1.json Gene-Atlas-GAD1.html`. To check clinical records, the map, the selection model and pinned tissue counts, run `node --test tests/*.test.cjs` with Node.js 18 or later.

## Explore

- **Choose a chromosome.** Read its size, protein-coding count, total number of annotated gene locations, and a source-linked overview. The tissue map shows the fraction of measured genes on this chromosome that reach each tissue’s RNA cutoff.
- **Choose a tissue.** Click an organ or its name. The outline marks your choice. A darker blue chromosome region has a higher share of measured genes reaching the RNA cutoff in that tissue. Hatching marks regions without measurements. The HPA choices are cerebral cortex, heart muscle, lung, liver, pancreas, kidney, stomach, small intestine, thyroid gland and adrenal gland. Open **Thyroid & adrenal glands** or click a gland on the diagram. The neck marker selects the separately measured cervical vagus nerve.
- **Choose both.** The list below the maps contains only genes on the selected chromosome that reach the cutoff in the chosen tissue (1 HPA nTPM or 1 median nerve TPM). It opens with the highest readings first. Search and additional filters work within these matches. The enlarged chromosome marks each matching gene at its midpoint. Nearby genes can overlap on the map and have separate rows in the list.
- **Start across the genome.** Clear the chromosome to see the selected tissue’s leading genes and chromosome comparisons. “Stands out here” compares all ten HPA tissues. A gene must reach four times the maximum of 1 nTPM and its nine other readings. The vagus nerve has a within-study RNA ranking. “Highest RNA” sorts by normalized RNA abundance in the chosen tissue.
- **Open a gene.** The Overview names its protein or RNA and explains its role where evidence is available. For a protein, the amino-acid count belongs to the linked reference sequence. Other isoforms and mature proteins can differ.
- **Choose Alleles & health.** Read the selected gene symbol, pick a site, then choose a DNA sequence at that position. The alternatives describe variants at one site. A gene can contain many such sites. A population frequency counts how often a version was observed in the study. A ClinVar entry describes how that particular change was classified for a specific condition. The separate ClinGen list evaluates gene-level associations and inheritance. The atlas links to additional variants for every gene.
- **Explore featured proteins.** Choose **Protein Coding Genes**, a body process, then a signal or task. The chromosome map shows where those genes sit. A tissue lights up if any of them reaches that tissue’s RNA cutoff. Choose one protein to focus both maps and open its record. The **Featured genes** list keeps the other genes in the same topic available, within any chromosome or tissue filter you selected. In **Break down a meal**, all four comparison cards stay visible. Open any card to see where its enzyme is made, where it works, and the research behind the explanation.
- **Broaden the view.** The first topic button includes every topic in the chosen group. For example, **Show all chemicals** includes the featured proteins for dopamine, GABA, serotonin and glutamate. **All protein-coding genes** includes 20,092 GENCODE v47 locations. The full-atlas search covers all gene types and accepts gene symbols, full gene names, identifiers and indexed protein names.
- **Switch gene sets.** Select **Human-lineage changes** for one combined list. Each example is identified as a new gene or copy on our branch, or a change to a gene shared with other apes. Search, tissue measurements, chromosome maps, and region counts use both groups. Historical links to either list open the combined view.
- **Find the data behind a result.** Open **Sources** and search for a gene, database, or study. Download the full list as Markdown.
- **Explore Studies.** Swipe through the stories or use the previous and next buttons. Search by gene, exposure or tissue to narrow the carousel. Each card explains why its finding might matter. Open a story for its limits, measured results, papers and gene records. The GAD1 gene record also links to the original guide.

The HPA tissue consensus combines reference RNA measurements for a tissue. A high reading or percentage cannot by itself establish how much a gene affects organ function. Tissue samples include multiple cell types. Genes without matched expression data are excluded from percentage denominators.

## Project structure

| Path | Purpose |
| --- | --- |
| `build.py` | Validates the input gene record and builds one complete offline HTML page. |
| `src/atlas.html`, `src/atlas.css` | Page structure and shared styles. |
| `src/explorer-map.html`, `src/tissue-picker.html` | Linked chromosome maps, anatomical diagram, and selection controls. |
| `src/chromosome-panel.html` | Chromosome overview, gene search, regions, and explicit gene selection. |
| `src/selection.js`, `src/explorer.js` | Shared URL selection, history, and synchronization of the two maps. |
| `src/tissue-rankings.js`, `src/tissue-results.html` | Tissue-level comparisons and reference measurements. |
| `src/gad1-guide.html`, `src/gad1-guide.js`, `src/species-links.js` | Curated GAD1 guide and linked species records. |
| `src/studies.*`, `records/exercise-studies.json`, `assets/studies/`, `scripts/study_pages.py` | Study pages, sourced comparisons, original editorial illustrations, and image packaging for hosted and offline use. |
| `records/` | Frozen catalog, chromosome overviews, curated tissue examples, GAD1 record, and source links. |
| `src/gene-details.js`, `src/gene-data-loader.js` | Protein, RNA, allele and health views and per-chromosome data access. |
| `scripts/gene_detail_data.py` | Packages the same records as compressed offline data or as local web assets. |
| `tests/` | Regression tests for selection and scientific counts. |

## Data and attribution

Tissue RNA data are adapted from the Human Protein Atlas v25.1. The atlas matches the source gene IDs to its reference catalog and applies the thresholds described below. [HPA data](https://v25.proteinatlas.org/about/download) · [Uhlén et al., *Tissue-based map of the human proteome*](https://doi.org/10.1126/science.1260419) · [Source credit and license](https://www.proteinatlas.org/about/licence)

The human reference is GRCh38.p14. GENCODE v47 contributes 78,724 annotated locations across 1–22, X, Y, and MT. Counts include coding genes, noncoding RNA genes, pseudogenes, and other gene annotations. The protein-coding count on a chromosome uses the GENCODE `protein_coding` biotype, including readthrough loci. The release summary separately counts 659 readthrough loci. Loci are counted once, independently of transcript count. Chromosome bands come from UCSC hg38. [GENCODE v47](https://www.gencodegenes.org/human/release_47.html) · [Release statistics](https://www.gencodegenes.org/human/stats_47.html) · [UCSC chromosome bands](https://hgdownload.soe.ucsc.edu/goldenPath/hg38/database/cytoBandIdeo.txt.gz)

Tissue RNA measurements and protein classes are adapted from the Human Protein Atlas v25.1 under Creative Commons Attribution 4.0. The atlas matches 20,135 gene locations to RNA records by Ensembl ID for ten HPA tissues. [Human Protein Atlas RNA methods](https://v25.proteinatlas.org/humanproteome/tissue/method/transcriptomics) · [License](https://v25.proteinatlas.org/about/licence)

The cervical vagus nerve uses the median of the five non-COVID control columns (GSM7433354–GSM7433358) in NCBI’s uniformly processed TPM matrix for GSE233732. Atlas matches use NCBI Gene IDs, HGNC and the reference locus. The mixed-cell samples come from the human neck after death. The study used a different measurement pipeline from HPA, so the nerve has a separate scale and ranking. The reading guide describes coverage, a low-complexity sample and how to read zeros. [Woo et al.](https://doi.org/10.1007/s00401-023-02612-x) · [GEO study](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE233732) · [NCBI processing](https://www.ncbi.nlm.nih.gov/geo/info/rnaseqcounts.html)

The curated evidence in `records/human-specific.json` identifies the gene copy or RNA that distinguishes each example. A human-lineage duplication can have an older parent gene shared with other apes. The evidence cards identify findings in extinct human relatives when relevant. The combined view covers curated examples. The shared-gene records name the species compared and identify which effects were measured in people, cells or other animals when applicable. The underlying catalog uses Ensembl gene IDs to distinguish loci with the same symbol.

Shared-gene entries identify nearby switches such as HARE5 for FZD8. The chromosome plot marks the gene itself. The combined view counts named reference loci and groups related locations where they share one explanation. Short-read RNA estimates for nearly identical copies can be difficult to separate. A study in a developing tissue can also find expression outside the tissues and ages sampled here.

For the chromosome 16 duplication, the entries for SLX1B and SULT1A4 agree with both the published physical map and the reference coordinates. BOLA2 copy names differ across sources, so the atlas leaves that pair out of the curated view. [Duplication study](https://doi.org/10.1038/nature19075) · [Map of the copies](https://pmc.ncbi.nlm.nih.gov/articles/PMC6849090/)

Chimpanzee and bonobo counterpart records come from Ensembl Compara release 116. `scripts/import_ape_orthologs.py` builds the frozen `records/ape-comparison.json` snapshot. A missing database match alone does not establish a gene’s origin. [Ensembl Compara](https://www.ensembl.org/info/genome/compara/homology_method.html)

HGNC full names are from the October 2024 archive. Comparisons with mouse and zebrafish use the October 1, 2026 HGNC HCOP files and retain Ensembl-supported orthology pairs. A missing match means the selected comparison has no matching record. [HGNC archives](https://www.genenames.org/download/archive/) · [HCOP](https://www.genenames.org/help/hcop/)

The GAD1 frequency map uses allele counts for rs3749034. In the 1000 Genomes Phase 3 panel, 879 of 5,008 measured chromosome copies carry A. Points mark approximate sample collection locations. The coastline comes from Natural Earth (public domain). Links to clinical and functional evidence are attached to the GAD1 record. [1000 Genomes](https://www.internationalgenome.org/)


## Gene products, variation and clinical evidence

The portable page embeds its data. The hosted version loads the selected chromosome on demand. To build for hosting, run `python3 build.py --split-gene-data`. The source snapshots in `records/` are sufficient to rebuild either version without downloading scientific datasets. A current browser with JavaScript and gzip decompression support opens the portable gene cards.

UniProtKB/Swiss-Prot supplies reviewed human protein records and their reference lengths. GENCODE v47 and Ensembl release 113 supply additional annotated translations. MedlinePlus Genetics supplies plain-language gene-function summaries for consumers. NCBI RefSeq supplies named noncoding RNAs and additional summaries through UCSC. Short explanations written for the atlas link to the original evidence. A pseudogene, an RNA gene or a provisional annotation may have no known protein sequence. [UniProtKB](https://www.uniprot.org/help/uniprotkb) · [GENCODE](https://www.gencodegenes.org/human/release_47.html)

The 118 individually sourced teaching examples are in `records/featured-proteins.json`. Each links an everyday description to a specific human gene and reviewed protein accession. The collection covers 13 processes, including how mitochondria make ATP, how muscles respond to exercise, and how proteins contribute to learning, sleep and the stress response. Each topic identifies additional steps or proteins beyond the featured set. Topic links can lead to experimental evidence in the species and tissue actually studied. The records for the earlier amino-acid picker remain in the source archive. The supplemental search index combines stable identifiers, protein names and alternate names from UniProt with annotated translation identifiers. To reproduce the frozen alias table using the original product-import cache, run `python3 scripts/protein_search.py --cache /tmp/atlas-products`.

The population snapshot shows selected observed substitutions inside gene spans. An intronic site can overlap multiple genes. Coordinates and DNA letters follow the GRCh38 forward strand, including genes read in the reverse direction. A named population or pooled frequency describes the sampled people. [UCSC dbSNP 155](https://genome.ucsc.edu/cgi-bin/hgTrackUi?db=hg38&g=dbSnp155Composite)

Each clinical example links a particular alternate DNA sequence to a named condition and a ClinVar classification. Selection favors records with a clear gene match, usable coordinates and documented review. ClinVar’s transcript name, when matched to this gene, describes the same alternate allele in transcript notation. A gene read on the reverse strand can have different chromosome and transcript letters. Different changes in one gene can have different effects. Many genes have additional variants, including larger changes, beyond the examples in the snapshot. The absence of a qualifying record leaves the clinical significance unresolved. ClinGen gene-level evaluations are shown separately. [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/docs/ftp_primer/) · [ClinGen](https://search.clinicalgenome.org/kb/gene-validity)

## Repeat the source checks

To rebuild the RNA records from the original public files, run the commands below from the project folder. Each importer verifies the expected file checksums. The nerve importer keeps an unambiguous NCBI-to-GENCODE gene match. The tissue importer attaches all eleven readings and regenerates the chromosome and tissue lookup flags.

```sh
python3 scripts/import_vagus_rna.py --inputs /tmp/atlas-vagus
python3 scripts/import_tissue_rna.py --inputs /tmp/atlas-hpa
```

Run `python3 scripts/audit_tissue_source.py --inputs /tmp/atlas-hpa --check-browser-logic` to download and verify the two pinned HPA v25.1 archives, then compare RNA readings, denominators, gene-set membership and tissue rankings with their source data. Node.js is required for the last option. The audit prints discrepancies and exits with an error when a check fails.

Run `python3 scripts/audit_reference_catalog.py --help` for the four input paths used to check GENCODE coordinates, HGNC full names, lengths and cytogenetic bands. Gene-level overviews span a range from experimental studies to source annotations and category-level explanations. The reading guide distinguishes whole-table checks from reviewed examples.
