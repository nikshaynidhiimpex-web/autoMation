from html import escape

# One theme for every page (Analytics, Shayari, Personal Analytics):
# colour tokens with light + dark mode, base layout, and shared components.
THEME_CSS = """
:root{color-scheme:light;--bg:#f6f6f4;--surface:#fff;--surface-2:#f0f0ed;--border:#e2e2de;
--text:#191919;--muted:#666;--accent:#257de0;--accent-soft:#257de022;--good:#008a17;--bad:#c62828;
--warn-bg:#fff4d6;--warn-text:#7a5200}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--bg:#111;
--surface:#191919;--surface-2:#222;--border:#2e2e2e;--text:#efefef;--muted:#9c9c9c;--accent:#338ced;
--accent-soft:#338ced33;--good:#0aac23;--bad:#eb6263;--warn-bg:#3a2e10;--warn-text:#f2c46b}}
:root[data-theme="dark"]{color-scheme:dark;--bg:#111;--surface:#191919;--surface-2:#222;--border:#2e2e2e;
--text:#efefef;--muted:#9c9c9c;--accent:#338ced;--accent-soft:#338ced33;--good:#0aac23;--bad:#eb6263;
--warn-bg:#3a2e10;--warn-text:#f2c46b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);
font:14px/1.45 system-ui,-apple-system,"Segoe UI","Noto Sans Devanagari",sans-serif}
a{color:var(--accent)}
.wrap{max-width:1280px;margin:0 auto;padding:20px 16px 60px}
h1{font-size:22px;margin:0 0 2px}.sub{color:var(--muted);margin:0 0 18px}
.muted{color:var(--muted)}
.panel{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:16px;margin:0 0 16px}
.panel h2{font-size:17px;margin:0 0 10px}
.notice{background:var(--warn-bg);color:var(--warn-text);border-radius:8px;padding:10px 14px;margin:0 0 16px;font-size:13px}
.badge{display:inline-block;background:var(--accent-soft);color:var(--accent);border-radius:999px;
padding:3px 10px;font-size:12px;font-weight:600}
.form label{display:block;font-size:12px;font-weight:600;color:var(--muted);margin:12px 0 4px}
.form input,.form textarea{display:block;width:100%;padding:8px 10px;border:1px solid var(--border);
border-radius:8px;background:var(--bg);color:var(--text);font:inherit}
.form textarea{min-height:80px;resize:vertical}
.btn{display:inline-block;margin:10px 8px 0 0;padding:7px 12px;border:1px solid var(--accent);border-radius:8px;
background:var(--accent);color:#fff;font:inherit;font-size:13px;text-decoration:none;cursor:pointer}
.btn.ghost{background:var(--accent-soft);color:var(--accent);border-color:transparent}
.status{color:var(--good);font-size:13px;min-height:18px;margin:6px 0 0}
.table-wrap{overflow-x:auto;background:var(--surface);border:1px solid var(--border);border-radius:10px}
.table-wrap table{border-collapse:collapse;width:100%;min-width:640px;font-variant-numeric:tabular-nums}
.table-wrap th,.table-wrap td{padding:8px 10px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}
.table-wrap th{background:var(--surface-2);font-size:12px;color:var(--muted);font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:18px}
.kpi{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:12px 14px}
.kpi b{display:block;font-size:24px;font-variant-numeric:tabular-nums}.kpi span{color:var(--muted);font-size:12px}
.kpi small{display:block;color:var(--muted);font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
@media (max-width:600px){.wrap{padding:16px 12px 60px}h1{font-size:19px}}
"""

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
