"""Turn raw API items into comparable growth numbers.

views_per_hour (VPH)  = views / hours since upload (average speed)
recent_vph            = views gained per hour since the previous run
                        (real "abhi kitni tezi se badh rahi hai")
engagement %          = (likes + comments) / views
views/subs            = views compared to the channel's subscribers
                        (high = video is spreading beyond its own audience)
growth score          = recent_vph if known, else VPH  (used for ranking)
"""
import re
from collections import Counter
from datetime import datetime

DUR = re.compile(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")
HASHTAG = re.compile(r"#([\wऀ-ॿ]+)", re.UNICODE)
GENERIC_TAGS = {"shorts", "short", "youtubeshorts", "ytshorts", "viral", "trending",
                "shortsfeed", "shortvideo", "viralshorts", "explore", "fyp",
                "shortsvideo", "trendingshorts", "viralvideo", "youtube", "foryou"}


def seconds(iso):
    m = DUR.fullmatch(iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def _int(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return 0


def _embed_ratio(player):
    """height/width of the embed; >1 means vertical video."""
    try:
        return int(player["embedHeight"]) / int(player["embedWidth"])
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


def classify(dur, ratio, title, desc, short_max):
    if dur == 0:
        return "live"
    if dur > short_max:
        return "long"
    if ratio is not None:
        return "short" if ratio >= 0.95 else "long"     # vertical/square = Short
    tagged = "#short" in f"{title} {desc}".lower()
    return "short" if dur <= 60 or tagged else "long"


def parse(item, now, categories, short_max):
    sn, st = item.get("snippet", {}), item.get("statistics", {})
    dur = seconds(item.get("contentDetails", {}).get("duration"))
    published = datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
    age_h = max((now - published).total_seconds() / 3600, 0.25)
    views, likes, comments = (_int(st.get(k)) for k in
                              ("viewCount", "likeCount", "commentCount"))
    title, desc = sn.get("title", ""), sn.get("description", "")
    kind = "live" if sn.get("liveBroadcastContent") in ("live", "upcoming") else \
        classify(dur, _embed_ratio(item.get("player", {})), title, desc, short_max)
    thumbs = sn.get("thumbnails", {})
    thumb = (thumbs.get("medium") or thumbs.get("default") or {}).get("url", "")
    cat_id = sn.get("categoryId", "")
    return {
        "id": item["id"], "title": title, "channel": sn.get("channelTitle", ""),
        "channel_id": sn.get("channelId", ""), "published": published.isoformat(),
        "age_h": round(age_h, 1), "duration_s": dur, "kind": kind,
        "category_id": cat_id, "category": categories.get(cat_id, cat_id),
        "language": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "",
        "views": views, "likes": likes, "comments": comments,
        "vph": round(views / age_h),
        "engagement": round((likes + comments) * 100 / views, 2) if views else 0.0,
        "tags": sn.get("tags", [])[:15],
        "all_tags": sn.get("tags", []),
        "description": desc[:3000],
        "hashtags": [h.lower() for h in HASHTAG.findall(f"{title} {desc}")][:20],
        "thumb": thumb,
        "url": f"https://www.youtube.com/{'shorts/' if kind == 'short' else 'watch?v='}{item['id']}",
        "subs": None, "views_per_sub": None,
        "recent_vph": None, "acceleration": None,
        "sources": set(), "chart_rank": None, "chart_prev_rank": None,
    }


def add_growth(videos, previous, now):
    for v in videos:
        prev = previous.get(v["id"])
        if not prev:
            continue
        ts, old_views = prev
        hours = (now - ts).total_seconds() / 3600
        if hours <= 0 or v["views"] < old_views:
            continue
        v["recent_vph"] = round((v["views"] - old_views) / hours)
        # >1 = speeding up compared to its own average, <1 = slowing down
        v["acceleration"] = round(v["recent_vph"] / v["vph"], 2) if v["vph"] else None


def add_channel_reach(videos, subs):
    for v in videos:
        s = subs.get(v["channel_id"])
        v["subs"] = s
        if s:
            v["views_per_sub"] = round(v["views"] / s, 2)


def score(v):
    return v["recent_vph"] if v["recent_vph"] is not None else v["vph"]


def hashtag_table(videos, top=40):
    count, views = Counter(), Counter()
    for v in videos:
        for h in set(v["hashtags"]):
            if h in GENERIC_TAGS or h.isdigit():
                continue
            count[h] += 1
            views[h] += v["vph"]
    rows = [{"tag": f"#{h}", "videos": c, "vph": views[h]} for h, c in count.items() if c >= 2]
    rows.sort(key=lambda r: (r["videos"], r["vph"]), reverse=True)
    return rows[:top]


def norm(text):
    return re.sub(r"[^\wऀ-ॿ]+", " ", (text or "").lower()).strip()


def match_songs(songs, videos):
    """Mark Apple Music chart songs that also appear in YouTube titles."""
    for s in songs:
        # 'Veezha Veera (From "OM") [Tamil]' -> 'veezha veera'
        name = norm(re.sub(r"\s*[\(\[].*$", "", s["song"]) or s["song"])
        hits = [v for v in videos if len(name) >= 4 and f" {name} " in f" {norm(v['title'])} "]
        s["yt_videos"] = len(hits)
        s["yt_vph"] = sum(v["vph"] for v in hits)
        s["yt_top"] = max(hits, key=lambda v: v["vph"])["url"] if hits else ""
    return songs
