"""Public channel performance summaries and metadata recommendations."""
import re
import statistics
from datetime import datetime, timezone
from html import escape
from urllib.parse import quote

from .navigation import TABS_CSS, app_tabs
from .youtube import YouTubeError

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "the", "this", "to", "with",
    "your", "new", "official", "video", "short", "shorts", "viral", "trending",
    "hai", "hain", "ka", "ki", "ke", "ko", "mein", "se", "par", "aur", "ye",
    "wo", "ab", "bhi", "ek",
}
WORD_RE = re.compile(r"[\wऀ-ॿ]+", re.UNICODE)


def unavailable(channel_identifier="", message=""):
    return {
        "channel_identifier": channel_identifier,
        "channel": None,
        "videos": [],
        "recommendations": [],
        "message": message,
    }


def _integer(value):
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _words(text):
    return [word.lower() for word in WORD_RE.findall(text or "")
            if len(word) > 2 and word.lower() not in STOP_WORDS]


def analyse(client, channel_identifier, report):
    channel = client.channel(channel_identifier)
    uploads_id = channel.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    if not uploads_id:
        raise YouTubeError(f"No public uploads playlist found for {channel_identifier}.")
    ids = client.playlist_videos(uploads_id, pages=2)
    raw_videos = client.videos(ids)
    now = datetime.now(timezone.utc)
    videos = []
    for item in raw_videos:
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        try:
            published = datetime.fromisoformat(
                snippet["publishedAt"].replace("Z", "+00:00"))
        except (KeyError, ValueError):
            continue
        age_days = max((now - published).total_seconds() / 86400, 0.25)
        views = _integer(stats.get("viewCount"))
        likes = _integer(stats.get("likeCount"))
        comments = _integer(stats.get("commentCount"))
        videos.append({
            "id": item.get("id", ""),
            "title": snippet.get("title", ""),
            "description": snippet.get("description", ""),
            "published": published.isoformat(),
            "views": views,
            "likes": likes,
            "comments": comments,
            "views_per_day": round(views / age_days),
            "engagement": round((likes + comments) * 100 / views, 2) if views else 0,
            "tags": snippet.get("tags", []),
        })
    videos.sort(key=lambda video: video["published"], reverse=True)

    top = sorted(videos, key=lambda video: video["views_per_day"], reverse=True)[:5]
    median_views_per_day = round(statistics.median(
        video["views_per_day"] for video in videos)) if videos else 0
    title_words = []
    tags = []
    for video in top:
        title_words.extend(_words(video["title"]))
        tags.extend(tag.strip().lstrip("#").lower() for tag in video["tags"] if tag.strip())
    trend_tags = [row.get("tag", "").lstrip("#").lower()
                  for row in report.get("hashtags", [])[:8]]
    trend_topics = [row.get("query", "") for row in report.get("searches", [])[:5]]
    keywords = []
    for value in title_words + tags + trend_tags:
        if value and value not in keywords:
            keywords.append(value)
        if len(keywords) == 12:
            break
    best = top[0] if top else None
    topic = trend_topics[0] if trend_topics else (
        best["title"] if best else "dosti aur zindagi")
    title_topic = topic[:55].strip().rstrip(".,!?")
    suggested_title = f"{title_topic.title()} par 4-Line Hinglish Shayari"
    suggested_description = (
        f"Aaj ki Hinglish Shayari: {topic}. "
        "Agar ye lines aapko apni si lagi hon, apni feeling comments mein share karein. "
        "Aur original Shayari ke liye channel follow karein.")
    suggested_tags = keywords[:8] or ["shayari", "hinglishshayari", "hindipoetry"]
    recommendations = []
    if best:
        recommendations.append(
            f"Title: '{best['title']}' is currently your strongest public video "
            f"({best['views_per_day']:,} views/day). Keep its proven topic, but use a fresh, "
            "specific emotional hook for the next Shayari.")
    if keywords:
        recommendations.append(
            "Tags: use only the most relevant channel terms and trend overlap: "
            + ", ".join(f"#{word}" for word in keywords[:8]) + ".")
    recommendations.append(
        "Description: put the central emotion/topic in the first sentence, add a short "
        "context line, then one clear comment/subscription prompt; avoid unrelated tags.")
    if videos and median_views_per_day:
        latest = videos[0]
        recommendations.append(
            f"Improve the next upload by comparing it with your recent baseline "
            f"({median_views_per_day:,} views/day median). Your newest video is at "
            f"{latest['views_per_day']:,} views/day so far; public data cannot reveal retention "
            "or impressions, so review those privately in YouTube Studio.")
    elif not videos:
        recommendations.append(
            "No public uploads were returned. Confirm the channel's videos are public and "
            "the configured channel identifier is correct.")

    return {
        "channel_identifier": channel_identifier,
        "channel": {
            "id": channel.get("id", ""),
            "title": channel.get("snippet", {}).get("title", ""),
            "url": f"https://www.youtube.com/channel/{quote(channel.get('id', ''), safe='')}",
            "subscribers": _integer(channel.get("statistics", {}).get("subscriberCount")),
            "views": _integer(channel.get("statistics", {}).get("viewCount")),
            "video_count": _integer(channel.get("statistics", {}).get("videoCount")),
            "hidden_subscribers": channel.get("statistics", {}).get(
                "hiddenSubscriberCount", False),
        },
        "videos": videos,
        "top_videos": top,
        "median_views_per_day": median_views_per_day,
        "keywords": keywords,
        "trend_topics": trend_topics,
        "suggested_title": suggested_title,
        "suggested_description": suggested_description,
        "suggested_tags": suggested_tags,
        "recommendations": recommendations,
        "message": "",
    }


def write_html(data, path, report_link, shayari_link, personal_link):
    tabs = app_tabs("personal", report_link, shayari_link, personal_link)
    channel = data.get("channel")
    if channel:
        subscriber_label = ("Hidden" if channel["hidden_subscribers"]
                            else f'{channel["subscribers"]:,}')
        summary = (
            f'<section class="summary"><article><small>Subscribers</small><b>{subscriber_label}</b></article>'
            f'<article><small>Channel views</small><b>{channel["views"]:,}</b></article>'
            f'<article><small>Public uploads reviewed</small><b>{len(data["videos"])}</b></article>'
            f'<article><small>Recent median views/day</small><b>{data["median_views_per_day"]:,}</b></article></section>'
            f'<h2>{escape(channel["title"])}</h2><p><a href="{escape(channel["url"], quote=True)}" '
            'target="_blank" rel="noopener">Open YouTube channel</a></p>')
        insights = "".join(f"<li>{escape(text)}</li>" for text in data["recommendations"])
        rows = "".join(
            "<tr>"
            f'<td><a href="https://www.youtube.com/watch?v={quote(video["id"], safe="")}" '
            f'target="_blank" rel="noopener">{escape(video["title"])}</a></td>'
            f'<td>{video["views"]:,}</td><td>{video["views_per_day"]:,}</td>'
            f'<td>{video["engagement"]:.2f}%</td><td>{escape(", ".join(video["tags"][:6]))}</td>'
            "</tr>" for video in data["videos"][:30])
        copy_fields = (
            ("Suggested title", "suggested-title", data["suggested_title"]),
            ("Suggested description", "suggested-description", data["suggested_description"]),
            ("Suggested tags", "suggested-tags", ", ".join(data["suggested_tags"])),
        )
        copy_html = "".join(
            f'<label for="{field_id}">{label}</label>'
            f'<textarea id="{field_id}" readonly>{escape(value)}</textarea>'
            f'<button type="button" data-copy="{field_id}">Copy {label.lower()}</button>'
            for label, field_id, value in copy_fields)
        suggested_tags_attr = escape(",".join(data["suggested_tags"]), quote=True)
        trend_topics_attr = escape(",".join(data["trend_topics"]), quote=True)
        content = (
            f'{summary}<section class="panel"><h2>Next video ke liye suggestions</h2>'
            f'<div class="copy-fields">{copy_html}<p id="copy-status" aria-live="polite"></p></div>'
            f'<ul>{insights}</ul><p class="muted">Public views, likes, comments, titles aur tags '
            "par based. Viral hone ki guarantee nahi; public API retention aur impressions nahi dikhata.</p>"
            f'</section><section class="panel draft-review" data-tags="{suggested_tags_attr}" '
            f'data-topics="{trend_topics_attr}"><h2>Upload se pehle apna draft review karein</h2>'
            '<label for="draft-title">Video title</label><input id="draft-title" maxlength="120">'
            '<label for="draft-description">Description</label><textarea id="draft-description"></textarea>'
            '<label for="draft-tags">Tags (comma separated)</label><input id="draft-tags">'
            '<button id="review-draft" type="button">Review draft</button>'
            '<div id="draft-result" aria-live="polite"></div>'
            '<p class="muted">Yeh simple local checks hain, virality score ya guarantee nahi.</p>'
            f'</section><section class="panel"><h2>Recent public videos</h2><div class="table-wrap">'
            f'<table><thead><tr><th>Title</th><th>Views</th><th>Views/day</th>'
            f'<th>Engagement</th><th>Current tags</th></tr></thead><tbody>{rows}</tbody></table></div></section>')
    else:
        message = data.get("message") or (
            "Public channel stats ke liye .env mein YOUTUBE_API_KEY aur YOUTUBE_CHANNEL "
            "(channel URL, @handle, ya channel ID) set karein. Is feature ko OAuth ya upload "
            "permission nahi chahiye.")
        content = f'<section class="panel notice">{escape(message)}</section>'
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Personal Analytics</title><style>{TABS_CSS}
:root{{--bg:#f6f7fb;--surface:#fff;--border:#e1e4eb;--text:#1b1d24;--muted:#626879;--accent:#5d5fef}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,sans-serif}}
main{{max-width:1100px;margin:auto;padding:22px 16px 60px}}h1{{margin:8px 0}}h2{{font-size:19px}}
.muted,small{{color:var(--muted)}}.summary{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:20px 0}}
.summary article,.panel{{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:15px}}
.summary small,.summary b{{display:block}}.summary b{{font-size:22px;margin-top:5px}}
.panel{{margin:16px 0}}.notice{{border-color:#e1bb55;background:#fff9e8}}.table-wrap{{overflow:auto}}
.copy-fields label,.draft-review label{{display:block;font-weight:600;margin:12px 0 4px}}
.copy-fields textarea,.draft-review textarea,.draft-review input{{display:block;width:100%;min-height:42px;padding:9px;border:1px solid var(--border);border-radius:8px;font:inherit}}
.copy-fields button,.draft-review button{{margin:5px 0 10px;padding:7px 10px;border:0;border-radius:7px;background:var(--accent);color:white;cursor:pointer}}
.draft-review textarea{{min-height:100px}}.draft-review ul{{padding-left:22px}}
table{{border-collapse:collapse;width:100%;min-width:700px}}th,td{{padding:9px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}}
a{{color:var(--accent)}}@media(max-width:600px){{main{{padding:14px 10px 40px}}}}
 </style></head><body><main><span class="muted">TRENDSCOPE · PUBLIC DATA ONLY</span>
<h1>Personal Analytics</h1><p class="muted">Channel-title, description, tags aur public performance suggestions.</p>
{tabs}{content}</main><script>document.querySelectorAll('[data-copy]').forEach(button=>button.addEventListener('click',async()=>{{
const field=document.getElementById(button.dataset.copy),status=document.getElementById('copy-status');
try{{await navigator.clipboard.writeText(field.value);status.textContent='Copied to clipboard.'}}
catch{{status.textContent='Copy nahi hua; text manually copy karein.'}}
}}));
const review=document.getElementById('review-draft');if(review)review.addEventListener('click',()=>{{
const panel=document.querySelector('.draft-review'),title=document.getElementById('draft-title').value.trim();
const description=document.getElementById('draft-description').value.trim();
const tags=document.getElementById('draft-tags').value.split(',').map(tag=>tag.trim().replace(/^#/, '').toLowerCase()).filter(Boolean);
const suggested=panel.dataset.tags.split(',').map(tag=>tag.trim().toLowerCase()).filter(Boolean);
const topics=panel.dataset.topics.split(',').map(topic=>topic.trim().toLowerCase()).filter(Boolean);
const text=(title+' '+description+' '+tags.join(' ')).toLowerCase(),tips=[];
if(!title)tips.push('Title add karein, phir review karein.');
else if(title.length>100)tips.push('Title 100 characters se chhota karein.');
else if(title.length<25)tips.push('Title ko thoda specific banayein; emotion ya clear topic dikhayein.');
else tips.push('Title length theek hai; opening words mein sabse strong hook rakhein.');
if(!description)tips.push('Description ki pehli line mein video ka topic/emotion likhein.');
else if(description.length<100)tips.push('Description mein 1-2 useful lines aur ek natural call-to-action jodein.');
else tips.push('Description maujood hai; pehli line ko clear aur relevant rakhein.');
if(!tags.length)tips.push('Relevant tags add karein, unrelated trending tags se bachein.');
else{{const overlap=tags.filter(tag=>suggested.includes(tag));tips.push(overlap.length?
'Channel/trend suggestions se match: '+overlap.join(', '):
'Tags ko channel ke relevant terms se match karein: '+suggested.slice(0,5).join(', ')+'.')}}
if(topics.length&&!topics.some(topic=>text.includes(topic)))tips.push('Trend topic naturally fit hota ho tabhi add karein: '+topics[0]+'.');
const result=document.getElementById('draft-result'),list=document.createElement('ul');
tips.forEach(tip=>{{const item=document.createElement('li');item.textContent=tip;list.appendChild(item)}});
result.replaceChildren(list);
}});</script></body></html>"""
    path.write_text(html, encoding="utf-8")
