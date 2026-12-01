import tempfile
import unittest
from pathlib import Path
from unittest import mock

import main


class MainIntegrationTests(unittest.TestCase):
    def test_builds_report_shayari_and_public_analytics_pages_without_upload_features(self):
        report_data = {"region": "IN"}

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output, data = root / "output", root / "data"

            def write_report_page(report, path, top=50, links=""):
                path.write_text(links, encoding="utf-8")

            with mock.patch.object(main, "OUTPUT_DIR", output), \
                    mock.patch.object(main, "DATA_DIR", data), \
            mock.patch.object(main, "Store", return_value=object()), \
                    mock.patch.object(main, "load_dotenv"), \
                    mock.patch("sys.argv", ["main.py", "--no-open"]), \
                    mock.patch.dict("os.environ", {}, clear=True), \
                    mock.patch.object(main.collect, "analyse", return_value=report_data), \
                    mock.patch.object(main.report, "console"), \
                    mock.patch.object(main.report, "write_html", side_effect=write_report_page), \
                    mock.patch.object(main.report, "write_json"), \
                    mock.patch.object(main.report, "write_csv"), \
                    mock.patch.object(main.report, "write_history_index"):
                main.main()

            analytics = (output / "report_IN.html").read_text(encoding="utf-8")
            shayari = (output / "shayari_IN.html").read_text(encoding="utf-8")
            personal = (output / "personal_analytics_IN.html").read_text(encoding="utf-8")

        for page in (analytics, shayari, personal):
            self.assertIn('aria-label="Main navigation"', page)
            self.assertIn("Shayari", page)
            self.assertIn("Personal Analytics", page)
            self.assertNotIn(">⬆ Upload", page)
        self.assertIn("Set GEMINI_API_KEY", shayari)
        self.assertIn("YOUTUBE_CHANNEL", personal)


if __name__ == "__main__":
    unittest.main()
