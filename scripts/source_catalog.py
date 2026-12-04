"""Build the atlas source directory from its versioned data and references."""
import json
from pathlib import Path
from urllib.parse import urlsplit


def generate(root):
    """Return ordered categories with a label, URL and atlas use for each link."""
    records = Path(root) / "records"

    def read(name):
        return json.loads((records / name).read_text(encoding="utf-8"))

    genome = read("human-genome.json")
    ape = read("ape-comparison.json")["source"]
    gad = read("GAD1.json")
    evolution = read("human-specific.json")
    groups = {}
    urls = {}

    def add(section, label, url, use):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError(f"Invalid source URL for {label}: {url}")
        host = parsed.netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        key = (host, parsed.path.rstrip("/"), parsed.query, parsed.fragment)
        if key not in urls:
            item = {"label": label, "url": url, "uses": []}
            urls[key] = item
            groups.setdefault(section, []).append(item)
        if use not in urls[key]["uses"]:
            urls[key]["uses"].append(use)

    studies_section = "DNA and RNA studies"
    studies = read("exercise-studies.json")
    for study in studies["studies"]:
        for reference in [study["reference"], *study.get("references", [])]:
            add(studies_section, reference["title"], reference["url"],
                f'{study["title"]} · {reference["where"]}')
        for gene in study.get("wormGenes", []):
            add(studies_section, gene["symbol"] + " · C. elegans gene", gene["url"],
                "Identity of the worm gene studied in the swimming experiments.")
    for entry in studies["definitions"]:
        reference = entry["reference"]
        add(studies_section, reference["label"], reference["url"], "Study terms · " + entry["term"])
    for symbol, gene_id in studies["ncbiGeneIds"].items():
        add("Human genes in the studies", symbol + " · NCBI Gene", f"https://www.ncbi.nlm.nih.gov/gene/{gene_id}",
            f"Identity of the {symbol} gene linked from the study collection.")

    genome_section = "Human genome, gene names and chromosome bands"
    expression_section = "Tissue RNA and protein functions"
    comparison_section = "Counterparts in other species"
    population_section = "GAD1 variant and population map"
    sample_section = "The 26 sampling groups"
    gad_section = "GAD1 biology, tissues and disease"
    evo_section = "Human-lineage studies and gene records"
    alignment_section = "Primate DNA and gene-annotation checks"
    chr_section = "Chromosome overview references"
    organ_section = "Featured genes on the body map"
    lookup_section = "Gene lookup links"

    g = genome
    add(genome_section, g["annotation"]["name"], g["annotation"]["url"],
        f'Gene coordinates, symbols and biotypes for {g["coverage"]["loci"]:,} annotated locations on {g["assembly"]}. '
        'The atlas uses the stable Ensembl gene ID on each featured protein record to place its gene on the chromosome map.')
    add(genome_section, "GENCODE v47 release statistics", g["annotation"]["stats"],
        "Reference totals and counting conventions, including readthrough loci.")
    assembly = gad["sources"]["assembly"]
    add(genome_section, "Genome Reference Consortium · GRCh38 chromosome lengths", assembly["url"],
        "Reference chromosome lengths for the GAD1 location diagram.")
    add(genome_section, "UCSC · hg38 cytogenetic band table", g["ideogram"]["url"],
        "Band boundaries and staining patterns on the chromosome drawings.")
    add(genome_section, "UCSC Table Browser · hg38 chromosome bands",
        "https://genome.ucsc.edu/cgi-bin/hgTables?db=hg38&hgta_track=cytoBandIdeo",
        "Interactive access to the chromosome-band track.")
    add(genome_section, "HGNC · approved gene names, 2024-10-01", g["names"]["source"],
        "Full names joined to reference loci by Ensembl ID. The displayed symbols come from GENCODE v47.")
    add(genome_section, "HGNC archive index", g["names"]["about"], "Directory for historical naming releases.")

    rna = g["expression"]["metadata"]
    classes = g["classification"]["metadata"]
    tissue_labels = {tissue["key"]: tissue["label"] for tissue in g["tissues"]}
    hpa_count = sum(tissue["sourceGroup"] == "hpa-consensus" for tissue in g["tissues"])
    add(expression_section, g["expression"]["name"], rna["source"],
        f'{hpa_count} HPA tissues, with {g["coverage"]["hpaMatched"]:,} loci matched to RNA readings. HPA combines its data with GTEx.')
    add(expression_section, "Uhlén et al. · Tissue-based map of the human proteome (Science, 2015)",
        "https://doi.org/10.1126/science.1260419",
        "Primary reference for the Human Protein Atlas tissue map.")
    add(expression_section, "HPA v25.1 · consensus tissue RNA download", rna["download"],
        "RNA abundance in normalized transcripts per million (nTPM). A gene reading of 1 nTPM or higher qualifies for the tissue highlight and the filtered gene list.")
    add(expression_section, "HPA · how tissue RNA is measured", rna["methods"],
        "Normalization, the HPA–GTEx consensus and interpretation of the tissue readings.")
    add(expression_section, "HPA v25.1 · protein classes", classes["source"],
        "Definitions for the protein function filters. One gene can belong to several classes.")
    add(expression_section, "HPA v25.1 · protein classification download", classes["download"],
        "Source table for the function labels attached to individual genes.")
    add(expression_section, "Human Protein Atlas data licence", rna["licenseUrl"], "CC BY 4.0 attribution.")

    add(expression_section, "Human cervical vagus nerve · GEO GSE233732",
        "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE233732",
        "Bulk RNA sequencing of the nerve trunk in the neck. The atlas uses the five non-COVID autopsy controls.")
    add(expression_section, "GSE233732 · NCBI gene-level TPM matrix",
        "https://ftp.ncbi.nlm.nih.gov/geo/rnaseq_counts/GSE233nnn/GSE233732_norm_counts_TPM_GRCh38.p13_NCBI.tsv.gz",
        "NCBI’s uniformly processed GRCh38.p13 RNA measurements. The atlas takes the median of the five control columns for each matched gene.")
    add(expression_section, "NCBI GEO · human RNA-seq processing",
        "https://www.ncbi.nlm.nih.gov/geo/info/rnaseqcounts.html",
        "How NCBI aligns sequencing reads, assigns them to genes and produces comparable measurements within this study.")
    add(expression_section, "NCBI gene identifiers, coordinates and strand for the nerve study",
        "https://ftp.ncbi.nlm.nih.gov/geo/rnaseq_counts/annot/Human.GRCh38.p13.annot.tsv.gz",
        "Reference for joining NCBI Gene IDs to the HGNC and GENCODE records shown in this atlas.")
    add(expression_section, "GSE233732 · raw counts used for coverage checks",
        "https://ftp.ncbi.nlm.nih.gov/geo/rnaseq_counts/GSE233nnn/GSE233732_raw_counts_GRCh38.p13_NCBI.tsv.gz",
        "Used to check detection counts and verify that every control has signal on every autosome.")
    add(expression_section, "GSE233732 · sample annotations",
        "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE233nnn/GSE233732/matrix/GSE233732_series_matrix.txt.gz",
        "Identifies the control samples GSM7433354 through GSM7433358 used for the nerve map.")
    add(expression_section, "Cervical vagus nerve study · methods",
        "https://pubmed.ncbi.nlm.nih.gov/37452829/",
        "Tissue location, study participants, bulk sequencing and clinical context.")
    add(expression_section, "Brain–gut communication via the vagus nerve",
        "https://journals.physiology.org/doi/full/10.1152/jn.00516.2024",
        "Functions of sensory and motor pathways linking the gut and brainstem.")

    for table, description in [("Comp", "Transcript coordinates and gene boundaries."), ("PseudoGene", "Pseudogene transcript coordinates."),
                               ("Attrs", "Transcript-to-gene identities and gene biotypes.")]:
        add(genome_section, f"UCSC · GENCODE v47 {table} table", f"https://hgdownload.soe.ucsc.edu/goldenPath/hg38/database/wgEncodeGencode{table}V47.txt.gz",
            description + " Input for the GRCh38 reference catalog.")
    add(expression_section, "Endocrine Society · adrenal hormones",
        "https://www.endocrine.org/patient-engagement/endocrine-library/hormones-and-endocrine-function/adrenal-hormones",
        "Adrenaline production in the center of the adrenal gland and its role in the stress response.")
    add(expression_section, "ARHGAP11B · heart muscle RNA and protein", "https://v25.proteinatlas.org/ENSG00000285077-ARHGAP11B/tissue/heart%2Bmuscle",
        "Separates the consensus, HPA and GTEx RNA results, individual antibody staining and the status of the overall protein assessment.")
    add(expression_section, "ARHGAP11B · tissue-staining validation", "https://v25.proteinatlas.org/ENSG00000285077-ARHGAP11B/summary/antibody",
        "HPA rates tissue staining with HPA064479 uncertain.")
    add(expression_section, "TH · cerebral cortex RNA", "https://v25.proteinatlas.org/ENSG00000180176-TH/tissue/cerebral%2Bcortex",
        "Consensus RNA is 1.0 nTPM in the cerebral cortex, the cortex region shown on the body map.")
    add(expression_section, "TH · adrenal gland RNA",
        "https://v25.proteinatlas.org/ENSG00000180176-TH/tissue/adrenal%2Bgland",
        "The same TH gene that contributes to dopamine synthesis also has measurable adrenal RNA, 185.6 nTPM.")
    add(expression_section, "Catecholamines · dopamine and adrenaline",
        "https://www.ncbi.nlm.nih.gov/books/NBK507716/",
        "The biochemical steps that connect dopamine and adrenaline in the adrenal medulla.")
    add(expression_section, "Endocrine Society · adrenal hormones",
        "https://www.endocrine.org/patient-engagement/endocrine-library/hormones-and-endocrine-function/adrenal-hormones",
        "What the adrenal glands release and how the hormones participate in stress responses.")
    add(expression_section, "MedlinePlus · catecholamines",
        "https://medlineplus.gov/lab-tests/catecholamine-tests/",
        "The adrenal gland map explains the release of adrenaline during stress.")
    add(expression_section, "NIDDK · thyroid hormones",
        "https://www.niddk.nih.gov/health-information/diagnostic-tests/thyroid",
        "The thyroid map explains how its hormones regulate energy use.")
    add(expression_section, "TH · midbrain RNA by region", "https://v25.proteinatlas.org/ENSG00000180176-TH/brain/midbrain",
        "The separate GTEx series reports a mean of 129.8 nTPM across 183 human substantia nigra samples.")
    add(expression_section, "MedlinePlus Genetics · TH", "https://medlineplus.gov/genetics/gene/th/",
        "Tyrosine hydroxylase helps cells make L-DOPA, which they can convert into dopamine.")
    add("Human alleles and disease evidence", "UCSC · hg38 reference DNA",
        "https://hgdownload.soe.ucsc.edu/goldenPath/hg38/bigZips/hg38.2bit", "Independent base-by-base check of the forward reference alleles in both sets of examples.")
    hcop = g["orthology"]
    add(comparison_section, "Ensembl Compara · June 2026 archive", ape["archive"],
        f'Release {ape["release"]} used for chimpanzee and bonobo comparisons.')
    add(comparison_section, "Ensembl Compara · types of counterparts", ape["url"],
        "Definitions of one-to-one, one-to-many and many-to-many orthologs.")
    add(comparison_section, "Ensembl Compara · release 116 methods", ape["methods"],
        "How Ensembl infers evolutionary relationships and assigns confidence.")
    add(comparison_section, "Ensembl Compara · general methods",
        "https://www.ensembl.org/info/genome/compara/homology_method.html", "Methods linked from the project documentation.")
    for species in ape["species"]:
        add(comparison_section, f'Ensembl BioMart 116 · human–{species["label"].lower()} export', species["query"],
            f'{species["mappedHumanGenes"]:,} human reference genes with a reported counterpart in the frozen export. High- and lower-confidence matches are retained.')
    add(comparison_section, "HGNC Comparison of Orthology Predictions (HCOP)", hcop["url"],
        "The atlas uses HCOP pairs supported by Ensembl for mouse and zebrafish.")
    add(comparison_section, "HGNC HCOP download index", hcop["downloadIndex"], "Index to the species comparison tables.")
    for s in hcop["species"]:
        use = ("Earlier chimpanzee comparison retained in the data snapshot. The current ape display uses Ensembl Compara."
               if s["key"] == "chimp" else "Ensembl-supported matches for the corresponding species on gene cards.")
        add(comparison_section, f'HGNC HCOP · {s["label"]}, {s["updated"]}', s["source"], use)
    for species in gad["speciesComparison"]["species"]:
        for gene in species["genes"]:
            add(comparison_section, f'{gene["source"]} · {species["species"]} {gene["symbol"]}', gene["url"],
                "Species-specific gene record used in the illustrated GAD1 guide.")
    for key in ("orthologDefinition", "humanOrthologs"):
        study = gad["speciesComparison"]["sources"][key]
        add(comparison_section, study["name"], study["url"], "Definition or counterpart record for GAD1.")

    variant = gad["variant"]
    add(population_section, "Ensembl Variation · rs3749034 population counts", variant["mapSource"],
        "Numbers of observed A alleles and called chromosome copies in each of the original Phase 3 groups.")
    add(population_section, "1000 Genomes Project / IGSR", "https://www.internationalgenome.org/",
        "Home of the project that supplied the original Phase 3 cohort.")
    add(population_section, "IGSR · population definitions",
        "https://www.internationalgenome.org/faq/which-populations-are-part-of-your-study/",
        "Population labels and ancestry descriptions for the map.")
    add(population_section, "Natural Earth · 1:110 million land",
        "https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/",
        "Public-domain map outline behind the sampling locations.")
    pop_uses = {
        "dbsnp": f'dbSNP Build {variant["dbSnpBuild"]}. Allele identities and published frequencies, including the distinct ancient Sardinian study.',
        "igsr": "Definition of the original 1000 Genomes Phase 3 panel.",
        "study2015": "Primary publication describing the 1000 Genomes Phase 3 cohort.",
        "sampleAreas": "Approximate sample collection locations on the population map.",
        "frequencyClinVar": "Clinical record for the G-to-A change at rs3749034.",
        "regulationStudy": "Human study used to discuss what is known about GAD1 expression and the variant.",
    }
    for key, use in pop_uses.items():
        s = gad["sources"][key]
        add(population_section, s["name"], s["url"], use)
    for sample in variant["mapSamples"]:
        provider = "IGSR" if "internationalgenome.org" in sample["source"] else "Coriell"
        add(sample_section, f'{sample["code"]} · {sample["populationName"]}', sample["source"],
            f'{provider} sampling record. {sample["locationNote"]}')

    uses = {
        "ncbi": "Human GAD1 identity, genomic position and RefSeq accessions.",
        "reaction": "The reaction that converts glutamate to GABA.",
        "biochemistry": "Experimental evidence for GAD67 enzyme activity and its regulation.",
        "gad2": "The related enzyme encoded by GAD2.",
        "transport": "How GABA enters the vesicles that release it.",
        "brain": "GAD1 RNA by human brain cell type.",
        "brainAtlas": "Human single-nucleus brain data for inhibitory neurons.",
        "vagus": "Which tissues and cells the human nodose ganglion study sampled.",
        "sparc": "Spatial RNA dataset used to assess the vagus nerve example.",
        "islets": "Experimental study of GAD in human pancreatic islets.",
        "heart": "GAD1 measurements in human heart muscle.",
        "clingen": "Expert evaluation of the relationship between GAD1 and developmental and epileptic encephalopathy.",
        "clinvar": "Clinical evidence for a reported disease-associated variant.",
        "caseSeries": "Clinical description of people with disease-causing variants in both copies of GAD1.",
        "pleiotropy": "Meaning of pleiotropy in the GAD1 disease explanation.",
        "gaba": "Background on excitatory and inhibitory signaling.",
        "hearing": "Example of how inhibition helps shape the timing of auditory signals.",
        "inhibition": "How inhibition shapes neural activity in the GABA guide.",
    }
    for key, study in gad["sources"].items():
        if key not in pop_uses and key not in ("assembly", "rnaMethod"):
            add(gad_section, study["name"], study["url"], uses.get(key, "Reference for the illustrated GAD1 guide."))
    add(gad_section, "Cold Spring Harbor Laboratory · auditory cortex study",
        "https://repository.cshl.edu/id/eprint/25615/", "Repository copy of the auditory timing study cited in the GABA guide.")
    add(gad_section, "HPA v25.1 · GAD1 source record (XML)", gad["bodyMap"]["snapshot"],
        f"HPA measurements for GAD1 across {hpa_count} tissues on the body illustration.")
    for t in gad["bodyMap"]["tissues"]:
        source = "GEO GSE233732" if t["key"] == "vagus" else "HPA v25.1"
        add(gad_section, f'{source} · GAD1 in {t["sample"]}', t["url"], "Source for this GAD1 tissue reading.")
        if t.get("extraSource"):
            s = t["extraSource"]
            add(gad_section, s["name"], s["url"], f'Additional evidence for GAD1 in the {t["label"].lower()} example.')

    gene_studies = {}
    for collection in ("genes", "sharedChanges"):
        for gene in evolution[collection].values():
            who = gene.get("family") or gene["symbol"]
            for s in [gene, *gene.get("additionalSources", [])]:
                item = gene_studies.setdefault(s["url"], {"label": s["source"], "genes": []})
                if who not in item["genes"]:
                    item["genes"].append(who)
            for asm, check in gene.get("evidenceNotes", {}).get("referenceExonChecks", {}).items():
                species = {"panTro6": "chimpanzee", "panPan3": "bonobo", "gorGor6": "gorilla",
                           "ponAbe3": "orangutan", "nomLeu3": "gibbon", "rheMac10": "rhesus macaque"}.get(asm, asm)
                add(alignment_section, f'UCSC · human hg19 to {species} ({asm})', check["alignment"],
                    f'Genome alignment used to locate the region corresponding to {gene["symbol"]}.')
                add(alignment_section, f'NCBI RefSeq via UCSC · {species} ({asm})', check["annotations"],
                    f'Exon annotations checked at the corresponding {gene["symbol"]} location. An empty annotation is limited evidence.')
    for url, s in gene_studies.items():
        add(evo_section, s["label"], url, "Evidence for " + ", ".join(s["genes"]) + ".")
    for s in evolution.get("sources", []) + evolution.get("sharedSources", []):
        add(evo_section, s["label"], s["url"], "Background for the evolutionary inclusion criteria.")
    add(evo_section, "Nuttle et al. · chromosome 16 duplications (publisher)",
        "https://doi.org/10.1038/nature19075", "Publisher version of the chromosome 16 study used to check the identity of the duplicated copies.")

    for chrom, record in read("chromosome-overviews.json").items():
        for study in record["sources"]:
            add(chr_section, study["label"], study["url"], "Mitochondrial overview." if chrom == "MT" else f"Chromosome {chrom} overview.")
    for chrom in g["chromosomes"]:
        example = chrom.get("example")
        if example:
            add("Original chromosome example gene records", "NCBI Gene · " + example["symbol"], example["url"],
                f'Original chromosome {chrom["id"]} example retained in the reference catalog. {example["summary"]}')
    for organ, item in read("tissue-examples.json").items():
        tissue = tissue_labels.get(organ, organ)
        add(organ_section, f'{item["symbol"]} · {tissue}', item["url"], item["summary"])
        if "rnaUrl" in item:
            add(organ_section, f'{item["symbol"]} · {tissue} RNA', item["rnaUrl"],
                f'HPA consensus measurement of {item["symbol"]} RNA in human {tissue.lower()} tissue.')

    for portal, address, purpose in [
        ("Ensembl human gene records", "https://www.ensembl.org/Homo_sapiens/Info/Index",
         "Gene cards link to the selected human gene by its Ensembl stable ID."),
        ("Ensembl stable ID lookup", "https://www.ensembl.org/",
         "Opens Ensembl records for species matches identified by an Ensembl ID."),
        ("NCBI Gene", "https://www.ncbi.nlm.nih.gov/gene/",
         "Opens individual records for species matches identified by a numeric Gene ID."),
    ]:
        add(lookup_section, portal, address, purpose)
    product_group = "Gene products, amino acids and RNA"
    allele_group = "Human alleles and disease evidence"
    add(product_group, "Human Proteoform Project", "https://proteoforms.org/initiatives/the-human-proteoform-project/",
        "Different ways of joining the RNA and chemical changes to the protein can produce several forms from one gene.")
    add(product_group, "Estimates of human protein forms", "https://pmc.ncbi.nlm.nih.gov/articles/PMC10564616/",
        "Some estimates reach millions of forms. The exact total depends on what is counted and remains unknown.")
    add(product_group, "Human Proteome Project · 2025 report", "https://pubmed.ncbi.nlm.nih.gov/41490290/",
        "Reports detection for 93.6% of its 19,435 reference proteins and separately evaluates evidence for their functions.")
    add(product_group, "Human selenoproteins", "https://pubmed.ncbi.nlm.nih.gov/16231092/",
        "Human cells use selenocysteine as an additional building block in a small group of proteins.")
    add(product_group, "Pyrrolysine in microbes", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11107668/",
        "Certain archaea and bacteria naturally use pyrrolysine when building proteins.")
    products = read("gene-products.json")["meta"]
    add(product_group, "UniProtKB/Swiss-Prot · " + products["release"], products["url"],
        "Reviewed reference protein names, amino-acid counts and function statements. The length belongs to the specified sequence.")
    add(product_group, "UniProt · human reviewed records used in this atlas", products["query"],
        "Source query for the protein records matched by Ensembl gene ID. The full-atlas search uses names, short names and alternate names from this release.")
    add(product_group, "UniProt data license", products["licenseUrl"],
        "Swiss-Prot product names and function excerpts are adapted under CC BY 4.0.")
    for item in products["gencodeSources"]:
        add(product_group, "GENCODE / Ensembl · " + item["url"].rsplit("/",1)[-1], item["url"],
            "Release-matched transcript and translation records used for additional protein IDs and amino-acid counts.")
    add(product_group, "GENCODE gene types", "https://www.gencodegenes.org/pages/biotypes.html",
        "Product class and explanations for genes without a more specific source.")
    add(product_group, "MedlinePlus Genetics · National Library of Medicine", "https://medlineplus.gov/about/developers/geneticsdatafilesapi/",
        "Opening normal-function sentences from consumer gene summaries, linked by NCBI Gene ID.")
    add(product_group, "MedlinePlus · using Genetics summaries", "https://medlineplus.gov/about/using/usingcontent/",
        "Attribution and public-domain status of National Library of Medicine Genetics summaries.")
    featured = read("featured-proteins.json")
    region = featured["serotoninRegion"]
    for gene in region["genes"]:
        add(expression_section, f'{region["sourceLabel"]} · {gene["symbol"]} in the dorsal raphe', gene["url"],
            f'Mean RNA across {region["sampleCount"]} human dorsal raphe samples in the brainstem ({gene["nTPM"]:.1f} nTPM). The cerebral cortex reading comes from the separate tissue consensus dataset.')
    for item in featured["topicSources"]:
        add("Featured proteins · signals and tasks", item["label"], item["url"], item["use"])
    for group in featured["groups"]:
        for entry in group["proteins"]:
            add("Featured proteins · " + group["title"], entry["name"] + " · " + entry["symbol"],
                entry["url"], entry["role"])
    amino_group = "Earlier amino-acid search · archived references"
    add(amino_group, "UniProt · reference sequences and processing", "https://www.uniprot.org/help/sequence_processing",
        "How a reference protein sequence can differ from its mature form.")
    composition = read("protein-amino-acids.json")["meta"]
    add(amino_group, "UniProt · reviewed human protein sequences", composition["uniprotUrl"],
        "Reference amino-acid sequences matched to the reviewed protein accessions on the gene cards.")
    add(amino_group, "Ensembl 113 · human peptide sequences", composition["ensemblUrl"],
        "Reference amino-acid sequences for displayed translations without a reviewed UniProt match.")
    synthesis = read("amino-acid-synthesis.json")
    for acid in read("amino-acid-facts.json"):
        add(amino_group, acid["name"] + " · example role", acid["url"], acid["role"])
        entry = synthesis[acid["code"]]
        add(amino_group, acid["name"] + " · human synthesis", entry["url"], entry["note"])
    for url in read("medline-overviews.json")["meta"]["sources"]:
        if url.endswith(".xml"):
            add(product_group, "MedlinePlus Genetics · downloadable summaries", url,
                "Source XML for gene-specific Normal Function text. Courtesy of MedlinePlus from the National Library of Medicine.")
    refseq = read("refseq-overviews.json")["meta"]
    for url in refseq["sources"]:
        if "ncbiRefSeqLink" in url:
            add(product_group, "NCBI RefSeq summaries and RNA products via UCSC hg38", url,
                "Curated NR transcript names and opening sentences of summaries credited to RefSeq.")
        elif "gene_info.gz" in url:
            add(product_group, "NCBI Gene · human ID cross-references", url,
                "Cross-check NCBI Gene IDs and Ensembl IDs; ambiguous links are omitted.")
    curated = read("curated-overviews.json")["genes"]
    loci = {r[0]: r[1] for c in genome["chromosomes"] for r in c["genes"]}
    for gene_id, annotation in curated.items():
        symbol = loci[gene_id]
        add("Plain-language gene overviews", symbol + " · gene product and role", annotation["source"],
            "Evidence for the plain-language " + symbol + " overview.")
        context = annotation.get("variantContext")
        if context:
            add(allele_group, symbol + " · " + context["label"], context["url"], context["text"])
    pop = read("population-alleles.json")["meta"]
    add(allele_group, "UCSC · Common dbSNP 155 on GRCh38", pop["url"],
        "Selected biallelic single-letter variants in gene spans, including introns.")
    add(allele_group, "UCSC · dbSNP 155 track definitions", pop["documentation"],
        "1000 Genomes Phase 3 frequencies, genomic orientation and variant inclusion criteria.")
    for key, label in [("methods", "1000 Genomes · mitochondrial consensus methods"), ("vcf", "1000 Genomes · phase 3 mtDNA calls"),
                       ("samplePanel", "1000 Genomes · phase 3 named samples"), ("rsidCrosswalk", "UCSC dbSNP · mitochondrial variant identifiers")]:
        add(allele_group, label, pop["mitochondria"][key], "Source for mitochondrial population examples. Frequency counts people with a consensus base.")
    add(allele_group, "Ensembl REST · genomic overlap", "https://rest.ensembl.org/documentation/info/overlap_region",
        "On-demand discovery of human dbSNP sites in the selected part of a gene.")
    add(allele_group, "Ensembl REST · variation and populations", "https://rest.ensembl.org/documentation/info/variation_id",
        "Checks the reference placement and reported human alleles before adding a live example.")
    for label, url in [
        ("CDC · sickle cell trait", "https://www.cdc.gov/sickle-cell/sickle-cell-trait/"),
        ("Cystic Fibrosis Foundation · CF genetics", "https://www.cff.org/intro-cf/cf-genetics-basics"),
        ("FOXP2 · clinical and functional review", "https://pmc.ncbi.nlm.nih.gov/articles/PMC8286808/"),
        ("GeneReviews · MELAS", "https://www.ncbi.nlm.nih.gov/books/NBK1233/")
    ]:
        add(allele_group, label, url, "Plain-language context for a selected allele and inheritance.")
    clinical = read("clinvar-alleles.json")["meta"]
    add(allele_group, "ClinVar · monthly variant summary", clinical["sources"][0],
        "Germline classifications with a specific condition and GRCh38 reference and alternate sequences.")
    add(allele_group, "ClinVar · two names for the DDC change rs137853207",
        "https://www.ncbi.nlm.nih.gov/clinvar/variation/17809/",
        "The forward genomic change C to T corresponds to G to A in this DDC transcript and glycine to serine in its protein.")
    for url in clinical["help"]:
        add(allele_group, "ClinVar · " + url.rstrip("/").split("/")[-1].replace("_"," "), url,
            "ClinVar record definitions, release methods and review evidence.")
    for url in clinical["sha256"]:
        if "efetch.fcgi" in url:
            number = url.split("id=")[1].split("&")[0]
            add(allele_group, "ClinVar XML · variation " + number, url,
                "Condition-specific expert or submitter classifications for selected teaching examples.")
    add(allele_group, "ClinGen · gene–disease validity evaluations", "https://search.clinicalgenome.org/kb/gene-validity/download",
        "Expert-curated disease associations and inheritance assessed at gene level. Shows current condition labels with Moderate, Strong or Definitive evidence.")
    add(allele_group, "ClinGen · gene–disease validity methods", "https://clinicalgenome.org/curation-activities/gene-disease-validity/",
        "Meaning of gene-level evidence strength.")
    add("Interface reference", "Ideogram · Gene Leads", "https://eweitz.github.io/ideogram/gene-leads?q=RAD51&org=pan-troglodytes",
        "Chromosome explorer referenced as a visual example during design.")

    return [{"title": name, "items": [{"label": s["label"], "url": s["url"], "use": " ".join(s["uses"])}
                                       for s in items]} for name, items in groups.items()]
