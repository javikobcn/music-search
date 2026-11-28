import unittest

from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from types import SimpleNamespace
from unittest.mock import patch

import requests

from app.services import musicbrainz_client as client


class MusicBrainzClientTests(unittest.TestCase):

    def setUp(self):
        self.clock = 100.0
        self.waits = []

        self.url = "https://musicbrainz.org/ws/2/artist"
        self.params = {
            "query": "Queen",
            "fmt": "json",
        }

        fake_time = SimpleNamespace(
            monotonic=lambda: self.clock,
            sleep=self.fake_sleep,
        )

        patches = (
            patch.object(client, "time", fake_time),
            patch.object(client, "_next_request_at", 0.0),
            patch.object(
                client,
                "get_cached_response",
                return_value=None,
            ),
            patch.object(
                client,
                "save_cached_response",
            ),
        )

        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)

    def fake_sleep(self, seconds):
        self.waits.append(round(seconds, 3))
        self.clock += seconds

    def response(self, status, retry_after=None):
        response = requests.Response()
        response.status_code = status
        response.encoding = "utf-8"
        response._content = b'{"artists":[]}'
        response._content_consumed = True

        if retry_after is not None:
            response.headers["Retry-After"] = str(
                retry_after
            )

        return response

    def request(self):
        return client.musicbrainz_request(
            self.url, params=self.params
        )

    def test_retry_success(self):
        responses = [
            self.response(status)
            for status in (503, 503, 503, 503, 200)
        ]

        with patch.object(
            client.requests,
            "get",
            side_effect=responses,
        ) as mock_get:

            result = self.request()

            self.assertEqual(result.status_code, 200)
            self.assertEqual(mock_get.call_count, 5)
            self.assertEqual(
                self.waits, [2, 4, 8, 16]
            )

    def test_maximum_attempts(self):
        with patch.object(
            client.requests,
            "get",
            side_effect=[
                self.response(503)
                for _ in range(5)
            ],
        ) as mock_get:

            result = self.request()

            self.assertEqual(result.status_code, 503)
            self.assertEqual(mock_get.call_count, 5)

    def test_retry_after(self):
        with patch.object(
            client.requests,
            "get",
            side_effect=[
                self.response(429, 60),
                self.response(200),
            ],
        ) as mock_get:

            result = self.request()

            self.assertEqual(result.status_code, 200)
            self.assertEqual(mock_get.call_count, 2)
            self.assertEqual(self.waits, [60])

    def test_retry_after_http_date(self):
        future = (
            datetime.now(timezone.utc)
            + timedelta(seconds=60)
        )

        response = self.response(
            503, format_datetime(future, usegmt=True)
        )

        seconds = client.get_retry_after(response)

        self.assertGreater(seconds, 55)
        self.assertLessEqual(seconds, 60)

    def test_invalid_retry_after(self):
        response = self.response(503, "invalid")

        self.assertEqual(
            client.get_retry_after(response), 0
        )

    def test_non_retryable_error(self):
        with patch.object(
            client.requests,
            "get",
            return_value=self.response(404),
        ) as mock_get:

            result = self.request()

            self.assertEqual(result.status_code, 404)
            mock_get.assert_called_once()
            self.assertEqual(self.waits, [])

    def test_rate_limit(self):
        with patch.object(
            client.requests,
            "get",
            return_value=self.response(200),
        ) as mock_get:

            for artist in ("Queen", "Genesis", "Pink Floyd"):
                client.musicbrainz_request(
                    self.url,
                    params={
                        "query": artist,
                        "fmt": "json",
                    },
                )

            self.assertEqual(mock_get.call_count, 3)
            self.assertEqual(self.waits, [1.1, 1.1])

    def test_cooldown_after_final_failure(self):
        responses = [
            self.response(503)
            for _ in range(5)
        ]

        responses.append(self.response(200))

        with patch.object(
            client.requests,
            "get",
            side_effect=responses,
        ):
            self.assertEqual(
                self.request().status_code, 503
            )

            self.assertEqual(
                self.request().status_code, 200
            )

            self.assertEqual(
                self.waits, [2, 4, 8, 16, 32]
            )


if __name__ == "__main__":
    unittest.main()
