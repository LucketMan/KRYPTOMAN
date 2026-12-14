import unittest
from unittest.mock import patch
from datetime import datetime, timezone
import news

class NewsLatencyPolicyTests(unittest.TestCase):
    def setUp(self):
        with news.GOOGLE_NEWS_RESOLVER_LOCK:
            news.GOOGLE_NEWS_RESOLVER_COOLDOWN_UNTIL = 0.0
            news.GOOGLE_NEWS_RESOLVER_CACHE.clear()

    def test_stackexchange_uses_one_bounded_request_per_site(self):
        now = int(datetime.now(timezone.utc).timestamp())
        calls = []
        def fake(url, timeout=0, **kwargs):
            calls.append(url)
            return {"items": [{
                "question_id": 100 + len(calls),
                "title": "BTC bridge exploit drained funds",
                "body": "A confirmed BTC bridge exploit caused a protocol outage.",
                "creation_date": now, "score": 5, "answer_count": 2,
                "owner": {"display_name": "tester"},
                "link": "https://example.com/question",
                "view_count": 100,
            }]}
        with patch.object(news, "_public_json_request", side_effect=fake):
            posts, status = news.collect_stackexchange_posts(["BTCUSDT"])
        self.assertEqual(len(calls), 3)
        self.assertEqual(status, "available")
        self.assertTrue(posts)
        self.assertTrue(all("q=" not in url for url in calls))

    def test_google_consent_redirect_opens_circuit_breaker(self):
        calls = []
        def fail(*args, **kwargs):
            calls.append(1)
            raise news.CollectorHTTPError("https://consent.google.com/", 302, "redirect to consent", {}, None)
        with patch.object(news, "download_url", side_effect=fail):
            first = news.resolve_google_news_url("https://news.google.com/rss/articles/first")
            second = news.resolve_google_news_url("https://news.google.com/rss/articles/second")
        self.assertEqual(first, "")
        self.assertEqual(second, "")
        self.assertEqual(len(calls), 1)

    def test_google_wrapper_resolution_is_cached(self):
        with patch.object(news, "download_url", return_value=("<html></html>", "https://publisher.example/story", "text/html")) as fetch:
            one = news.resolve_google_news_url("https://news.google.com/rss/articles/no-token")
            two = news.resolve_google_news_url("https://news.google.com/rss/articles/no-token")
        self.assertEqual(one, two)
        self.assertEqual(fetch.call_count, 1)

if __name__ == "__main__":
    unittest.main()
