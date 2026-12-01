from html import escape

TABS_CSS = """
.app-tabs{display:flex;gap:8px;overflow-x:auto;padding:8px 0}
.app-tabs a{display:inline-block;padding:8px 14px;border:1px solid var(--border);
border-radius:999px;background:var(--surface);color:var(--text);font-weight:600;
text-decoration:none;white-space:nowrap}
.app-tabs a[aria-current=page]{background:var(--accent);border-color:var(--accent);color:#fff}
.app-tabs a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.page-navigation{display:flex;justify-content:space-between;align-items:center;
gap:12px;flex-wrap:wrap;margin:8px 0}
.quick-links{display:flex;gap:12px;flex-wrap:wrap;font-size:13px}
"""


def app_tabs(active, report_url, shayari_url, personal_analytics_url):
    pages = (
        ("analytics", "📊 Analytics", report_url),
        ("shayari", "✍️ Shayari", shayari_url),
        ("personal", "📈 Personal Analytics", personal_analytics_url),
    )
    links = []
    for key, label, url in pages:
        current = ' aria-current="page"' if key == active else ""
        links.append(f'<a href="{escape(url, quote=True)}"{current}>{label}</a>')
    return f'<nav class="app-tabs" aria-label="Main navigation">{"".join(links)}</nav>'
