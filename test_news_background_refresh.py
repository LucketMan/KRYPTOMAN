import threading
import time
import unittest
from unittest.mock import patch
import main

class NewsBackgroundRefreshTests(unittest.TestCase):
    def setUp(self):
        with main._NEWS_LOCK:
            self.old_report = main._NEWS_LAST_REPORT
            self.old_mono = main._NEWS_LAST_RUN_MONO
            self.old_progress = main._NEWS_REFRESH_IN_PROGRESS
            main._NEWS_LAST_REPORT = None
            main._NEWS_LAST_RUN_MONO = 0.0
            main._NEWS_REFRESH_IN_PROGRESS = False

    def tearDown(self):
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            with main._NEWS_LOCK:
                if not main._NEWS_REFRESH_IN_PROGRESS:
                    break
            time.sleep(0.01)
        with main._NEWS_LOCK:
            main._NEWS_LAST_REPORT = self.old_report
            main._NEWS_LAST_RUN_MONO = self.old_mono
            main._NEWS_REFRESH_IN_PROGRESS = self.old_progress

    def test_first_news_refresh_returns_pending_without_waiting(self):
        entered = threading.Event()
        release = threading.Event()
        def slow_news():
            entered.set()
            release.wait(1.0)
            return {"status": "INSUFFICIENT_DATA", "articles_count": 0,
                    "sentiment": "UNKNOWN", "mentioned_assets": [],
                    "articles": [], "summary": "test", "warnings": []}
        with patch.object(main, "_collect_news_for_market", side_effect=slow_news):
            started = time.monotonic()
            result = main.analyze_news_for_market()
            elapsed = time.monotonic() - started
            self.assertLess(elapsed, 0.2)
            self.assertEqual(result["status"], "PENDING")
            self.assertTrue(result["refresh_in_progress"])
            self.assertTrue(entered.wait(0.5))
            release.set()
        deadline = time.monotonic() + 1.0
        while time.monotonic() < deadline:
            with main._NEWS_LOCK:
                if not main._NEWS_REFRESH_IN_PROGRESS:
                    break
            time.sleep(0.01)
        with main._NEWS_LOCK:
            self.assertFalse(main._NEWS_REFRESH_IN_PROGRESS)
            self.assertEqual(main._NEWS_LAST_REPORT["status"], "INSUFFICIENT_DATA")

if __name__ == "__main__":
    unittest.main()