(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const genome = window.atlasGenomeData;
  if (!genome) return;
  const chromosomes = new Set(genome.chromosomes.map(item => item.id));
  const tissues = new Map(genome.tissues.map(item => [item.key, item.label]));
  const {fromHash, toHash} = window.createAtlasSelection(
    chromosomes, tissues, window.atlasFindGene, window.atlasTissueExplorer.isActive, window.atlasSpecies
  );
  const examples = JSON.parse(byId('organ-examples').textContent);
  const welcome = byId('atlas-welcome');
  const guide = byId('curated-gene');
  const explorer = byId('atlas-page');
  const organResults = byId('atlas-organ-results');
  const studies = byId('atlas-studies');
  const studiesLink = byId('to-studies');
  const directory = byId('atlas-sources');
  const directoryLink = byId('to-atlas-sources');
  const scopeTools = byId('species-tools');
  const mapLink = byId('to-genome');
  const explorerTitle = document.title;
  const bar = guide.querySelector('.gene-views');
  const list = bar.querySelector('.gene-tabs');
  const tabs = Array.from(list.querySelectorAll('a[data-view]'));
  const panels = new Map(tabs.map(tab => [tab.dataset.view, byId(tab.dataset.view)]));
  let currentState = null;

  list.setAttribute('role', 'tablist');
  for (const tab of tabs) {
    const panel = panels.get(tab.dataset.view);
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', panel.id);
    panel.setAttribute('role', 'tabpanel');
    panel.setAttribute('aria-labelledby', tab.id);
    panel.tabIndex = 0;
  }

  function showSection(section) {
    guide.hidden = section !== 'guide';
    explorer.hidden = section !== 'genome';
    studies.hidden = section !== 'studies';
    directory.hidden = section !== 'sources';
    scopeTools.hidden = explorer.hidden && guide.hidden;
    byId('explorer-title').hidden = explorer.hidden;
    byId('export').hidden = guide.hidden;
    const active = section === 'studies' ? studiesLink : section === 'sources' ? directoryLink : mapLink;
    for (const link of [mapLink, studiesLink, directoryLink]) {
      if (link === active) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
  }

  function showPanel(id) {
    for (const tab of tabs) {
      const selected = tab.dataset.view === id;
      panels.get(tab.dataset.view).hidden = !selected;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
    }
  }

  function guideTarget(hash) {
    if (!hash) return null;
    let target;
    try { target = byId(decodeURIComponent(hash.slice(1))); } catch { return null; }
    const panel = target?.closest('[data-gene-panel]');
    return panel && panels.has(panel.id) ? {panel, target} : null;
  }

  const comparison = window.atlasSpecies;
  const allSpecies = byId('species-all');
  const scopeInputs = Array.from(byId('gene-scope').querySelectorAll('input[name="gene-scope"]'));
  const sourceList = byId('species-sources');

  function showSources(studies) {
    sourceList.replaceChildren();
    sourceList.hidden = !studies.length;
    for (const item of studies) {
      const link = document.createElement('a');
      link.href = item.url;
      link.textContent = item.label;
      link.target = '_blank';
      link.rel = 'noopener';
      if (sourceList.childNodes.length) sourceList.append(document.createTextNode(' · '));
      sourceList.append(link);
    }
  }

  showSources([...comparison.catalog.sources, ...comparison.catalog.sharedSources]);

  const shelf = byId('featured-shelf');
  const groupPicker = byId('featured-group');
  const featuredList = byId('featured-list');
  const mealPanel = byId('featured-meal-panel');
  const proteinPicker = byId('featured-protein');
  const topicLinks = byId('featured-topics');
  const groups = comparison.featuredGroups;
  const allTopicsLabels = {
    'brain-signals': 'Show all chemicals',
    'nerves-heart': 'Show all signals and tasks',
    'blood-sugar': 'Show all hormones and tasks',
    senses: 'Show all senses',
    energy: 'Show all energy topics',
    movement: 'Show all exercise topics',
    memory: 'Show all memory topics',
    sleep: 'Show all sleep topics',
    stress: 'Show all stress topics'
  };
  byId('featured-count').textContent = comparison.featuredByGene.size + ' featured proteins · ~20,000 protein-coding genes';

  const allCodingOption = document.createElement('option');
  allCodingOption.value = 'all-coding';
  allCodingOption.textContent = 'All protein-coding genes';
  groupPicker.append(allCodingOption);
  const menuSections = [
    ['Energy and movement', ['energy', 'movement', 'blood-sugar']],
    ['Brain, nerves and hormones', ['memory', 'sleep', 'stress', 'brain-signals', 'nerves-heart', 'senses']]
  ];
  const assignedGroups = new Set(menuSections.flatMap(([, ids]) => ids));
  menuSections.push(['Other body processes', [...groups.keys()].filter(id => !assignedGroups.has(id))]);
  for (const [label, ids] of menuSections) {
    const section = document.createElement('optgroup');
    section.label = label;
    for (const id of ids) {
      const group = groups.get(id);
      if (!group) continue;
      const option = document.createElement('option');
      option.value = id;
      option.textContent = group.title;
      section.append(option);
    }
    if (section.children.length) groupPicker.append(section);
  }
  let displayedGroup = null;
  let displayedSection = null;

  // Opening a protein also opens its chromosome. A new topic clears that
  // automatic location, while keeping a chromosome chosen independently.
  function browsingState(state) {
    const geneChromosome = state.protein && window.atlasFindGene(state.protein)?.[0].id;
    const chromosome = state.listChr || (state.gene || geneChromosome === state.chr ? null : state.chr);
    return {...state, chr:chromosome, listChr:null, gene:null, protein:null, focus:null};
  }

  function isMealTopic(scope) {
    return scope?.group.id === 'energy' && scope.topic?.id === 'digest-food';
  }

  function featuredGeneHash(id, state) {
    const [chr, row] = window.atlasFindGene(id);
    const scope = comparison.proteinSelection(state);
    const matchesTissue = !state.tissue || window.atlasTissueExplorer.isActive(row, state.tissue);
    return toHash({chr:chr.id, listChr:browsingState(state).chr, gene:matchesTissue ? id : null, protein:id,
      tissue:state.tissue, species:'protein-coding', group:scope.group.id, topic:scope.topic?.id || 'all'});
  }

  function externalLink(source) {
    const link = document.createElement('a');
    link.textContent = source.label;
    link.href = source.url;
    link.target = '_blank';
    link.rel = 'noopener';
    return link;
  }

  function fillMealDetails(details, protein, role, state, matchesTissue) {
    details.append(role);
    const evidence = protein.mealDetail;
    if (evidence) {
      const locations = document.createElement('dl');
      for (const [label, value] of [['Made in', evidence.madeIn], ['Works in', evidence.actsIn]]) {
        const term = document.createElement('dt');
        term.textContent = label;
        const description = document.createElement('dd');
        description.textContent = value;
        locations.append(term, description);
      }
      const fact = document.createElement('p');
      fact.textContent = evidence.fact;
      details.append(locations, fact);
    }
    const sources = document.createElement('p');
    sources.className = 'meal-sources';
    sources.append(document.createTextNode('Sources '));
    const references = evidence?.sources || [{label:protein.symbol + ' protein function', url:protein.url}];
    references.forEach((source, i) => {
      if (i) sources.append(document.createTextNode(' · '));
      sources.append(externalLink(source));
    });
    const record = document.createElement('a');
    record.textContent = matchesTissue ? 'View full ' + protein.symbol + ' gene record' :
      'View ' + protein.symbol + ' without the tissue filter';
    record.href = featuredGeneHash(protein.id, matchesTissue ? state : {...state, tissue:null});
    details.append(sources, record);
  }

  function makeFeatureCard(protein, jobText, roleText, state, meal) {
    const [chr, row] = window.atlasFindGene(protein.id);
    const reader = window.atlasTissueExplorer;
    const matchesTissue = !state.tissue || reader.isActive(row, state.tissue);
    const link = document.createElement('a');
    link.className = 'featured-card';
    link.dataset.protein = protein.id;
    const selected = state.protein === protein.id;
    link.href = meal && selected ? toHash(browsingState(state)) : featuredGeneHash(protein.id, state);
    if (selected) link.setAttribute('aria-current', 'true');
    const job = document.createElement('span');
    job.className = 'featured-job';
    job.textContent = jobText;
    const name = document.createElement('strong');
    name.textContent = protein.name;
    const gene = document.createElement('span');
    gene.className = 'featured-gene';
    gene.textContent = 'Gene ' + protein.symbol + ' · ' + (chr.id === 'MT' ? 'mtDNA' : 'Chr ' + chr.id);
    const role = document.createElement('span');
    role.className = 'featured-role';
    role.textContent = roleText;
    link.append(job, name, gene);
    if (!meal) link.append(role);
    if (state.tissue) {
      const tissue = reader.measure(state.tissue);
      const value = reader.measuredValue(row, state.tissue);
      const sample = tissue.sample.charAt(0).toUpperCase() + tissue.sample.slice(1);
      const heading = sample + (tissue.sourceGroup === 'human-vagus' ? ' median RNA' : ' RNA');
      const note = document.createElement('span');
      note.className = 'featured-filter-note';
      note.textContent = heading + ' · ' + reader.readingLabel(value, state.tissue);
      link.append(note);
    }
    const item = document.createElement('li');
    item.append(link);
    if (meal) {
      const details = document.createElement('div');
      details.id = 'meal-detail-' + protein.id;
      details.className = 'meal-details';
      details.hidden = !selected;
      link.setAttribute('role', 'button');
      link.setAttribute('aria-expanded', String(selected));
      link.setAttribute('aria-controls', details.id);
      if (selected) fillMealDetails(details, protein, role, state, matchesTissue);
      item.append(details);
    }
    return item;
  }

  function showEvidence(overview, protein) {
    const evidence = byId('featured-evidence');
    const sources = [...(overview.sources || [])];
    if (protein && !sources.some(source => source.url === protein.url)) {
      sources.unshift({label:protein.symbol + ' protein function', url:protein.url});
    }
    evidence.hidden = !sources.length;
    evidence.replaceChildren();
    if (!sources.length) return;
    const title = document.createElement('strong');
    title.textContent = 'Sources';
    evidence.append(title);
    for (const source of sources) {
      evidence.append(externalLink(source));
    }
  }

  function showFeatured(state, inGuide) {
    const coding = state.species === 'protein-coding';
    byId('protein-tools').hidden = !coding || inGuide;
    const scope = coding && comparison.proteinSelection(state);
    if (coding) groupPicker.value = scope ? scope.group.id : 'all-coding';
    byId('featured-browse').hidden = !scope;
    topicLinks.hidden = !scope;
    shelf.hidden = !scope;
    if (!scope || inGuide) {
      displayedSection = null;
      displayedGroup = null;
      return;
    }
    const {group, topic} = scope;
    const selected = topic?.id || 'all';
    const sectionKey = group.id + '/' + selected;
    const meal = isMealTopic(scope);
    if (displayedSection !== sectionKey) {
      shelf.open = false;
      mealPanel.hidden = !meal;
      byId('featured-title').textContent = meal ? 'Meal topic coverage and sources' : 'How the proteins work together';
      if (meal) {
        mealPanel.append(featuredList);
        featuredList.removeAttribute('aria-labelledby');
        featuredList.setAttribute('aria-label', 'Genes for breaking down a meal');
      } else {
        shelf.insertBefore(featuredList, byId('featured-coverage'));
        featuredList.removeAttribute('aria-label');
        featuredList.setAttribute('aria-labelledby', 'featured-title');
      }
    }
    if (displayedGroup !== group.id) {
      byId('featured-topic-label').textContent = group.chooser;
      const options = [{id:'all', label:allTopicsLabels[group.id] || 'Show all tasks'}, ...group.topics];
      topicLinks.replaceChildren(...options.map(option => {
        const link = document.createElement('a');
        link.dataset.topic = option.id;
        link.textContent = option.label;
        return link;
      }));
    }
    for (const link of topicLinks.children) {
      link.href = toHash({...browsingState(state), group:group.id, topic:link.dataset.topic});
      if (link.dataset.topic === selected) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    }
    displayedGroup = group.id;
    const overview = topic || group;
    byId('featured-example').textContent = overview.summary;
    byId('featured-coverage-note').textContent = overview.coverageNote;
    byId('featured-shown').textContent = overview.shown;
    byId('featured-scope').textContent = overview.scope;
    const cards = topic ? topic.cards.map(card => {
      const protein = group.proteins.find(p => p.symbol === card.symbol);
      return makeFeatureCard(protein, card.job, card.role, state, meal);
    }) : group.proteins.map(protein => {
      const topics = group.topics.filter(t => t.cards.some(c => c.symbol === protein.symbol));
      const jobs = topics.map(t => t.label).join(' / ');
      const role = topics.length === 1 ? topics[0].cards.find(c => c.symbol === protein.symbol).role : protein.role;
      return makeFeatureCard(protein, jobs, role, state, meal);
    });
    featuredList.replaceChildren(...cards);
    const entries = topic ? topic.cards.map(card => group.proteins.find(p => p.symbol === card.symbol)) : group.proteins;
    if (displayedSection !== sectionKey) {
      const all = document.createElement('option');
      all.value = '';
      all.textContent = meal ? 'All ' + entries.length + ' genes' : entries.length === 1 ? 'Overview · 1 featured protein' : 'All ' + entries.length + ' featured proteins';
      const options = entries.map(protein => {
        const option = document.createElement('option');
        option.value = protein.id;
        option.textContent = meal ? protein.symbol + ' · ' + protein.name : protein.name + ' (' + protein.symbol + ')';
        return option;
      });
      proteinPicker.replaceChildren(all, ...options);
    }
    displayedSection = sectionKey;
    proteinPicker.value = state.protein || '';
    const names = entries.filter(p => scope.ids.has(p.id)).map(p => p.symbol);
    const currentProtein = comparison.featuredByGene.get(state.protein);
    showEvidence(overview, meal ? null : currentProtein?.protein);
    if (currentProtein && !meal) {
      const role = topic?.cards.find(card => card.symbol === currentProtein.protein.symbol)?.role || currentProtein.protein.role;
      byId('featured-example').textContent = currentProtein.protein.name + ' · ' + role;
    }
    const scopeLabel = names.length <= 3 ? names.join(' · ') : names.length + ' genes';
    let mapScope = scopeLabel;
    if (meal) {
      mapScope = currentProtein ? 'Maps focus on ' + currentProtein.protein.symbol : entries.length + ' meal genes';
      if (state.tissue) mapScope += ' · ' + tissues.get(state.tissue) + ' filter';
      if (state.chr && !currentProtein) mapScope += ' · Chr ' + state.chr;
    }
    byId('featured-map-scope').textContent = mapScope;
    const back = byId('featured-back');
    back.hidden = !state.protein;
    if (state.protein) {
      back.textContent = meal ? 'Show all ' + entries.length + ' genes' : 'Back to ' + (topic?.label || group.title);
      back.href = toHash({...browsingState(state), group:group.id, topic:selected});
    }
  }

  function focusMap() {
    const map = byId('g7-map');
    map.tabIndex = -1;
    map.scrollIntoView({block:'start', behavior:'instant'});
    map.focus({preventScroll:true});
  }

  proteinPicker.addEventListener('change', () => {
    if (!currentState || currentState.species !== 'protein-coding') return;
    const id = proteinPicker.value;
    if (!id) {
      navigate(toHash(browsingState(currentState)));
      return;
    }
    navigate(featuredGeneHash(id, currentState));
  });

  mealPanel.addEventListener('keydown', event => {
    const card = event.target.closest('a[data-protein]');
    if (event.key === ' ' && card) {
      event.preventDefault();
      card.click();
    }
  });

  byId('featured-map').addEventListener('click', focusMap);
  byId('gb-view-maps').addEventListener('click', () => {
    if (currentState?.gene && !currentState.protein && !currentState.focus) {
      navigate(toHash({...currentState, focus:currentState.gene}));
    }
    focusMap();
  });
  groupPicker.addEventListener('change', () => {
    if (currentState?.species !== 'protein-coding') return;
    const group = groupPicker.value;
    const startingTopics = {energy:'make-atp', movement:'all', memory:'all', sleep:'all', stress:'all'};
    const topic = startingTopics[group] || null;
    navigate(toHash({...browsingState(currentState), group, topic}));
  });

  function showSpecies(state, inGuide = false) {
    const focused = state.species !== 'all';
    for (const input of scopeInputs) input.checked = input.value === state.species;
    byId('explorer-title').hidden = inGuide;
    byId('explorer-title').textContent = focused ? comparison.label(state.species) : 'Human genome explorer';
    const lineage = state.species === 'human-lineage';
    showFeatured(state, inGuide);
    byId('species-method').hidden = !lineage;
    byId('species-hint').hidden = !lineage;
    allSpecies.hidden = !lineage || !(state.chr || state.tissue);
    allSpecies.textContent = 'See all human-lineage changes';
    allSpecies.href = comparison.withFilter('#genome', state.species, state.group, state.topic);
    const maps = byId('g7-map');
    const results = byId('genome');
    if (lineage && !state.chr && !state.tissue) {
      if (maps.previousElementSibling !== results) maps.before(results);
    } else if (maps.nextElementSibling !== results) maps.after(results);
  }

  function organExample(state) {
    const {tissue:key, species, group, topic, protein} = state;
    const scope = comparison.proteinSelection(state);
    const display = byId('g6-featured-gene');
    display.replaceChildren();
    const example = examples[key];
    const row = example && window.atlasFindGene(example.id)?.[1];
    if (!row || (scope && !scope.ids.has(example.id)) || !comparison.matches(row, species) || !window.atlasTissueExplorer.isActive(row, key)) return;
    const gene = document.createElement('a');
    gene.href = comparison.withFilter('#gene/' + example.id + '/' + key, species, group, topic, scope ? example.id : protein);
    gene.textContent = example.symbol;
    const source = document.createElement('a');
    source.href = example.url;
    source.textContent = 'Source';
    source.target = '_blank';
    source.rel = 'noopener';
    source.setAttribute('aria-label', 'Source for ' + example.symbol + ' function');
    display.append(gene, document.createTextNode(' · ' + example.summary + ' '), source);
  }

  function isStudyRoute(hash) {
    return hash === '#studies' || hash.startsWith('#studies/');
  }

  function hideWelcome() {
    welcome.hidden = true;
    document.body.classList.remove('atlas-arriving');
  }

  function render(hash) {
    if (hash === '#main') return;
    if (hash && hash !== '#home') hideWelcome();
    if (hash === '#atlas-sources' || isStudyRoute(hash)) {
      mapLink.setAttribute('href', currentState ? toHash(currentState) : '#home');
      if (hash === '#atlas-sources') {
        showSection('sources');
        document.title = 'Sources · Gene Atlas';
        return byId('atlas-sources-title');
      }
      showSection('studies');
      const heading = window.atlasStudies.render(hash.slice('#studies/'.length) || null);
      document.title = heading.textContent + ' · Gene Atlas';
      return heading;
    }
    const guideView = guideTarget(hash);
    if (guideView) {
      const returnState = currentState || fromHash('');
      mapLink.setAttribute('href', toHash(returnState));
      showSection('guide');
      showSpecies(returnState, true);
      document.title = 'GAD1 & GABA · Gene Atlas';
      showPanel(guideView.panel.id);
      for (let node = guideView.target; node && node !== guideView.panel; node = node.parentElement) {
        if (node.tagName === 'DETAILS') node.open = true;
      }
      return;
    }
    showSection('genome');
    document.title = explorerTitle;
    const state = fromHash(hash);
    if ((hash.startsWith('#gene/') && state.chr && !state.gene) || (hash.includes('?species=') && hash !== toHash(state))) {
      const intersection = toHash(state);
      try { window.history.replaceState(null, '', intersection); }
      catch { window.location.hash = intersection; }
    }
    currentState = state;
    showSpecies(state);
    mapLink.setAttribute('href', toHash(state));
    organResults.hidden = !state.tissue || Boolean(state.chr);
    byId('atlas-empty').hidden = Boolean(state.chr || state.tissue || state.species !== 'all');
    const detail = {...state, genome, bandPaint: window.atlasBandPaint, tissueExplorer: window.atlasTissueExplorer};
    document.dispatchEvent(new CustomEvent('atlas-explore-change', {detail}));
    if (state.gene) window.atlasSetGeneDetailTab(state.view || 'overview');
    if (!organResults.hidden) {
      document.dispatchEvent(new CustomEvent('atlas-tissue-change', {detail: {...state, key:state.tissue}}));
      organExample(state);
    }
  }

  function navigate(hash, replace = false) {
    if (window.location.hash !== hash) {
      try { window.history[replace ? 'replaceState' : 'pushState'](null, '', hash); }
      catch { window.location.hash = hash; }
    }
    return render(hash);
  }

  byId('gene-scope').addEventListener('change', event => {
    const scope = event.target;
    if (!scopeInputs.includes(scope)) return;
    const path = window.location.hash.split('?')[0];
    const landing = !path || path === '#home' || !guide.hidden;
    let next = {...browsingState(currentState || fromHash('')), species:scope.value, group:null, topic:null};
    if (landing && scope.value !== 'all') {
      // The default chromosome is only an opening overview, not an active user filter.
      next = {...next, chr:null, tissue:null, gene:null};
    } else if (scope.value === 'protein-coding' && (next.tissue || next.chr)) {
      // A deliberate map selection starts with all of its coding genes.
      next.group = 'all-coding';
    } else if (scope.value === 'all' && !next.chr && !next.tissue) {
      next = {...next, chr:'2'};
    }
    navigate(toHash(next));
  });

  document.addEventListener('atlas-explore-clear-gene', () => {
    if (!currentState?.gene) return;
    const browse = comparison.proteinSelection(currentState) ? browsingState(currentState) : {...currentState, gene:null};
    navigate(toHash(browse), true);
  });

  document.addEventListener('atlas-gene-tab-change', event => {
    const {gene, view} = event.detail;
    if (currentState?.gene === gene && view !== (currentState.view || 'overview')) {
      navigate(toHash({...currentState, view}));
    }
  });

  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button > 0 || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    const link = event.target.closest('a[href^="#"]');
    if (!link) return;
    const hash = link.getAttribute('href');
    if (hash === '#atlas-sources' || isStudyRoute(hash)) {
      event.preventDefault();
      const heading = navigate(hash);
      window.scrollTo({top:0, behavior:'instant'});
      heading.focus({preventScroll:true});
      return;
    }
    const target = guideTarget(hash);
    const mapRoute = /^#(?:home$|genome$|tissue-explorer$|tissue(?:\/|$)|chromosome\/|gene\/)/.test(hash.split('?')[0]);
    if (!target && !mapRoute) return;
    event.preventDefault();
    const wasInGuide = !guide.hidden;
    const fromTopTools = scopeTools.contains(link);
    const mealCard = mealPanel.contains(link) && link.dataset.protein;
    const lowerFeaturedRow = link.closest('#gb-results') && comparison.proteinSelection(currentState) && link.dataset.gene;
    const mealGeneResult = Boolean(link.closest('#protein-search-results, #g6-genes-panel, #g6-featured-gene'));
    const fromBody = Boolean(link.closest('#g7-body'));
    const fromMap = link.closest('#atlas-page') && !link.closest('#atlas-organ-results');
    navigate(hash);
    if (mealCard) {
      featuredList.querySelector('[data-protein="' + mealCard + '"]').focus({preventScroll:true});
    } else if (lowerFeaturedRow && currentState.gene === lowerFeaturedRow) {
      const row = byId('gb-results').querySelector('[aria-current="true"]');
      row.focus({preventScroll:true});
      row.scrollIntoView({block:'nearest', behavior:'instant'});
    } else if (mealGeneResult && isMealTopic(comparison.proteinSelection(currentState)) && currentState.protein) {
      const opened = featuredList.querySelector('[aria-expanded="true"]');
      opened.scrollIntoView({block:'start', behavior:'instant'});
      opened.focus({preventScroll:true});
    } else if (link.classList.contains('featured-card')) {
      focusMap();
    } else if (!fromBody && hash.startsWith('#gene/') && currentState?.gene) {
      const card = byId('gb-card');
      if (card && !card.hidden) {
        card.tabIndex = -1;
        card.scrollIntoView({block:fromTopTools ? 'start' : 'nearest', behavior:'instant'});
        card.focus({preventScroll:true});
      }
    } else if (target) {
      if (target.target !== target.panel) target.target.scrollIntoView({block:'start'});
      else if (wasInGuide && list.contains(link)) {
        if (target.panel.getBoundingClientRect().top < bar.getBoundingClientRect().bottom) {
          target.panel.scrollIntoView({block:'start', behavior:'instant'});
        }
      } else {
        window.scrollTo({top:0, behavior:'instant'});
        target.panel.focus({preventScroll:true});
      }
    } else if (!fromMap && !topicLinks.contains(link)) {
      window.scrollTo({top:0, behavior:'instant'});
      explorer.focus({preventScroll:true});
    }
  });

  list.addEventListener('keydown', event => {
    const tab = event.target.closest('a[data-view]');
    if (!tab || event.ctrlKey || event.metaKey || event.altKey) return;
    const i = tabs.indexOf(tab);
    const next = {ArrowRight:tabs[(i+1)%tabs.length], ArrowLeft:tabs[(i+tabs.length-1)%tabs.length],
      Home:tabs[0], End:tabs[tabs.length-1], ' ':tab, Enter:tab}[event.key];
    if (next) {
      event.preventDefault();
      next.focus();
      next.click();
    }
  });
  showPanel('overview');
  // URL fragment navigation and browser back/forward both fire hashchange.
  window.addEventListener('hashchange', () => render(window.location.hash));
  const initialHash = window.location.hash;
  render(initialHash === '#main' ? '' : initialHash);
  if (!initialHash || initialHash === '#home') {
    welcome.hidden = false;
    document.body.classList.add('atlas-arriving');
  }
  byId('welcome-explore').addEventListener('click', () => {
    hideWelcome();
    focusMap();
  });
  if (window.location.hash.startsWith('#gene/') && currentState?.gene) {
    if (currentState.view === 'alleles') requestAnimationFrame(() => byId('gd-details').scrollIntoView({block:'start'}));
    else if (isMealTopic(comparison.proteinSelection(currentState))) {
      requestAnimationFrame(() => featuredList.querySelector('[aria-expanded="true"]')?.scrollIntoView({block:'nearest'}));
    } else if (currentState.protein || currentState.focus) requestAnimationFrame(focusMap);
    else requestAnimationFrame(() => byId('gb-card').scrollIntoView({block:'start'}));
  }
})();
