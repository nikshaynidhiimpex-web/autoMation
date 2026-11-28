"""TrendScope — last 24h mein kya trend kar raha hai (Shorts, long videos, audio).

Examples:
  python main.py                      # India, last 24h, report browser mein khulega
  python main.py --region IN,US       # do countries
  python main.py --hours 12 --top 30
  python main.py --no-open --search-pages 1   # kam quota (cron / GitHub Actions)
"""
import argparse
import shutil
import sys
import webbrowser

from trendscope import collect, creator, report
from trendscope.config import DATA_DIR, OUTPUT_DIR, Settings, env, load_dotenv
from trendscope.store import Store, utcnow


def main():
    load_dotenv()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--region", default=env("REGION", "IN"), help="Country code(s), comma separated. Default IN")
    p.add_argument("--hours", type=int, default=int(env("HOURS", "24")), help="Window in hours. Default 24")
    p.add_argument("--lang", default=env("LANGUAGE", "auto"),
                   help="Search language (hi, en, ...). auto = region ke hisaab se, any = koi filter nahi")
    p.add_argument("--search-pages", type=int, default=int(env("SEARCH_PAGES", "2")),
                   help="Pages per search (50 videos/page, 100 quota units/page). Default 2")
    p.add_argument("--top", type=int, default=50, help="Rows per table. Default 50")
    p.add_argument("--no-open", action="store_true", help="Report browser mein mat kholo")
    a = p.parse_args()

    cfg = Settings(api_key=env("YOUTUBE_API_KEY"), hours=a.hours, language=a.lang,
                   search_pages=max(1, a.search_pages), top=a.top,
                   regions=[r.strip().upper() for r in a.region.split(",") if r.strip()])
    OUTPUT_DIR.mkdir(exist_ok=True)
    store = Store(DATA_DIR / "snapshots.db")
    now = utcnow()
    stamp = now.strftime("%Y%m%d_%H%M")

    history = OUTPUT_DIR / "history"
    history.mkdir(exist_ok=True)

    def links(prefix):
        regions = " ".join(f'<a href="{prefix}report_{x}.html">🌍 {x}</a>' for x in cfg.regions) \
            if len(cfg.regions) > 1 else ""
        return f'{regions} <a class="mode-switch" href="{prefix}creator_{{r}}.html">🔁 Switch to Creator Mode</a> ' \
               f'<a href="{prefix}history/index.html">📅 Purani reports</a> ' \
               f'<a href="{prefix}videos_{{r}}.csv">⬇ CSV</a>'

    pages = []
    for region in cfg.regions:
        r = collect.analyse(cfg, region, store, now)
        report.console(r)
        html = OUTPUT_DIR / f"report_{region}.html"
        report.write_html(r, html, cfg.top, links("").replace("{r}", region))
        report.write_json(r, OUTPUT_DIR / f"report_{region}.json")
        report.write_csv(r, OUTPUT_DIR / f"videos_{region}.csv")
        # dated copy so you can look back at older days (links point one folder up)
        report.write_html(r, history / f"report_{region}_{stamp}.html", cfg.top,
                          links("../").replace("{r}", region))
        creator_page = OUTPUT_DIR / f"creator_{region}.html"
        creator.write_html(r, creator_page, f"report_{region}.html", "history/index.html")
        pages.append(html)
        print(f"\nReport: {html}")
        print(f"Creator mode: {creator_page}")

    report.write_history_index(history)
    if pages:   # website home page = first region's report
        shutil.copy(pages[0], OUTPUT_DIR / "index.html")

    if pages and not a.no_open and sys.stdout.isatty():
        webbrowser.open(pages[0].as_uri())


if __name__ == "__main__":
    main()
