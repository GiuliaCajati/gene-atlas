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

## How to explore featured proteins

Choose **Protein Coding Genes** to explore 118 proteins across 13 body processes. Humans have roughly 20,000 protein-coding genes. The full-atlas search covers all 78,724 gene locations in this edition, including 20,092 labeled protein-coding by GENCODE v47. That count includes 659 readthrough locations. Search by a gene symbol such as GAD1 or a protein name such as insulin. [GENCODE release 47 counts](https://www.gencodegenes.org/human/stats_47.html)

Each example links a protein to the gene that encodes it and to evidence for its role. A protein can work in several processes. Some proteins can also come from more than one gene. For example, HBA1 and HBA2 both encode alpha-globin. [Alpha-globin](https://medlineplus.gov/genetics/gene/hba1/)

Choosing Protein Coding Genes with a tissue or chromosome already selected starts with every matching coding gene. To explore a featured protein, choose a body process, then a signal or task. A sentence below the description gives an example of what other proteins do in that process. It stays visible when you focus on one protein. The chromosome map shows where the genes for those protein cards sit in the genome. The body lights up where their RNA reaches the cutoff. Tap a chromosome, a tissue or both to narrow the gene list. In the **Featured genes** list below the maps, opening a gene keeps its neighbors from the same topic available. For example, open GCK in **Release insulin** to read about glucokinase on chromosome 7, then choose ABCC8 or KCNJ11 directly from that list. Both are on chromosome 11. If you select chromosome 11 yourself, the list shows only those two.

Try **How neurons send messages** and select **Dopamine**. Dopamine helps control movement and helps us learn from rewards. TH on chromosome 11 and DDC on chromosome 7 encode the two enzymes that turn tyrosine into dopamine. Select **Dopamine transporter** and the map focuses on SLC6A3 on chromosome 5. Its protein carries released dopamine back into a nerve cell. **What’s missing** explains other jobs, such as storing dopamine or receiving its signal. [Dopamine’s role](https://pmc.ncbi.nlm.nih.gov/articles/PMC6358212/) · [TH](https://medlineplus.gov/genetics/gene/th/) · [DDC](https://medlineplus.gov/genetics/gene/ddc/) · [Dopamine transporter](https://medlineplus.gov/genetics/gene/slc6a3/) · [Dopamine signaling](https://pmc.ncbi.nlm.nih.gov/articles/PMC11346439/)

In How neurons send messages, **Show all chemicals** shows the featured proteins for all four messengers, counting shared proteins once. Other groups have the same option for their senses, signals or tasks. **All protein-coding genes** opens the full set of 20,092 coding locations. You can also use the full-atlas search at any time to find other genes.

## Break down a meal

Choose **Protein Coding Genes → Mitochondria, food and ATP → Break down a meal**. AMY2A, LCT, PNLIP and SI stay on screen while you switch between them. Opening a card focuses the chromosome and RNA maps on that gene. **All 4 genes** restores the group view.

| Gene | Where cells make the enzyme | What the enzyme does in the small intestine |
| --- | --- | --- |
| AMY2A · chr 1 | Pancreas | Pancreatic amylase mixes with the meal and cuts starch into shorter chains. Other enzymes release glucose from the pieces. [NCBI Gene](https://www.ncbi.nlm.nih.gov/gene/279) |
| LCT · chr 2 | Small-intestinal lining | Lactase stays on the cell surface facing the meal. It splits lactose into glucose and galactose. [MedlinePlus Genetics](https://medlineplus.gov/genetics/gene/lct/) |
| PNLIP · chr 10 | Pancreas | Pancreatic lipase works on fat droplets. It typically releases two fatty acids and one monoglyceride from a triglyceride. [UniProt](https://www.uniprot.org/uniprotkb/P16233/entry) |
| SI · chr 3 | Small-intestinal lining | Sucrase-isomaltase has two working parts on the cell surface. They split table sugar into glucose and fructose and can release glucose from starch fragments. [UniProt](https://www.uniprot.org/uniprotkb/P14410/entry) |

**How to read the body map.** The shading tells you where researchers measured a gene’s RNA. Pancreatic cells can make an enzyme and send it down a duct to work on food in the small intestine. The map measures neither the amount of enzyme in that meal nor how efficiently a person digests it. Other enzymes help digest a meal, including enzymes that break down protein. [NIDDK guide to digestion](https://www.niddk.nih.gov/health-information/digestive-diseases/digestive-system-how-it-works)

**How to read the DNA examples.** For these four genes we checked the gene locations, reviewed protein identities, all 44 tissue readings, eight population examples and seven selected clinical records against the archived sources. The single-letter examples under AMY2A cannot tell how many copies of the gene someone carries. For LCT, an important switch for keeping lactase active after childhood lies inside the neighboring MCM6 gene. The PNLIP variant shown, p.Asn229Ser, has uncertain clinical significance. These four teaching cards cover a small part of digestion. [Amylase copy-number study](https://www.nature.com/articles/s41586-024-07911-1) · [MedlinePlus Genetics](https://medlineplus.gov/genetics/condition/lactose-intolerance/) · [PNLIP ClinVar record](https://www.ncbi.nlm.nih.gov/clinvar/RCV003135057/)

## How to read a DNA or RNA study

**Studies** opens with a carousel. Swipe, use the previous and next buttons, or focus the cards and press the left and right arrow keys. Search for a gene such as GAD1 or an exposure such as sauna. **Why it might matter** connects a finding to an everyday question where the evidence allows. Open the card for what researchers measured, what remains uncertain and the original paper. Illustrations show the setting. Charts use the researchers’ values.

The sunlight and sauna stories measure different things. Scientists counted acquired DNA changes in normal-looking skin from usually exposed and covered areas of the same donors. A separate team measured a short-term RNA response in white blood cells after dry sauna bathing. The sunlight counts describe patches of skin, while the sauna result describes copies of an RNA message at the time blood was taken. [Skin DNA, Figure 1](https://www.science.org/doi/10.1126/sciadv.abd7703) · [Sauna and HSPB1 RNA, Figure 1](https://pubmed.ncbi.nlm.nih.gov/28378983/)

Study links match both the gene symbol and its NCBI Gene ID to an Ensembl record. For example, two chromosome 9 records in this genome release carry the symbol KYAT1. The enzyme in the exercise study corresponds to NCBI Gene 883 and Ensembl ENSG00000171097. [KYAT1 gene record](https://www.ncbi.nlm.nih.gov/gene/883)

The muscle–brain story follows a molecule called kynurenine. A human training study measured RNA in muscle and chemicals in blood. A separate mouse experiment tested how changing the pathway affected behavior under stress. Whether this mechanism explains mood changes in people remains open. [Human training study, Figure 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC6457098/) · [Mouse experiment](https://pubmed.ncbi.nlm.nih.gov/25259918/)

In the same-ride cycling experiment, each RNA bar compares a four-hour thigh-muscle biopsy with the resting sample from **that day’s ride**. Heart rate came from the fixed ride and VO₂peak from a separate fitness test. The body map draws on different reference tissue datasets. [Cycling study, Tables 2–4](https://www.mdpi.com/1660-4601/19/9/5554)

Across these studies, acute RNA responses, inherited DNA variants, and DNA methylation answer different questions. The altitude study compared people who carried particular HBB variants. The worm experiment directly tested two worm genes. Its links to human genes identify related machinery, and the effect on human training remains an open question. [Hemoglobin study, Figure 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC7325343/) · [Worm study, Figures 1–2](https://pmc.ncbi.nlm.nih.gov/articles/PMC9926278/)

## Energy, exercise, memory, sleep and stress

In **Protein Coding Genes**, choose a body process. Selecting one protein shows the chromosome that carries its gene and the RNA measurements available for it. The examples below distinguish where genes are measured from what scientists learned about their proteins in experiments.

| What you want to explore | What to look for |
| --- | --- |
| How mitochondria make ATP | ATP synthase uses the flow of hydrogen ions to make ATP from ADP and phosphate. Select MT-ATP6 to see one part encoded by mitochondrial DNA. Select ATP5F1B to see another part encoded on chromosome 12. Both proteins work in the same molecular machine. [ATP synthase](https://medlineplus.gov/genetics/gene/mt-atp6/) · [ATP5F1B](https://www.uniprot.org/uniprotkb/P06576/entry) |
| What changes during exercise | CKM helps a working muscle replenish ATP quickly. Exercise can also change which messages muscle cells produce. Human muscle biopsies showed a temporary rise in PPARGC1A RNA after exercise. The study measured the response to a workout. The body map shows reference tissues and has no skeletal muscle sample. [Human exercise study](https://pubmed.ncbi.nlm.nih.gov/12563009/) |
| How a connection can change with learning | BDNF is a signal and TrkB, encoded by NTRK2, is its receptor. In rodent brain slices, scientists watched this signal act at a single activated connection. The map shows human RNA. The experiment helps explain how connections change, while individual memory ability depends on many factors. [Single-synapse experiment](https://pubmed.ncbi.nlm.nih.gov/27680698/) |
| Why sleep timing and staying awake differ | CRY1 helps keep time inside cells. A particular variant was linked to unusually late sleep in some families. Orexin is a separate signal that helps sustain wakefulness. Cells that make it are in the hypothalamus, while the main brain shape represents cerebral cortex. [Human CRY1 study](https://pubmed.ncbi.nlm.nih.gov/28388406/) · [HCRT in human hypothalamus](https://v25.proteinatlas.org/ENSG00000161610-HCRT/brain/hypothalamus) |
| How a stress signal reaches cells | PNMT helps adrenal cells make adrenaline. A different set of proteins helps the body produce and respond to cortisol. Choosing the adrenal glands on the map shows which of these genes reached the RNA cutoff there. The readings cannot tell how stressed a person feels. [Adrenal hormones](https://www.endocrine.org/patient-engagement/endocrine-library/hormones-and-endocrine-function/adrenal-hormones) |

**What goes into a protein?** Human cells build proteins from 20 standard amino acids. For a small group of proteins, they also use selenocysteine. Pyrrolysine, sometimes called the 22nd amino acid, occurs naturally in proteins made by certain microbes and is outside the human genetic code. [Human selenoproteins](https://pubmed.ncbi.nlm.nih.gov/16231092/) · [Pyrrolysine in microbes](https://pmc.ncbi.nlm.nih.gov/articles/PMC11107668/)

**How many different protein forms are there?** One gene can make several. A cell can join different pieces of its RNA or add chemical tags to the finished protein. Some estimates run into the millions of human protein forms. The exact total is still unknown. [Human Proteoform Project](https://proteoforms.org/initiatives/the-human-proteoform-project/) · [How estimates vary](https://pmc.ncbi.nlm.nih.gov/articles/PMC10564616/)

**How much do we know?** In its 2025 report, the Human Proteome Project found evidence of detection for 93.6% of its 19,435 reference proteins. The project evaluates evidence for each protein’s job separately. [Human Proteome Project report](https://pubmed.ncbi.nlm.nih.gov/41490290/)

## Where each part of a gene card comes from

| Question | Source and interpretation |
| --- | --- |
| Where is the gene? | GENCODE v47 supplies human gene IDs, chromosome, strand, gene type and endpoints on GRCh38.p14. Coordinates count from 1 and include both endpoints. HGNC supplies matched full names. UCSC hg38 supplies the chromosome bands. Counts cover coding genes, RNA genes and pseudogenes. [GENCODE v47](https://www.gencodegenes.org/human/release_47.html) · [HGNC](https://www.genenames.org/download/archive/) · [UCSC bands](https://hgdownload.soe.ucsc.edu/goldenPath/hg38/database/cytoBandIdeo.txt.gz) |
| What does it make? | Reviewed human UniProtKB/Swiss-Prot records (2026_04) supply named proteins and the length of a particular reference sequence. When needed, GENCODE v47 and Ensembl 113 supply an annotated translation. Fragments are labeled. Other isoforms or mature proteins can have a different length. NCBI RefSeq supplies named RNA products where available. [UniProtKB](https://www.uniprot.org/help/uniprotkb) · [RefSeq via UCSC](https://hgdownload.soe.ucsc.edu/goldenPath/hg38/database/ncbiRefSeqLink.txt.gz) |
| What does it do? | Atlas-written explanations link to their evidence. Other entries use MedlinePlus Genetics, then reviewed UniProt function or a RefSeq summary when available. 19,466 locations have a gene-specific overview. For the remaining 59,258, the card explains the gene type and labels the gap in this edition. HPA protein classes supply broad functional filters. [MedlinePlus Genetics](https://medlineplus.gov/about/developers/geneticsdatafilesapi/) · [HPA protein classes](https://v25.proteinatlas.org/humanproteome/proteinclasses) |
| Which DNA versions have people carried? | The nuclear examples come from UCSC’s GRCh38 dbSNP build 155 Common track, with frequencies from 1000 Genomes Phase 3. The atlas picks up to two qualifying single-letter sites inside each gene span, including introns. DNA letters follow the reference chromosome’s forward strand. A site can overlap two genes. [UCSC dbSNP methods](https://genome.ucsc.edu/cgi-bin/hgTrackUi?db=hg38&g=dbSnp155Composite) |
| Is a change linked to disease? | NCBI ClinVar supplies a classification for a particular alternate sequence and condition. The December 2026 snapshot includes selected germline records and links to the condition-specific record. ClinGen independently evaluates links between whole genes and conditions. The general ClinGen list includes Moderate, Strong and Definitive relationships with a current condition label. [ClinVar records](https://www.ncbi.nlm.nih.gov/clinvar/docs/ftp_primer/) · [ClinGen evaluations](https://search.clinicalgenome.org/kb/gene-validity) |
| What changed on the human lineage? | The list combines new genes or gene copies with documented changes to genes shared with other apes. Primary papers identify the particular change and the species or model tested. Ensembl Compara 116 supplies chimpanzee and bonobo counterparts. HGNC HCOP supplies Ensembl-supported mouse and zebrafish matches. A missing match leaves evolutionary origin unresolved. [Ensembl Compara](https://www.ensembl.org/info/genome/compara/homology_method.html) · [HGNC HCOP](https://www.genenames.org/help/hcop/) |

## How to read a frequency or a disease label

On a gene card, first choose a DNA site, then a letter or sequence **at that site**. The same letter at two different positions can have very different effects. A person carries many such sites on each copy of a gene. The atlas shows examples and does not reconstruct anyone’s complete gene sequence.

For example, **GAD1** has two separate records involving an A on chromosome 2 (GRCh38).

| Position | Change | What the record says |
| --- | --- | --- |
| 170,816,965 (rs3749034) | G to A | This site is in the untranslated part of the GAD1 message, before its protein instructions begin. One lab classified this change as benign for the developmental condition it assessed. [ClinVar record](https://www.ncbi.nlm.nih.gov/clinvar/variation/332221/) |
| 170,822,091 | C to A | This change creates an early stop in the protein instructions (p.Tyr29Ter). One lab classified it as pathogenic for developmental and epileptic encephalopathy 89, a recessive condition. [ClinVar record](https://www.ncbi.nlm.nih.gov/clinvar/RCV006436612.1/) |

Population records are chosen by their position inside GENCODE gene boundaries. A single site can appear on two cards if the genes overlap. Clinical records also require a match to the gene named by ClinVar. For genes read on the reverse strand, a change can have different letters on the chromosome and in the transcript. For instance, DDC rs137853207 is C to T on chromosome 7 and G to A in the DDC transcript. Both describe the same DNA change. [DDC variant and reference sequences](https://www.ncbi.nlm.nih.gov/clinvar/variation/17809/)

The GAD1 map uses the original 26 Phase 3 study groups. For rs3749034, 879 of 5,008 sampled chromosome copies carried A. A pin stands for a study group at an approximate sampling location. Its frequency is specific to that sample. A person’s birthplace, ancestry, GABA level or behavior cannot be inferred from that point. [Ensembl counts](https://rest.ensembl.org/variation/human/rs3749034?pops=1&content-type=application/json) · [How the samples were defined](https://www.internationalgenome.org/faq/which-populations-are-part-of-your-study/)

Mitochondrial examples use a different denominator. Each of 2,503 matched people contributes one consensus mtDNA call. That fraction tells you how many people carried the consensus letter. Measuring the mix of mtDNA copies within one person or tissue, called heteroplasmy, requires different data. [Mitochondrial call methods](https://ftp.1000genomes.ebi.ac.uk/vol1/ftp/release/20130502/README_chrMT_phase3_callmom.md)

Clinical records are educational. A pathogenic label concerns a specific change, condition and inheritance pattern. ClinVar stars describe the review process. They give no numerical estimate of an individual’s risk. A variant of uncertain significance lacks enough evidence for a firm conclusion. ClinVar labels disagreements between submitting groups separately. An empty clinical panel means no qualifying example was included here. Interpreting a personal result requires the actual lab report and clinical context. [ClinVar classifications](https://www.ncbi.nlm.nih.gov/clinvar/docs/clinsig/) · [Review status](https://www.ncbi.nlm.nih.gov/clinvar/docs/review_status/)

## What does “stands out here” mean?

For the ten HPA tissues, this filter requires measurements in all ten. The selected tissue must reach at least four times the largest of the other nine readings, using 1 nTPM as a floor. The vagus nerve study has its own “Highest RNA” list. Comparing its TPM values directly with HPA’s nTPM would mix different methods. This is an atlas sorting rule. A leading result need not have the greatest influence on the organ. A curated tissue example, such as TNNI3 in heart muscle, is chosen for a documented biological role and links to its own evidence.

## What the accuracy checks cover

- Reference locations were compared gene by gene with the release annotation, checking chromosome, endpoints, strand, gene type and symbol. Full names and comparison records were joined by stable gene identifiers to distinguish similar names such as ARHGAP11A and ARHGAP11B. The GAD1 guide uses RefSeq coordinates; its start differs by three bases from the GENCODE gene definition used in the explorer. Both identify the same gene.
- The atlas matches 20,135 of its 78,724 annotated gene locations to all ten HPA tissues, giving 201,350 readings to check against HPA. The nerve study maps to 27,485 gene locations, including 12,322 that reach its cutoff. For each source, the percentage uses only measured genes in the selection. All 865,964 gene/tissue combinations were checked, including 637,129 without a matched reading. The browser filtering audit checked 48,950 combinations of tissue, chromosome and gene selection, including all 118 individual featured proteins, and 33 ranked lists.
- The reference DNA was checked for all 122,890 bundled population examples and 13,528 clinical examples. These totals count gene–site records. An overlapping site can appear for more than one gene. For example, MT-ATP6 and MT-ATP8 both contain the same mitochondrial site, rs3020563. The mitochondrial calls and the 26 GAD1 sample counts were also checked against their study data.
- Rebuilding the reviewed protein, ape-counterpart, MedlinePlus, RefSeq, population and clinical datasets reproduced the bundled records. All 2,872 ClinGen evaluations were checked for gene, condition, inheritance, rating, date and link. All 13,528 clinical examples matched their NCBI gene ID, chromosome, position, reference and alternate DNA, and available rsID. The condition and classification matched the single condition-specific record in the archived summary for 13,523 examples and the original ClinVar XML for the five teaching examples. A separate random sample of 24 examples was compared directly with NCBI’s condition-specific records.
- The checks establish agreement with particular source releases. The strength of each biological or clinical claim still depends on the original study design, participants, tissue, species and evidence. See the source directory for dataset links and the studies underlying individual claims.
- The atlas uses frozen releases so its numbers can be reproduced. “Find more DNA sites online” queries the current Ensembl service for a small region and checks human population observations. Online records and classifications can change. The source links on each card identify which record to consult. [Ensembl variation lookup](https://rest.ensembl.org/documentation/info/variation_id)
