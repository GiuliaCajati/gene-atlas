# How to read the Gene Atlas

The atlas brings together measurements, clinical reports and research studies. Each answers a different question. This guide describes the December 2026 edition. The full source list and the links on each gene card lead back to the records.

## Why did ARHGAP11B appear in the heart?

The earlier map kept showing the selected chromosome’s genes even after you opened one gene. On chromosome 15, 433 of 605 genes with heart measurements met the cutoff. In the human-lineage filter, just one of the two measured genes reached 1 nTPM in heart muscle. That gene was CHRFAM7A (1.2 nTPM). Selecting ARHGAP11B now shows its own RNA readings.

| What was measured | What the source reports |
| --- | --- |
| Heart-muscle RNA | 0.1 nTPM consensus. HPA’s own estimate was 0.0 and its GTEx estimate was 0.1. The atlas uses 1 nTPM for inclusion in the heart list. [Heart measurement](https://v25.proteinatlas.org/ENSG00000285077-ARHGAP11B/tissue/heart%2Bmuscle) |
| Heart-muscle protein | One antibody stained heart muscle cells strongly. HPA rates that antibody’s tissue staining uncertain and lists the final heart protein assessment as pending. A role in heart function remains unestablished by these data. [Heart protein record](https://v25.proteinatlas.org/ENSG00000285077-ARHGAP11B/tissue/heart%2Bmuscle) · [Antibody validation](https://v25.proteinatlas.org/ENSG00000285077-ARHGAP11B/summary/antibody) |
| Developing brain | Researchers found ARHGAP11B RNA in cells that give rise to neurons in the developing human cortex. In embryonic mice, expressing it increased the supply of these precursor cells. The adult cortex sample measures a different stage of life. Its reported value of 0.0 does not contradict the fetal result. [Florio et al., 2015](https://pubmed.ncbi.nlm.nih.gov/25721503/) · [Cortical organoid study](https://pubmed.ncbi.nlm.nih.gov/36098218/) |

## What the body and chromosome colors measure

Most nucleated cells carry this DNA. A tissue measurement asks how much RNA was read from the gene in a sample. The map includes cerebral cortex, heart muscle, lung, liver, pancreas, kidney, stomach, small intestine, thyroid, adrenal glands and the neck portion of the vagus nerve. Each tissue contains a mixture of cells. A whole-tissue reading can average out a signal from a rare cell type or a particular stage of development.

- For one gene or featured protein, the body shows how much RNA from its gene was measured. The ten Human Protein Atlas tissues use normalized transcripts per million (nTPM). The cervical vagus nerve uses the median transcripts per million (TPM) in a separate study. Each has a cutoff of 1 in its own units. Open “Tissue measurements” for the numbers.
- For a group of proteins or a chromosome, each tissue shows the share of measured genes in your selection that reach its cutoff. The measurements show the counts behind the color.
- Click a tissue on the body or select its name. An outline marks your choice. The list keeps only genes that meet the cutoff there and match your other selections. The chromosome map groups them by region using each gene’s midpoint.

The Human Protein Atlas v25.1 provides a consensus for each gene and tissue using the larger of its normalized HPA and GTEx tissue estimates. A value of 0.1 is below the filter threshold. A reported 0.0 is a rounded measurement. A missing value means the atlas has no matched reading. None of those establishes absence from every cell. RNA abundance alone cannot tell us how much protein was made or how strongly a gene affects an organ. [HPA data and download](https://v25.proteinatlas.org/humanproteome/tissue/data) · [HPA methods](https://v25.proteinatlas.org/humanproteome/tissue/method/transcriptomics)

## How do the stomach, small intestine and vagus nerve fit together?

The stomach helps break down food. The small intestine digests and absorbs nutrients. The vagus nerve carries messages between digestive organs and the brainstem in both directions. Its neck segment is the part sampled here. Select a tissue to find genes whose RNA was measured there, then select a chromosome or protein to narrow the same list. [Gut–brain signaling](https://journals.physiology.org/doi/full/10.1152/jn.00516.2024)

| Try this tissue and gene | What you can learn |
| --- | --- |
| Stomach · GAST · chromosome 17 | 9,038.0 nTPM in stomach. The gene makes a precursor of gastrin, a hormone that tells the stomach to release acid. [RNA measurement](https://v25.proteinatlas.org/ENSG00000184502-GAST/tissue/stomach) · [Gastrin](https://www.ncbi.nlm.nih.gov/gene/2520) |
| Small intestine · SI · chromosome 3 | 422.2 nTPM in small intestine. Its protein, sucrase-isomaltase, helps break down sugars in food. Find it in the featured proteins for digestion. [RNA measurement](https://v25.proteinatlas.org/ENSG00000090402-SI/tissue/small%2Bintestine) · [Sucrase-isomaltase](https://medlineplus.gov/genetics/gene/si/) |
| Vagus nerve · MPZ · chromosome 1 | 595.5 median TPM in the sampled neck segment. Its protein helps form the insulating myelin that Schwann cells wrap around peripheral nerve fibers. [Nerve RNA study](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE233732) · [Myelin protein zero](https://medlineplus.gov/genetics/gene/mpz/) |

## Why add the adrenal glands and thyroid?

Open **Thyroid & adrenal glands** or select either gland on the diagram. The adrenal glands sit above the kidneys and release adrenaline during stress. The thyroid sits at the front of the neck. Its hormones help regulate how quickly the body uses energy. Both use the same Human Protein Atlas measurements and cutoff as the stomach. [Adrenal hormones](https://www.endocrine.org/patient-engagement/endocrine-library/hormones-and-endocrine-function/adrenal-hormones) · [Thyroid hormones](https://medlineplus.gov/genetics/gene/tpo/)

| Try this selection | Follow the connection |
| --- | --- |
| Adrenal glands · chromosome 17 · PNMT | The PNMT gene makes the enzyme that turns noradrenaline into adrenaline. Its adrenal RNA reading is 149.2 nTPM. [RNA](https://v25.proteinatlas.org/ENSG00000141744-PNMT/tissue/adrenal%2Bgland) · [Protein function](https://www.ncbi.nlm.nih.gov/gene/5409) |
| Thyroid · chromosome 2 · TPO | Thyroid peroxidase helps add iodine to a protein called thyroglobulin, one step in making thyroid hormones. TPO reads 1,387.6 nTPM in the thyroid. [RNA](https://v25.proteinatlas.org/ENSG00000115705-TPO/tissue/thyroid%2Bgland) · [Protein function](https://medlineplus.gov/genetics/gene/tpo/) |

## Where do the vagus nerve numbers come from?

Woo and colleagues sampled the human cervical vagus nerve after death. The atlas uses the five non-COVID controls (GSM7433354–GSM7433358). NCBI processed the original RNA sequencing uniformly. For each matched gene, the atlas orders the five TPM readings and displays the middle one. A median of at least 1 TPM means at least three samples reached that level. These samples mix nerve fibers, Schwann cells and other cells. A reading cannot identify the cell that made the RNA, show a particular stomach connection, or measure how often the nerve fired. [Study](https://doi.org/10.1007/s00401-023-02612-x) · [NCBI expression files](https://www.ncbi.nlm.nih.gov/geo/download/?type=rnaseq_counts&acc=GSE233732) · [NCBI processing](https://www.ncbi.nlm.nih.gov/geo/info/rnaseqcounts.html)

All five NCBI control columns have reads on each of the 22 autosomes. One control has fewer genes with detectable reads (3,546), so small or zero readings deserve particular care. For example, four controls had zero recorded GAD1 TPM and one had 0.02154 TPM. The atlas displays a median of 0 and keeps a missing gene match separate. Five donors give a limited picture of variation between people. A separate human ganglion study is linked in the GAD1 guide. [Study and sample details](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE233732)

## Why does the brainstem light up for serotonin while the cortex stays pale?

Many neurons that make serotonin are in the brainstem. The main brain shape shows measurements from the cerebral cortex. All three featured serotonin genes fall below the map’s cutoff of 1 nTPM there. In the serotonin view, select the separate brainstem marker to see the dorsal raphe, a small region where neurons make serotonin. [Human raphe study](https://pubmed.ncbi.nlm.nih.gov/16192985/)

| Gene | Cerebral cortex, tissue consensus (nTPM) | Dorsal raphe, brain RNA study (nTPM) |
| --- | ---: | ---: |
| TPH2 | 0.5 | [397.0](https://v25.proteinatlas.org/ENSG00000139287-TPH2/brain/midbrain) |
| DDC | 0.4 | [98.3](https://v25.proteinatlas.org/ENSG00000132437-DDC/tissue/midbrain) |
| SLC6A4 | 0.0 | [311.8](https://v25.proteinatlas.org/ENSG00000108576-SLC6A4/brain/midbrain) |

Each dorsal raphe value is the mean of five human samples in the Human Protein Atlas brain RNA study. The cortex values come from a separate series. Both measure gene RNA. Measuring serotonin itself requires a different test. [HPA v25.1 datasets](https://v25.proteinatlas.org/about/download)

## What does a brain reading of 1.0 mean for TH?

For TH (tyrosine hydroxylase), the cerebral cortex just reaches the cutoff at 1.0 nTPM. The adrenal gland reads 185.6 nTPM. Both tissues can use the same enzyme to start making dopamine. In the adrenal gland, dopamine is also a step on the way to adrenaline. These numbers measure the gene’s RNA. Measuring dopamine or adrenaline requires a separate test. [Adrenal RNA](https://v25.proteinatlas.org/ENSG00000180176-TH/tissue/adrenal%2Bgland) · [How the pathway works](https://www.ncbi.nlm.nih.gov/books/NBK507716/) · [Cerebral cortex RNA](https://v25.proteinatlas.org/ENSG00000180176-TH/tissue/cerebral%2Bcortex) · [TH and dopamine](https://medlineplus.gov/genetics/gene/th/)

Other brain regions can give a very different reading. In a separate GTEx series, TH RNA averaged 129.8 nTPM across 183 human samples from the substantia nigra, a region in the midbrain. That region is outside the map’s tissue panel. [GTEx substantia nigra measurements](https://v25.proteinatlas.org/ENSG00000180176-TH/brain/midbrain)

## What does “stands out here” mean?

For the ten HPA tissues, this filter requires measurements in all ten. The selected tissue must reach at least four times the largest of the other nine readings, using 1 nTPM as a floor. The vagus nerve study has its own “Highest RNA” list. Comparing its TPM values directly with HPA’s nTPM would mix different methods. This is an atlas sorting rule. A leading result need not have the greatest influence on the organ. A curated tissue example, such as TNNI3 in heart muscle, is chosen for a documented biological role and links to its own evidence.

## What the accuracy checks cover

- Reference locations were compared gene by gene with the release annotation, checking chromosome, endpoints, strand, gene type and symbol. Full names and comparison records were joined by stable gene identifiers to distinguish similar names such as ARHGAP11A and ARHGAP11B. The GAD1 guide uses RefSeq coordinates; its start differs by three bases from the GENCODE gene definition used in the explorer. Both identify the same gene.
- The atlas matches 20,135 of its 78,724 annotated gene locations to all ten HPA tissues, giving 201,350 readings to check against HPA. The nerve study maps to 27,485 gene locations, including 12,322 that reach its cutoff. For each source, the percentage uses only measured genes in the selection. All 865,964 gene/tissue combinations were checked, including 637,129 without a matched reading. The browser filtering audit checked 48,950 combinations of tissue, chromosome and gene selection, including all 118 individual featured proteins, and 33 ranked lists.
- The reference DNA was checked for all 122,890 bundled population examples and 13,528 clinical examples. These totals count gene–site records. An overlapping site can appear for more than one gene. For example, MT-ATP6 and MT-ATP8 both contain the same mitochondrial site, rs3020563. The mitochondrial calls and the 26 GAD1 sample counts were also checked against their study data.
- Rebuilding the reviewed protein, ape-counterpart, MedlinePlus, RefSeq, population and clinical datasets reproduced the bundled records. All 2,872 ClinGen evaluations were checked for gene, condition, inheritance, rating, date and link. All 13,528 clinical examples matched their NCBI gene ID, chromosome, position, reference and alternate DNA, and available rsID. The condition and classification matched the single condition-specific record in the archived summary for 13,523 examples and the original ClinVar XML for the five teaching examples. A separate random sample of 24 examples was compared directly with NCBI’s condition-specific records.
- The checks establish agreement with particular source releases. The strength of each biological or clinical claim still depends on the original study design, participants, tissue, species and evidence. See the source directory for dataset links and the studies underlying individual claims.
- The atlas uses frozen releases so its numbers can be reproduced. “Find more DNA sites online” queries the current Ensembl service for a small region and checks human population observations. Online records and classifications can change. The source links on each card identify which record to consult. [Ensembl variation lookup](https://rest.ensembl.org/documentation/info/variation_id)
