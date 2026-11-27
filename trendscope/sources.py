"""Free, key-less trend sources outside YouTube."""
import re
import time
import xml.etree.ElementTree as ET

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; TrendScope/1.0)"}
TRENDS_RSS = "https://trends.google.com/trending/rss"
HT = "{https://trends.google.com/trending/rss}"
APPLE = "https://rss.marketingtools.apple.com/api/v2/{country}/music/most-played/{n}/songs.json"


def _clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()


def _traffic_num(text):
    """'20K+' -> 20000, '1M+' -> 1000000."""
    m = re.match(r"([\d.,]+)\s*([KMB]?)", (text or "").upper())
    if not m:
        return 0
    n = float(m.group(1).replace(",", ""))
    return int(n * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m.group(2)])


def google_trends(region):
    """Google search trends (roughly last 24h) for a country."""
    r = requests.get(TRENDS_RSS, params={"geo": region}, headers=HEADERS, timeout=20)
    r.raise_for_status()
    out = []
    for item in ET.fromstring(r.content).iter("item"):
        title = _clean(item.findtext("title"))
        if not title:
            continue
        news = [{"title": _clean(n.findtext(f"{HT}news_item_title")),
                 "url": _clean(n.findtext(f"{HT}news_item_url")),
                 "source": _clean(n.findtext(f"{HT}news_item_source"))}
                for n in item.findall(f"{HT}news_item")][:3]
        traffic = _clean(item.findtext(f"{HT}approx_traffic"))
        out.append({"query": title, "traffic": traffic,
                    "traffic_num": _traffic_num(traffic),
                    "started": _clean(item.findtext("pubDate")),
                    "news": [n for n in news if n["title"]]})
    out.sort(key=lambda t: t["traffic_num"], reverse=True)
    return out


def apple_music(region, n=50):
    """Apple Music 'most played' songs chart for a country."""
    # this feed is often slow and sometimes returns 502/504 -> retry
    for attempt in range(3):
        try:
            r = requests.get(APPLE.format(country=region.lower(), n=n),
                             headers=HEADERS, timeout=60)
            r.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(5)
    songs = r.json().get("feed", {}).get("results", [])
    return [{"rank": i + 1, "song": s.get("name", ""), "artist": s.get("artistName", ""),
             "released": s.get("releaseDate", ""), "url": s.get("url", ""),
             "art": s.get("artworkUrl100", "")}
            for i, s in enumerate(songs)]
