(() => {
  'use strict';

  const byId = id => document.getElementById(id);
  const number = value => Number(value).toLocaleString('en-US');
  const typeSource = 'https://www.gencodegenes.org/pages/biotypes.html';
  const clinvar = 'https://www.ncbi.nlm.nih.gov/clinvar/';
  const ensemblGene = 'https://www.ensembl.org/Homo_sapiens/Gene/';
  let selectedGene = null;
  let revision = 0;
  let gad1Guide;

  function node(tag, text, className) {
    const element = document.createElement(tag);
    if (text != null) element.textContent = text;
    if (className) element.className = className;
    return element;
  }

  function link(text, href) {
    const element = node('a', text);
    element.href = href;
    if (!href.startsWith('#')) {
      element.target = '_blank';
      element.rel = 'noopener';
    }
    return element;
  }

  function disclosure(title, ...children) {
    const details = node('details');
    details.append(node('summary', title), ...children);
    return details;
  }

  // These explain a GENCODE category, without assigning a precise role to every member.
  const rnaTypes = {
    lncRNA: ['Long noncoding RNA', 'Some long noncoding RNAs help control when genes are used.'],
    miRNA: ['MicroRNA precursor', 'Cells can process a microRNA precursor into short RNAs that guide them to messages and turn down protein production.'],
    snRNA: ['Small nuclear RNA', 'Many small nuclear RNAs help cells cut and join RNA messages.'],
    snoRNA: ['Small nucleolar RNA', 'Many small nucleolar RNAs guide chemical changes to other RNAs.'],
    scaRNA: ['Small Cajal body RNA', 'Members of this RNA family guide chemical changes to other small RNAs.'],
    rRNA: ['Ribosomal RNA', 'Ribosomal RNAs form part of the machinery that reads messages and joins amino acids into proteins.'],
    Mt_rRNA: ['Mitochondrial ribosomal RNA', 'Mitochondrial ribosomal RNAs help form the machinery that builds proteins inside mitochondria.'],
    Mt_tRNA: ['Mitochondrial transfer RNA', 'This type of RNA carries an amino acid to a ribosome while a mitochondrion builds a protein.'],
    ribozyme: ['Catalytic RNA', 'A ribozyme is an RNA that helps a chemical reaction take place.'],
    misc_RNA: ['Noncoding RNA', 'GENCODE groups this RNA with other noncoding RNAs.'],
    scRNA: ['Small cytoplasmic RNA', 'GENCODE classifies this as a small cytoplasmic RNA.'],
    sRNA: ['Small RNA', 'GENCODE classifies this as a small RNA.'],
    vault_RNA: ['Vault RNA', 'This RNA belongs to the vault RNA family.']
  };

  function categoryOverview(biotype) {
    if (rnaTypes[biotype]) return rnaTypes[biotype][1] + ' This edition has no more specific function summary for this gene.';
    if (biotype === 'TEC') return 'GENCODE marks this location as provisional. Its product and its role still need confirmation.';
    if (biotype === 'artifact') return 'GENCODE flagged this location as an annotation artifact. It has no confirmed gene product in this atlas.';
    if (biotype === 'translated_processed_pseudogene') return 'This location resembles an older gene, and researchers have found evidence that it is translated. This edition has no more specific function summary.';
    if (biotype.includes('pseudogene')) return 'This stretch of DNA resembles another gene. GENCODE classifies it as a pseudogene. Its specific role is unresolved here.';
    if (/^IG_.*_gene$/.test(biotype)) return 'This DNA segment contributes instructions for part of an antibody, a protein the immune system uses to recognize targets.';
    if (/^TR_.*_gene$/.test(biotype)) return 'This DNA segment contributes instructions for part of a T-cell receptor, a protein that helps an immune cell recognize a target.';
    return biotype === 'protein_coding' ? 'This gene carries instructions for a protein. This edition has no more specific function summary for it.' : 'This edition has no gene-specific function summary for this location.';
  }

  function fallbackProduct(gene, refseqProduct) {
    const type = gene[5];
    if (rnaTypes[type]) return refseqProduct || gene[8] || rnaTypes[type][0];
    if (type === 'protein_coding') return 'Specific protein unconfirmed in this edition';
    if (type === 'translated_processed_pseudogene') return 'Translation reported, specific protein unresolved';
    if (type.includes('pseudogene') || type === 'TEC' || type === 'artifact') return 'No confirmed product in this edition';
    if (/^(IG|TR)_.*_gene$/.test(type)) return gene[8] || 'Immune receptor segment';
    return 'Product unresolved in this edition';
  }

  function overview(panel, gene, db) {
    const id = gene[0];
    const curated = db.curated?.genes?.[id];
    const refseq = db.refseq?.genes?.[id];
    const medline = db.medline?.genes?.[id];
    const proteins = db.products?.genes?.[id] || [];
    const translation = db.products?.gencode?.[id];
    const protein = proteins[0];
    const summary = curated?.overview || medline?.[0] || protein?.[3] || refseq?.[2];
    const uniprot = accession => 'https://www.uniprot.org/uniprotkb/' + encodeURIComponent(accession) + '/entry';
    const geneUrl = refseq?.[0] && 'https://www.ncbi.nlm.nih.gov/gene/' + refseq[0];
    const sources = node('div', null, 'gd-links');
    if (curated?.overview && curated.source) sources.append(link('Function source', curated.source));
    else if (medline?.[0]) sources.append(link('Courtesy of MedlinePlus from the National Library of Medicine', medline[1]));
    else if (!protein?.[3] && refseq?.[2] && geneUrl) sources.append(link('NCBI Gene function', geneUrl));
    else if (!summary) sources.append(link('GENCODE gene type', typeSource));
    panel.append(node('h4', 'What it does'), node('p', summary || categoryOverview(gene[5])));

    const productCard = node('div', null, 'gd-product');
    const isRNA = Boolean(rnaTypes[gene[5]]);
    const label = protein || translation || gene[5] === 'protein_coding' ? 'Protein it makes' : isRNA ? 'RNA it makes' : 'Gene product';
    productCard.append(node('h4', label));
    const productName = curated?.product || protein?.[1] || (translation ? translation[0] : fallbackProduct(gene, refseq?.[1]));
    productCard.append(node('p', productName));
    if (protein) {
      const line = node('div', null, 'gd-meta');
      const recordName = protein[1].toLowerCase() === productName.toLowerCase() ? protein[0] : protein[1] + ' (' + protein[0] + ')';
      line.append(link(recordName, uniprot(protein[0])), document.createTextNode(' · ' + number(protein[2]) + ' amino acids in the reference sequence'));
      productCard.append(line);
      const existence = {2:'Evidence at the RNA level',3:'Protein inferred by similarity to other proteins',4:'Predicted protein'}[protein[4]];
      if (existence) productCard.append(node('div', existence, 'gd-meta'));
      if (proteins.length > 1) {
        const more = disclosure('Other reviewed protein records');
        for (const [accession, name, length] of proteins.slice(1)) {
          const entry = node('p');
          entry.append(link(name, uniprot(accession)), document.createTextNode(' · ' + number(length) + ' amino acids'));
          more.append(entry);
        }
        productCard.append(more);
      }
      if (!curated?.overview && !medline?.[0] && protein[3]) sources.append(link('UniProt function', uniprot(protein[0])));
    } else if (translation) {
      const [ensp, enst, length, selection] = translation;
      const entry = node('div', null, 'gd-meta');
      const lengthLabel = selection === 'Partial coding sequence' ? ' amino acids in the annotated fragment. The full protein length is unresolved.' : ' amino acids in this annotated sequence';
      entry.append(link('Ensembl protein record', 'https://oct2024.archive.ensembl.org/id/' + encodeURIComponent(ensp.split('.')[0])), document.createTextNode(' · ' + number(length) + lengthLabel));
      productCard.append(entry, disclosure('Which transcript?', node('p', enst + (selection ? ' · ' + selection : ''), 'gd-meta')));
    } else if (refseq?.[1] && isRNA && geneUrl) {
      productCard.append(link('NCBI Gene product record', geneUrl));
    }
    const studies = window.atlasStudies?.forGene(id) || [];
    if (studies.length && geneUrl && !Array.from(sources.children).some(item => item.href === geneUrl)) {
      sources.append(link('NCBI Gene record', geneUrl));
    }
    if (sources.childElementCount) panel.append(sources);
    panel.append(productCard);
    if (studies.length) {
      const articles = disclosure('Explore related studies (' + studies.length + ')');
      for (const study of studies) {
        const row = node('p');
        row.append(link(study.title, '#studies/' + study.id));
        articles.append(row);
      }
      panel.append(articles);
    }
  }

  function collectSites(gene, db) {
    const sites = new Map();
    function siteAt(pos, ref, rsid) {
      const key = pos + '/' + ref;
      if (!sites.has(key)) sites.set(key, {pos, ref, rsids:new Set(), alleles:new Map()});
      const site = sites.get(key);
      if (rsid) site.rsids.add(rsid);
      return site;
    }
    function alleleAt(site, alt) {
      if (!site.alleles.has(alt)) site.alleles.set(alt, {claims: []});
      return site.alleles.get(alt);
    }
    if (gene[0] === 'ENSG00000128683') {
      gad1Guide ||= JSON.parse(byId('atlas-data').textContent);
      const v = gad1Guide.variant;
      const common = siteAt(v.position, v.ref, v.id);
      for (const alt of v.alts) {
        const allele = alleleAt(common, alt);
        allele.rsid = v.id;
      }
      const a = alleleAt(common, v.allele);
      a.map = true;
      a.frequency = v.ac / v.an;
      a.sampleCount = v.ac; a.sampleTotal = v.an;
      a.guide = v.personalMeaning;
      a.guideSource = gad1Guide.sources.frequencyClinVar.url;
      const clinical = gad1Guide.disease.clinicalVariant;
      if (clinical.position && clinical.ref && clinical.alt) {
        const site = siteAt(clinical.position, clinical.ref, null);
        const allele = alleleAt(site, clinical.alt);
        site.name = clinical.hgvs;
        allele.detail = clinical.description;
        allele.inheritance = 'For this GAD1 condition, both copies of the gene typically carry a disease-causing change.';
        allele.claims.push({condition:clinical.condition, classification:clinical.classification, stars:1, reviewStatus:clinical.reviewStatus, rcv:clinical.accession, variationId:clinical.variationId});
      }
    }
    for (const row of db.clinical?.genes?.[gene[0]] || []) {
      const [variationId, rs, pos, ref, alt, condition, classification, stars, rcv, date, clinicalName, reviewStatus] = row;
      const rsid = rs ? 'rs' + String(rs).replace(/^rs/i, '') : null;
      const allele = alleleAt(siteAt(pos, ref, rsid), alt);
      if (rsid) allele.rsid = rsid;
      const claim = {condition, classification, stars, rcv, date, variationId, clinicalName, reviewStatus};
      const prior = allele.claims.findIndex(c => c.rcv && c.rcv.split('.')[0] === rcv?.split('.')[0]);
      if (prior < 0) allele.claims.push(claim);
      else allele.claims[prior] = {...allele.claims[prior], ...claim, reviewStatus:reviewStatus || allele.claims[prior].reviewStatus};
    }
    for (const [rsid, pos, ref, alt, frequency] of db.population?.genes?.[gene[0]] || []) {
      const a = alleleAt(siteAt(pos, ref, rsid), alt);
      a.population = true; a.rsid = rsid;
      if (typeof frequency === 'number' && a.frequency == null) a.frequency = frequency;
    }
    // Start with a population example when available. Keep the GAD1 teaching site first.
    return Array.from(sites.values()).sort((a, b) => sitePriority(a) - sitePriority(b));
  }

  function sitePriority(site) {
    const alleles = [...site.alleles.values()];
    if (alleles.some(a => a.map)) return 0;
    return alleles.some(a => a.population) ? 1 : 2;
  }

  function siteName(site) {
    return [...site.rsids].join(', ') || site.name || ('Position ' + number(site.pos));
  }

  function siteSources(site) {
    const alleles = [...site.alleles.values()];
    const sources = [];
    if (alleles.some(a => a.population || a.map)) sources.push('1000 Genomes');
    if (alleles.some(a => a.map)) sources.push('dbSNP');
    if (alleles.some(a => a.claims.length || a.guideSource)) sources.push('ClinVar');
    if (alleles.some(a => a.fromEnsembl)) sources.push('Ensembl populations');
    return sources.join(' + ');
  }

  function classMeaning(value) {
    const c = value.toLowerCase();
    if (c.includes('conflict')) return 'Submissions to ClinVar disagree about whether this change contributes to the listed condition.';
    if (c.includes('uncertain significance')) return 'The evidence in this ClinVar record is insufficient to say whether this change contributes to the condition.';
    if (c.includes('low penetrance')) return 'This ClinVar record reports low penetrance. Only some people with the relevant genetic change develop the condition.';
    if (c.includes('uncertain risk')) return 'The evidence is insufficient to establish whether this allele affects the chance of developing the condition.';
    if (c.includes('risk')) return 'This ClinVar record describes a change in the chance of developing the condition. It cannot predict the outcome for one person.';
    if (c === 'pathogenic') return 'This ClinVar record classifies the change as disease-causing for the listed condition. Its effect on a person depends in part on how the condition is inherited.';
    if (c === 'likely pathogenic') return 'This ClinVar record says the change is likely to cause the listed condition, depending on how the condition is inherited.';
    if (c === 'pathogenic/likely pathogenic') return 'ClinVar submitters classify the change as disease-causing or likely disease-causing for this condition.';
    if (c === 'benign') return 'This ClinVar record classifies the change as harmless with respect to the listed condition.';
    if (c === 'likely benign' || c === 'benign/likely benign') return 'This ClinVar record indicates that the change is unlikely to cause the listed condition.';
    return 'The linked ClinVar record explains the classification for the listed condition.';
  }

  const teachingVariants = {
    15333: {
      text:'This swaps glutamate for valine in beta-globin, producing hemoglobin S (HbS). One HbS copy paired with a usual HBB copy gives sickle cell trait. Two HbS copies cause HbSS, a form of sickle cell disease.',
      label:'Sickle cell trait and inheritance', source:'https://www.cdc.gov/sickle-cell/sickle-cell-trait/'
    },
    7105: {
      text:'This three-letter deletion removes one amino acid, phenylalanine, from the CFTR protein (Phe508del). The protein has trouble folding. Someone with one copy and a working second copy is a carrier. Cystic fibrosis generally requires disease-causing changes in both copies.',
      label:'How cystic fibrosis is inherited', source:'https://www.cff.org/intro-cf/cf-genetics-basics'
    },
    5067: {
      text:'This changes arginine to histidine in the part of FOXP2 that binds DNA (Arg553His). In the family where it was first studied, one changed copy was enough to make it hard to plan the mouth movements needed for speech.',
      label:'FOXP2 speech and language research', source:'https://pmc.ncbi.nlm.nih.gov/articles/PMC8286808/'
    },
    9589: {
      text:'This letter change affects a transfer RNA that mitochondria use to build proteins. A person can have a mix of A and G across their mitochondrial DNA copies. The proportion can differ between tissues and helps explain why the same change can have different effects.',
      label:'MELAS and mitochondrial inheritance', source:'https://www.ncbi.nlm.nih.gov/books/NBK1233/'
    }
  };

  function showClaim(parent, claim) {
    const item = node('div', null, 'gd-record');
    const classification = node('p');
    classification.append(node('strong', 'ClinVar · ' + claim.classification, 'gd-classification'), document.createTextNode(' · ' + claim.condition));
    const teaching = teachingVariants[claim.variationId];
    item.append(classification, node('p', teaching?.text || classMeaning(claim.classification)));
    if (teaching) item.append(link(teaching.label, teaching.source));
    const meta = node('div', null, 'gd-meta');
    const record = claim.rcv ? clinvar + encodeURIComponent(claim.rcv) + '/' : clinvar + 'variation/' + encodeURIComponent(claim.variationId) + '/';
    meta.append(link('ClinVar record', record));
    if (Number.isInteger(claim.stars)) {
      const review = claim.reviewStatus || ({2:'Multiple submitters, no conflicts',3:'Expert panel',4:'Practice guideline'})[claim.stars];
      const reviewLabel = (review ? review + ' · ' : '') + claim.stars + '/4 review stars';
      meta.append(document.createTextNode(' · '), link(reviewLabel, clinvar + 'docs/review_status/'));
    }
    if (claim.date) meta.append(document.createTextNode(' · Evaluated ' + claim.date));
    item.append(meta);
    parent.append(item);
  }

  function populationReading(base, fraction, chromosome, count, total) {
    const percent = new Intl.NumberFormat('en-US', {style:'percent', maximumFractionDigits:2}).format(fraction);
    if (Number.isInteger(count) && Number.isInteger(total)) return node('p', base + ' appeared in ' + number(count) + ' of ' + number(total) + ' DNA copies (' + percent + ') sampled by 1000 Genomes Phase 3.');
    const sample = chromosome === 'MT'
      ? base + ' was the consensus sequence in ' + percent + ' of 2,503 people in 1000 Genomes Phase 3. The study recorded one mitochondrial sequence per person.'
      : base + ' appeared in ' + percent + ' of the DNA copies sampled by 1000 Genomes Phase 3.';
    return node('p', sample);
  }

  function showReport(report, gene, site, selected, chromosome) {
    const name = siteName(site);
    report.replaceChildren(node('h4', gene[1] + ' · ' + name + ' · ' + shortAllele(selected) + ' allele'));
    if (selected === site.ref) {
      // The saved population examples contain exactly two observed panel alleles.
      // Check the evidence for that panel independently of other reported alleles.
      const panelAlleles = [...site.alleles.values()].filter(a => (a.map || a.population) && a.frequency != null);
      if (panelAlleles.length === 1) {
        const alt = panelAlleles[0];
        report.append(populationReading(selected, 1 - alt.frequency, chromosome, alt.sampleTotal - alt.sampleCount, alt.sampleTotal));
      }
      report.append(node('p', 'This matches the GRCh38 reference genome at this site. Other sites in the same gene can still vary.'));
      if (site.rsids.size) {
        const sources = node('div', null, 'gd-links');
        for (const rsid of site.rsids) sources.append(link('dbSNP · ' + rsid, 'https://www.ncbi.nlm.nih.gov/snp/' + encodeURIComponent(rsid)));
        report.append(sources);
      }
      return;
    }
    const allele = site.alleles.get(selected);
    if (allele.frequency != null) report.append(populationReading(selected, allele.frequency, chromosome, allele.sampleCount, allele.sampleTotal));
    if (allele.guide) {
      report.append(node('p', allele.guide.short), node('p', allele.guide.clinical));
      report.append(link('ClinVar record for G to A', allele.guideSource));
    }
    if (allele.detail) report.append(node('p', allele.detail));
    const clinicalNames = [...new Set(allele.claims.map(claim => claim.clinicalName).filter(Boolean))];
    if (clinicalNames.length) {
      report.append(node('p', 'ClinVar names this change ' + clinicalNames.join(' · '), 'gd-meta'));
      if (gene[4] === '-') report.append(node('p', gene[1] + ' is on the opposite strand, so transcript and genomic DNA changes can use complementary letters (A pairs with T, C with G).', 'gd-meta'));
    }
    for (const claim of allele.claims) showClaim(report, claim);
    if (!allele.claims.length && !allele.guide) report.append(node('p', 'No health classification is included here for this allele. Its location alone cannot establish an effect on ' + gene[1] + ' or on health.'));
    if (allele.inheritance) report.append(node('p', allele.inheritance));
    if (allele.map) report.append(link('See A in all 26 study groups', '#dna'));
    if (allele.rsid) {
      const source = node('div', null, 'gd-links');
      source.append(link('dbSNP · ' + allele.rsid, 'https://www.ncbi.nlm.nih.gov/snp/' + encodeURIComponent(allele.rsid)));
      if (allele.fromEnsembl) source.append(link('Ensembl population observations', 'https://www.ensembl.org/Homo_sapiens/Variation/Population?v=' + encodeURIComponent(allele.rsid)));
      report.append(source);
    }
  }

  function shortAllele(sequence) {
    return sequence.length > 15 ? sequence.slice(0, 7) + '…' + sequence.slice(-4) + ' (' + sequence.length + ' bases)' : sequence;
  }

  function drawSite(holder, gene, chromosome, site, preferredAllele) {
    holder.replaceChildren();
    const location = (chromosome === 'MT' ? 'mtDNA' : 'Chr ' + chromosome) + ' · position ' + number(site.pos);
    const inside = gene[2] <= site.pos && site.pos + site.ref.length - 1 <= gene[3];
    holder.append(node('p', location + ' · ' + (inside ? 'within the ' + gene[1] + ' gene span' : 'outside the annotated ' + gene[1] + ' gene span') + ' · GRCh38 forward strand', 'gd-meta'));
    const geneRows = window.atlasFindGene(gene[0])?.[0]?.genes || [];
    const overlaps = [...new Set(geneRows.filter(row => row[0] !== gene[0] && row[2] <= site.pos + site.ref.length - 1 && row[3] >= site.pos).map(row => row[1]))];
    if (overlaps.length) holder.append(node('p', 'This site also overlaps ' + overlaps.slice(0, 3).join(', ') + (overlaps.length > 3 ? ' and ' + (overlaps.length - 3) + ' more gene spans' : '') + '.', 'gd-meta'));
    if ([...site.alleles.values()].some(a => a.map)) {
      holder.append(node('p', 'Across the 26 study groups, researchers observed G and A. dbSNP also lists C and T.', 'gd-meta'));
    }
    const title = node('p', 'DNA sequences at this site', 'gd-choice-label');
    title.id = 'gd-choices-label';
    const choices = node('div', null, 'gd-choices');
    choices.id = 'gd-choices'; choices.setAttribute('role','group'); choices.setAttribute('aria-labelledby',title.id);
    const report = node('div', null, 'gd-report');
    report.id = 'gd-report'; report.setAttribute('aria-live','polite');
    const alternatives = Array.from(site.alleles.keys());
    const buttons = new Map();
    function choose(allele) {
      for (const [key, button] of buttons) button.setAttribute('aria-pressed', String(allele === key));
      showReport(report, gene, site, allele, chromosome);
    }
    for (const allele of [site.ref, ...alternatives]) {
      const btn = node('button', shortAllele(allele), 'gd-choice');
      btn.type = 'button'; btn.title = allele; btn.dataset.allele = allele;
      btn.append(node('small', allele === site.ref ? 'reference' : 'alternate'));
      btn.addEventListener('click', () => choose(allele));
      buttons.set(allele, btn); choices.append(btn);
    }
    holder.append(title, choices, report);
    const long = [site.ref, ...alternatives].filter(a => a.length > 15);
    if (long.length) holder.append(disclosure('Full DNA letters', ...long.map(sequence => node('p', sequence))));
    choose(site.alleles.has(preferredAllele) ? preferredAllele : alternatives[0]);
  }

  function variants(panel, gene, chromosome, db) {
    const sites = collectSites(gene, db);
    const intro = node('p');
    panel.append(node('h4', 'DNA variants for ' + gene[1]));
    const picker = node('div');
    const label = node('label');
    const select = node('select');
    select.id = 'gd-site-select'; label.htmlFor = select.id;
    const holder = node('div');
    picker.append(label, select, holder); panel.append(intro, picker);
    function populate(index, preferredAllele) {
      picker.hidden = !sites.length;
      select.replaceChildren();
      if (!sites.length) {
        intro.textContent = 'No example DNA sites are included here for ' + gene[1] + '. This gene can still have variants.';
        return;
      }
      intro.textContent = 'Each example shows one DNA site. The choices are the DNA sequences recorded at that spot. A single copy of ' + gene[1] + ' can carry variants at many sites.';
      label.textContent = 'Example DNA site' + (sites.length > 1 ? ' (' + sites.length + ' shown)' : '');
      for (const [idx, site] of sites.entries()) {
        const letters = [site.ref, ...site.alleles.keys()].map(shortAllele).join(' / ');
        const opt = node('option', siteName(site) + ' · ' + letters + ' · ' + siteSources(site)); opt.value = String(idx); select.append(opt);
      }
      select.value = String(index);
      drawSite(holder, gene, chromosome, sites[index], preferredAllele);
    }
    select.addEventListener('change', () => { const site = sites[Number(select.value)]; if (site) drawSite(holder, gene, chromosome, site); });
    populate(0, gene[0] === 'ENSG00000128683' ? gad1Guide.variant.allele : undefined);
    if (window.atlasMoreSiteControl) {
      const onSites = rows => {
        if (selectedGene !== gene || !panel.contains(picker)) return 0;
        const touched = new Map();
        for (const {pos, ref, alts, rsid} of rows) {
          let site = sites.find(s => s.pos === pos && s.ref === ref);
          if (!site) {
            site = {pos, ref, rsids:new Set(), alleles:new Map()};
            sites.push(site);
          }
          if (rsid) site.rsids.add(rsid);
          for (const alt of alts) {
            if (!site.alleles.has(alt)) {
              site.alleles.set(alt, {rsid, fromEnsembl:true, claims:[]});
              if (!touched.has(site)) touched.set(site, alt);
            }
          }
        }
        if (touched.size) {
          const [first, letter] = touched.entries().next().value;
          populate(sites.indexOf(first), letter);
        }
        return touched.size;
      };
      panel.append(window.atlasMoreSiteControl({gene, chromosome, onSites}));
    }
    const context = db.curated?.genes?.[gene[0]]?.variantContext;
    if (context) {
      panel.append(disclosure('What else matters for ' + gene[1] + '?',
        node('p', context.text), link(context.label, context.url)));
    }
    let evaluations = db.validity?.genes?.[gene[0]] || [];
    if (!evaluations.length && gene[0] === 'ENSG00000128683') {
      evaluations = [['Early infantile epileptic encephalopathy (term used in the 2021 review)', 'Autosomal recessive', 'Definitive', gad1Guide.sources.clingen.url, '2021-05-13']];
    }
    if (evaluations.length) {
      const records = disclosure('Gene-level evidence for ' + gene[1] + ' (' + evaluations.length + ')',
        node('p', 'ClinGen reviewed the relationship between ' + gene[1] + ' and each condition below. Applying that evidence to a specific DNA change requires a separate review.'));
      for (const [condition, inheritance, classification, url, date] of evaluations) {
        const row = node('p');
        row.append(link(condition, url), document.createTextNode(' · ' + [classification, inheritance, date].filter(Boolean).join(' · ')));
        records.append(row);
      }
      panel.append(records);
    }
    const sid = gene[0].replace(/_PAR_Y$/, '');
    const ncbiId = db.refseq?.genes?.[gene[0]]?.[0];
    const term = ncbiId ? ncbiId + '[Gene ID]' : '"' + gene[1] + '"[Gene Name]';
    const links = node('div', null, 'gd-links');
    links.append(link('Explore variants in Ensembl', ensemblGene + 'Variation_Gene/Table?g=' + encodeURIComponent(sid)), link('Search this gene in ClinVar', clinvar + '?term=' + encodeURIComponent(term)));
    panel.append(links, disclosure('How to read the evidence',
      node('p', '1000 Genomes records which DNA sequences its participants carried. These examples include sites in the gene, even in sections between its coding segments or spans shared with other genes.'),
      node('p', 'ClinVar records what submitters concluded about a specific DNA change and condition. The stars describe its review. Reference and alternate are labels for DNA sequences on the forward genomic strand. A gene on the opposite strand uses complementary letters.'),
      node('p', 'These are selected examples for learning. A personal result needs the lab report, inheritance pattern and clinical context.'),
      link('Read the atlas source guide', '#atlas-sources')));
  }

  const views = ['overview','alleles'];
  function setTab(name) {
    for (const view of views) {
      const tab = byId('gd-tab-' + view);
      const active = view === name;
      tab.setAttribute('aria-selected',String(active)); tab.tabIndex = active ? 0 : -1;
      byId('gd-' + view).hidden = !active;
    }
  }
  window.atlasSetGeneDetailTab = setTab;
  function chooseTab(view) {
    setTab(view);
    if (selectedGene) document.dispatchEvent(new CustomEvent('atlas-gene-tab-change', {detail:{gene:selectedGene[0], view}}));
  }
  for (const view of views) {
    const tab = byId('gd-tab-' + view);
    tab.addEventListener('click', () => chooseTab(view));
    tab.addEventListener('keydown', event => {
      if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
      event.preventDefault();
      const next = event.key === 'Home' ? views[0] : event.key === 'End' ? views[1] : views.find(key => key !== view);
      chooseTab(next); byId('gd-tab-' + next).focus();
    });
  }

  window.atlasRenderGeneDetails = async (gene, chromosome) => {
    if (selectedGene === gene) return;
    selectedGene = gene;
    const request = ++revision;
    if (!gene) return;
    setTab('overview');
    const summary = byId('gd-overview'), alleles = byId('gd-alleles');
    const root = byId('gd-details');
    root.setAttribute('aria-busy','true');
    summary.replaceChildren(node('p','Loading gene details…'));
    alleles.replaceChildren(node('p','Loading allele records…'));
    try {
      const db = await window.atlasGeneDetails(gene[0]);
      if (request !== revision) return;
      summary.replaceChildren(); alleles.replaceChildren();
      overview(summary, gene, db);
      variants(alleles, gene, chromosome, db);
    } catch (error) {
      if (request !== revision) return;
      console.error('Unable to read gene details', error);
      const id = encodeURIComponent(gene[0].replace(/_PAR_Y$/, ''));
      summary.replaceChildren(node('p', 'The additional gene records could not be read.'), link('Open gene overview in Ensembl', ensemblGene + 'Summary?g=' + id));
      alleles.replaceChildren(node('p', 'The allele records could not be read.'), link('Open variants in Ensembl', ensemblGene + 'Variation_Gene/Table?g=' + id));
      const retry = () => {
        const view = byId('gd-alleles').hidden ? 'overview' : 'alleles';
        selectedGene = null;
        window.atlasRenderGeneDetails(gene, chromosome);
        setTab(view);
      };
      for (const panel of [summary, alleles]) {
        const btn = node('button','Try again','gd-choice'); btn.type = 'button'; btn.addEventListener('click', retry); panel.append(btn);
      }
    } finally { if (request === revision) root.removeAttribute('aria-busy'); }
  };
})();
