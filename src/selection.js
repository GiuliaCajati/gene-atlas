// A shareable fragment records the maps, the gene filters, and an optional gene.
window.createAtlasSelection = function createAtlasSelection(chromosomes, tissues, findGene, isActive, comparison) {
  function fromHash(hash) {
    const [path, query] = hash.slice(1).split('?');
    const [kind, id, requestedTissue] = path.split('/');
    const params = new URLSearchParams(query);
    const species = comparison.normalize(params.get('species'));
    const neutral = {chr: null, tissue: null, gene: null, species};
    const group = params.get('group');
    if (species === 'protein-coding' && group === 'all-coding') {
      neutral.group = group;
    } else if (species === 'protein-coding' && comparison.featuredGroups.has(group)) {
      neutral.group = group;
      const topic = params.get('topic');
      if (topic && comparison.validTopic(group, topic)) neutral.topic = topic;
    }
    // Older links could open any coding gene before the protein shelf filtered the map.
    if (kind === 'gene' && species === 'protein-coding' && neutral.group !== 'all-coding') {
      const member = comparison.featuredByGene.get(id);
      if (!neutral.group) neutral.group = member?.group.id || 'all-coding';
      if (!neutral.topic && neutral.group === member?.group.id) {
        neutral.topic = member.group.topics.find(item => item.cards.some(card => card.symbol === member.protein.symbol)).id;
      }
    }
    const selection = comparison.proteinSelection(neutral);
    const protein = params.get('protein');
    if (selection?.ids.has(protein)) neutral.protein = protein;
    else if (kind === 'gene' && selection?.ids.has(id)) neutral.protein = id;
    const tissue = tissues.has(requestedTissue) ? requestedTissue : null;
    // A tissue click can retain one ordinary gene even when RNA is below the cutoff.
    // Require its actual chromosome and current gene filter before limiting the maps.
    const focus = params.get('focus');
    if (focus && !selection && (kind === 'gene' || (kind === 'chromosome' && tissue))) {
      const location = findGene(focus);
      if (location && (kind === 'gene' ? focus === id : location[0].id === id) &&
          comparison.matches(location[1], species)) neutral.focus = focus;
    }
    if (!kind || kind === 'home') return {...neutral, chr:species === 'all' ? '2' : null};
    if (kind === 'tissue' || kind === 'tissue-explorer') {
      return {...neutral, tissue: tissues.has(id) ? id : 'brain'};
    }
    if (kind === 'chromosome' && chromosomes.has(id)) {
      if (neutral.protein && params.get('listChr') === id && findGene(neutral.protein)?.[0].id === id) neutral.listChr = id;
      return {...neutral, chr:id, tissue};
    }
    if (kind === 'gene') {
      const match = findGene(id);
      if (match) {
        const inSelection = (!selection || selection.ids.has(id)) && (!neutral.protein || neutral.protein === id);
        const qualifies = inSelection && comparison.matches(match[1], species) && (!tissue || isActive(match[1], tissue));
        // A gene's location focuses the maps. Only an explicitly chosen chromosome filters its sibling list.
        if (selection && neutral.protein === id && params.get('listChr') === match[0].id) neutral.listChr = match[0].id;
        if (qualifies && params.get('view') === 'alleles') neutral.view = 'alleles';
        return {...neutral, chr:match[0].id, gene:qualifies ? id : null, tissue};
      }
    }
    return neutral;
  }

  function toHash(state) {
    const {chr, tissue, gene} = state;
    const tail = tissue ? '/' + tissue : '';
    let path = '#genome';
    if (gene) path = '#gene/' + gene + tail;
    else if (chr) path = '#chromosome/' + chr + tail;
    else if (tissue) path = '#tissue/' + tissue;
    const hash = comparison.withFilter(path, state.species, state.group, state.topic, state.protein, state.focus, state.listChr);
    return gene && state.view === 'alleles' ? hash + '&view=alleles' : hash;
  }

  return {fromHash, toHash};
};
