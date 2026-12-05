const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const root = path.join(__dirname, '..');
const read = file => JSON.parse(fs.readFileSync(path.join(root, 'records', file), 'utf8'));

const catalog = read('human-genome.json');
const rows = new Map(catalog.chromosomes.flatMap(chr => chr.genes.map(row => [row[0], {chr:chr.id, row}])));
const products = read('gene-products.json');
const curated = read('curated-overviews.json');
const population = read('population-alleles.json');
const clinical = read('clinvar-alleles.json');
const validity = read('gene-disease-validity.json');
const refseq = read('refseq-overviews.json');

test('each evidence record belongs to a reference gene ID; names alone can be ambiguous', () => {
  for (const group of [products, curated, population, clinical, validity, refseq]) {
    const ids = Object.keys(group.genes);
    assert.ok(ids.length > 0);
    for (const id of ids) assert.ok(rows.has(id), id+' is missing from this edition of GENCODE');
  }
});

test('reviewed protein references agree with benchmark accessions and full chain lengths', () => {
  for (const [id, accession, length] of [
    ['ENSG00000128683', 'Q99259', 594],  // GAD1
    ['ENSG00000244734', 'P68871', 147],  // HBB
    ['ENSG00000001626', 'P13569', 1480], // CFTR
    ['ENSG00000254647', 'P01308', 110],  // INS precursor
  ]) {
    const entry = products.genes[id].find(record => record[0] === accession);
    assert.ok(entry, id+' '+accession);
    assert.equal(entry[2], length);
    assert.ok(entry[1].trim());
  }
  for (const id of ['ENSG00000229807', 'ENSG00000211459', 'ENSG00000209082']) {
    assert.equal(products.genes[id], undefined, rows.get(id).row[1]+' is a noncoding RNA');
  }
});

test('curated descriptions for GAD1, FOXP2 and XIST include their product and evidence link', () => {
  for (const id of ['ENSG00000128683','ENSG00000128573','ENSG00000229807']) {
    const item = curated.genes[id];
    for (const field of ['overview','product']) assert.ok(item[field].trim(), id+' '+field);
    assert.match(item.source, /^https:\/\//);
  }
});

test('every population example is a biallelic SNV inside the selected gene on GRCh38', () => {
  assert.deepEqual(population.fields, ['rsid','position','ref','alt','altFrequency']);
  for (const [id, sites] of Object.entries(population.genes)) {
    const {chr, row} = rows.get(id);
    const minimum = chr === 'MT' ? 2 / 2503 - 0.0000005 : 0.01;
    const seen = new Set();
    for (const [rs, position, ref, alt, frequency] of sites) {
      assert.match(rs, /^rs[1-9][0-9]*$/);
      assert.ok(Number.isInteger(position) && row[2] <= position && position <= row[3], id+' '+rs);
      assert.match(ref, /^[ACGT]$/);
      assert.match(alt, /^[ACGT]$/);
      assert.notEqual(ref, alt);
      assert.ok(Number.isFinite(frequency) && frequency>=minimum && frequency<=1-minimum, rs+' '+frequency);
      assert.ok(!seen.has(rs), id+' duplicate '+rs);
      seen.add(rs);
    }
  }
});

test('clinical examples identify a variant, an alternate allele and a condition-specific record', () => {
  for (const [id, sites] of Object.entries(clinical.genes)) {
    const {row} = rows.get(id);
    for (const [variationID, rs, position, ref, alt, condition, classification, stars, rcv] of sites) {
      assert.ok(Number(variationID)>0);
      assert.ok(rs===null || Number(rs)>0);
      assert.ok(Number.isInteger(position) && position>=row[2] && position+ref.length-1<=row[3], id+' '+rcv);
      assert.match(ref, /^[ACGT]+$/);
      assert.match(alt, /^[ACGT]+$/);
      assert.notEqual(ref, alt);
      assert.match(rcv, /^RCV[0-9]{9}(?:\.[0-9]+)?$/);
      assert.ok(condition.trim() && classification.trim());
      assert.ok(Number.isInteger(stars) && stars>=0 && stars<=4, rcv+' '+stars);
    }
  }
});

test('known reverse-strand and disease alleles keep genomic letters and their reported condition', () => {
  const sickle = clinical.genes.ENSG00000244734.find(entry => entry[1]===334 && /^RCV000016574\b/.test(entry[8]));
  assert.ok(sickle,'HBB sickle hemoglobin, Hb SS disease RCV');
  assert.deepEqual(sickle.slice(2,5), [5227002,'T','A']);
  assert.match(sickle[5], /Hb SS|sickle/i);
  assert.match(sickle[6], /^pathogenic$/i);
  const gad = clinical.genes.ENSG00000128683.find(entry => /^RCV006436612\b/.test(entry[8]));
  assert.ok(gad,'GAD1 early-stop allele');
  assert.match(gad[5], /encephalopathy/i);
  assert.match(gad[6], /^pathogenic$/i);
  assert.notEqual(gad[1], 3749034);
});

test('separate variant-condition and gene-condition records preserve different inheritance patterns', () => {
  const records = validity.genes.ENSG00000244734;
  assert.ok(records.some(([disease, inheritance])=>/thalassemia/i.test(disease) && inheritance==='Autosomal recessive'));
  assert.ok(records.some(([disease, inheritance])=>/thalassemia/i.test(disease) && inheritance==='Autosomal dominant'));
  const mt = clinical.genes.ENSG00000209082.find(site=>site[8]==='RCV000010206');
  assert.ok(mt);
  assert.deepEqual(mt.slice(2,5),[3243,'A','G']);
  assert.match(mt[5],/MELAS/i);
  const deletion = clinical.genes.ENSG00000001626.find(site=>site[8]==='RCV000007523');
  assert.ok(deletion);
  assert.deepEqual(deletion.slice(2,5), [117559590,'ATCT','A']);
  assert.match(deletion[5],/cystic fibrosis/i);
});
