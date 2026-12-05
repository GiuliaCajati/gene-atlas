(() => {
  'use strict';

  const api = 'https://rest.ensembl.org';
  const basesPerWindow = 250;
  const recordsPerWindow = 6;
  const validChromosome = /^(?:[1-9]|1[0-9]|2[0-2]|X|Y|MT)$/;
  const base = /^[ACGT]$/;
  const rsID = /^rs[1-9]\d*$/;
  const format = new Intl.NumberFormat('en-US');

  async function readJson(path, signal) {
    const reply = await fetch(api + path, {
      signal, credentials: 'omit', referrerPolicy: 'no-referrer', headers: { Accept: 'application/json' }
    });
    if (!reply.ok) throw new Error('Ensembl returned HTTP ' + reply.status);
    return reply.json();
  }

  function candidates(features, chromosome, start, end) {
    if (!Array.isArray(features)) throw new Error('Unexpected Ensembl overlap response');
    const seen = new Set();
    return features.filter(feature => {
      if (feature.assembly_name !== 'GRCh38' || feature.seq_region_name !== chromosome ||
          feature.source !== 'dbSNP' || feature.feature_type !== 'variation' || feature.strand !== 1 ||
          feature.start !== feature.end || !Number.isSafeInteger(feature.start) ||
          feature.start < start || feature.start > end || !rsID.test(feature.id) ||
          !Array.isArray(feature.alleles) || feature.alleles.length < 2 ||
          !feature.alleles.every(letter => base.test(letter)) || seen.has(feature.id)) return false;
      seen.add(feature.id);
      return true;
    }).sort((a,b) => a.id.length - b.id.length || a.id.localeCompare(b.id)).slice(0, recordsPerWindow);
  }

  async function observedSite(feature, signal) {
    const variant = await readJson('/variation/human/' + feature.id + '?pops=1;content-type=application/json', signal);
    if (variant.name !== feature.id || variant.var_class !== 'SNP' || variant.failed ||
        !Array.isArray(variant.populations) || !Array.isArray(variant.mappings)) return null;
    const placements = variant.mappings.filter(item =>
      item.assembly_name === 'GRCh38' && item.coord_system === 'chromosome' && validChromosome.test(item.seq_region_name));
    if (placements.length !== 1) return null;
    const item = placements[0];
    if (item.start !== feature.start || item.end !== feature.end || item.strand !== 1 ||
        item.seq_region_name !== feature.seq_region_name || typeof item.allele_string !== 'string') return null;
    const alleles = item.allele_string.split('/');
    const ref = alleles[0];
    if (ref !== feature.alleles[0] || !alleles.every(letter => base.test(letter))) return null;
    const observed = new Set(variant.populations.filter(row =>
      typeof row.population === 'string' && row.population.length > 0 &&
      (row.allele_count != null ? Number(row.allele_count) > 0 : Number(row.frequency) > 0)
    ).map(row => row.allele));
    if (!observed.has(ref)) return null;
    const alts = [...new Set(alleles.slice(1))].filter(letter =>
      letter !== ref && feature.alleles.includes(letter) && observed.has(letter));
    if (!alts.length) return null;
    return {pos:item.start, ref, alts, rsid:feature.id};
  }

  window.atlasMoreSiteControl = ({gene, chromosome, onSites}) => {
    const container = document.createElement('div');
    container.className = 'gd-online';
    if (!validChromosome.test(chromosome)) return container;
    const start = gene[2], end = gene[3];
    if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || start < 1 || end < start) return container;
    let cursor = start;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'gd-choice';
    button.textContent = 'Find more DNA sites online';
    const status = document.createElement('p');
    status.className = 'gd-meta';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    container.append(button, status);

    button.addEventListener('click', async () => {
      if (button.disabled || cursor > end) return;
      const last = Math.min(end, cursor + basesPerWindow - 1);
      const range = (chromosome === 'MT' ? 'mtDNA' : 'chr ' + chromosome) + ', ' +
        format.format(cursor) + '–' + format.format(last);
      button.disabled = true;
      status.textContent = 'Checking human population records in Ensembl for ' + range + '…';
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 20000);
      try {
        const region = chromosome + ':' + cursor + '-' + last + ':1';
        const features = await readJson('/overlap/region/human/' + region + '?feature=variation;content-type=application/json', controller.signal);
        if (!container.isConnected) return;
        const sample = candidates(features, chromosome, cursor, last);
        const attempts = await Promise.allSettled(sample.map(feature => observedSite(feature, controller.signal)));
        if (!container.isConnected) return;
        const failures = attempts.filter(result => result.status === 'rejected').length;
        if (failures && failures === attempts.length) throw new Error('Unable to verify population records');
        const found = attempts.filter(result => result.status === 'fulfilled' && result.value).map(result => result.value);
        const added = found.length ? onSites(found) : 0;
        cursor = last + 1;
        const finding = added ? 'Added DNA choices from Ensembl.' : 'No additional DNA choices in this sample.';
        status.textContent = finding + ' Sampled ' + range + '. ' +
          (failures ? 'Some records could not be checked. ' : '') +
          'Only DNA letters observed in human population data are included. A site’s location alone does not establish a health effect.';
        if (cursor <= end) button.textContent = 'Check the next stretch online';
        else button.hidden = true;
      } catch {
        if (container.isConnected) {
          button.textContent = 'Retry online search';
          status.textContent = 'Ensembl could not finish this lookup. You can retry or open the Ensembl variant table below.';
        }
      } finally {
        clearTimeout(timer);
        button.disabled = false;
      }
    });
    return container;
  };
})();
