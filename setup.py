"""One-command setup: YouTube login + saves every key as a GitHub secret.

Pehle ye 2 cheezein ek baar karo (5-10 minute):
  A) Google Cloud Console (console.cloud.google.com):
     - New project -> "YouTube Data API v3" aur "YouTube Analytics API" enable
     - OAuth consent screen -> External -> apna email -> "Publish app"
     - Credentials -> Create OAuth client ID -> Desktop app -> JSON download
       -> is folder mein `client_secret.json` naam se rakho
  B) GitHub CLI install + login:  winget install GitHub.cli  ->  gh auth login

Phir sirf:   python setup.py
"""
import getpass
import shutil
import subprocess
import sys
from pathlib import Path

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def ask(label, secret=False, default=""):
    prompt = f"{label}" + (f" [{default}]" if default else "") + ": "
    value = (getpass.getpass(prompt) if secret else input(prompt)).strip()
    return value or default


def youtube_token():
    if not Path("client_secret.json").exists():
        sys.exit("client_secret.json nahi mila. Upar step A dekho.")
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    print("\nBrowser khulega: APNE CHANNEL wale Google account se login karke Allow karo.")
    flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    if not creds.refresh_token:
        sys.exit("Refresh token nahi mila. Dobara chalao.")
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    items = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
    if not items:
        sys.exit("Is account par koi YouTube channel nahi hai.")
    channel = items[0]["snippet"]["title"]
    print(f"Channel mila: {channel}")
    return creds.to_json(), channel


def set_secret(name, value):
    subprocess.run(["gh", "secret", "set", name], input=value, text=True,
                   check=True, encoding="utf-8")
    print(f"  OK  {name}")


def main():
    if not shutil.which("gh"):
        sys.exit("GitHub CLI (gh) nahi mila. Upar step B dekho.")
    token, channel = youtube_token()

    print("\nKeys (input screen par nahi dikhega, paste karke Enter):")
    gemini = ask("Gemini API key (aistudio.google.com/apikey)", secret=True)
    pixabay = ask("Pixabay API key (pixabay.com/api/docs, khali chhod sakte ho)", secret=True)
    if not gemini:
        sys.exit("Gemini key zaroori hai.")

    print("\nGitHub secrets save ho rahe hain...")
    set_secret("YOUTUBE_TOKEN_JSON", token)
    set_secret("YOUTUBE_EXPECTED_CHANNEL_NAME", channel)
    set_secret("GEMINI_API_KEY", gemini)
    if pixabay:
        set_secret("PIXABAY_API_KEY", pixabay)

    print("\nHo gaya! Ab test karo:")
    print("  gh workflow run daily-short.yml -f privacy=private")
    print("  gh run watch")
    print("Video private banegi; YouTube Studio mein dekh kar sab sahi lage tab")
    print("roz ka automatic public upload (06:00 IST) apne aap chalta rahega.")


if __name__ == "__main__":
    main()
