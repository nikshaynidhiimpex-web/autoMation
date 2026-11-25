# AI Hindi YouTube Shorts Automation (trend-aware)

Roz ek **original** Hindi facts Short apne aap banata hai. Topic chunte waqt
India mein abhi kya trending hai wo dekhta hai, best time par publish karta hai,
aur pichhli videos ke analytics se seekh kar agli video behtar banata hai.

## Har run mein kya hota hai

1. **Analytics**: pichhli videos ke views, likes, comments, retention, shares
   (`data/history.json` mein save).
2. **Trending**: Google Trends India (daily searches) + YouTube India
   "Trending" chart. Politics, crime, haadse, court cases, music/film trailers
   filter ho jaate hain.
3. **Script**: Gemini ko analytics + trends diye jaate hain. Agar koi trend
   kisi pakke, evergreen fact se judta hai (jaise RBI trending → "sona kyon
   kharidte hain central banks"), to us par Short banta hai; warna normal facts topic.
   System track karta hai ki trend-based videos zyada chalti hain ya evergreen.
4. **Voice**: Microsoft Edge neural Hindi voice (free).
5. **Visuals**: Pixabay / Pexels / Wikimedia Commons (free license, credit
   description mein apne aap).
6. **Render (FFmpeg)**: zoom/pan, karaoke subtitles, hook card, progress bar, CTA.
7. **Upload**: analytics ke best time slot par scheduled public.

## Kisi aur ki video clip kyon NAHI karte

Trending videos download karke clip/re-upload karne se: Content ID claim
(earning original owner ko jaati hai), copyright strike (3 strike = channel
delete), aur YPP "reused content" policy ke kaaran **monetization reject**.
Isliye trends sirf *topic idea* ke liye use hote hain; video hamesha apni banti hai.

## Setup (ek baar, ~10 minute)

1. **Google Cloud Console** → naya project → *YouTube Data API v3* aur
   *YouTube Analytics API* enable → OAuth consent screen (External) →
   **Publish app** → Credentials → OAuth client ID (Desktop app) → JSON
   download karke is folder mein `client_secret.json` naam se rakho.
2. **Keys**: Gemini key — https://aistudio.google.com/apikey ;
   Pixabay key (optional, free) — https://pixabay.com/api/docs/
3. **GitHub CLI**: `winget install GitHub.cli` → `gh auth login`
4. `pip install -r requirements.txt` → **`python setup.py`**
   (browser mein channel wale account se login; baaki sab secrets apne aap set)
5. Test: `gh workflow run daily-short.yml -f privacy=private` → YouTube Studio mein video dekho.

Iske baad roz 06:00 IST par video banti hai aur best time par public hoti hai.

**Optional variables** (Settings → Secrets and variables → Actions → Variables):
`TRENDING_REGION` (default `IN`), `USE_TRENDING` (`0` = band), `GEMINI_MODEL`,
`TTS_VOICE` (`hi-IN-MadhurNeural` / `hi-IN-SwaraNeural`), `PUBLISH_SLOTS_IST`.

## Monetization ke liye zaroori baatein

- YPP: 1,000 subscribers + 10M Shorts views (90 din) *ya* 4,000 watch hours.
- YouTube "inauthentic / mass-produced content" ko monetize nahi karta.
  Review mein accept hone ke chances badhane ke liye: hafte mein kuch videos
  khud dekho/edit karo, apni awaaz ya face wali videos bhi daalo, aur comments
  ka jawab do. Pure auto channel reject ho sakta hai.
- Facts galat na hon — har kuch din private test video dekh lo.
- `client_secret.json` / token kabhi commit mat karna (`.gitignore` mein hai).

## Local test (bina upload, ffmpeg chahiye)

```bash
DRY_RUN=1 GEMINI_API_KEY=... python main.py
```
