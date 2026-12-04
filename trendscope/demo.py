"""Demo data: used only when no YouTube API key is set (and DEMO_DATA != 0).

Builds fake items in the same shape as the YouTube Data API, so the whole
pipeline (parse, ranking, tables, details popup) can be previewed offline.
Every channel name contains "Demo" and the report shows a big DEMO banner.
"""
import random
from html import escape
from datetime import timedelta
from urllib.parse import quote

CATEGORIES = {"10": "Music", "17": "Sports", "20": "Gaming", "22": "People & Blogs",
              "23": "Comedy", "24": "Entertainment", "26": "Howto & Style",
              "27": "Education", "28": "Science & Technology"}

# (category, short?, title, tags)
TOPICS = [
    ("26", True, "5 minute mein masala chai ka perfect tarika ☕", ["chai recipe", "masala chai", "indian tea", "kitchen hacks"]),
    ("23", True, "Jab mummy ko pata chala result aa gaya 😂", ["comedy", "family comedy", "relatable", "funny shorts"]),
    ("27", True, "Aasmaan neela kyun dikhta hai? 1 minute science", ["science facts", "sky", "physics", "hindi facts"]),
    ("28", True, "Phone ki battery 2 din chalane ki 3 settings 📱", ["phone tips", "battery saver", "android tricks", "tech hindi"]),
    ("10", True, "Dil Ki Baatein — original lofi hook 🎧", ["lofi", "hindi song", "original music", "chill"]),
    ("17", True, "Gully cricket ka sabse ajeeb rule 🏏", ["gully cricket", "cricket comedy", "sports shorts"]),
    ("20", True, "Is game mein ye secret room kisi ko nahi pata 🎮", ["gaming", "secret", "game tips", "hindi gaming"]),
    ("24", True, "Shaadi mein har rishtedaar ye zaroor bolta hai", ["wedding", "rishtedaar", "comedy", "relatable"]),
    ("26", True, "1 cheez se pura ghar chamkao ✨", ["cleaning hacks", "home tips", "diy"]),
    ("27", True, "Chand par footprint kabhi kyun nahi mitte? 🌙", ["moon facts", "space", "science", "hindi"]),
    ("22", True, "Subah 5 baje uthne ka 30 din ka challenge", ["morning routine", "challenge", "motivation"]),
    ("10", True, "Tere Bina — 30 sec acoustic cover 🎸", ["acoustic", "cover song", "guitar", "hindi music"]),
    ("23", True, "Teacher vs students: exam ke din 😅", ["school comedy", "exam", "students", "funny"]),
    ("28", True, "Laptop ko fast karne ka sabse aasaan tarika", ["laptop tips", "windows", "speed up pc"]),
    ("26", True, "Bina oven ke 10 minute cake 🍰", ["cake recipe", "no oven", "easy dessert"]),
    ("27", False, "Bharat ke 10 ajeeb gaon — poori kahani | Documentary", ["india facts", "villages", "documentary", "travel"]),
    ("20", False, "Full gameplay: last level bina ek bhi hit ke | Part 7", ["gameplay", "full walkthrough", "gaming hindi"]),
    ("24", False, "Hamari road trip: Manali tak 3 din | Vlog", ["vlog", "road trip", "manali", "travel vlog"]),
    ("28", False, "₹15,000 ke andar best phone? Poora comparison", ["phone comparison", "budget phone", "tech review"]),
    ("27", False, "Solar system 20 minute mein samjho — class 8 se 12", ["solar system", "education", "space", "study"]),
    ("10", False, "Barish — Full Song (Official Demo Audio)", ["full song", "romantic song", "hindi music", "barish"]),
    ("23", False, "Office ke 9 type ke log — sketch comedy", ["office comedy", "sketch", "corporate", "funny"]),
    ("26", False, "Ek hafte ka meal prep, sirf ₹700 mein", ["meal prep", "budget cooking", "healthy food"]),
    ("17", False, "Fitness: 20 minute home workout, bina equipment", ["home workout", "fitness", "no equipment"]),
    ("22", False, "Maine 30 din social media chhoda — kya badla?", ["digital detox", "self improvement", "experiment"]),
    ("24", False, "Podcast: chhote sheher se bade sapne | Ep 12", ["podcast", "inspiration", "hindi podcast"]),
    ("20", False, "Naya update aaya! Sab kuch jo badla | Live reaction", ["game update", "patch notes", "gaming news"]),
    ("28", False, "AI se resume kaise banaye — step by step", ["resume", "career", "ai tools", "jobs"]),
]

COLORS = ["#257de0", "#f47230", "#00b894", "#6a4ce2", "#ec4647", "#008a17", "#ee7fac", "#f2a600"]


def _thumb(text, color, vertical):
    w, h = (180, 320) if vertical else (320, 180)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
           f'<rect width="{w}" height="{h}" fill="{color}"/>'
           f'<text x="50%" y="45%" font-family="sans-serif" font-size="22" font-weight="700" '
           f'fill="#fff" text-anchor="middle">DEMO</text>'
           f'<text x="50%" y="62%" font-family="sans-serif" font-size="13" fill="#fff" '
           f'text-anchor="middle">{escape(text)}</text></svg>')
    return "data:image/svg+xml," + quote(svg)


def build(now, hours=24, seed=7):
    """Return (raw_items, categories, subs, chart_ids, music_chart_ids, found)."""
    rnd = random.Random(seed)
    raw, subs = [], {}
    for i, (cat, short, title, tags) in enumerate(TOPICS):
        vid = f"demo{i:03d}"
        ch = f"democh{i % 9}"
        age = rnd.uniform(0.6, hours - 1) if i % 6 else rnd.uniform(hours + 4, hours * 3)
        views = int(rnd.lognormvariate(11.5 if short else 11, 1.1))
        dur = rnd.randint(18, 170) if short else rnd.randint(300, 2400)
        subs[ch] = rnd.choice([1800, 9500, 42000, 310000, 2400000])
        hashtags = " ".join("#" + t.replace(" ", "") for t in tags[:3])
        desc = (f"[DEMO DATA — ye asli YouTube video nahi hai]\n\n{title}\n\n"
                f"Is video mein: topic ka intro, 3 main points aur end mein ek sawal. "
                f"Pasand aaye to like aur share karo, aur comment mein batao aapka experience.\n\n"
                f"Chapters:\n0:00 Intro\n0:15 Main baat\n0:45 Result\n\n{hashtags}"
                + (" #shorts" if short else ""))
        h, m = divmod(dur, 60)
        raw.append({
            "id": vid,
            "snippet": {
                "publishedAt": (now - timedelta(hours=age)).isoformat().replace("+00:00", "Z"),
                "title": title, "description": desc,
                "channelTitle": f"Demo Channel {i % 9 + 1}", "channelId": ch,
                "categoryId": cat, "tags": tags + ["demo"],
                "defaultAudioLanguage": "hi", "liveBroadcastContent": "none",
                "thumbnails": {"medium": {"url": _thumb(CATEGORIES[cat], COLORS[i % len(COLORS)], short)}},
            },
            "statistics": {"viewCount": str(views), "likeCount": str(int(views * rnd.uniform(0.02, 0.07))),
                           "commentCount": str(int(views * rnd.uniform(0.001, 0.006)))},
            "contentDetails": {"duration": f"PT{h}M{m}S"},
            "player": {"embedHeight": "1280" if short else "720",
                       "embedWidth": "720" if short else "1280"},
        })
    ids = [r["id"] for r in raw]
    chart_ids = rnd.sample(ids, 18)
    music_chart_ids = [r["id"] for r in raw if r["snippet"]["categoryId"] == "10"]
    found = {"new_shorts": [r["id"] for r in raw if r["player"]["embedHeight"] == "1280"],
             "new_medium": ids, "new_long": ids, "new_music": music_chart_ids}
    return raw, dict(CATEGORIES), subs, chart_ids, music_chart_ids, found
