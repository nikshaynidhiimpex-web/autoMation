"""Build a standalone creator dashboard from an existing trend report."""
import re
from collections import defaultdict
from datetime import datetime
from html import escape
from math import log1p
from urllib.parse import urlparse

from .config import IST
from .metrics import GENERIC_TAGS

TOKEN_RE = re.compile(r"[\wऀ-ॿ]+", re.UNICODE)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
    "how", "in", "is", "it", "its", "of", "on", "or", "the", "this", "to",
    "was", "what", "when", "where", "which", "who", "why", "with", "you",
    "your", "new", "official", "video", "videos", "full", "episode", "song",
    "songs", "music", "short", "shorts", "viral", "trending", "live", "hd",
    "hai", "hain", "ka", "ki", "ke", "ko", "kaise", "kya", "mein", "se",
    "par", "aur", "ye", "wo", "ab", "bhi", "ek", "kaisa", "kyun", "wala",
    "wali", "wale", "ho", "gaya", "gayi", "tha", "thi", "the",
}
VIDEO_LISTS = ("fast_shorts", "fast_long", "breakout", "trending_chart",
               "music_chart", "music_new")
IDEA_LIMIT = 12


def _normal(text):
    return " ".join(TOKEN_RE.findall((text or "").casefold())).strip()


def _tokens(text):
    return [word.strip("_") for word in TOKEN_RE.findall((text or "").casefold())
            if len(word.strip("_")) > 2 and word.strip("_") not in STOP_WORDS
            and word.strip("_") not in GENERIC_TAGS and not word.strip("_").isdigit()]


def _topic(title):
    words = _tokens(title)
    if not words:
        return (title or "current trend")[:70].strip()
    return " ".join(words[:4])


def _video_candidates(report):
    found = {}
    for group in VIDEO_LISTS:
        for video in report.get(group, []):
            key = video.get("id") or video.get("url") or video.get("title")
            if not key:
                continue
            if key not in found:
                found[key] = {"video": video}
    return list(found.values())


def _speed(video):
    value = video.get("recent_vph")
    if value is None:
        value = video.get("vph")
    return max(0.0, float(value or 0))


def _rank_candidates(candidates, hours):
    if not candidates:
        return []
    max_speed = max((_speed(item["video"]) for item in candidates), default=0)
    max_reach = max((float(item["video"].get("views_per_sub") or 0)
                     for item in candidates), default=0)
    scored = []
    for item in candidates:
        video = item["video"]
        speed = _speed(video)
        speed_signal = log1p(speed) / log1p(max_speed) if max_speed else 0
        acceleration = video.get("acceleration")
        acceleration_signal = (min(2.0, max(0.0, float(acceleration))) / 2
                               if acceleration is not None else 0.5)
        age = max(0.0, float(video.get("age_h") or 0))
        freshness_signal = max(0.0, 1 - age / max(1, float(hours or 24)))
        reach = max(0.0, float(video.get("views_per_sub") or 0))
        reach_signal = log1p(reach) / log1p(max_reach) if max_reach else 0
        engagement_signal = min(1.0, max(0.0, float(video.get("engagement") or 0)) / 10)
        rank = video.get("chart_rank")
        chart_signal = max(0.0, 1 - (float(rank) - 1) / 20) if rank else 0
        score = round(100 * (
            0.35 * speed_signal + 0.20 * acceleration_signal
            + 0.15 * freshness_signal + 0.15 * reach_signal
            + 0.10 * engagement_signal + 0.05 * chart_signal))
        item["score"] = score
        item["speed"] = speed
        item["topic"] = _topic(video.get("title", ""))
        item["topic_key"] = _normal(item["topic"])
        scored.append(item)
    return sorted(scored, key=lambda item: item["score"], reverse=True)


def _keyword_rows(candidates):
    terms = defaultdict(lambda: {"label": "", "videos": 0, "vph": 0})
    for item in candidates:
        video = item["video"]
        speed = item.get("speed", _speed(video))
        per_video = {}
        for word in _tokens(video.get("title", "")):
            per_video.setdefault(word, word)
        for tag in video.get("tags", []):
            label = str(tag or "").strip()
            key = _normal(label)
            if (key and key not in GENERIC_TAGS
                    and not all(word in STOP_WORDS for word in key.split())):
                per_video.setdefault(key, label)
        for key, label in per_video.items():
            row = terms[key]
            row["label"] = row["label"] or label
            row["videos"] += 1
            row["vph"] += speed
    return sorted(terms.values(), key=lambda row: (row["videos"], row["vph"]),
                  reverse=True)[:30]


def _idea_tags(video, hashtags):
    tags, seen = [], set()

    def add(value):
        value = str(value or "").strip()
        if not value:
            return
        key = _normal(value)
        if key and key not in seen:
            seen.add(key)
            tags.append(value)

    for value in video.get("hashtags", [])[:4]:
        add(value if str(value).startswith("#") else f"#{value}")
    for value in hashtags[:5]:
        add(value.get("tag", ""))
    for value in video.get("tags", [])[:4]:
        add(value)
    return tags[:10]


def _reason(item):
    video = item["video"]
    speed_label = "recent" if video.get("recent_vph") is not None else "average"
    parts = [f'{item["speed"]:,.0f} views/hour {speed_label} speed']
    if video.get("acceleration") is not None:
        parts.append(f'{float(video["acceleration"]):.1f}x acceleration')
    if video.get("views_per_sub") is not None:
        parts.append(f'{float(video["views_per_sub"]):.1f} views/subscriber')
    if video.get("chart_rank"):
        parts.append(f'chart rank #{video["chart_rank"]}')
    parts.append(f'{float(video.get("age_h") or 0):.1f}h old')
    return " · ".join(parts)


def _make_suggestion(item, index, hashtags):
    topic, video = item["topic"], item["video"]
    hooks = [
        f"{topic}: is trend ke peeche kya hai? 👀",
        f"{topic} itna viral kyun ho raha hai? 🔥",
        f"Kya {topic} sach mein worth the hype hai?",
        f"{topic}: 3 baatein jo aap miss kar rahe ho",
    ]
    title = hooks[(index - 1) % len(hooks)][:95].strip()
    is_short = video.get("kind") == "short"
    format_name = "Shorts" if is_short else "Long video"
    angle = (
        f"'{topic}' par apna original angle banao: pehle 2 seconds mein sawal ya "
        "result dikhao, phir ek clear example aur quick payoff do."
        if is_short else
        f"'{topic}' par original explainer banao: context se shuru karo, "
        "2-3 verifiable points dikhayo, aur end mein apna conclusion do."
    )
    tags = _idea_tags(video, hashtags)
    description = (
        f"{topic} ke trend par ek original breakdown. Is video mein apna "
        "perspective, examples aur verified details share karein.\n\n"
        "Aapka kya view hai? Comments mein batayein.\n\n"
        + " ".join(tags)
    ).strip()
    return {
        "score": item["score"], "topic": topic, "format": format_name,
        "angle": angle, "title": title, "tags": " ".join(tags),
        "description": description, "reason": _reason(item),
        "source_title": video.get("title", ""),
        "source_url": video.get("url", ""),
        "category": video.get("category", ""),
    }


def _search_suggestions(searches):
    if not searches:
        return []
    peak = max((float(row.get("traffic_num") or 0) for row in searches), default=0)
    output = []
    for index, row in enumerate(searches[:IDEA_LIMIT], 1):
        topic = str(row.get("query") or "current search trend").strip()
        traffic = max(0, float(row.get("traffic_num") or 0))
        score = round(100 * log1p(traffic) / log1p(peak)) if peak else 0
        news = (row.get("news") or [{}])[0]
        tags = " ".join(f"#{word}" for word in _tokens(topic)[:4])
        output.append({
            "score": score, "topic": topic, "format": "Shorts idea",
            "angle": f"'{topic}' par ek short, fact-checked explainer ya reaction banayein. "
                     "Search interest ek topic signal hai, video performance ka proof nahi.",
            "title": f"{topic}: log abhi ise kyun search kar rahe hain? 👀"[:95],
            "tags": tags,
            "description": f"{topic} par ek original, fact-checked breakdown.\n\n"
                           f"Aapka kya view hai? Comments mein batayein.\n\n{tags}",
            "reason": f'Google Trends search signal · {row.get("traffic") or "traffic unavailable"}',
            "source_title": topic, "source_url": news.get("url", ""),
            "category": "Google search",
        })
    return output


def build_creator_data(report):
    candidates = _rank_candidates(_video_candidates(report), report.get("hours", 24))
    hashtags = report.get("hashtags", [])
    suggestions, seen = [], set()
    for item in candidates:
        if item["topic_key"] in seen:
            continue
        seen.add(item["topic_key"])
        suggestions.append(_make_suggestion(item, len(suggestions) + 1, hashtags))
        if len(suggestions) >= IDEA_LIMIT:
            break
    if not suggestions:
        suggestions = _search_suggestions(
            sorted(report.get("searches", []),
                   key=lambda row: row.get("traffic_num", 0), reverse=True))
    return {
        "suggestions": suggestions,
        "keywords": _keyword_rows(candidates),
        "hashtags": hashtags[:30],
        "searches": sorted(report.get("searches", []),
                           key=lambda row: row.get("traffic_num", 0), reverse=True)[:15],
        "has_video_data": bool(candidates),
        "generated": report.get("generated", ""),
        "region": report.get("region", ""),
        "hours": report.get("hours", 24),
    }


CSS = """
:root{color-scheme:light;--bg:#f6f6f4;--surface:#fff;--surface-2:#f0f0ed;--border:#e2e2de;
--text:#191919;--muted:#666;--accent:#257de0;--accent-soft:#257de022;--good:#008a17;--bad:#c62828;
--warn-bg:#fff4d6;--warn-text:#7a5200;--soft:var(--accent-soft)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--bg:#111;
--surface:#191919;--surface-2:#222;--border:#2e2e2e;--text:#efefef;--muted:#9c9c9c;--accent:#338ced;
--accent-soft:#338ced33;--good:#0aac23;--bad:#eb6263;--warn-bg:#3a2e10;--warn-text:#f2c46b}}
:root[data-theme="dark"]{color-scheme:dark;--bg:#111;--surface:#191919;--surface-2:#222;--border:#2e2e2e;
--text:#efefef;--muted:#9c9c9c;--accent:#338ced;--accent-soft:#338ced33;--good:#0aac23;--bad:#eb6263;
--warn-bg:#3a2e10;--warn-text:#f2c46b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);
font:15px/1.5 system-ui,-apple-system,"Segoe UI","Noto Sans Devanagari",sans-serif}
a{color:var(--accent)}.wrap{max-width:1180px;margin:auto;padding:24px 18px 60px}
header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
h1{font-size:clamp(25px,4vw,36px);margin:8px 0}.sub,.muted{color:var(--muted)}
.links{display:flex;gap:14px;flex-wrap:wrap}.links a{text-decoration:none}
.mode-switch{padding:5px 10px;border:1px solid var(--accent);border-radius:8px;font-weight:600}
.section-nav{position:sticky;top:0;z-index:3;display:flex;gap:8px;overflow-x:auto;
background:var(--bg);padding:10px 0;border-bottom:1px solid var(--border);
-webkit-overflow-scrolling:touch;scrollbar-width:thin}
.section-nav a,.filter-button,.idea-action{flex:none;min-height:40px;padding:8px 12px;
border:1px solid var(--border);border-radius:999px;background:var(--surface);
color:var(--text);font:inherit;text-decoration:none;cursor:pointer;white-space:nowrap}
.section-nav a:hover,.filter-button:hover,.idea-action:hover{border-color:var(--accent)}
.section-nav a:focus-visible,.filter-button:focus-visible,.idea-action:focus-visible,
summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.section-nav a{color:var(--accent);font-weight:600}
.hero{background:linear-gradient(120deg,#25215e,#635cf0);color:#fff;border-radius:18px;padding:24px;margin:18px 0}
.hero p{max-width:760px;margin:8px 0 0;color:#e3e1ff}.kpis{display:grid;
grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:14px 0 24px}
.kpi,.idea,.panel{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:16px}
.kpi small{display:block;color:var(--muted)}.kpi b{font-size:22px}
h2{font-size:20px;margin:0 0 12px}.section{margin:28px 0;scroll-margin-top:72px}
.ideas{display:grid;gap:10px}
.idea{padding:0;overflow:hidden}.idea[hidden]{display:none}
.idea>summary{list-style:none;cursor:pointer;padding:14px 16px}
.idea>summary::-webkit-details-marker{display:none}
.idea-summary{display:flex;justify-content:space-between;align-items:center;gap:12px}
.idea-summary-main{min-width:0}.idea-summary h3{margin:7px 0 2px;overflow-wrap:anywhere}
.summary-title{display:block;color:var(--muted);overflow-wrap:anywhere}
.expand-hint{display:block;font-size:12px;color:var(--accent);margin-top:5px}
.idea-content{padding:0 16px 16px}
.idea-toolbar{display:flex;align-items:center;justify-content:space-between;gap:10px;
flex-wrap:wrap;margin:12px 0}
.filter-buttons,.idea-actions{display:flex;flex-wrap:wrap;gap:7px}
.filter-button.active{background:var(--accent);border-color:var(--accent);color:#fff}
.idea-count{color:var(--muted);font-size:13px;margin-left:auto}
.idea-head{display:flex;justify-content:space-between;align-items:start;gap:12px}
.pill{display:inline-block;background:var(--soft);color:var(--accent);border-radius:20px;padding:3px 9px;
font-size:12px;font-weight:650;margin-right:6px}.score{text-align:right;white-space:nowrap;color:var(--muted)}
.score b{font-size:24px;color:var(--accent)}.bar{height:7px;background:var(--surface-2);border-radius:9px;overflow:hidden;margin:8px 0 14px}
.bar i{display:block;height:100%;background:var(--accent);border-radius:9px}
.idea h3{margin:8px 0}.why{color:var(--muted);font-size:13px;margin:10px 0}
.angle{background:var(--surface-2);border-left:3px solid var(--accent);padding:10px 12px;border-radius:5px}
.fields{display:grid;grid-template-columns:1fr;gap:10px;margin-top:12px}
.field label{font-size:12px;font-weight:700;color:var(--muted);display:block;margin-bottom:4px}
textarea{width:100%;resize:vertical;min-height:54px;padding:9px;border:1px solid var(--border);
border-radius:8px;font:inherit;color:var(--text);background:var(--surface)}
textarea.long{min-height:88px}.field button{margin-top:5px;border:0;border-radius:7px;
background:var(--soft);color:var(--accent);padding:7px 11px;font:inherit;cursor:pointer}
.tables{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:14px}
.tbl{overflow:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:9px 8px;
border-bottom:1px solid var(--border);vertical-align:top}th{font-size:12px;color:var(--muted)}
.empty{padding:18px;text-align:center;color:var(--muted)}.notice{background:#fff7df;border:1px solid #f1dfa5;
padding:11px 13px;border-radius:10px;color:#664e12}.copy-status{min-height:24px;color:var(--good);font-size:13px}
@media(max-width:600px){.wrap{padding:15px 11px 40px}.hero{padding:18px}
.kpis{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.kpi{padding:11px}
.kpi b{font-size:18px;overflow-wrap:anywhere}.panel{padding:13px}
.idea-toolbar{align-items:stretch}.filter-buttons{flex-wrap:nowrap;overflow-x:auto;padding:3px 1px 7px;
-webkit-overflow-scrolling:touch}.idea-actions{display:grid;grid-template-columns:1fr 1fr}
.idea-action{width:100%;white-space:normal}.idea>summary{padding:12px}
.idea-summary{align-items:flex-start}.score{font-size:13px}.score b{font-size:21px}
.idea-content{padding:0 12px 12px}.section{scroll-margin-top:68px}
.tables{grid-template-columns:minmax(0,1fr)}.field button{min-height:40px}
}
"""

INTERACTIONS = """
document.querySelectorAll('[data-copy]').forEach(button=>button.addEventListener('click',async()=>{
 const text=document.getElementById(button.dataset.copy).value;
 const status=document.getElementById('copy-status');
 try{await navigator.clipboard.writeText(text);status.textContent='Copied to clipboard.'}
 catch{status.textContent='Copy nahi hua; text select karke manually copy karein.'}
}));
const ideaCards=[...document.querySelectorAll('details.idea')];
const ideaCount=document.querySelector('#idea-count');
document.querySelectorAll('[data-idea-filter]').forEach(button=>button.addEventListener('click',()=>{
 const filter=button.dataset.ideaFilter;
 let shown=0;
 ideaCards.forEach(card=>{
  const visible=filter==='all'||card.dataset.format===filter;
  card.hidden=!visible;
  if(!visible)card.open=false;
  if(visible)shown++;
 });
 document.querySelectorAll('[data-idea-filter]').forEach(item=>{
  const active=item===button;
  item.classList.toggle('active',active);
  item.setAttribute('aria-pressed',String(active));
 });
 ideaCount.textContent=`${shown} idea${shown===1?'':'s'}`;
}));
document.querySelectorAll('[data-idea-expand]').forEach(button=>button.addEventListener('click',()=>{
 const open=button.dataset.ideaExpand==='open';
 ideaCards.filter(card=>!card.hidden).forEach(card=>card.open=open);
}));
"""


def _cell(value):
    return escape(str(value if value is not None else ""))


def _safe_url(value):
    url = str(value or "")
    parsed = urlparse(url)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""
    return escape(url, quote=True)


def _rows_table(rows, headers, fields):
    if not rows:
        return '<p class="empty">Is report mein is data ke liye entries nahi hain.</p>'
    head = "".join(f"<th>{_cell(label)}</th>" for label in headers)
    body = "".join("<tr>" + "".join(
        f"<td>{_cell(row.get(field, ''))}</td>" for field in fields) + "</tr>"
        for row in rows)
    return f'<div class="tbl"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def _suggestion_cards(suggestions):
    if not suggestions:
        return '<div class="panel empty">Abhi recommendations banane ke liye report data nahi mila.</div>'
    cards = []
    for index, idea in enumerate(suggestions, 1):
        title_id, tags_id, desc_id = f"title-{index}", f"tags-{index}", f"description-{index}"
        source_url = _safe_url(idea.get("source_url"))
        reference = (f'<a href="{source_url}" target="_blank" '
                     f'rel="noopener">Trend reference: {_cell(idea["source_title"])}</a>'
                     if source_url else
                     f'<span class="muted">Trend reference: {_cell(idea["source_title"])}</span>')
        fields = [
            ("Suggested title", title_id, idea["title"], False),
            ("Suggested tags / hashtags", tags_id, idea["tags"], False),
            ("Suggested description", desc_id, idea["description"], True),
        ]
        field_html = "".join(
            f'<div class="field"><label for="{field_id}">{label}</label>'
            f'<textarea id="{field_id}" class="{"long" if is_long else ""}" readonly>'
            f'{_cell(value)}</textarea><button type="button" data-copy="{field_id}">'
            f'Copy {label.lower()}</button></div>'
            for label, field_id, value, is_long in fields)
        cards.append(
            f'<details class="idea" data-format="{_cell(idea["format"])}">'
            f'<summary><div class="idea-summary"><div class="idea-summary-main">'
            f'<span class="pill">Idea {index}</span><span class="pill">{_cell(idea["format"])}</span>'
            f'<h3>{_cell(idea["topic"])}</h3>'
            f'<span class="summary-title">{_cell(idea["title"])}</span>'
            f'<span class="expand-hint">Tap to see idea details</span></div>'
            f'<div class="score"><b>{idea["score"]}</b>/100<small> trend match</small></div>'
            f'</div></summary><div class="idea-content">'
            f'<div class="bar" aria-label="Trend match score {idea["score"]} out of 100">'
            f'<i style="width:{idea["score"]}%"></i></div>'
            f'<p class="angle">{_cell(idea["angle"])}</p>'
            f'<p class="why"><b>Report signals:</b> {_cell(idea["reason"])} · '
            f'{_cell(idea["category"])}</p><p>{reference}</p>'
            f'<div class="fields">{field_html}</div></div></details>')
    return "".join(cards)


def _idea_controls(suggestions):
    formats = list(dict.fromkeys(idea["format"] for idea in suggestions))
    buttons = ['<button type="button" class="filter-button active" '
               'data-idea-filter="all" aria-pressed="true">All ideas</button>']
    buttons.extend(
        f'<button type="button" class="filter-button" data-idea-filter="{_cell(name)}" '
        f'aria-pressed="false">{_cell(name)}</button>' for name in formats)
    return (
        f'<div class="idea-toolbar"><div class="filter-buttons">{"".join(buttons)}</div>'
        f'<div class="idea-actions"><button type="button" class="idea-action" '
        f'data-idea-expand="open">Expand visible</button>'
        f'<button type="button" class="idea-action" data-idea-expand="close">Collapse visible</button></div>'
        f'<span class="idea-count" id="idea-count">{len(suggestions)} ideas</span></div>')


def write_html(report, path, report_link="", history_link=""):
    data = build_creator_data(report)
    top_topic = data["suggestions"][0]["topic"] if data["suggestions"] else "—"
    top_hashtag = data["hashtags"][0]["tag"] if data["hashtags"] else "—"
    if data["has_video_data"]:
        note = ("Score report ke relative speed, acceleration, recency, views/subscriber, "
                "engagement aur chart rank signals ka weighted match hai; viral hone ki probability "
                "ya guarantee nahi.")
    else:
        note = ("YouTube video data is report mein nahi hai. Neeche ke ideas Google search interest "
                "par based hain; YouTube performance ke liye Actions report mein API key configured honi chahiye.")
    report_time = ""
    if data["generated"]:
        report_time = datetime.fromisoformat(data["generated"]).astimezone(IST).strftime(
            "%d %b %Y, %I:%M %p IST")
    links = []
    if report_link:
        links.append(f'<a class="mode-switch" href="{escape(report_link, quote=True)}">'
                     "🔁 Switch to Analytics</a>")
    if history_link:
        links.append(f'<a href="{escape(history_link, quote=True)}">📅 Date-wise reports</a>')
    link_html = " · ".join(links)
    keywords_html = _rows_table(data["keywords"],
                                ("Keyword / video tag", "Videos using it", "Combined views/hour"),
                                ("label", "videos", "vph"))
    hashtags_html = _rows_table(data["hashtags"],
                                ("Hashtag", "Shorts using it", "Combined views/hour"),
                                ("tag", "videos", "vph"))
    searches_html = _rows_table(data["searches"],
                                ("Google search topic", "Approx. traffic"),
                                ("query", "traffic"))
    section_nav = (
        '<nav class="section-nav" aria-label="Creator Mode sections">'
        '<a href="#ideas">💡 Ideas</a><a href="#keywords">#️⃣ Keywords &amp; hashtags</a>'
        '<a href="#searches">🔍 Google search interest</a></nav>')
    html = f"""<!doctype html><html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Creator Mode · {_cell(data["region"])}</title><style>{CSS}</style></head>
<body><main class="wrap"><header><div><span class="pill">TRENDSCOPE · CREATOR MODE</span>
<h1>Trend se creator ideas</h1><p class="sub">{_cell(data["region"])} · {_cell(report_time)}
  · Last {_cell(data["hours"])}h report</p></div><nav class="links">{link_html}</nav></header>
{section_nav}
<section class="hero"><h2>Trend ko apne original angle mein badlo</h2><p>{_cell(note)}
 Ideas current report se rank hote hain. Reference ko copy karne ke bajaye apna perspective aur verified details add karein.</p></section>
<section class="kpis"><div class="kpi"><small>Creator ideas</small><b>{len(data["suggestions"])}</b></div>
<div class="kpi"><small>Top topic signal</small><b>{_cell(top_topic)}</b></div>
<div class="kpi"><small>Top ranked hashtag</small><b>{_cell(top_hashtag)}</b></div></section>
<p id="copy-status" class="copy-status" aria-live="polite"></p>
<section class="section" id="ideas"><h2>Ranked video suggestions</h2>
<p class="sub">Har card mein concept, trend signals, suggested title, tags aur description hain.</p>
{_idea_controls(data["suggestions"])}
<div class="ideas">{_suggestion_cards(data["suggestions"])}</div></section>
<section class="section" id="keywords"><h2>Rank mein upar keywords aur hashtags</h2>
<div class="tables"><div class="panel"><h3>Video titles / tags se keywords</h3>{keywords_html}</div>
<div class="panel"><h3>Trending hashtags</h3>{hashtags_html}</div></div></section>
<section class="section" id="searches"><div class="panel"><h2>Google search interest</h2>
<p class="sub">Yeh search topic signal hai; video-ranking data nahi.</p>{searches_html}</div></section>
<footer class="sub">Suggestions trend data se bane starting points hain. Title, claims, tags aur description publish karne se pehle verify aur personalize karein.</footer>
</main><script>{INTERACTIONS}</script></body></html>"""
    path.write_text(html, encoding="utf-8")
