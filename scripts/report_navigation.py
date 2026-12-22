"""Cross-navigation shared by the three research reports."""
from html import escape
import re

DESTINATIONS = [
    ('alex', 'Alex Donega', 'file:///Users/alexdonega/Downloads/benchmark-alexdonega.html'),
    ('zona', 'Zona de Genialidade', 'https://notebook.google.com/notebook/53b6fa39-3236-40bd-bcc1-d91f6c43e75c'),
    ('doxa', 'Doxa', 'file:///Users/alexdonega/Dev/blueocean-agencia/doxa/report/index.html'),
    ('benchmark', 'Benchmark', 'file:///Users/alexdonega/Downloads/blueocean-benchmark-principais/report/index.html#comparativo'),
]
STYLE = '''<style id="report-navigation-style">
.report-switcher{display:flex;align-items:center;gap:7px;flex-wrap:wrap;padding:10px 0 0;margin:0;font-size:12px}
.app>.report-switcher{padding:10px 32px 0;max-width:1520px;margin:0 auto;box-sizing:border-box}
.report-switcher a{display:inline-flex;align-items:center;justify-content:center;min-height:31px;box-sizing:border-box;gap:6px;color:var(--text,var(--txt));background:var(--surface,var(--panel));border:1px solid var(--border,var(--line));padding:6px 10px;border-radius:8px;text-decoration:none;font-size:12px;font-weight:600;line-height:1.3}
.report-switcher a:hover,.report-switcher a:focus-visible{color:var(--accent);border-color:var(--accent);background:var(--accent-soft,var(--soft));text-decoration:none}
@media(max-width:850px){.app>.report-switcher{padding:10px 16px 0}.report-switcher{gap:5px}.report-switcher a{font-size:11px;padding:6px 8px}}
@media print{.report-switcher{display:none!important}}
</style>'''

def add_report_navigation(document, current):
    """Place three links below the existing toolbar, avoiding duplicate injection."""
    if current not in {x[0] for x in DESTINATIONS if x[0] != 'zona'}:
        raise ValueError(f'Relatório desconhecido: {current}')
    document = re.sub(r'<style id="report-navigation-style">.*?</style>', '', document, flags=re.S)
    document = re.sub(r'<nav id="report-switcher"[^>]*>.*?</nav>', '', document, flags=re.S)
    links = []
    for key, name, href in DESTINATIONS:
        if key == current:
            continue
        external = ' target="_blank" rel="noopener noreferrer"' if key == 'zona' else ''
        links.append(f'<a href="{escape(href, quote=True)}"{external}>{escape(name)}</a>')
    nav = '<nav id="report-switcher" class="report-switcher" aria-label="Navegação entre relatórios">' + ''.join(links) + '</nav>'
    if '</header>' not in document or '</head>' not in document:
        raise ValueError('Estrutura de relatório não encontrada')
    return document.replace('</head>', STYLE + '\n</head>', 1).replace('</header>', '</header>\n' + nav, 1)
