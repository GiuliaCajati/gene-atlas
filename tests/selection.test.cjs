const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');
const root = path.join(__dirname, '..');

function loadBrowserScript(name, window = {}, document = {}) {
  vm.runInNewContext(fs.readFileSync(path.join(root, 'src', name), 'utf8'), {window, document, URLSearchParams});
  return window;
}
const catalog=JSON.parse(fs.readFileSync(path.join(root, 'records', 'human-genome.json'), 'utf8'));
const gene = 'ENSG00000128683';
const chromosomes = new Set(catalog.chromosomes.map(chr => chr.id));
const tissues = new Set(catalog.tissues.map(tissue => tissue.key));
const dataFiles = {
  'human-specific-data': 'human-specific.json',
  'ape-comparison-data': 'ape-comparison.json',
  'featured-proteins-data': 'featured-proteins.json'
};
const documentStub = {getElementById: id => ({textContent:fs.readFileSync(path.join(root, 'records', dataFiles[id]), 'utf8')})};
const browser = loadBrowserScript('species-filter.js', {}, documentStub);
const comparison = browser.atlasSpecies;
const engine = loadBrowserScript('tissue-rankings.js', browser).createTissueExplorer(catalog);
const chr2 = catalog.chromosomes.find(chr => chr.id === '2');
const gad1 = chr2.genes.find(row => row[0] === gene);
const geneIndex = new Map(catalog.chromosomes.flatMap(chr => chr.genes.map(row => [row[0], [chr, row]])));
const selection = loadBrowserScript('selection.js').createAtlasSelection(
  chromosomes, tissues, id => geneIndex.get(id), engine.isActive, comparison
);

test('opening or selecting any chromosome gives its overview without selecting a gene', () => {
  assert.equal(selection.fromHash('').chr, '2');
  assert.equal(selection.fromHash('').species, 'all');
  for (const id of chromosomes) {
    for (const suffix of ['', '/pancreas']) {
      const state = selection.fromHash('#chromosome/' + id + suffix);
      assert.equal(state.chr, id);
      assert.equal(state.gene, null);
      assert.equal(state.tissue, suffix ? 'pancreas' : null);
      assert.equal(state.species, 'all');
      assert.equal(selection.toHash(state), '#chromosome/' + id + suffix + '?species=all');
    }
  }
});

test('an alleles link opens the named gene only when it passes the active filters', () => {
  for (const route of [
    '#gene/' + gene + '?species=all',
    '#gene/' + gene + '/brain?species=all&focus=' + gene,
    '#gene/' + gene + '?species=protein-coding&group=brain-signals&topic=gaba&protein=' + gene
  ]) {
    const state = selection.fromHash(route + '&view=alleles');
    assert.equal(state.gene, gene);
    assert.equal(state.view, 'alleles');
    assert.equal(selection.toHash(state), route + '&view=alleles');
    assert.equal(selection.toHash({...state, view:'overview'}), route);
  }
  assert.equal(selection.fromHash('#gene/' + gene + '?view=alleles').view, 'alleles');
  for (const route of [
    '#gene/' + gene + '/lung?species=all',
    '#gene/' + gene + '?species=protein-coding&group=brain-signals&topic=serotonin',
    '#gene/' + gene + '?species=human-lineage',
    '#gene/unknown?species=all',
    '#chromosome/2?species=all'
  ]) {
    const state = selection.fromHash(route + '&view=alleles');
    assert.equal(state.gene, null);
    assert.equal(state.view, undefined);
    assert.ok(!selection.toHash(state).includes('view='));
  }
  assert.equal(selection.fromHash('#gene/ENSG00000139287').view, undefined);
});

test('tissue, explicit gene, and cleared selections stay distinct', () => {
  assert.equal(selection.fromHash('#genome').chr, null);
  assert.equal(selection.fromHash('#gene/' + gene).gene, gene);
  assert.equal(selection.fromHash('#gene/' + gene + '?species=all').gene, gene);
  for (const tissue of tissues) {
    const organ = selection.fromHash('#tissue/' + tissue);
    assert.equal(organ.chr, null);
    assert.equal(organ.gene, null);
    assert.equal(organ.tissue, tissue);
    const state = selection.fromHash('#gene/' + gene + '/' + tissue + '?species=all');
    assert.equal(state.chr, '2');
    const qualifies = ['brain', 'kidney', 'adrenal'].includes(tissue);
    assert.equal(state.gene, qualifies ? gene : null);
    assert.equal(selection.toHash(state), (qualifies ? '#gene/' + gene : '#chromosome/2') + '/' + tissue + '?species=all');
  }
});

test('active genes require a measured reading at or above the cutoff', () => {
  const fields = catalog.geneFields;
  const valueField = fields.indexOf('tissueValues');
  const knownField = fields.indexOf('knownMask');
  const tissue = catalog.tissues[0];
  for (const [value, known, expected] of [[1,tissue.bit,true], [0.9,tissue.bit,false],
    [0,tissue.bit,false], [null,tissue.bit,false], [12,0,false]]) {
    const row = [];
    row[valueField] = [value];
    row[knownField] = known;
    assert.equal(engine.isActive(row, tissue.key), expected);
  }
});

test('pancreas and cortex counts use only measured genes for chromosome and MT percentages', () => {
  for (const [key, expected] of [['pancreas',922],['brain',952]]) {
    const summary=engine.summary(key);
    const two=summary.chromosomes.find(chr=>chr.id==='2');
    const mt=summary.chromosomes.find(chr=>chr.id==='MT');
    assert.equal(two.measured,1281);
    assert.equal(two.active,expected);
    assert.equal(two.share,expected/1281);
    assert.equal(mt.measured,13);
    assert.equal(mt.total,37);
  }
});


test('organ filters use the measured chromosome and protein-coding intersections', () => {
  const organs = [
    ['stomach', 14449, 14167, 970, 918],
    ['small-intestine', 14468, 14175, 987, 936],
    ['adrenal', 13704, 13572, 918, 887],
    ['thyroid', 13786, 13642, 946, 906]
  ];
  for (const [key, active, codingActive, chromosomeActive, chromosomeCodingActive] of organs) {
    const measure = engine.measure(key);
    assert.equal(measure.unit, 'nTPM');
    assert.equal(measure.sourceGroup, 'hpa-consensus');
    for (const [scope, measured, hits, chrMeasured, chrHits] of [
      ['all', 20135, active, 1281, chromosomeActive],
      ['protein-coding', 19722, codingActive, 1229, chromosomeCodingActive]
    ]) {
      const summary = engine.summary(key, scope);
      assert.equal(summary.measured, measured);
      assert.equal(summary.active, hits);
      const chr = summary.chromosomes.find(item => item.id === '2');
      assert.equal(chr.measured, chrMeasured);
      assert.equal(chr.active, chrHits);
    }
  }
  const digestiveGenes = [
    ['ENSG00000184502', 'GAST', 9038, 0.1],
    ['ENSG00000090402', 'SI', 0.6, 422.2],
    ['ENSG00000132437', 'DDC', 17.2, 156.1]
  ];
  for (const [id, symbol, stomach, intestine] of digestiveGenes) {
    const row = geneIndex.get(id)[1];
    assert.equal(row[1], symbol);
    assert.equal(engine.measuredValue(row, 'stomach'), stomach);
    assert.equal(engine.measuredValue(row, 'small-intestine'), intestine);
  }
  const serotonin = '?species=protein-coding&group=brain-signals&topic=serotonin';
  const featured = comparison.proteinSelection(selection.fromHash('#genome' + serotonin));
  for (const [key, expected] of [['stomach', ['DDC']], ['small-intestine', ['DDC','SLC6A4']], ['vagus', []]]) {
    const summary = engine.summary(key, 'protein-coding', featured);
    assert.deepEqual(Array.from(summary.genes, row => row.symbol).sort(), expected);
    const onSeven = summary.chromosomes.find(chr => chr.id === '7');
    assert.equal(onSeven.active, Number(expected.includes('DDC')));
    const url = '#chromosome/7/' + key + serotonin;
    assert.equal(selection.toHash(selection.fromHash(url)), url);
  }
});

test('endocrine tissues keep gene, chromosome and featured-protein measurements connected', () => {
  const fixtures = [
    ['ENSG00000160882', 'CYP11B1', '8', 3344.5, 0.2],
    ['ENSG00000042832', 'TG', '8', 3.1, 8743.8],
    ['ENSG00000115705', 'TPO', '2', 0.3, 1387.6],
    [gene, 'GAD1', '2', 3.3, 0.1],
    ['ENSG00000180176', 'TH', '11', 185.6, 0]
  ];
  for (const [id, symbol, chromosome, adrenal, thyroid] of fixtures) {
    const [chr, row] = geneIndex.get(id);
    assert.equal(chr.id, chromosome);
    assert.equal(row[1], symbol);
    for (const [organ, value] of [['adrenal', adrenal], ['thyroid', thyroid]]) {
      assert.equal(engine.measuredValue(row, organ), value);
      const link = selection.fromHash('#gene/' + id + '/' + organ + '?species=protein-coding&group=all-coding');
      assert.equal(link.chr, chromosome);
      assert.equal(link.gene, value >= 1 ? id : null);
    }
  }
  const topic = '?species=protein-coding&group=brain-signals&topic=dopamine';
  const featured = comparison.proteinSelection(selection.fromHash('#genome' + topic));
  for (const [organ, expected] of [['adrenal', ['DDC', 'TH']], ['thyroid', []]]) {
    const result = engine.summary(organ, 'protein-coding', featured);
    assert.deepEqual(Array.from(result.genes, g => g.symbol).sort(), expected);
    for (const [chromosome, symbol] of [['7', 'DDC'], ['11', 'TH'], ['5', 'SLC6A3']]) {
      const chr = result.chromosomes.find(item => item.id === chromosome);
      assert.equal(chr.measured, 1);
      assert.equal(chr.active, Number(expected.includes(symbol)));
      const url = '#chromosome/' + chromosome + '/' + organ + topic;
      assert.equal(selection.toHash(selection.fromHash(url)), url);
    }
  }
});

test('cervical vagus RNA preserves the five-control median, missing readings and cutoff precision', () => {
  const key = 'vagus';
  const measure = engine.measure(key);
  assert.equal(measure.unit, 'TPM');
  assert.equal(measure.sampleCount, 5);
  const fixtures = [
    ['ENSG00000158887', 'MPZ', 595.5, true],
    ['ENSG00000128683', 'GAD1', 0, false],
    ['ENSG00000185621', 'LMLN', 0.9997, false],
    ['ENSG00000198924', 'DCLRE1A', 1.002, true],
    ['ENSG00000227232', 'WASH7P', 74.92, true],
    ['ENSG00000288636', 'ENSG00000288636', null, false]
  ];
  for (const [id, symbol, median, passes] of fixtures) {
    const [, row] = geneIndex.get(id);
    assert.equal(row[1], symbol);
    assert.equal(engine.measuredValue(row, key), median);
    assert.equal(engine.isActive(row, key), passes);
    assert.equal(selection.fromHash('#gene/' + id + '/vagus').gene, passes ? id : null);
  }
  assert.equal(engine.measuredValue(geneIndex.get('ENSG00000227232')[1], 'stomach'), null);
  assert.equal(engine.readingLevel(0, key), 'zero');
  assert.equal(engine.readingLevel(null, key), 'missing');
  assert.match(engine.readingLabel(0.9997, key), /^<1 TPM .*below cutoff$/);
  assert.match(engine.readingLabel(1.002, key), /^1.0 TPM .*meets cutoff$/);
  const all = engine.summary(key);
  assert.equal(all.measured, 27485);
  assert.equal(all.active, 12322);
  const coding = engine.summary(key, 'protein-coding');
  assert.equal(coding.measured, 19197);
  assert.equal(coding.active, 11440);
});

test('distinctive RNA compares only tissues measured on a common scale', () => {
  const stomach = engine.summary('stomach');
  assert.equal(stomach.comparableTissues, 9);
  const ly6d = stomach.genes.find(gene => gene.symbol === 'LY6D');
  assert.equal(ly6d.value, 11.6);
  assert.equal(ly6d.otherMax, 53.9);
  assert.equal(ly6d.distinctive, false);  // Adrenal expression exceeds stomach expression.
  const thyroid = engine.summary('thyroid');
  const wdr86 = thyroid.distinctiveGenes.find(gene => gene.id === 'ENSG00000187260');
  assert.equal(wdr86.value, 27.6);
  assert.equal(wdr86.otherMax, 5.6);
  assert.equal(wdr86.ratio, 27.6 / 5.6);
  // The higher nerve value is on a separate scale and cannot disqualify the thyroid result.
  assert.equal(engine.measuredValue(geneIndex.get(wdr86.id)[1], 'vagus'), 29.44);
  const nerve = engine.summary('vagus');
  assert.equal(nerve.comparableTissues, 0);
  assert.equal(nerve.comparable, 0);
  assert.equal(nerve.distinctiveGenes.length, 0);
});

const lineageScope = 'human-lineage';
const lineageGenes = {...comparison.catalog.genes, ...comparison.catalog.sharedChanges};

test('lineage changes include both disjoint evidence groups, with a stable source for every reference locus', () => {
  const {genes, sharedChanges} = comparison.catalog;
  assert.equal(Object.keys(lineageGenes).length, Object.keys(genes).length + Object.keys(sharedChanges).length);
  const selected = [...geneIndex.values()].map(([,row]) => row).filter(row => comparison.matches(row, lineageScope));
  assert.deepEqual(selected.map(row => row[0]).sort(), Object.keys(lineageGenes).sort());
  assert.equal(comparison.matches(gad1, lineageScope), false);
  assert.equal(genes.ENSG00000228231.symbol, 'TINAG-AS1');
  assert.equal(Object.values(genes).filter(record => record.family === 'miR-941').length, 5);
  for (const id of ['ENSG00000237339', 'ENSG00000256288']) {
    assert.equal(Object.hasOwn(lineageGenes, id), false);
  }
  for (const row of selected) {
    const id = row[0];
    const record = lineageGenes[id];
    const evidence = comparison.evidence(row);
    assert.equal(record, comparison.entryFor(row, lineageScope));
    assert.equal(evidence.candidate, genes[id] || null);
    assert.equal(evidence.sharedChange, sharedChanges[id] || null);
    assert.equal(record.symbol, row[1]);
    assert.ok((record.summary || (record.change && record.effect)) && record.source);
    for (const study of [record, ...(record.additionalSources || [])]) {
      assert.match(study.url, /^https:\/\//);
      assert.ok(study.source);
    }
  }
});

test('both former curated links open the combined view and preserve eligible context', () => {
  const paths = ['#genome','#tissue/brain','#chromosome/1','#chromosome/1/brain',
    '#gene/ENSG00000285077','#gene/ENSG00000128573/brain'];
  for (const query of [lineageScope, 'human-specific', 'shared-changed']) {
    for (const path of paths) {
      const state = selection.fromHash(path + '?species=' + query);
      assert.equal(state.species, lineageScope);
      assert.equal(selection.toHash(state), path + '?species=' + lineageScope);
    }
    const restricted = selection.fromHash('#gene/' + gene + '/brain?species=' + query);
    assert.equal(selection.toHash(restricted), '#chromosome/2/brain?species=' + lineageScope);
  }
  for (const old of ['chimp', 'bonobo', 'both', 'unknown']) {
    assert.equal(selection.fromHash('#genome?species=' + old).species, 'all');
  }
});

test('combined tissue rankings count every qualifying locus once across the two groups', () => {
  for (const tissue of tissues) {
    const observed = engine.summary(tissue, lineageScope);
    const expected = engine.summary(tissue).genes.filter(gene => Object.hasOwn(lineageGenes, gene.id));
    assert.equal(observed.total, Object.keys(lineageGenes).length);
    assert.deepEqual(Array.from(observed.genes, gene => gene.id), Array.from(expected, gene => gene.id));
  }
});

test('the human-specific copy and its shared parent open in the appropriate modes', () => {
  const copy = 'ENSG00000285077';  // ARHGAP11B
  const parent = 'ENSG00000198826';  // ARHGAP11A
  assert.equal(comparison.evidence(geneIndex.get(copy)[1]).candidate.symbol, 'ARHGAP11B');
  assert.equal(comparison.matches(geneIndex.get(parent)[1], 'human-specific'), false);
  assert.equal(selection.fromHash('#gene/' + copy + '?species=human-specific').gene, copy);
  assert.equal(selection.fromHash('#gene/' + parent + '?species=human-specific').gene, null);
  for (const id of [copy, parent]) {
    assert.equal(selection.fromHash('#gene/' + id).gene, id);
  }
});

test('human-specific tissue links require evidence for that gene and RNA in that tissue', () => {
  const srgap2c = 'ENSG00000171943';
  const active = selection.fromHash('#gene/' + srgap2c + '/brain?species=human-specific');
  assert.equal(active.chr, '1');
  assert.equal(active.gene, srgap2c);
  // Adult reference cortex for ARHGAP11B is below threshold, despite developmental expression.
  const belowCutoff = selection.fromHash('#gene/ENSG00000285077/brain?species=human-specific');
  assert.equal(belowCutoff.chr, '15');
  assert.equal(belowCutoff.gene, null);
});

test('the GAD1 guide retains the population records used by its frequency map', () => {
  const record = JSON.parse(fs.readFileSync(path.join(root, 'records', 'GAD1.json'), 'utf8'));
  const variant = record.variant;
  assert.equal(variant.id, 'rs3749034');
  assert.equal(variant.mapSamples.length, 26);
  assert.equal(new Set(variant.mapSamples.map(group => group.code)).size, 26);
  assert.equal(variant.mapSamples.reduce((sum, group) => sum + group.ac, 0), variant.ac);
  assert.equal(variant.mapSamples.reduce((sum, group) => sum + group.an, 0), variant.an);
});

test('every featured tissue deep link respects the reference RNA measurements', () => {
  for (const id of Object.keys(lineageGenes)) {
    const [chromosome, row] = geneIndex.get(id);
    for (const tissue of tissues) {
      const state = selection.fromHash('#gene/' + id + '/' + tissue + '?species=' + lineageScope);
      assert.equal(state.chr, chromosome.id);
      assert.equal(state.gene, engine.isActive(row, tissue) ? id : null);
    }
  }
});

test('evolutionary examples resolve to the studied copies even when other reference loci have similar names', () => {
  const modes = [
    ['ENSG00000205571', 'SMN2', 'human-specific'],
    ['ENSG00000276975', 'HYDIN2', 'human-specific'],
    ['ENSG00000168405', 'CMAHP', 'shared-changed']
  ];
  for (const [id, symbol, mode] of modes) {
    const [, row] = geneIndex.get(id);
    assert.equal(row[1], symbol);
    assert.equal(selection.fromHash('#gene/' + id + '?species=' + mode).gene, id);
  }
  const otherCmahp = geneIndex.get('ENSG00000293489')[1];
  assert.equal(otherCmahp[1], 'CMAHP');
  assert.equal(comparison.matches(otherCmahp, 'shared-changed'), false);
  const records = Object.values(comparison.catalog.genes);
  const fam72 = records.filter(record => ['FAM72B','FAM72C','FAM72D'].includes(record.symbol));
  assert.equal(fam72.length, 3);
  assert.ok(fam72[0].family && fam72.every(record => record.family === fam72[0].family));
});

test('heart RNA for ARHGAP11B stays distinct from the lineage chromosome 15 heart count', () => {
  const geneId = 'ENSG00000285077';
  const [, row] = geneIndex.get(geneId);
  const heart = engine.measuredValue(row, 'heart');
  assert.equal(heart, 0.1);
  assert.equal(engine.readingLevel(heart), 'trace');
  assert.equal(engine.readingLabel(heart), '0.1 nTPM · below cutoff');
  assert.equal(engine.readingLevel(engine.measuredValue(row,'brain')), 'zero');
  assert.equal(engine.readingLevel(null), 'missing');
  assert.equal(engine.readingLevel(1), 'detected');
  assert.equal(engine.readingLevel(10), 'higher');
  const lineage = engine.summary('heart', 'human-lineage');
  const chr15 = lineage.chromosomes.find(c => c.id === '15');
  assert.equal(chr15.measured, 2);
  assert.equal(chr15.active, 1);
  assert.deepEqual(Array.from(lineage.genes.filter(g => g.chr === '15'),g => g.symbol), ['CHRFAM7A']);
  assert.equal(selection.fromHash('#gene/'+geneId+'/heart?species=human-lineage').gene, null);
});


test('the unrestricted coding view includes all coding loci, and each featured protein opens its own gene', () => {
  const featured = JSON.parse(documentStub.getElementById('featured-proteins-data').textContent);
  const proteins = featured.groups.flatMap(group => group.proteins);
  assert.equal(new Set(featured.groups.map(group => group.id)).size, featured.groups.length);
  assert.equal(new Set(proteins.map(protein => protein.id)).size, proteins.length);
  assert.equal(new Set(proteins.map(protein => protein.accession)).size, proteins.length);
  const products = JSON.parse(fs.readFileSync(path.join(root, 'records', 'gene-products.json'), 'utf8'));
  const accessionIndex = products.fields.indexOf('accession');
  const scope = 'protein-coding';
  const allUrl = '#genome?species=protein-coding&group=all-coding';
  const allCoding = selection.fromHash(allUrl);
  assert.equal(selection.toHash(allCoding), allUrl);
  assert.equal(comparison.proteinSelection(allCoding), null);
  const selected = [...geneIndex.values()].filter(([, row]) => comparison.matches(row, scope));
  assert.equal(selected.length, 20092);
  assert.ok(selected.every(([, row]) => row[5] === 'protein_coding'));
  for (const group of featured.groups) {
    assert.ok(group.id && group.title && group.topics.length);
    assert.ok(group.proteins.length > 0);
    const groupUrl = '#genome?species=protein-coding&group=' + group.id;
    assert.equal(selection.toHash(selection.fromHash(groupUrl)), groupUrl);
    for (const protein of group.proteins) {
      const [chr, row] = geneIndex.get(protein.id);
      assert.equal(row[1], protein.symbol);
      assert.match(protein.url, /^https:\/\//);
      assert.ok(protein.name && protein.role && protein.accession);
      assert.ok(products.genes[protein.id].some(item => item[accessionIndex] === protein.accession),
        protein.symbol + ' must link to its own reviewed protein');
      assert.ok(comparison.matches(row, scope));
      const detailUrl = '#gene/' + protein.id + '?species=protein-coding&group=' + group.id;
      const state = selection.fromHash(detailUrl);
      assert.equal(state.gene, protein.id);
      assert.equal(state.chr, chr.id);
      assert.equal(state.protein, protein.id);
      assert.deepEqual([...comparison.proteinSelection(state).ids], [protein.id]);
      assert.deepEqual(selection.fromHash(selection.toHash(state)), state);
    }
  }
});

test('bookmarks with just the original energy or movement group still open their original topic', () => {
  for (const [group, topic] of [['energy', 'digest-food'], ['movement', 'move-muscle']]) {
    const hash = '#genome?species=protein-coding&group=' + group;
    const selected = selection.fromHash(hash);
    assert.equal(selection.toHash(selected), hash);
    assert.equal(comparison.proteinSelection(selected).topic.id, topic);
  }
});

test('a meal gene keeps all four choices available while the maps use only that gene and tissue', () => {
  // GRCh38 / GENCODE v47 and the HPA v25 pancreas and small-intestine consensus.
  const meal = [
    ['AMY2A', 'ENSG00000243480', '1', 145041.3, 10.3],
    ['LCT', 'ENSG00000115850', '2', 0, 128.5],
    ['PNLIP', 'ENSG00000175535', '10', 419355.6, 32],
    ['SI', 'ENSG00000090402', '3', 0, 422.2]
  ];
  const query = '?species=protein-coding&group=energy&topic=digest-food';
  const process = comparison.proteinSelection(selection.fromHash('#genome' + query));
  const symbols = meal.map(([symbol]) => symbol);
  assert.deepEqual(Array.from(process.topic.cards, card => card.symbol).sort(), symbols);
  for (const [symbol, id, chr, pancreas, intestine] of meal) {
    const [chromosome, row] = geneIndex.get(id);
    assert.equal(row[1], symbol);
    assert.equal(chromosome.id, chr);
    for (const [tissue, value] of [['pancreas', pancreas], ['small-intestine', intestine]]) {
      assert.equal(engine.measuredValue(row, tissue), value);
      const route = '#gene/' + id + '/' + tissue + query + '&protein=' + id;
      const state = selection.fromHash(route);
      assert.equal(state.chr, chr);
      assert.equal(state.protein, id);
      assert.equal(state.gene, value >= 1 ? id : null);
      assert.deepEqual(selection.fromHash(selection.toHash(state)), state);
      const focused = comparison.proteinSelection(state);
      assert.deepEqual([...focused.ids], [id]);
      assert.deepEqual(Array.from(focused.topic.cards, card => card.symbol).sort(), symbols);
      const result = engine.summary(tissue, state.species, focused);
      assert.deepEqual(Array.from(result.genes, gene => gene.symbol), value >= 1 ? [symbol] : []);
    }
  }
  for (const [tissue, expected] of [['pancreas', ['AMY2A', 'PNLIP']], ['small-intestine', symbols]]) {
    const restored = comparison.proteinSelection(selection.fromHash('#tissue/' + tissue + query));
    const result = engine.summary(tissue, 'protein-coding', restored);
    assert.deepEqual(Array.from(result.genes, gene => gene.symbol).sort(), expected);
  }
});

test('energy, memory, exercise, sleep and stress selections use the recorded DNA location and tissue RNA', () => {
  const check = (group, symbol, chrom, tissue, value) => {
    const entry = comparison.featuredGroups.get(group).proteins.find(protein => protein.symbol === symbol);
    assert.ok(entry, symbol + ' in ' + group);
    const scope = selection.fromHash('#genome?species=protein-coding&group=' + group + '&topic=all&protein=' + entry.id);
    const selected = comparison.proteinSelection(scope);
    assert.deepEqual([...selected.ids], [entry.id]);
    const [location, row] = geneIndex.get(entry.id);
    assert.equal(location.id, chrom);
    assert.equal(engine.measuredValue(row, tissue), value);
    const result = engine.summary(tissue, 'protein-coding', selected);
    assert.equal(result.measured, 1);
    assert.equal(result.active, Number(value >= 1));
    assert.equal(result.chromosomes.find(chr => chr.id === chrom).active, result.active);
  };
  // Members of the same mitochondrial enzyme complex can be encoded on different chromosomes.
  check('energy', 'MT-ATP6', 'MT', 'heart', 240225.6);
  check('energy', 'ATP5F1B', '12', 'heart', 2013.2);
  check('movement', 'CKM', '19', 'heart', 4663.7);
  check('movement', 'PPARGC1A', '4', 'heart', 34.3);
  check('memory', 'BDNF', '11', 'brain', 4.9);
  // The brain tissue in this atlas is cerebral cortex; this is a measured, below-cutoff orexin reading.
  check('sleep', 'HCRT', '17', 'brain', 0.2);
  check('sleep', 'CRY1', '12', 'brain', 7.4);
  check('stress', 'PNMT', '17', 'adrenal', 149.2);
  check('stress', 'CYP11B1', '8', 'adrenal', 3344.5);
});

test('featured task links preserve the chosen role, including a protein shared between signals', () => {
  const normalizedHash = hash => selection.toHash(selection.fromHash(hash));
  const {protein, group} = [...comparison.featuredByGene.values()].find(entry => entry.protein.symbol === 'DDC');
  const base = '?species=protein-coding&group=' + group.id;
  const genePath = '#gene/' + protein.id;
  for (const chosen of ['serotonin', 'dopamine']) {
    const task = group.topics.find(item => item.id === chosen);
    assert.ok(task.cards.some(card => card.symbol === 'DDC'));
    for (const path of ['#genome', '#tissue/brain', '#chromosome/7/brain', genePath]) {
      const hash = path + base + '&topic=' + chosen;
      assert.equal(normalizedHash(hash), path === genePath ? hash + '&protein=' + protein.id : hash);
    }
  }
  assert.equal(normalizedHash(genePath + base + '&topic=all'), genePath + base + '&topic=all&protein=' + protein.id);
  assert.equal(normalizedHash(genePath + base + '&topic=unknown-task'), normalizedHash(genePath + base));
  assert.equal(normalizedHash('#genome?species=all&group=' + group.id + '&topic=serotonin'), '#genome?species=all');
  assert.equal(normalizedHash('#genome?species=protein-coding&topic=serotonin'), '#genome?species=protein-coding');
});

test('every featured protein belongs to a task in its group and every card describes its role', () => {
  for (const group of comparison.featuredGroups.values()) {
    assert.ok(group.summary && group.shown && group.scope, group.id);
    const taskIds = group.topics.map(topic => topic.id);
    assert.equal(new Set(taskIds).size, taskIds.length);
    assert.ok(!taskIds.includes('all'));
    const symbols = new Set(group.proteins.map(protein => protein.symbol));
    const covered = new Set();
    for (const topic of group.topics) {
      assert.ok(topic.id && topic.label && topic.summary && topic.shown && topic.scope, topic.id);
      assert.ok(topic.cards.length);
      const perTask = new Set();
      for (const card of topic.cards) {
        assert.ok(symbols.has(card.symbol), card.symbol + ' in ' + topic.id);
        assert.ok(card.job && card.role);
        assert.ok(!perTask.has(card.symbol));
        perTask.add(card.symbol);
        covered.add(card.symbol);
      }
    }
    assert.deepEqual(covered, symbols);
  }
});

test('old amino-acid links retain eligible genes and normalize to the coding view', () => {
  const legacy = '#gene/ENSG00000171759/liver?species=protein-coding&aa=Y&relation=synthesis';
  assert.equal(selection.toHash(selection.fromHash(legacy)), '#gene/ENSG00000171759/liver?species=protein-coding&group=all-coding');
  const gene = selection.fromHash('#gene/ENSG00000128683?species=protein-coding&aa=O');
  assert.equal(gene.gene, 'ENSG00000128683');
  const noncoding = chr2.genes.find(row => row[5] === 'lncRNA');
  const target = '#gene/' + noncoding[0];
  assert.equal(selection.fromHash(target + '?species=protein-coding').gene, null);
  assert.equal(selection.fromHash(target + '?species=all').gene, noncoding[0]);
});

test('map scope exactly follows the cards for every topic and the all-proteins option for every group', () => {
  for (const group of comparison.featuredGroups.values()) {
    const base = '#genome?species=protein-coding&group=' + group.id;
    const all = comparison.proteinSelection(selection.fromHash(base + '&topic=all'));
    assert.deepEqual([...all.ids], Array.from(group.proteins, protein => protein.id));
    assert.equal(all.label, group.title);
    for (const topic of group.topics) {
      const state = selection.fromHash(base + '&topic=' + topic.id);
      const scoped = comparison.proteinSelection(state);
      const ids = Array.from(topic.cards, card => group.proteins.find(protein => protein.symbol === card.symbol).id);
      assert.deepEqual([...scoped.ids], ids);
      assert.equal(scoped.label, topic.label);
      for (const id of ids) {
        const target = selection.toHash({...state, protein:id, chr:geneIndex.get(id)[0].id, tissue:'brain'});
        const reopened = selection.fromHash(target);
        assert.equal(reopened.protein, id);
        assert.equal(reopened.gene, null);
        assert.deepEqual([...comparison.proteinSelection(reopened).ids], [id]);
        assert.equal(selection.toHash(reopened), target);
      }
    }
  }
});

test('default coding scope, explicit unrestricted scope and contradictory gene links stay distinct', () => {
  const coding = '#genome?species=protein-coding';
  const dopamine = comparison.proteinSelection(selection.fromHash(coding));
  const locations = [...dopamine.ids].map(id => geneIndex.get(id)).map(([chr, row]) => row[1] + ':' + chr.id);
  assert.deepEqual(locations.sort(), ['DDC:7', 'SLC6A3:5', 'TH:11']);
  const base = '?species=protein-coding&group=brain-signals&topic=dopamine';
  const unrelated = selection.fromHash('#gene/' + gene + base);
  assert.equal(unrelated.gene, null);
  assert.equal(comparison.proteinSelection(unrelated).ids.has(gene), false);
  assert.equal(selection.fromHash('#gene/' + gene + '?species=protein-coding&group=all-coding').gene, gene);
  for (const target of [base + '&protein=' + gene, base + '&protein=unknown']) {
    assert.equal(selection.toHash(selection.fromHash('#genome' + target)), '#genome' + base);
  }
});

test('choosing a tissue from a gene preserves its own RNA profile, including a missing or below-cutoff reading', () => {
  browser.atlasFindGene = id => geneIndex.get(id);
  const unmeasured = [...geneIndex.values()].find(([, row]) => engine.measuredValue(row, 'brain') === null)[1][0];
  const pinned = selection.fromHash(comparison.withFilter('#gene/' + gene, 'all', null, null, null, gene));
  assert.equal(pinned.focus, gene);
  assert.deepEqual([...comparison.geneSelection(pinned).ids], [gene]);
  const examples = [
    [gene, 'all', null], [gene, 'protein-coding', 'all-coding'],
    ['ENSG00000285077', 'human-lineage', null], [unmeasured, 'all', null]
  ];
  for (const [id, species, group] of examples) {
    const [chr, row] = geneIndex.get(id);
    for (const tissue of tissues) {
      const url = comparison.withFilter('#gene/' + id + '/' + tissue, species, group, null, null, id);
      const state = selection.fromHash(url);
      assert.equal(state.focus, id);
      assert.equal(state.gene, engine.isActive(row, tissue) ? id : null);
      assert.equal(state.chr, chr.id);
      assert.deepEqual([...comparison.geneSelection(state).ids], [id]);
      assert.equal(comparison.geneSelection(state).label, row[1]);
      assert.deepEqual(selection.fromHash(selection.toHash(state)), state);
      const clearGene = selection.fromHash(comparison.withFilter('#chromosome/' + chr.id + '/' + tissue, species, group));
      assert.equal(clearGene.focus, undefined);
      assert.equal(comparison.geneSelection(clearGene), null);
    }
  }
});

test('an ordinary gene focus cannot cross chromosomes, gene IDs, or the selected gene scope', () => {
  const routes = [
    '#chromosome/7/brain?species=all',
    '#chromosome/2/brain?species=human-lineage',
    '#gene/ENSG00000180176/brain?species=all',
    '#tissue/brain?species=all',
    '#chromosome/2/brain?species=protein-coding&group=brain-signals&topic=dopamine'
  ];
  for (const route of routes) {
    const state = selection.fromHash(route + '&focus=' + gene);
    assert.equal(state.focus, undefined, route);
    assert.ok(!selection.toHash(state).includes('focus='), route);
  }
});

test('featured gene bookmarks distinguish an explicit results chromosome from the gene’s map location', () => {
  browser.atlasFindGene = id => geneIndex.get(id);
  const topic = '?species=protein-coding&group=blood-sugar&topic=insulin-release';
  const abcc8 = 'ENSG00000006071';
  const detail = '#gene/' + abcc8 + topic + '&protein=' + abcc8;
  const unfiltered = selection.fromHash(detail);
  assert.equal(unfiltered.chr, '11');
  assert.equal(unfiltered.listChr, undefined);
  for (const panel of ['', '&view=alleles']) {
    const narrowed = selection.fromHash(detail + '&listChr=11' + panel);
    assert.equal(narrowed.gene, abcc8);
    assert.equal(narrowed.chr, '11');
    assert.equal(narrowed.listChr, '11');
    assert.deepEqual(selection.fromHash(selection.toHash(narrowed)), narrowed);
  }

  for (const route of [
    detail + '&listChr=7',
    detail + '&listChr=unknown',
    '#gene/' + abcc8 + '?species=all&listChr=11',
    '#gene/' + abcc8 + '?species=protein-coding&group=all-coding&listChr=11',
    '#genome' + topic + '&listChr=11'
  ]) {
    const state = selection.fromHash(route);
    assert.equal(state.listChr, undefined, route);
    assert.ok(!selection.toHash(state).includes('listChr='), route);
  }
});
