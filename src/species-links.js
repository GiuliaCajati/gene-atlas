(() => {
  'use strict';
  const comparison = JSON.parse(document.getElementById('ape-comparison-data').textContent);
  const outsideComparison = new Set(comparison.unrepresented);
  const species = [
    ['chimp', 'Chimpanzee'], ['bonobo', 'Bonobo'],
    ['mouse', 'House mouse'], ['zebrafish', 'Zebrafish']
  ];

  function makeLink(title, href) {
    const a = document.createElement('a');
    a.textContent = title;
    a.href = href;
    a.target = '_blank';
    a.rel = 'noopener';
    return a;
  }

  function showEvidence(slot, record, group) {
    const kind = document.createElement('p');
    kind.className = 'gb-evidence-kind';
    kind.textContent = [group, record.category].filter(Boolean).join(' · ');
    slot.append(kind);
    const sections = record.change || record.effect
      ? [['What changed', record.change], ['What it does', record.effect], ['Still unknown', record.limit]]
      : [['What we know', record.summary]];
    for (const [label, copy] of sections) {
      if (!copy) continue;
      const title = document.createElement('h4');
      title.textContent = label;
      const explanation = document.createElement('p');
      explanation.textContent = copy;
      slot.append(title, explanation);
    }
    const sources = document.createElement('p');
    sources.className = 'gb-evidence-links';
    for (const study of [record, ...(record.additionalSources || [])]) {
      if (sources.childNodes.length) sources.append(document.createTextNode(' · '));
      sources.append(makeLink(study.source, study.url));
    }
    slot.append(sources);
  }

  function addGeneLinks(parent, pairs) {
    pairs.forEach(([symbol, id, confidence], index) => {
      if (index) parent.append(document.createTextNode(', '));
      const base = /^\d+$/.test(String(id)) ? 'https://www.ncbi.nlm.nih.gov/gene/' : 'https://www.ensembl.org/id/';
      parent.append(makeLink(symbol || String(id), base + encodeURIComponent(id)));
      if (confidence === 0 || confidence === null) {
        const note = document.createElement('small');
        note.textContent = confidence === 0 ? ' (lower confidence)' : ' (confidence unreported)';
        parent.append(note);
      }
    });
  }

  function showMatches(disclosure, label, pairs) {
    const row = document.createElement('p');
    const name = document.createElement('b');
    name.textContent = label;
    row.append(name, document.createTextNode(' · '));
    if (pairs.length) addGeneLinks(row, pairs.slice(0, 3));
    else row.append(document.createTextNode('No counterpart listed'));
    disclosure.append(row);
    if (pairs.length <= 3) return;
    const more = document.createElement('details');
    const caption = document.createElement('summary');
    caption.textContent = 'Show ' + (pairs.length - 3) + ' more ' + label.toLowerCase() + ' matches';
    const names = document.createElement('p');
    addGeneLinks(names, pairs.slice(3));
    more.append(caption, names);
    disclosure.append(more);
  }

  document.addEventListener('atlas-gene-select', event => {
    const slot = document.getElementById('genome-species-slot');
    if (!slot) return;
    slot.replaceChildren();
    const {id, evidence, orthologs} = event.detail || {};
    if (!id) return;
    const candidate = evidence?.candidate;
    if (candidate) showEvidence(slot, candidate, 'Human-lineage origin');
    const sharedChange = evidence?.sharedChange;
    if (sharedChange) showEvidence(slot, sharedChange, 'Shared gene');

    const disclosure = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = 'Compare this gene across species';
    disclosure.append(summary);
    if (candidate && ['New gene copy', 'Gene fusion', 'Gene copy with altered RNA processing', 'Transcribed pseudogene'].includes(candidate.category)) {
      const note = document.createElement('p');
      note.textContent = candidate.category === 'Gene fusion'
        ? 'Other species can carry the older genes whose parts joined to form this human gene.'
        : 'When one ancestral gene gives rise to two human genes, a database can match both human copies to the older gene in another species.';
      disclosure.append(note);
    }
    const apeMatches = comparison.orthologs[id] || {};
    let missing = false;
    for (const [key, label] of species) {
      const pairs = (key === 'chimp' || key === 'bonobo' ? apeMatches[key] : orthologs?.[key]) || [];
      showMatches(disclosure, label, pairs);
      missing ||= !pairs.length;
    }
    if (missing) {
      const note = document.createElement('p');
      note.textContent = outsideComparison.has(id)
        ? 'The Ensembl comparison did not cover this human gene ID. A missing record leaves its presence in an animal unresolved.'
        : 'A missing record leaves the gene’s presence in that animal unresolved.';
      disclosure.append(note);
    }
    const sources = document.createElement('p');
    sources.append(makeLink(comparison.source.name + ' release ' + comparison.source.release, comparison.source.url),
      document.createTextNode(' · '), makeLink('HGNC HCOP (mouse and zebrafish)', 'https://www.genenames.org/help/hcop/'));
    disclosure.append(sources);
    slot.append(disclosure);
  });
})();
