"""Render the short subset of Markdown used by the downloadable atlas reading guide."""
import base64
from html import escape
import re


def linked_text(line):
    def prose(part):
        return re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', escape(part))

    parts = []
    start = 0
    for link in re.finditer(r'\[([^\]]+)\]\((https://[^\s)]+)\)', line):
        parts.append(prose(line[start:link.start()]))
        parts.append(f'<a target="_blank" rel="noopener" href="{escape(link[2], quote=True)}">{escape(link[1])}</a>')
        start = link.end()
    parts.append(prose(line[start:]))
    return ''.join(parts)


def render(path):
    raw = path.read_bytes()
    text = raw.decode('utf-8').strip()
    introduction, *sections = text.split('\n## ')
    heading, first = introduction.split('\n', 1)
    elements = [f'<h2>{escape(heading[2:])}</h2><p>{linked_text(first.strip())}</p>']
    data = base64.b64encode(raw).decode('ascii')
    elements.append(f'<a class="guide-save" href="data:text/markdown;charset=utf-8;base64,{data}" download="{escape(path.name)}">Download the reading guide</a>')
    for section in sections:
        title, body = section.split('\n', 1)
        elements.append(f'<details class="guide-section"><summary>{escape(title)}</summary>')
        for block in body.strip().split('\n\n'):
            if block.startswith('|'):
                rows = [[cell.strip() for cell in row.strip().strip('|').split('|')] for row in block.splitlines()]
                if len(rows)<3 or not all(re.fullmatch('[-:]+',cell) for cell in rows[1]):
                    raise ValueError(f'Invalid table in {title}')
                elements.append('<table><thead><tr>'+''.join(f'<th scope="col">{escape(cell)}</th>' for cell in rows[0])+'</tr></thead><tbody>')
                for row in rows[2:]:
                    if len(row)!=len(rows[0]):
                        raise ValueError(f'Column mismatch in {title}')
                    elements.append('<tr><th scope="row">'+linked_text(row[0])+'</th>'+''.join('<td>'+linked_text(cell)+'</td>' for cell in row[1:])+'</tr>')
                elements.append('</tbody></table>')
            elif block.startswith('- '):
                items = block.splitlines()
                if any(not item.startswith('- ') for item in items):
                    raise ValueError(f'Invalid list in {title}')
                elements.append('<ul>'+''.join('<li>'+linked_text(item[2:])+'</li>' for item in items)+'</ul>')
            else:
                elements.append('<p>'+linked_text(block)+'</p>')
        elements.append('</details>')
    return '<section class="reading-guide" aria-label="Atlas reading guide">'+''.join(elements)+'</section>'
