import sys, re

ACCENT = "#3CB371"  # medium sea green; замена на "#20B2AA" — одной строкой

CSS = f"""
@page {{ size: A4; margin: 13mm 13mm 16mm 13mm; }}
body {{ font-family: -apple-system, 'Helvetica Neue', Arial, sans-serif; font-size: 9.8pt; line-height: 1.36; color: #1a1a1a; margin: 0; }}
table.sheet {{ width: 100%; border-collapse: collapse; }}
td.content {{ border: none; padding: 0; vertical-align: top; }}
td.footer {{ border: none; border-top: 0.7pt solid {ACCENT}; padding: 4px 0 0; font-size: 6.3pt; line-height: 1.3; color: #777; text-align: justify; }}
h1 {{ font-size: 15pt; margin: 0 0 8px; color: {ACCENT}; border-bottom: 2px solid {ACCENT}; padding-bottom: 5px; page-break-before: always; page-break-after: avoid; }}
h1:first-of-type {{ page-break-before: avoid; }}
h2 {{ font-size: 11.5pt; margin: 10px 0 5px; color: {ACCENT}; page-break-after: avoid; }}
h3 {{ font-size: 10.5pt; margin: 9px 0 3px; color: #2f8f63; page-break-after: avoid; }}
p {{ margin: 3px 0; }}
ul {{ margin: 2px 0 5px; padding-left: 16px; page-break-inside: avoid; }}
ul.check {{ list-style: none; padding-left: 0; }}
li {{ margin: 1.5px 0; }}
pre {{ background: #f7f7f7; border: 1px solid #ddd; padding: 6px 8px; font-size: 8.5pt; line-height: 1.35; page-break-inside: avoid; white-space: pre-wrap; margin: 5px 0; }}
code {{ font-family: 'SF Mono', Menlo, monospace; font-size: 8.3pt; }}
.notes-line {{ border-bottom: 1px solid #bbb; height: 24px; }}
td.content table {{ border-collapse: collapse; width: 100%; margin: 5px 0; font-size: 8.3pt; }}
td.content th, td.content td {{ border: 1px solid #999; padding: 2.5px 5px; text-align: left; vertical-align: top; }}
td.content th {{ background: #f0f0f0; font-weight: 600; }}
hr {{ border: none; border-top: 1px solid {ACCENT}; margin: 12px 0; }}
blockquote {{ border-left: 3px solid {ACCENT}; margin: 6px 0; padding: 3px 10px; color: #444; background: #f7f7f7; page-break-inside: avoid; }}
"""

DISCLAIMER_FALLBACK = ""

def inline(text):
    text = re.sub(r'`([^`\n]+)`', r'<code>\1</code>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'(?<!\*)\*([^*\n]+?)\*(?!\*)', r'<i>\1</i>', text)
    text = text.replace('[ ]', '☐')
    text = text.replace('[x]', '☑')
    return text

def convert(md_text):
    lines = md_text.split('\n')
    out = []
    in_ul = False
    in_table = False
    in_code = False
    table_rows = []

    def close_ul():
        nonlocal in_ul
        if in_ul:
            out.append('</ul>')
            in_ul = False

    def close_table():
        nonlocal in_table, table_rows
        if in_table:
            out.append('<table>')
            header = [c.strip() for c in table_rows[0].strip().strip('|').split('|')]
            out.append('<thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in header) + '</tr></thead>')
            body = [r for r in table_rows[1:] if not re.match(r'^[\s|:\-]+$', r)]
            if body:
                out.append('<tbody>')
                for r in body:
                    cells = [c.strip() for c in r.strip().strip('|').split('|')]
                    out.append('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in cells) + '</tr>')
                out.append('</tbody>')
            out.append('</table>')
            in_table = False
            table_rows = []

    for line in lines:
        stripped = line.strip()

        if line.lstrip().startswith('|'):
            close_ul()
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(line)
            continue
        else:
            close_table()

        if stripped.startswith('```'):
            close_ul()
            in_code = not in_code
            out.append('<pre><code>' if in_code else '</code></pre>')
            continue
        if in_code:
            out.append(line)
            continue

        if stripped.startswith('<'):
            close_ul()
            out.append(line)
            continue

        m = re.match(r'^(#{1,6})\s+(.*)$', stripped)
        if m:
            close_ul()
            lvl = len(m.group(1))
            out.append(f'<h{lvl}>{inline(m.group(2))}</h{lvl}>')
            continue

        if re.match(r'^(-{3,}|\*{3,})$', stripped):
            close_ul()
            out.append('<hr>')
            continue

        if stripped.startswith('>'):
            close_ul()
            out.append(f'<blockquote>{inline(stripped[1:].strip())}</blockquote>')
            continue

        m = re.match(r'^[-*]\s+(.*)$', stripped)
        if m:
            content = m.group(1)
            if not in_ul:
                is_check = content.startswith('[ ]') or content.startswith('[x]') or content.startswith('[X]')
                out.append('<ul class="check">' if is_check else '<ul>')
                in_ul = True
            out.append(f'<li>{inline(content)}</li>')
            continue

        # продолжение многострочного пункта списка (строка с отступом внутри ul)
        if in_ul and line.startswith(('  ', '\t')) and stripped:
            if out and out[-1].startswith('<li>'):
                out[-1] = out[-1][:-5] + '<br>' + inline(stripped) + '</li>'
            continue

        m = re.match(r'^\d+\.\s+(.*)$', stripped)
        if m:
            close_ul()
            out.append(f'<p style="margin-left:18px">{inline(stripped)}</p>')
            continue

        if not stripped:
            continue  # loose list: пустая строка не закрывает ul

        close_ul()
        out.append(f'<p>{inline(stripped)}</p>')

    close_ul()
    close_table()
    return '\n'.join(out)

def split_disclaimer(md_text):
    lines = md_text.split('\n')
    disc_idx = None
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith('## Дисклеймер') or s.startswith('# Дисклеймер'):
            disc_idx = i
            break
    if disc_idx is None:
        return md_text, DISCLAIMER_FALLBACK
    body_lines = lines[:disc_idx]
    disc_lines = lines[disc_idx + 1:]
    while body_lines and (not body_lines[-1].strip() or body_lines[-1].strip().startswith('<div')):
        body_lines.pop()
    disclaimer = ' '.join(d.strip().removeprefix('>').strip() for d in disc_lines if d.strip())
    return '\n'.join(body_lines), disclaimer

def main():
    inp, outp = sys.argv[1], sys.argv[2]
    with open(inp, encoding='utf-8') as f:
        md = f.read()
    md_body, disclaimer = split_disclaimer(md)
    body = convert(md_body)
    html_doc = f"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<style>{CSS}</style></head>
<body>
<table class="sheet">
<tbody><tr><td class="content">
{body}
</td></tr></tbody>
<tfoot><tr><td class="footer">{disclaimer}</td></tr></tfoot>
</table>
</body></html>"""
    with open(outp, 'w', encoding='utf-8') as f:
        f.write(html_doc)
    print(f"OK: {len(body)} chars body, disclaimer {len(disclaimer)} chars -> {outp}")

if __name__ == '__main__':
    main()
