"""Collect everything for one region and build the analysis lists."""
import statistics
from datetime import timedelta

from . import demo, metrics, sources
from .config import env
from .youtube import YouTube, YouTubeError

MUSIC = "10"

# name -> search.list filters. Each page = 100 quota units.
SEARCHES = {
    "new_shorts": {"duration": "short"},     # < 4 min (we re-check real Shorts)
    "new_medium": {"duration": "medium"},    # 4-20 min
    "new_long":   {"duration": "long"},      # > 20 min
    "new_music":  {"category": MUSIC},
}


def _try(warnings, label, fn, default):
    try:
        return fn()
    except (YouTubeError, Exception) as e:   # one failed source must not stop the run
        warnings.append(f"{label}: {str(e)[:220]}")
        print(f"  ! {label} skipped: {str(e)[:160]}")
        return default


def analyse(cfg, region, store, now):
    warnings = []
    since = now - timedelta(hours=cfg.hours)
    result = {"region": region, "generated": now.isoformat(), "hours": cfg.hours,
              "language": cfg.lang_for(region) or "any", "warnings": warnings}

    print(f"[{region}] Google Trends + Apple Music ...")
    result["searches"] = _try(warnings, "Google Trends",
                              lambda: sources.google_trends(region), [])
    songs = _try(warnings, "Apple Music chart", lambda: sources.apple_music(region), [])

    yt = None
    if cfg.api_key:
        yt = YouTube(cfg.api_key)
    else:
        warnings.append("YOUTUBE_API_KEY set nahi hai - YouTube analysis skip hua. README dekho.")
    use_demo = yt is None and env("DEMO_DATA", "1") != "0"
    if use_demo:   # report mein bada DEMO banner already dikhta hai
        warnings.pop()
    result["demo"] = use_demo

    videos, chart_ids, music_chart_ids, found = [], [], [], {}
    if yt:
        print(f"[{region}] YouTube trending charts ...")
        cats = _try(warnings, "Categories", lambda: yt.categories(region), {})
        chart_ids = _try(warnings, "Trending chart", lambda: yt.chart(region, pages=4), [])
        music_chart_ids = _try(warnings, "Music chart",
                               lambda: yt.chart(region, category=MUSIC), [])
        after = since.isoformat().replace("+00:00", "Z")
        for name, f in SEARCHES.items():
            print(f"[{region}] Search: {name} (last {cfg.hours}h) ...")
            found[name] = _try(warnings, f"Search {name}", lambda f=f: yt.search(
                region, after, pages=cfg.search_pages, language=cfg.lang_for(region), **f), [])

        all_ids = list(dict.fromkeys(chart_ids + music_chart_ids
                                     + [i for ids in found.values() for i in ids]))
        print(f"[{region}] Details for {len(all_ids)} videos ...")
        raw = _try(warnings, "Video details", lambda: yt.videos(all_ids), [])
        videos = [metrics.parse(r, now, cats, cfg.short_max_seconds) for r in raw]

        subs = _try(warnings, "Channel subscribers",
                    lambda: yt.channels([v["channel_id"] for v in videos]), {})
        metrics.add_channel_reach(videos, subs)
        metrics.add_growth(videos, store.previous_snapshots([v["id"] for v in videos], now), now)

    elif use_demo:
        print(f"[{region}] DEMO DATA (API key nahi hai) ...")
        raw, cats, subs, chart_ids, music_chart_ids, found = demo.build(now, cfg.hours)
        videos = [metrics.parse(r, now, cats, cfg.short_max_seconds) for r in raw]
        metrics.add_channel_reach(videos, subs)
        for v in videos:
            v["url"] = "#demo"           # demo videos YouTube par exist nahi karte

    by_id = {v["id"]: v for v in videos}
    for name, ids in found.items():
        for i in ids:
            if i in by_id:
                by_id[i]["sources"].add(name)
    prev_ts, prev_ranks = (None, {}) if use_demo else store.previous_chart(region, now)
    for rank, i in enumerate(chart_ids, 1):
        if i in by_id:
            by_id[i]["sources"].add("trending_chart")
            by_id[i]["chart_rank"] = rank
            by_id[i]["chart_prev_rank"] = prev_ranks.get(i)
    for i in music_chart_ids:
        if i in by_id:
            by_id[i]["sources"].add("music_chart")

    rank = lambda vs: sorted(vs, key=metrics.score, reverse=True)
    recent = [v for v in videos if v["age_h"] <= cfg.hours and v["kind"] != "live"]
    shorts = [v for v in videos if v["kind"] == "short"]

    result["fast_shorts"] = rank([v for v in recent if v["kind"] == "short"])
    result["fast_long"] = rank([v for v in recent if v["kind"] == "long"])
    result["breakout"] = sorted(
        [v for v in recent if (v["views_per_sub"] or 0) >= cfg.breakout_ratio
         and v["views"] >= cfg.breakout_min_views],
        key=lambda v: v["views_per_sub"], reverse=True)
    result["trending_chart"] = [by_id[i] for i in chart_ids if i in by_id]
    result["chart_compared_to"] = prev_ts.isoformat() if prev_ts else None
    result["chart_dropped"] = len([i for i in prev_ranks if i not in set(chart_ids)])
    result["music_chart"] = [by_id[i] for i in music_chart_ids if i in by_id]
    result["music_new"] = rank([v for v in recent if v["category_id"] == MUSIC])
    result["hashtags"] = metrics.hashtag_table(shorts)
    result["songs"] = metrics.match_songs(
        songs, [v for v in videos if v["category_id"] == MUSIC or v["kind"] == "short"])
    result["categories"] = category_table(recent)
    result["has_growth_history"] = any(v["recent_vph"] is not None for v in videos)
    result["stats"] = {
        "videos": len(videos), "recent": len(recent),
        "shorts": sum(v["kind"] == "short" for v in recent),
        "long": sum(v["kind"] == "long" for v in recent),
        "quota_units": yt.units if yt else 0,
    }

    if not use_demo:   # demo data ko growth history mein mat milao
        store.save(now, videos, {region: chart_ids})
    for v in videos:
        v["sources"] = sorted(v["sources"])
    return result


def category_table(videos):
    groups = {}
    for v in videos:
        groups.setdefault(v["category"] or "?", []).append(v)
    rows = [{"category": c, "videos": len(vs),
             "shorts": sum(v["kind"] == "short" for v in vs),
             "long": sum(v["kind"] == "long" for v in vs),
             "median_vph": round(statistics.median(v["vph"] for v in vs)),
             "top_vph": max(v["vph"] for v in vs),
             "views": sum(v["views"] for v in vs)}
            for c, vs in groups.items()]
    rows.sort(key=lambda r: r["median_vph"], reverse=True)
    return rows
