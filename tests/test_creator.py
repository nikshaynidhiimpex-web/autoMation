import tempfile
import unittest
from pathlib import Path

from trendscope.creator import build_creator_data, write_html


def video(video_id, title, speed, kind="short"):
    return {
        "id": video_id, "title": title, "url": f"https://youtube.com/watch?v={video_id}",
        "kind": kind, "category": "Music", "views": speed * 10, "vph": speed,
        "recent_vph": speed, "acceleration": 1.4, "age_h": 2,
        "views_per_sub": 2.5, "engagement": 4.0, "chart_rank": 1,
        "tags": ["original audio", "creator idea"], "hashtags": ["#music"],
    }


class CreatorDashboardTests(unittest.TestCase):
    def test_builds_ranked_ideas_and_reuses_ranked_tags(self):
        report = {
            "region": "IN", "hours": 24, "generated": "2026-11-28T17:00:00+00:00",
            "fast_shorts": [video("one", "New music dance challenge", 12000),
                            video("two", "New comedy reaction trend", 6000)],
            "fast_long": [], "breakout": [], "trending_chart": [],
            "music_chart": [], "music_new": [],
            "hashtags": [{"tag": "#dance", "videos": 8, "vph": 9000}],
            "searches": [],
        }

        data = build_creator_data(report)

        self.assertEqual(len(data["suggestions"]), 2)
        self.assertGreaterEqual(data["suggestions"][0]["score"],
                                data["suggestions"][1]["score"])
        self.assertIn("#dance", data["suggestions"][0]["tags"])
        self.assertTrue(any(row["label"] == "dance" for row in data["keywords"]))

    def test_uses_searches_when_youtube_video_data_is_unavailable(self):
        report = {
            "region": "IN", "hours": 24, "generated": "",
            "searches": [{"query": "cricket final", "traffic": "20K+",
                          "traffic_num": 20000, "news": []}],
            "hashtags": [],
        }

        data = build_creator_data(report)

        self.assertFalse(data["has_video_data"])
        self.assertEqual(data["suggestions"][0]["topic"], "cricket final")
        self.assertEqual(data["suggestions"][0]["category"], "Google search")

    def test_writes_standalone_html_with_copyable_fields(self):
        report = {
            "region": "IN", "hours": 24, "generated": "",
            "fast_shorts": [video("one", "<script> music trend", 12000)],
            "hashtags": [], "searches": [],
        }

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "creator.html"
            write_html(report, path, "report_IN.html", "history/index.html")
            page = path.read_text(encoding="utf-8")

        self.assertIn("Suggested title", page)
        self.assertIn("Suggested tags / hashtags", page)
        self.assertIn("Suggested description", page)
        self.assertIn("Switch to Analytics", page)
        self.assertIn('href="#searches">🔍 Google search interest</a>', page)
        self.assertIn('data-idea-filter="Shorts"', page)
        self.assertIn('data-idea-expand="open"', page)
        self.assertIn('<details class="idea"', page)
        self.assertIn("@media(max-width:600px)", page)
        self.assertIn("@media (prefers-color-scheme:dark)", page)
        self.assertIn(':root[data-theme="dark"]', page)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script> music trend", page)
        self.assertIn("history/index.html", page)


if __name__ == "__main__":
    unittest.main()
