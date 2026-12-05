# Gene Atlas

A human genome explorer with linked chromosome and body maps, searchable gene records, and an illustrated collection of DNA and RNA studies. The two maps share a selection. Click either one first, then choose a chromosome or organ on the other to explore their intersection. The atlas opens in **All genes** on the chromosome 2 overview. **Human-lineage changes** brings together new genes and gene copies with documented changes to shared genes. Choose a gene to read its evidence.

The [atlas reading guide](Gene-Atlas-README.md) explains what each color, number and clinical label means, with source versions and verification scope. It is also available under **Sources** in the atlas.

## Run the project

The offline build uses Python 3.8 or later and the standard library. Use Python 3.11 or later to refresh the optional data imports.

```sh
python3 build.py
python3 -m http.server 8000 --directory dist
```

Visit `http://localhost:8000` or open `dist/index.html` directly in a browser. The maps, charts, searches, and gene records run offline. Study links open their original sources online. “Find more DNA sites online” runs an optional Ensembl lookup when you choose it. With JavaScript disabled, the page includes chromosome totals, the grouped evolutionary evidence, a complete source directory, and the GAD1 tissue and population tables.

To rebuild a custom application filename, run `python3 build.py records/GAD1.json Gene-Atlas-GAD1.html`. To check clinical records, the map, the selection model and pinned tissue counts, run `node --test tests/*.test.cjs` with Node.js 18 or later.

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


## Repeat the source checks

To rebuild the RNA records from the original public files, run the commands below from the project folder. Each importer verifies the expected file checksums. The nerve importer keeps an unambiguous NCBI-to-GENCODE gene match. The tissue importer attaches all eleven readings and regenerates the chromosome and tissue lookup flags.

```sh
python3 scripts/import_vagus_rna.py --inputs /tmp/atlas-vagus
python3 scripts/import_tissue_rna.py --inputs /tmp/atlas-hpa
```

Run `python3 scripts/audit_tissue_source.py --inputs /tmp/atlas-hpa --check-browser-logic` to download and verify the two pinned HPA v25.1 archives, then compare RNA readings, denominators, gene-set membership and tissue rankings with their source data. Node.js is required for the last option. The audit prints discrepancies and exits with an error when a check fails.

Run `python3 scripts/audit_reference_catalog.py --help` for the four input paths used to check GENCODE coordinates, HGNC full names, lengths and cytogenetic bands. Gene-level overviews span a range from experimental studies to source annotations and category-level explanations. The reading guide distinguishes whole-table checks from reviewed examples.
