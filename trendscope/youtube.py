"""Small YouTube Data API v3 client (API key only, public data).

Quota (default 10,000 units/day per Google Cloud project):
  videos.list / channels.list / videoCategories.list = 1 unit per call
  search.list = 100 units per call
"""
import requests
from urllib.parse import urlparse

API = "https://www.googleapis.com/youtube/v3/"


class YouTubeError(RuntimeError):
    pass


def chunks(items, size=50):
    for i in range(0, len(items), size):
        yield items[i:i + size]


class YouTube:
    def __init__(self, api_key):
        if not api_key:
            raise YouTubeError("YOUTUBE_API_KEY missing (README ka Setup dekho).")
        self.key = api_key
        self.units = 0
        self.http = requests.Session()

    def _get(self, endpoint, cost, **params):
        params = {k: v for k, v in params.items() if v not in (None, "")}
        params["key"] = self.key
        try:
            r = self.http.get(API + endpoint, params=params, timeout=30)
        except requests.RequestException as error:
            raise YouTubeError(
                f"{endpoint}: request failed ({type(error).__name__}).") from error
        self.units += cost
        if r.status_code != 200:
            try:
                err = r.json()["error"]
                reason = (err.get("errors") or [{}])[0].get("reason", "")
                msg = f"{err.get('code')} {reason}: {err.get('message')}"
            except Exception:
                msg = f"HTTP {r.status_code}: {r.text[:200]}"
            raise YouTubeError(f"{endpoint}: {msg}")
        return r.json()

    # ---- listings (return video ids) -------------------------------------
    def chart(self, region, category=None, pages=1):
        """Official 'Trending' chart for a region (optionally one category)."""
        ids, token = [], None
        for _ in range(pages):
            res = self._get("videos", 1, part="id", chart="mostPopular",
                            regionCode=region, videoCategoryId=category,
                            maxResults=50, pageToken=token)
            ids += [v["id"] for v in res.get("items", [])]
            token = res.get("nextPageToken")
            if not token:
                break
        return ids

    def search(self, region, published_after, pages=1, duration=None,
               category=None, language=None, query=None, order="viewCount"):
        """Most-viewed videos uploaded after `published_after` (RFC3339)."""
        ids, token = [], None
        for _ in range(pages):
            res = self._get("search", 100, part="id", type="video", order=order,
                            regionCode=region, publishedAfter=published_after,
                            videoDuration=duration, videoCategoryId=category,
                            relevanceLanguage=language, q=query,
                            maxResults=50, pageToken=token)
            ids += [i["id"]["videoId"] for i in res.get("items", [])
                    if i.get("id", {}).get("videoId")]
            token = res.get("nextPageToken")
            if not token:
                break
        return ids

    # ---- details ---------------------------------------------------------
    def videos(self, ids):
        out = []
        for part in chunks(list(dict.fromkeys(ids))):
            # maxHeight/maxWidth make the API return embed size -> aspect ratio
            res = self._get("videos", 1, id=",".join(part),
                            part="snippet,statistics,contentDetails,player",
                            maxHeight=1280, maxWidth=1280)
            out += res.get("items", [])
        return out

    def channel(self, identifier):
        """Return a public channel by ID or @handle."""
        value = identifier.strip()
        if value.startswith(("https://", "http://")):
            path = urlparse(value).path.strip("/")
            if path.startswith("@"):
                value = path.split("/", 1)[0]
            elif path.startswith("channel/"):
                value = path.split("/", 1)[1]
            elif path.startswith("user/"):
                username = path.split("/", 1)[1]
                res = self._get("channels", 1, part="snippet,statistics,contentDetails",
                                forUsername=username)
                if not res.get("items"):
                    raise YouTubeError(f"Channel not found: {identifier}")
                return res["items"][0]
            else:
                raise YouTubeError(
                    "Use a YouTube @handle, /channel/ URL, /user/ URL, or channel ID.")
        query = {"forHandle": value.lstrip("@")} if value.startswith("@") else {"id": value}
        res = self._get("channels", 1, part="snippet,statistics,contentDetails", **query)
        if not res.get("items"):
            raise YouTubeError(f"Channel not found: {identifier}")
        return res["items"][0]

    def playlist_videos(self, playlist_id, pages=2):
        """Return recent video IDs from a public playlist."""
        ids, token = [], None
        for _ in range(pages):
            res = self._get("playlistItems", 1, part="contentDetails",
                            playlistId=playlist_id, maxResults=50, pageToken=token)
            ids.extend(item["contentDetails"]["videoId"] for item in res.get("items", [])
                       if item.get("contentDetails", {}).get("videoId"))
            token = res.get("nextPageToken")
            if not token:
                break
        return ids

    def channels(self, ids):
        out = {}
        for part in chunks(list(dict.fromkeys(ids))):
            res = self._get("channels", 1, id=",".join(part), part="statistics")
            for c in res.get("items", []):
                st = c.get("statistics", {})
                out[c["id"]] = None if st.get("hiddenSubscriberCount") \
                    else int(st.get("subscriberCount", 0))
        return out

    def categories(self, region):
        res = self._get("videoCategories", 1, part="snippet", regionCode=region)
        return {c["id"]: c["snippet"]["title"] for c in res.get("items", [])}
