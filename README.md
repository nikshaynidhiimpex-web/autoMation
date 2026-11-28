# TrendScope — YouTube Trend Analytics (last 24h)

Ye tool batata hai ki **last 24 ghante mein kya trend kar raha hai** — Shorts,
long videos, audio/music, hashtags aur Google searches — aur **kaunsi video ne
kam time mein sabse zyada growth ki**.

## Report mein kya milta hai

| Tab | Kya dikhata hai |
|---|---|
| 🚀 **Fast Shorts** | Last 24h mein upload hue Shorts, sabse tez growth (views/hour) wale pehle |
| 🎬 **Fast Long videos** | Last 24h ki normal (long) videos, sabse tez growth wali |
| 💥 **Breakout** | Chhote channels jinki nayi video ke views subscribers se kai guna zyada hain (algorithm push kar raha hai) |
| 📈 **YouTube Trending** | Official Trending chart + **NEW** entries aur rank ▲▼ (pichhle run se compare) |
| 🎵 **Audio / Music** | YouTube Music trending, last 24h ke naye songs (fastest), Apple Music top songs + YouTube par kitni videos unhe use kar rahi hain |
| #️⃣ **Hashtags** | Trending Shorts mein sabse zyada use hone wale hashtags |
| 🔍 **Google Searches** | Google Trends — log abhi kya search kar rahe hain + related news |
| 🗂 **Categories** | Kaunsi category (Music, Comedy, Gaming…) sabse tez chal rahi hai |

Har video ke saath: views, **views/hour**, **abhi ki speed** (pichhle run se
ab tak har ghante kitne views), **Trend ▲/▼** (video tez ho rahi hai ya slow),
engagement %, subscribers, views ÷ subs.

### Growth kaise naapte hain

- **Views/hour** = total views ÷ upload se ab tak ke ghante.
- **Abhi ki speed** = har run views ka snapshot save hota hai (`data/snapshots.db`).
  Agla run (jaise 10 ghante baad) dekhta hai kitne naye views aaye → asli
  current growth. Isliye tool ko **din mein kai baar chalao** (GitHub Actions
  din mein 2 baar apne aap chalata hai).
- **Short ya long**: ≤ 3 min **aur** vertical video = Short.

## Setup (5 minute)

1. **API key**: [Google Cloud Console](https://console.cloud.google.com/) →
   project → *APIs & Services* → *Library* → **YouTube Data API v3** enable →
   *Credentials* → **Create credentials → API key**.
2. `pip install -r requirements.txt`
3. `.env.example` ko copy karke `.env` banao aur `YOUTUBE_API_KEY=...` daalo.
4. Chalao:

```bash
python main.py                    # India, last 24h; report browser mein khulega
python main.py --region IN,US     # kai countries
python main.py --hours 12 --top 30
python main.py --lang any         # language filter band (global videos bhi)
```

Output `output/` folder mein:
- `report_IN.html` — dashboard (tabs, sort, filter, dark mode)
- `creator_IN.html` — separate Creator Mode (ideas, titles, tags, descriptions)
- `videos_IN.csv` — Excel ke liye saari lists
- `report_IN.json` — poora data
- `history/` — har run ki purani report

Creator Mode alag page hai; Analytics aur Creator Mode ke beech dono pages par switch link hai.
Report dashboard ke baaki UI aur trend-ranking logic ko change nahi karta.
Ismein trend signals se multiple ideas, ranked keywords/hashtags, aur copy-ready title, tags
aur description milte hain. Theme system ke light/dark preference ko follow karta hai.
Score sirf report ke relative signals ka match hai, viral hone ki guarantee nahi.

Bina API key ke bhi chalega, par sirf Google Trends + Apple Music dikhenge.

## Auto-run + laptop par roz ki report (GitHub Pages)

`.github/workflows/trend-report.yml` din mein 2 baar (08:00 aur 18:00 IST) chalta hai aur report ek
website par publish karta hai:

**https://niksnimje.github.io/autoMation/**

Creator Mode: **https://niksnimje.github.io/autoMation/creator_IN.html**

Ek baar setup:
1. Repo → *Settings → Secrets and variables → Actions* → **New repository secret**
   → `YOUTUBE_API_KEY` = aapki key.
2. Repo → *Settings → Pages* → *Build and deployment → Source* = **GitHub Actions**.
3. *Actions* tab → **Trend Report** → **Run workflow** (pehli baar haath se).

Iske baad link bookmark kar lo. Subah 8 aur shaam 6 baje report apne aap update hogi;
"📅 Purani reports" mein din ke filter se aaj, kal, ya kisi available date ki report chuno.
Har din ki multiple runs ke links bhi wahi milenge.
Optional variables: `REGION` (default `IN`), `HOURS`, `LANGUAGE`, `SEARCH_PAGES`.

> Repo public hai, isliye ye report page bhi public hoga (sirf trending
> videos ka data hai, koi key ya personal info nahi).

## Quota (free: 10,000 units/din)

Ek run (1 region, `SEARCH_PAGES=2`) ≈ **830 units** (search = 100/page, baaki ~1).
Din mein 2 runs ≈ 1,700/din — local runs ke liye kaafi jagah bachti hai.
Quota kam karna ho to `--search-pages 1` (≈ 430 units).

## Limitations (YouTube API ki)

- Shorts mein **kaunsa sound/audio use hua**, ye YouTube API nahi deta. Isliye
  audio trend = YouTube Music chart + naye songs ki growth + Apple Music chart,
  aur un songs ke naam YouTube titles mein kitni baar aaye.
- `search` "kis desh mein bani" filter nahi karta; `--lang` (India ke liye
  default `hi`) se local results aate hain. English Indian content ke liye
  `--lang en` se alag run karo.
- Search results YouTube ke ~top 100 most-viewed (per type) tak hi hote hain.

## Files

```
main.py                  CLI
trendscope/youtube.py    YouTube Data API client
trendscope/sources.py    Google Trends, Apple Music
trendscope/collect.py    data collect + lists banana
trendscope/metrics.py    views/hour, growth, Short detection, hashtags
trendscope/store.py      SQLite snapshots (growth history)
trendscope/report.py     HTML / CSV / JSON / terminal report
```
