(() => {
  'use strict';

  window.createTissueExplorer = function createTissueExplorer(genome) {
    const fields = Object.fromEntries(genome.geneFields.map((key, index) => [key, index]));
    const tissueIndices = new Map(genome.tissues.map((tissue, index) => [tissue.key, index]));
    const referenceMeasure = {sourceGroup:'hpa-consensus', unit:'nTPM', threshold:1};
    const measures = genome.tissues.map(tissue => ({...referenceMeasure, ...tissue}));
    const peers = measures.map((item, index) => measures.flatMap((other, i) =>
      i !== index && other.sourceGroup === item.sourceGroup && other.unit === item.unit ? [i] : []
    ));
    const decimal = new Intl.NumberFormat('en-US', {minimumFractionDigits:1, maximumFractionDigits:2});
    function measure(key) {
      return measures[tissueIndices.get(key)] || referenceMeasure;
    }
    const distinctivenessThreshold = 4;
    const cached = new Map();

    function reading(row, index) {
      const known = row[fields.knownMask];
      const bit = genome.tissues[index].bit;
      if (Number.isInteger(known) && Number.isInteger(bit) && (known & bit) === 0) return null;
      const value = row[fields.tissueValues]?.[index];
      return Number.isFinite(value) && value >= 0 ? value : null;
    }

    function maximumElsewhere(row, selectedIndex) {
      const comparable = peers[selectedIndex];
      if (!comparable.length) return null;
      let highest = 0;
      for (const i of comparable) {
        const value = reading(row, i);
        if (value === null) return null;
        highest = Math.max(highest, value);
      }
      return highest;
    }

    const alphabetical = (a, b) => a < b ? -1 : a > b ? 1 : 0;
    function byExpression(a, b) {
      return b.value - a.value || alphabetical(a.symbol, b.symbol) ||
        alphabetical(a.id, b.id) || alphabetical(a.chr, b.chr);
    }

    function summary(tissueKey, species = 'all', featured = null) {
      if (!tissueIndices.has(tissueKey)) throw new RangeError('Unknown tissue: ' + tissueKey);
      const cacheKey = tissueKey + '/' + species + (featured ? '/' + Array.from(featured.ids).join(',') : '');
      if (cached.has(cacheKey)) return cached.get(cacheKey);
      const index = tissueIndices.get(tissueKey);
      const {threshold} = measures[index];
      const genes = [];
      const chromosomes = [];
      let total = 0, measured = 0, comparable = 0;

      for (const chromosome of genome.chromosomes) {
        let chrTotal = 0, chrMeasured = 0, chrActive = 0;
        for (const row of chromosome.genes) {
          if (featured ? !featured.ids.has(row[fields.id]) : species !== 'all' && !window.atlasSpecies.matches(row, species)) continue;
          chrTotal++;
          const value = reading(row, index);
          if (value === null) continue;
          chrMeasured++;
          if (value < threshold) continue;
          chrActive++;
          const otherMax = maximumElsewhere(row, index);
          const ratio = otherMax === null ? null : value / Math.max(threshold, otherMax);
          if (ratio !== null) comparable++;
          genes.push({
            id: row[fields.id],
            symbol: row[fields.symbol],
            name: row[fields.name] || '',
            chr: chromosome.id,
            value,
            otherMax,
            ratio,
            distinctive: ratio !== null && ratio >= distinctivenessThreshold
          });
        }
        total += chrTotal;
        measured += chrMeasured;
        chromosomes.push({
          id: chromosome.id,
          total: chrTotal,
          measured: chrMeasured,
          active: chrActive,
          share: chrMeasured > 0 ? chrActive / chrMeasured : null
        });
      }

      genes.sort(byExpression);
      const distinctiveGenes = genes.filter(gene => gene.distinctive)
        .sort((a, b) => b.ratio - a.ratio || byExpression(a, b));
      const result = {
        tissueKey, species, threshold, distinctivenessThreshold, total, measured, active: genes.length,
        comparable, comparableTissues:peers[index].length, genes, distinctiveGenes, chromosomes
      };
      // Keep recent rankings without retaining every tissue and scope combination.
      if (cached.size >= 12) cached.delete(cached.keys().next().value);
      cached.set(cacheKey, result);
      return result;
    }

    function measuredValue(row, key) {
      const index = tissueIndices.get(key);
      return index === undefined ? null : reading(row, index);
    }

    function isActive(row, key) {
      const value = measuredValue(row, key);
      return value !== null && value >= measure(key).threshold;
    }

    function readingLevel(value, key) {
      const item = measure(key);
      if (value === null) return 'missing';
      if (value === 0) return 'zero';
      if (value < item.threshold) return 'trace';
      if (item.sourceGroup !== 'hpa-consensus') return 'detected';
      return value < 10 ? 'detected' : 'higher';
    }

    function formatValue(value, key) {
      if (value == null) return 'No measurement';
      const item = measure(key);
      if (item.sourceGroup === 'hpa-consensus') return value.toFixed(1);
      if (value > 0 && value < 0.01) return '<0.01';
      // A rounded label must not appear to meet a threshold the gene missed.
      if (value < item.threshold && Math.round(value * 100) / 100 >= item.threshold) return '<' + item.threshold;
      return decimal.format(value);
    }

    function readingLabel(value, key) {
      if (value == null) return 'No measurement';
      const {unit, threshold, sourceGroup} = measure(key);
      const status = value === 0 ? (sourceGroup === 'human-vagus' ? 'median zero' : 'reported zero') :
        value < threshold ? 'below cutoff' : 'meets cutoff';
      return formatValue(value, key) + ' ' + unit + ' · ' + status;
    }

    return {summary, measure, measuredValue, isActive, formatValue, readingLevel, readingLabel};
  };
})();
