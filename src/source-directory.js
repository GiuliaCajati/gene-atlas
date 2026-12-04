(() => {
  'use strict';
  const section = document.getElementById('atlas-sources');
  if (!section) return;
  const query = document.getElementById('source-query');
  const status = document.getElementById('source-status');
  const groups = Array.from(section.querySelectorAll('.source-group'), element => ({
    element,
    title: element.dataset.title,
    items: Array.from(element.querySelectorAll('li'), row => ({
      row, link: row.querySelector('a'), description: row.querySelector('p').textContent
    }))
  }));
  document.getElementById('source-tools').hidden = false;
  let openBeforeSearch = null;
  query.addEventListener('input', () => {
    const term = query.value.trim().toLowerCase();
    if (term && !openBeforeSearch) openBeforeSearch = groups.map(group => group.element.open);
    let count = 0;
    for (const [index, group] of groups.entries()) {
      let matches = 0;
      for (const item of group.items) {
        const content = [group.title, item.link.textContent, item.link.href, item.description].join(' ').toLowerCase();
        item.row.hidden = term !== '' && !content.includes(term);
        if (!item.row.hidden) matches++;
      }
      group.element.hidden = matches === 0;
      if (term) group.element.open = matches > 0;
      else if (openBeforeSearch) group.element.open = openBeforeSearch[index];
      count += matches;
    }
    if (!term) openBeforeSearch = null;
    status.hidden = !term;
    status.textContent = count ? count + (count === 1 ? ' matching source' : ' matching sources') : 'No matching sources. Try a gene symbol or a dataset name.';
  });
  document.getElementById('source-download').addEventListener('click', () => {
    const lines = ['# Gene Atlas sources', '', 'Data, studies, comparison records and documented research checks used for this atlas.'];
    for (const group of groups) {
      lines.push('', '## ' + group.title, '');
      for (const item of group.items) {
        const label = item.link.textContent.replaceAll('[', '\\[').replaceAll(']', '\\]');
        lines.push('- [' + label + '](<' + item.link.getAttribute('href') + '>) — ' + item.description);
      }
    }
    const url = URL.createObjectURL(new Blob([lines.join('\n') + '\n'], {type:'text/markdown;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'Gene-Atlas-Sources.md';
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
})();
