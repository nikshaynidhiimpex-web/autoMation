"""Settings: CLI args > environment / .env file > defaults."""
import os
from dataclasses import dataclass, field
from datetime import timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
IST = timezone(timedelta(hours=5, minutes=30))

# Default search language per region (search.list has no "made in" filter,
# relevanceLanguage keeps results local instead of global MrBeast-type videos).
DEFAULT_LANG = {"IN": "hi", "PK": "ur", "BD": "bn", "US": "en", "GB": "en"}


def load_dotenv(path=ROOT / ".env"):
    """Minimal .env reader (KEY=VALUE lines). Real env vars win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def env(name, default=""):
    value = os.getenv(name)
    return value.strip() if value and value.strip() else default


@dataclass
class Settings:
    api_key: str = ""
    regions: list = field(default_factory=lambda: ["IN"])
    hours: int = 24              # "last N hours" window
    language: str = "auto"       # relevanceLanguage for search; "any" = off
    search_pages: int = 2        # 50 results/page, 100 quota units/page
    top: int = 50                # rows per table in the report
    short_max_seconds: int = 180 # YouTube Shorts can be up to 3 minutes
    breakout_ratio: float = 3.0  # views >= ratio x subscribers = breakout
    breakout_min_views: int = 20000

    def lang_for(self, region):
        if self.language == "any":
            return None
        if self.language != "auto":
            return self.language
        return DEFAULT_LANG.get(region)
