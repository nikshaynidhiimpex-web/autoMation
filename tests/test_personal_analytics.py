import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
import requests

from trendscope.personal_analytics import analyse, write_html
from trendscope.youtube import YouTube, YouTubeError


class FakeYouTube:
    def channel(self, identifier):
        return {
            "id": "UC-example",
            "snippet": {"title": "My Shayari Channel"},
            "statistics": {"subscriberCount": "1200", "viewCount": "50000",
                           "videoCount": "12"},
            "contentDetails": {"relatedPlaylists": {"uploads": "uploads"}},
        }

    def playlist_videos(self, playlist_id, pages=2):
        return ["video1", "video2"]

    def videos(self, ids):
        now = datetime.now(timezone.utc)
        return [
            {"id": "video1", "snippet": {
                "title": "Dosti ka safar", "description": "Original poem",
                "publishedAt": (now - timedelta(days=1)).isoformat(),
                "tags": ["dosti", "shayari"]},
             "statistics": {"viewCount": "3000", "likeCount": "120", "commentCount": "20"}},
            {"id": "video2", "snippet": {
                "title": "Umeed ki subah", "description": "New start",
                "publishedAt": (now - timedelta(days=3)).isoformat(),
                "tags": ["motivation"]},
             "statistics": {"viewCount": "1500", "likeCount": "45", "commentCount": "5"}},
        ]


class PersonalAnalyticsTests(unittest.TestCase):
    def test_summarizes_only_public_channel_video_metrics(self):
        data = analyse(FakeYouTube(), "@mychannel", {
            "hashtags": [{"tag": "#dosti"}],
            "searches": [{"query": "new beginnings"}],
        })

        self.assertEqual(data["channel"]["title"], "My Shayari Channel")
        self.assertEqual(len(data["videos"]), 2)
        self.assertEqual(data["top_videos"][0]["id"], "video1")
        self.assertTrue(any("Title:" in row for row in data["recommendations"]))
        self.assertTrue(any("#dosti" in row for row in data["recommendations"]))
        self.assertFalse(any("retention" in row.lower() for row in data["recommendations"][:2]))

    def test_page_contains_suggestions_and_no_oauth_or_upload_controls(self):
        data = analyse(FakeYouTube(), "@mychannel", {"hashtags": [], "searches": []})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "personal.html"
            write_html(data, path, "report_IN.html", "shayari_IN.html", "personal_IN.html")
            page = path.read_text(encoding="utf-8")

        self.assertIn("Personal Analytics", page)
        self.assertIn("Next video ke liye suggestions", page)
        self.assertIn("Suggested title", page)
        self.assertIn("Suggested description", page)
        self.assertIn("Suggested tags", page)
        self.assertIn('id="suggested-title"', page)
        self.assertIn('id="draft-title"', page)
        self.assertIn('id="review-draft"', page)
        self.assertIn("Dosti ka safar", page)
        self.assertIn("PUBLIC DATA ONLY", page)
        self.assertNotIn(">⬆ Upload", page)
        self.assertNotIn("OAuth", page)

    def test_channel_handle_and_uploads_playlist_use_public_api(self):
        yt = YouTube("public-key")
        with mock.patch.object(yt, "_get", return_value={"items": [{"id": "UC1"}]}) as get:
            yt.channel("@mychannel")
        self.assertEqual(get.call_args.args[:2], ("channels", 1))
        self.assertEqual(get.call_args.kwargs["forHandle"], "mychannel")

        with mock.patch.object(
                yt, "_get", return_value={"items": [
                    {"contentDetails": {"videoId": "video1"}}]}) as get:
            ids = yt.playlist_videos("uploads", pages=1)
        self.assertEqual(ids, ["video1"])
        self.assertEqual(get.call_args.args[:2], ("playlistItems", 1))

    def test_api_transport_error_does_not_expose_the_api_key(self):
        yt = YouTube("sensitive-key")
        with mock.patch.object(
                yt.http, "get",
                side_effect=requests.ConnectionError("https://example.test/?key=sensitive-key")):
            with self.assertRaises(YouTubeError) as error:
                yt.channel("UC-example")

        self.assertNotIn("sensitive-key", str(error.exception))


if __name__ == "__main__":
    unittest.main()
