const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const records = path.join(__dirname, '..', 'records');
const read = name => JSON.parse(fs.readFileSync(path.join(records, name + '.json'), 'utf8'));

test('an overlapping population site only gets a clinical report for the matched gene', () => {
  const population = read('population-alleles').genes;
  const clinical = read('clinvar-alleles').genes;
  const zmynd10 = 'ENSG00000004838', antisense = 'ENSG00000235058';
  const site = ['rs114377074', 50343622, 'A', 'G'];
  for (const gene of [zmynd10, antisense]) {
    const entry = population[gene].find(row => row[0] === site[0]);
    assert.deepEqual(entry.slice(0, 4), site);
  }
  const claim = clinical[zmynd10].find(row => row[8] === 'RCV000225963');
  assert.deepEqual(claim.slice(1, 7), [114377074, ...site.slice(1), 'Primary ciliary dyskinesia', 'Benign']);
  assert.ok(!(clinical[antisense] || []).some(row => row[8] === 'RCV000225963'));
});

test('the GAD1 frequency map and its clinical interpretation specify the same single alternate allele', () => {
  const guide = read('GAD1');
  const site = guide.variant;
  assert.equal(site.id, 'rs3749034');
  assert.equal(site.position, 170816965);
  assert.equal(site.ref, 'G');
  assert.deepEqual(site.alts, ['A', 'C', 'T']);
  assert.equal(site.allele, 'A');
  assert.equal(site.personalMeaning.variant, 'NM_000817.3:c.-147G>A');
  assert.match(guide.sources.frequencyClinVar.url, /RCV001836775/);
  assert.notEqual(guide.disease.clinicalVariant.position, site.position);
  assert.match(guide.disease.clinicalVariant.accession, /^RCV006436612\b/);
});

test('clinical names and review status belong to the same gene and condition report', () => {
  const clinical = read('clinvar-alleles');
  const nameField = clinical.fields.indexOf('clinvarName');
  const reviewField = clinical.fields.indexOf('reviewStatus');
  assert.notEqual(nameField, -1);
  assert.notEqual(reviewField, -1);
  const reviewStars = new Map([
    ['criteria provided, single submitter', 1],
    ['criteria provided, conflicting classifications', 1],
    ['criteria provided, multiple submitters, no conflicts', 2],
    ['reviewed by expert panel', 3],
    ['practice guideline', 4],
  ]);
  for (const chromosome of read('human-genome').chromosomes) {
    for (const [id, symbol] of chromosome.genes) {
      for (const record of clinical.genes[id] || []) {
        const [stars, rcv] = record.slice(7, 9);
        assert.equal(reviewStars.get(record[reviewField]), stars, rcv);
        const name = record[nameField];
        if (name === null) continue;
        const parts = /^([^()]+)\(([^()]+)\):([cnm])\./.exec(name);
        assert.ok(parts, rcv);
        assert.equal(parts[2], symbol, rcv);
        if (chromosome.id === 'MT') {
          assert.equal(parts[1], 'NC_012920.1', rcv);
          assert.equal(parts[3], 'm', rcv);
        } else {
          assert.match(parts[1], /^N[MR]_\d+\.\d+$/, rcv);
          assert.equal(parts[3], parts[1].startsWith('NM_') ? 'c' : 'n', rcv);
        }
      }
    }
  }
  const ddc = clinical.genes.ENSG00000132437.find(row => row[8] === 'RCV000019387');
  assert.deepEqual(ddc.slice(3, 5), ['C', 'T']);
  assert.equal(ddc[nameField], 'NM_001082971.2(DDC):c.304G>A (p.Gly102Ser)');
  assert.equal(ddc[reviewField], 'criteria provided, multiple submitters, no conflicts');
  const serotoninTransporter = clinical.genes.ENSG00000108576.find(row => row[8] === 'RCV001731115');
  assert.equal(serotoninTransporter[reviewField], 'criteria provided, single submitter');
});
