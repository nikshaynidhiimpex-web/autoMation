"""What is trending right now in India — used only as TOPIC INSPIRATION.

We never download, clip or re-upload anyone else's video. Re-uploading other
creators' clips gets Content ID claims / copyright strikes and is rejected for
monetization under YouTube's "reused content" policy. Instead, Gemini picks a
trend and makes an ORIGINAL fact Short connected to it.

Sources (both free):
  1. Google Trends daily searches RSS (no key)
  2. YouTube "mostPopular" chart for the region (uses the existing OAuth token,
     1 quota unit per call)

Environment:
  TRENDING_REGION   ISO country code, default IN
  USE_TRENDING=0    switch trends off completely
"""
import re
import xml.etree.ElementTree as ET

import requests

from .common import env

TRENDS_RSS = "https://trends.google.com/trending/rss"
HT_NS = "{https://trends.google.com/trending/rss}"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ShortsTopicBot/1.0)"}

# Topics a facts channel should stay away from (policy, accuracy, advertiser-safety).
BLOCKED = re.compile(
    r"\b(death|dies|died|dead|killed|murder|rape|accident|crash|blast|attack|"
    r"terror|war|riot|suicide|arrest|scam|election|bjp|congress|modi|court|petition|row|controversy|protest|police|fir|"
    r"vote|poll result|lottery|satta|matka|leak|mms|viral video|bigg boss)\b"
    r"|मौत|हत्या|हादसा|दुर्घटना|हमला|चुनाव|गिरफ्तार", re.I)

# YouTube categories that never make good fact topics (music videos, film
# trailers, gaming streams, news, sports matches are mostly someone's IP / news).
SKIP_YT_CATEGORIES = {"10", "20", "24", "25", "17", "1", "43", "44"}


def _clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()


def google_trends(region):
    r = requests.get(TRENDS_RSS, params={"geo": region}, headers=HEADERS, timeout=20)
    r.raise_for_status()
    out = []
    for item in ET.fromstring(r.content).iter("item"):
        title = _clean(item.findtext("title"))
        traffic = _clean(item.findtext(f"{HT_NS}approx_traffic"))
        news = [_clean(n.findtext(f"{HT_NS}news_item_title"))
                for n in item.findall(f"{HT_NS}news_item")][:2]
        if title:
            out.append({"source": "Google Trends", "title": title,
                        "traffic": traffic, "context": " / ".join(n for n in news if n)})
    return out


def youtube_trending(yt, region):
    res = yt.videos().list(part="snippet,statistics", chart="mostPopular",
                           regionCode=region, maxResults=50).execute()
    out = []
    for v in res.get("items", []):
        sn = v.get("snippet", {})
        if sn.get("categoryId") in SKIP_YT_CATEGORIES:
            continue
        out.append({"source": "YouTube Trending", "title": _clean(sn.get("title")),
                    "traffic": f"{int(v.get('statistics', {}).get('viewCount', 0)):,} views",
                    "context": ", ".join(sn.get("tags", [])[:6])})
    return out


def fetch(yt=None, limit=25):
    """Return a list of safe trending signals (may be empty; never raises)."""
    if env("USE_TRENDING", "1") != "1":
        return []
    region = env("TRENDING_REGION", "IN").upper()
    signals = []
    try:
        signals += google_trends(region)
    except Exception as error:
        print("GOOGLE TRENDS skipped:", str(error)[:200])
    if yt is not None:
        try:
            signals += youtube_trending(yt, region)
        except Exception as error:
            print("YOUTUBE TRENDING skipped:", str(error)[:200])

    safe, seen = [], set()
    for s in signals:
        key = s["title"].lower()
        if key in seen or BLOCKED.search(f"{s['title']} {s['context']}"):
            continue
        seen.add(key)
        safe.append(s)
    safe = safe[:limit]
    print(f"TRENDING: {len(safe)} safe signals from {len(signals)} ({region})")
    return safe


def to_prompt(signals):
    if not signals:
        return ""
    lines = "\n".join(
        f"- [{s['source']}] {s['title']}"
        + (f" ({s['traffic']})" if s["traffic"] else "")
        + (f" — {s['context'][:140]}" if s["context"] else "")
        for s in signals)
    return f"""
TRENDING IN INDIA RIGHT NOW (topic inspiration only):
{lines}

HOW TO USE TRENDS
- If one of these trends connects naturally to a timeless, verifiable fact
  (the science, history, geography or technology behind it), build today's
  Short around that fact and mention the trend in the hook. Example: a cricket
  final is trending -> "cricket ball swing ke peeche ka science".
- Do NOT report news. Your knowledge may be outdated: never state scores,
  results, dates, statements or events about the trend itself. Only explain
  the evergreen fact behind it.
- No real people's private lives, no politics, no tragedies, no film/music
  plot summaries. Never copy another video's title.
- If no trend fits these rules, ignore the list and set "trend_used" to "none".
"""
