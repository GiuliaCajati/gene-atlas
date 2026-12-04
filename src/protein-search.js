(() => {
  'use strict';
  const element = id => document.getElementById(id);
  const form = element('protein-search');
  const input = element('protein-search-input');
  const list = element('protein-search-results');
  const panel = element('protein-search-panel');
  const clear = element('protein-search-clear');
  const previous = element('protein-search-prev');
  const next = element('protein-search-next');
  const pageSize = 8;
  const separator = '\u001f';
  const greekLetters = {α:'alpha', β:'beta', γ:'gamma', δ:'delta', ε:'epsilon', ζ:'zeta', η:'eta', θ:'theta',
    ι:'iota', κ:'kappa', λ:'lambda', μ:'mu', ν:'nu', ξ:'xi', ο:'omicron', π:'pi', ρ:'rho', σ:'sigma',
    τ:'tau', υ:'upsilon', φ:'phi', χ:'chi', ψ:'psi', ω:'omega'};

  // Normalize scientific punctuation and Greek symbols, preserving exact-ID priority.
  function normalize(value) {
    const text = String(value || '').toLowerCase();
    if (/^[a-z0-9]+(?: [a-z0-9]+)*$/.test(text)) return text;
    return text.normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
      .replace(/[α-ω]/g, letter => ' ' + (greekLetters[letter] || letter) + ' ')
      .replace(/[^a-z0-9]+/g, ' ').trim();
  }

  let index = null;
  function* prepareEntries() {
    const terms = JSON.parse(element('protein-search-index').textContent);
    const featured = window.atlasSpecies.featuredByGene;
    const entries = [];
    let count = 0;
    for (const chromosome of window.atlasGenomeData.chromosomes) {
      for (const row of chromosome.genes) {
        const [id, symbol] = row;
        const displayNames = [featured.get(id)?.protein.name, ...(terms[id] || []), row[8]].filter(Boolean);
        const labels = new Set();
        for (const name of displayNames) {
          const normal = normalize(name);
          labels.add(normal);
          // GAD-67, IL-2 and similar short protein names are often typed without punctuation.
          if (normal.length < 24 && /[-/]/.test(name)) labels.add(normal.replaceAll(' ', ''));
        }
        entries.push({row, chr:chromosome.id, id:normalize(id), symbol:normalize(symbol),
          displayNames, names:separator + [...labels].join(separator) + separator});
        if (++count % 256 === 0) yield;
      }
    }
    const compare = new Intl.Collator('en', {numeric:true, sensitivity:'base'});
    entries.sort((a,b) => compare.compare(a.row[1],b.row[1]) || compare.compare(a.chr,b.chr) || a.row[2]-b.row[2]);
    index = entries;
  }

  // Build in small batches while idle so the user's first keystroke usually needs no setup.
  const preparation = prepareEntries();
  function warmIndex(deadline) {
    if (index) return;
    do { preparation.next(); } while (!index && deadline.timeRemaining() > 4);
    if (!index) window.requestIdleCallback(warmIndex);
  }
  if (window.requestIdleCallback) window.requestIdleCallback(warmIndex);

  let matches = [];
  let page = 0;
  let query = '';
  let context = {species:'all', tissue:null};
  function rank(entry, q, words) {
    if (entry.symbol === q || entry.id === q) return 0;
    if (entry.names.includes(separator + q + separator)) return 1;
    if (entry.symbol.startsWith(q) || entry.id.startsWith(q)) return 2;
    if (entry.names.includes(separator + q)) return 3;
    if (entry.names.includes(q) || entry.symbol.includes(q)) return 4;
    if (words.length > 1 && words.every(word => entry.names.includes(word) || entry.symbol.includes(word) || entry.id.includes(word))) return 5;
    return -1;
  }
  function lookup() {
    query = normalize(input.value);
    page = 0;
    matches = [];
    if (query) {
      while (!index) preparation.next();
      const groups = [[],[],[],[],[],[]];
      const words = query.split(' ');
      for (const entry of index) {
        const priority = rank(entry, query, words);
        if (priority >= 0) groups[priority].push(entry);
      }
      matches = groups.flat();
    }
    render();
  }

  function resultLink(entry) {
    const {row, chr, displayNames} = entry;
    const comparison = window.atlasSpecies;
    const scope = comparison.matches(row, context.species) ? context.species : 'all';
    // A second gene from the same topic replaces the focused protein.
    const selected = comparison.proteinSelection({...context, protein:null});
    const inSelection = selected?.ids.has(row[0]);
    const group = selected && !inSelection ? 'all-coding' : context.group;
    const keepTissue = context.tissue && (inSelection || window.atlasTissueExplorer.isActive(row, context.tissue));
    const tissue = keepTissue ? '/' + context.tissue : '';
    const listChr = context.listChr || (!context.gene && !context.protein ? context.chr : null);
    const link = document.createElement('a');
    link.href = comparison.withFilter('#gene/' + encodeURIComponent(row[0]) + tissue, scope, group, context.topic,
      inSelection ? row[0] : null, null, inSelection && listChr === chr ? listChr : null);
    link.dataset.geneId = row[0];
    const symbol = document.createElement('strong');
    symbol.textContent = row[1];
    const name = document.createElement('span');
    name.className = 'ps-name';
    const matchingName = displayNames.find(label => normalize(label) === query);
    name.textContent = matchingName || displayNames[0] || row[5].replaceAll('_',' ');
    const location = document.createElement('span');
    location.className = 'ps-location';
    location.textContent = 'Chr ' + chr;
    link.append(symbol, name, location);
    return link;
  }
  function render() {
    clear.hidden = !input.value;
    list.replaceChildren();
    panel.hidden = !query;
    const status = element('protein-search-status');
    if (!query) { status.textContent = ''; return; }
    const offset = page * pageSize;
    const end = Math.min(offset + pageSize, matches.length);
    status.textContent = matches.length ? (matches.length === 1 ? '1 matching gene' : matches.length.toLocaleString('en-US') + ' matching genes') +
      (matches.length > pageSize ? ' · ' + (offset+1) + '–' + end : '') : 'No genes or proteins match this search.';
    for (const entry of matches.slice(offset,end)) {
      const item = document.createElement('li');
      item.append(resultLink(entry));
      list.append(item);
    }
    element('protein-search-page').hidden = matches.length <= pageSize;
    previous.disabled = page === 0;
    next.disabled = end >= matches.length;
  }
  function clearQuery() {
    input.value = '';
    lookup();
    input.focus();
  }
  function changePage(step) {
    page += step;
    render();
    list.querySelector('a')?.focus();
  }

  input.addEventListener('input', lookup);
  clear.addEventListener('click', clearQuery);
  previous.addEventListener('click', () => changePage(-1));
  next.addEventListener('click', () => changePage(1));
  form.addEventListener('submit', event => {
    event.preventDefault();
    list.querySelector('a')?.click();
  });
  form.addEventListener('keydown', event => {
    if (event.key === 'Enter' && event.target === input) {
      if (event.isComposing) return;
      event.preventDefault();
      list.querySelector('a')?.click();
      return;
    }
    if (event.key === 'Escape' && input.value) {
      event.preventDefault();
      clearQuery();
    } else if (event.key === 'ArrowDown' && list.firstElementChild) {
      if (event.target === input || list.contains(event.target)) {
        event.preventDefault();
        const following = event.target === input ? list.firstElementChild : event.target.closest('li')?.nextElementSibling;
        following?.querySelector('a')?.focus();
      }
    } else if (event.key === 'ArrowUp' && list.contains(event.target)) {
      event.preventDefault();
      (event.target.closest('li')?.previousElementSibling?.querySelector('a') || input).focus();
    }
  });
  document.addEventListener('atlas-explore-change', event => {
    context = event.detail;
    if (query) render();
  });
})();
