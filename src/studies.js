(() => {
  'use strict';

  const catalog = JSON.parse(document.getElementById('study-records').textContent);
  const content = document.getElementById('study-content');
  const studies = catalog.studies;
  const path = study => '#studies/' + encodeURIComponent(study.id);
  const filters = { query: '', topic: '', organism: '' };
  let currentStoryId = null;
  const organisms = [
    { label: 'Human', matches: study => /\bhumans?\b/i.test(study.species) },
    { label: 'Mouse', matches: study => /\b(mouse|mice)\b/i.test(study.species) },
    { label: 'C. elegans', matches: study => /elegans/i.test(study.species) }
  ];
  const topics = [...new Set(studies.flatMap(study => study.topics || ['Movement']))];

  function normalize(text) {
    return text.toLowerCase().normalize('NFKD').replace(/\p{M}/gu, '').replace(/[‐‑–—-]/g, ' ')
      .replace(/\bvitamin\s+([abcdek]\d*)\b/g, 'vitamin_$1');
  }

  // Index just the study text. Image data and paper URLs can be very large offline.
  const searchText = new Map(studies.map(study => [study.id, normalize([
    study.title, study.subtitle, study.finding, study.implication, study.implicationContext,
    study.kind, study.species, study.sample, study.tissue, study.measurement,
    ...study.genes, ...(study.keywords || []), ...(study.topics || ['Movement']), ...(study.wormGenes || []).map(gene => gene.symbol),
    ...(study.evidence || []).flatMap(row => [row.label, row.text]),
    ...[study.reference, ...(study.references || [])].map(paper => paper.title)
  ].join(' '))]));

  function el(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text) element.textContent = text;
    return element;
  }

  function link(text, href, className, external = false) {
    const a = el('a', className, text);
    a.href = href;
    if (external) {
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
    }
    return a;
  }

  function heading(text) {
    const h1 = el('h1', 'study-heading', text);
    h1.tabIndex = -1;
    h1.dataset.studyHeading = '';
    return h1;
  }

  function disclosure(label, className) {
    const details = el('details', className);
    details.append(el('summary', null, label));
    return details;
  }

  function visual(study, priority = false) {
    const frame = el('div', 'study-picture');
    const img = el('img');
    img.alt = study.imageAlt || '';
    img.loading = priority ? 'eager' : 'lazy';
    img.decoding = 'async';
    img.src = study.image;
    frame.append(img);
    return frame;
  }

  function genes(study) {
    const panel = el('section', 'study-genes');
    if (study.wormGenes?.length) {
      panel.append(el('h3', null, 'Worm genes tested'));
      const wormLinks = el('div', 'study-gene-links');
      for (const gene of study.wormGenes) wormLinks.append(link(gene.symbol, gene.url, null, true));
      panel.append(wormLinks);
    }
    panel.append(el('h3', null, study.wormGenes?.length ? 'Related human genes' : 'Explore the genes'));
    const links = el('div', 'study-gene-links');
    for (const symbol of study.genes) {
      const id = catalog.geneIds[symbol];
      if (id) links.append(link(symbol, '#gene/' + encodeURIComponent(id) + '?species=all'));
    }
    panel.append(links);
    return panel;
  }

  function chart(data) {
    const figure = el('figure', 'study-chart');
    figure.append(el('figcaption', null, data.title));
    if (data.unit) figure.append(el('p', 'study-chart-unit', data.unit));
    const max = Math.max(...data.points.map(p => p.value));
    const list = el('dl', 'study-bars');
    for (const point of data.points) {
      const row = el('div', 'study-bar-row');
      const reading = el('dd', 'study-bar-reading');
      const bar = el('span', 'study-bar-track');
      bar.setAttribute('aria-hidden', 'true');
      const fill = el('span', 'study-bar-fill');
      fill.style.width = (point.value / max * 100) + '%';
      bar.append(fill);
      reading.append(bar, el('strong', null, point.display));
      row.append(el('dt', null, point.label), reading);
      list.append(row);
    }
    figure.append(list);
    if (data.note) figure.append(el('p', 'study-chart-note', data.note));
    return figure;
  }

  function slide(study, index, total) {
    const wrapper = el('div', 'study-slide');
    wrapper.setAttribute('role', 'group');
    wrapper.setAttribute('aria-roledescription', 'slide');
    wrapper.setAttribute('aria-label', (index + 1) + ' of ' + total);
    const a = link('', path(study), 'study-feature');
    a.setAttribute('aria-label', 'Explore study: ' + study.title);
    const copy = el('div', 'study-feature-copy');
    const subtitle = el('p', 'study-feature-intro', study.subtitle);
    subtitle.id = 'slide-summary-' + study.id;
    a.setAttribute('aria-describedby', subtitle.id);
    copy.append(el('p', 'study-symbols', study.species + ' · ' + study.kind),
      el('h2', null, study.title), subtitle);
    if (study.implication) {
      const note = el('p', 'study-preview-implication');
      note.id = 'slide-implication-' + study.id;
      note.append(el('strong', null, 'Why it might matter'), document.createTextNode(study.implication));
      copy.append(note);
      a.setAttribute('aria-describedby', subtitle.id + ' ' + note.id);
    }
    copy.append(el('span', 'study-action', 'Explore this study'));
    a.append(visual(study, index < 2), copy);
    wrapper.append(a);
    return wrapper;
  }

  function matchingStudies() {
    const organism = organisms.find(option => option.label === filters.organism);
    const words = normalize(filters.query).trim().split(/\s+/).filter(Boolean);
    return studies.filter(study =>
      (!organism || organism.matches(study)) &&
      (!filters.topic || (study.topics || ['Movement']).includes(filters.topic)) &&
      words.every(word => searchText.get(study.id).includes(word)));
  }

  function carouselButton(direction) {
    const button = el('button', 'study-carousel-button ' + direction.toLowerCase());
    button.type = 'button';
    button.setAttribute('aria-label', direction + ' story');
    button.title = direction + ' story';
    button.setAttribute('aria-controls', 'study-carousel-track');
    return button;
  }

  function carousel(records) {
    const region = el('section', 'study-carousel');
    region.setAttribute('aria-label', 'Study stories');
    region.setAttribute('aria-roledescription', 'carousel');
    if (!records.length) {
      region.append(el('p', 'study-empty', 'No matches. Try another gene or clear the filters.'));
      return region;
    }
    const previous = carouselButton('Previous');
    const next = carouselButton('Next');
    const position = el('span', 'study-position');
    position.setAttribute('aria-live', 'polite');
    position.setAttribute('aria-atomic', 'true');
    const controls = el('div', 'study-carousel-controls');
    controls.append(position, previous, next);
    const track = el('div', 'study-carousel-track');
    track.id = 'study-carousel-track';
    track.tabIndex = 0;
    track.setAttribute('role', 'group');
    track.setAttribute('aria-label', 'Story cards');
    track.setAttribute('aria-keyshortcuts', 'ArrowLeft ArrowRight Home End');
    const slides = records.map((study, index) => slide(study, index, records.length));
    track.append(...slides);
    region.append(controls, track);
    let index = -1;

    function select(newIndex) {
      if (newIndex === index) return;
      if (index !== -1) {
        slides[index].removeAttribute('data-current');
        slides[index].firstElementChild.tabIndex = -1;
      }
      index = newIndex;
      currentStoryId = records[index].id;
      slides[index].dataset.current = 'true';
      slides[index].firstElementChild.tabIndex = 0;
      position.textContent = (index + 1) + ' of ' + records.length;
      previous.disabled = index === 0;
      next.disabled = index === records.length - 1;
    }

    function move(newIndex) {
      const target = Math.max(0, Math.min(newIndex, slides.length - 1));
      select(target);
      track.scrollLeft = slides[target].offsetLeft;
    }

    previous.addEventListener('click', () => move(index - 1));
    next.addEventListener('click', () => move(index + 1));
    track.addEventListener('keydown', event => {
      if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      const targets = { ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: slides.length - 1 };
      if (!Object.hasOwn(targets, event.key)) return;
      event.preventDefault();
      move(targets[event.key]);
      if (event.target !== track) slides[index].firstElementChild.focus({ preventScroll: true });
    });
    track.addEventListener('scroll', () => {
      if (slides.length < 2 || !track.isConnected) return;
      const step = slides[1].offsetLeft - slides[0].offsetLeft;
      if (step > 0) select(Math.max(0, Math.min(Math.round(track.scrollLeft / step), slides.length - 1)));
    }, { passive: true });
    for (const item of slides) item.firstElementChild.tabIndex = -1;
    select(Math.max(0, records.findIndex(study => study.id === currentStoryId)));
    // The width of each slide is its viewport. Restore the saved one after mounting.
    if (index) requestAnimationFrame(() => { if (track.isConnected) move(index); });
    return region;
  }

  function glossary() {
    if (!catalog.definitions?.length) return null;
    const details = disclosure('Study terms', 'study-glossary');
    const dl = el('dl');
    for (const definition of catalog.definitions) {
      const dd = el('dd', null, definition.text);
      const ref = definition.reference;
      if (ref?.url) dd.append(document.createTextNode(' '), link(ref.label || 'Source', ref.url, null, true));
      dl.append(el('dt', null, definition.term), dd);
    }
    details.append(dl);
    return details;
  }

  function selectField(label, emptyLabel, choices, value) {
    const select = el('select');
    for (const [key, text] of [['', emptyLabel], ...choices.map(choice => [choice, choice])]) {
      const option = el('option', null, text);
      option.value = key;
      select.append(option);
    }
    select.value = value;
    const field = el('label', 'study-filter-field');
    const shell = el('span', 'study-select-shell');
    shell.append(select);
    field.append(el('span', 'study-field-label', label), shell);
    return { field, select };
  }

  function overview() {
    const h1 = heading('DNA & RNA studies');
    const searchLabel = el('label', 'study-filter-field study-search');
    const search = el('input');
    search.type = 'search';
    search.placeholder = 'Gene, exposure or tissue';
    search.value = filters.query;
    searchLabel.append(el('span', 'study-field-label', 'Find a study'), search);
    const topic = selectField('Topic', 'All topics', topics, filters.topic);
    const organism = selectField('Organism', 'All organisms', organisms.map(option => option.label), filters.organism);
    const toolbar = el('div', 'study-toolbar');
    toolbar.append(searchLabel, topic.field, organism.field);
    const statusBar = el('div', 'study-status');
    const count = el('span', 'study-count');
    count.setAttribute('role', 'status');
    const clear = el('button', 'study-clear', 'Clear filters');
    clear.type = 'button';
    statusBar.append(count, clear);
    const results = el('div', 'study-results');

    function update() {
      filters.query = search.value;
      filters.topic = topic.select.value;
      filters.organism = organism.select.value;
      const records = matchingStudies();
      clear.hidden = !(filters.query.trim() || filters.topic || filters.organism);
      count.textContent = records.length + (records.length === 1 ? ' story' : ' stories');
      results.replaceChildren(carousel(records));
    }
    function changeFilters() {
      currentStoryId = null;
      update();
    }
    search.addEventListener('input', changeFilters);
    topic.select.addEventListener('change', changeFilters);
    organism.select.addEventListener('change', changeFilters);
    clear.addEventListener('click', () => {
      search.value = topic.select.value = organism.select.value = '';
      changeFilters();
      search.focus();
    });
    content.replaceChildren(h1, results, toolbar, statusBar);
    update();
    const terms = glossary();
    if (terms) content.append(terms);
    return h1;
  }

  function measurements(study) {
    const panel = disclosure('Measurements and methods', 'study-disclosure');
    const inner = el('div', 'study-disclosure-content');
    if (study.evidence?.length) {
      const list = el('dl', 'study-evidence');
      for (const row of study.evidence) {
        const item = el('div');
        item.append(el('dt', null, row.label), el('dd', null, row.text));
        list.append(item);
      }
      inner.append(list);
    }
    if (study.chart) inner.append(chart(study.chart));
    if (study.metrics?.length) {
      const metrics = el('dl', 'study-numbers');
      for (const metric of study.metrics) {
        const item = el('div');
        const val = el('dd');
        val.append(el('strong', null, metric.value), el('span', null, metric.detail));
        item.append(el('dt', null, metric.label), val);
        metrics.append(item);
      }
      inner.append(metrics);
    }
    const facts = [[study.wormGenes ? 'Study organism' : 'Who took part', study.sample], ['Tissue sampled', study.tissue], ['Experiment', study.measurement]];
    const fields = el('dl', 'study-facts');
    for (const [term, value] of facts) {
      if (value) fields.append(el('dt', null, term), el('dd', null, value));
    }
    if (fields.childElementCount) inner.append(fields);
    if (!inner.childElementCount) return null;
    panel.append(inner);
    return panel;
  }

  function papers(study) {
    const unique = [...new Map([study.reference, ...(study.references || [])].map(ref => [ref.url, ref])).values()];
    const panel = disclosure(unique.length === 1 ? 'Read the paper' : `Read the ${unique.length} papers`, 'study-disclosure study-references');
    const list = el('ul', 'study-paper-list');
    for (const paper of unique) {
      const item = el('li');
      item.append(link(paper.title, paper.url, null, true), el('p', null, paper.where));
      list.append(item);
    }
    panel.append(list);
    return panel;
  }

  function article(study) {
    currentStoryId = study.id;
    const matches = matchingStudies();
    const neighbors = matches.includes(study) ? matches : studies;
    const index = neighbors.indexOf(study);
    const storyNav = el('nav', 'study-reader-nav');
    storyNav.setAttribute('aria-label', 'Browse stories');
    storyNav.append(link('All studies', '#studies', 'study-back'));
    if (index > 0) storyNav.append(link('Previous story', path(neighbors[index - 1]), 'study-adjacent'));
    if (index >= 0 && index + 1 < neighbors.length) {
      storyNav.append(link('Next story', path(neighbors[index + 1]), 'study-adjacent'));
    }
    const h1 = heading(study.title);
    const head = el('header', 'study-detail-header');
    head.append(el('p', 'study-meta', study.species + ' · ' + study.kind), h1);
    head.append(el('p', 'study-deck', study.subtitle));
    const image = el('figure', 'study-detail-visual');
    image.append(visual(study, true), el('figcaption', null, study.imageCredit || 'Illustration of the study setting.'));
    const intro = el('div', 'study-intro');
    const meaning = el('section', 'study-findings');
    meaning.append(el('h2', null, 'What researchers found'), el('p', 'study-finding', study.finding));
    if (study.implication) {
      const implication = el('div', 'study-implication');
      implication.append(el('h3', null, 'Why it might matter'),
        el('p', null, study.implication), el('p', null, study.implicationContext));
      meaning.append(implication);
    }
    if (study.limit) {
      const limit = el('div', 'study-limit');
      limit.append(el('h3', null, 'What’s still open'), el('p', null, study.limit));
      meaning.append(limit);
    }
    if (study.genes.length) meaning.append(genes(study));
    intro.append(image, meaning);
    const details = el('div', 'study-details');
    const data = measurements(study);
    if (data) details.append(data);
    details.append(papers(study));
    content.replaceChildren(storyNav, head, intro, details);
    return h1;
  }

  window.atlasStudies = {
    forGene(ensemblId) {
      return studies.filter(study => study.genes.some(symbol => catalog.geneIds[symbol] === ensemblId))
        .map(({id, title}) => ({id, title}));
    },
    render(slug) {
      const study = studies.find(item => item.id === slug);
      return study ? article(study) : overview();
    }
  };
})();
