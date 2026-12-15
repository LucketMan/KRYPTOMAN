import contextlib
import io
import unittest

import news


class NewsRunDurationReportTests(unittest.TestCase):
    def test_print_report_includes_duration_and_timestamps(self):
        report = {
            "status": "completed",
            "counts": {},
            "memory": {},
            "source_status": {},
            "last_run": {
                "duration_seconds": 12.34,
                "started_at": "2026-12-13T21:00:00+00:00",
                "finished_at": "2026-12-13T21:00:12+00:00",
            },
        }
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            news.print_news_run_report(report)
        rendered = output.getvalue()
        self.assertIn("NEWS run duration: 12.34s", rendered)
        self.assertIn("2026-12-13T21:00:00+00:00", rendered)
        self.assertIn("2026-12-13T21:00:12+00:00", rendered)

    def test_missing_duration_is_reported_as_unavailable(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            news.print_news_run_report({"status": "failed", "counts": {}, "memory": {}, "source_status": {}})
        self.assertIn("NEWS run duration: unavailable", output.getvalue())


if __name__ == "__main__":
    unittest.main()
