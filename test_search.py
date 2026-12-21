import unittest
from unittest.mock import Mock, patch

import main


def page(tweets=(), cursor=""):
    return Mock(status_code=200, json=lambda: {"tweets": tweets, "next_cursor": cursor})


def discontinued():
    return Mock(status_code=410, json=lambda: {"status": "error", "code": "service_discontinued"})


def tweet(text):
    return {
        "text": text,
        "createdAt": "Mon Dec 14 15:00:00 +0000 2026",
        "author": {"followers": 120, "userName": "example"},
    }


@patch("main.requests.get")
class SearchTests(unittest.TestCase):
    def test_shutdown_stops_the_hourly_scan(self, get):
        get.return_value = discontinued()
        result = main.search_tweets("example", "2026-12-14")
        self.assertEqual(get.call_count, 1)
        self.assertIn("discontinued", result["Error"])

    def test_shutdown_during_pagination_does_not_report_partial_success(self, get):
        get.side_effect = [page([tweet("partial")], "more"), discontinued()]
        result = main.search_tweets("example", "2026-12-14")
        self.assertIn("discontinued", result["Error"])
        self.assertEqual(get.call_count, 2)

    def test_empty_hour_and_cursor_still_advance(self, get):
        get.side_effect = [page(), page([tweet("later")], "more"), page([tweet("earlier")])]
        result = main.search_tweets("example", "2026-12-14", limit=2)
        self.assertEqual([t["text"] for t in result], ["earlier", "later"])
        self.assertEqual(get.call_args.kwargs["params"]["cursor"], "more")

    def test_health_probe_stays_local(self, get):
        self.assertEqual(main.search_tweets("example", "2026-12-14", checkAlive=True), {"Status": 200})
        get.assert_not_called()
