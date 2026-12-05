(() => {
  'use strict';
  const data = id => JSON.parse(document.getElementById(id).textContent);
  const catalog = data('human-specific-data');
  const {groups, serotoninRegion} = data('featured-proteins-data');
  const featuredGroups = new Map(groups.map(group => [group.id, group]));
  const featuredByGene = new Map();
  const featuredSelections = new Map();
  for (const group of groups) {
    for (const protein of group.proteins) featuredByGene.set(protein.id, {protein, group});
    const bySymbol = new Map(group.proteins.map(protein => [protein.symbol, protein.id]));
    const topics = new Map();
    topics.set('all', {group, topic:null, label:group.title, ids:new Set(bySymbol.values())});
    for (const topic of group.topics) {
      const ids = new Set(topic.cards.map(card => bySymbol.get(card.symbol)));
      topics.set(topic.id, {group, topic, label:topic.label, ids});
    }
    featuredSelections.set(group.id, topics);
  }
  const lineage = 'human-lineage';
  const coding = 'protein-coding';
  const lineageAliases = new Set([lineage, 'human-specific', 'shared-changed']);
  const records = {...catalog.genes, ...catalog.sharedChanges};

  function normalize(scope) {
    if (lineageAliases.has(scope)) return lineage;
    return scope === coding ? coding : 'all';
  }

  function entryFor(row, scope) {
    return normalize(scope) === lineage ? records[row[0]] || null : null;
  }

  function matches(row, filter) {
    const scope = normalize(filter);
    if (scope === coding) return row[5] === 'protein_coding';
    return scope === 'all' || Object.hasOwn(records, row[0]);
  }

  function validTopic(group, topic) {
    return featuredSelections.get(group)?.has(topic) || false;
  }

  // All map and list views use the same stable gene IDs as the displayed protein cards.
  function proteinSelection({species, group, topic, protein}) {
    if (species !== coding || group === 'all-coding') return null;
    const collection = featuredGroups.get(group) || groups[0];
    const topics = featuredSelections.get(collection.id);
    const selection = topics.get(topic) || topics.get(collection.topics[0].id);
    if (!selection.ids.has(protein)) return selection;
    const entry = featuredByGene.get(protein);
    return {...selection, label:entry.protein.name, ids:new Set([protein])};
  }

  function geneSelection(state) {
    const selection = proteinSelection(state);
    if (selection || !state.focus) return selection;
    const row = window.atlasFindGene(state.focus)?.[1];
    return row && matches(row, state.species) ? {ids:new Set([row[0]]), label:row[1]} : null;
  }

  function withFilter(hash, filter, group, topic, protein, focus, listChr) {
    const scope = normalize(filter);
    const params = new URLSearchParams();
    params.set('species', scope);
    if (scope === coding && group === 'all-coding') {
      params.set('group', group);
    } else if (scope === coding && featuredGroups.has(group)) {
      params.set('group', group);
      if (topic && validTopic(group, topic)) params.set('topic', topic);
    }
    if (protein && proteinSelection({species:scope, group, topic, protein})?.ids.has(protein)) {
      params.set('protein', protein);
      if (listChr && window.atlasFindGene(protein)?.[0].id === listChr) {
        const [kind, id] = hash.slice(1).split(/[/?]/);
        if ((kind === 'gene' && id === protein) || (kind === 'chromosome' && id === listChr)) {
          params.set('listChr', listChr);
        }
      }
    } else if (focus && !proteinSelection({species:scope, group, topic})) {
      params.set('focus', focus);
    }
    return hash.split('?')[0] + '?' + params;
  }

  function label(filter) {
    if (filter === coding) return 'Protein coding genes';
    return normalize(filter) === lineage ? 'Human-lineage changes' : 'All genes';
  }

  window.atlasSpecies = {
    normalize, matches, proteinSelection, geneSelection, withFilter, validTopic, entryFor, label, featuredGroups, featuredByGene,
    evidence:row => ({candidate:catalog.genes[row[0]] || null, sharedChange:catalog.sharedChanges[row[0]] || null}),
    catalog, serotoninRegion
  };
})();
