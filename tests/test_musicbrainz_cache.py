import sqlite3
import tempfile
import time
import unittest

from pathlib import Path
from unittest.mock import patch

import requests

from app.services import musicbrainz_cache as cache
from app.services import musicbrainz_client as client


class MusicBrainzCacheTests(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        self.directory = Path(tmp.name)

        patcher = patch.object(
            cache,
            "CACHE_FILE",
            self.directory / "cache.db",
        )

        patcher.start()
        self.addCleanup(patcher.stop)

        self.url = "https://musicbrainz.org/ws/2/artist"
        self.params = {
            "query": "Queen",
            "fmt": "json",
        }

        self.key = cache.make_cache_key(
            self.url, self.params
        )

    def response(self, status=200, body=b'{"artists":[]}'):
        response = requests.Response()
        response.status_code = status
        response.encoding = "utf-8"
        response._content = body
        response._content_consumed = True
        return response

    def test_empty_cache(self):
        self.assertIsNone(
            cache.get_cached_response(self.key)
        )

    def test_cache_key_parameter_order(self):
        reversed_params = dict(
            reversed(list(self.params.items()))
        )

        self.assertEqual(
            self.key,
            cache.make_cache_key(
                self.url, reversed_params
            ),
        )

    def test_save_and_read(self):
        response = self.response()

        cache.save_cached_response(
            self.key, response
        )

        cached = cache.get_cached_response(
            self.key
        )

        self.assertTrue(cache.CACHE_FILE.exists())
        self.assertEqual(cached.status_code, 200)
        self.assertEqual(
            cached.json(), response.json()
        )

    def test_expiration(self):
        cache.save_cached_response(
            self.key, self.response()
        )

        with sqlite3.connect(cache.CACHE_FILE) as conn:
            conn.execute(
                "UPDATE cache SET expires_at = ?",
                (time.time() - 10,),
            )

        self.assertIsNone(
            cache.get_cached_response(self.key)
        )

    def test_errors_are_not_cached(self):
        for status in (429, 404, 502, 503, 504):
            with self.subTest(status=status):
                cache.save_cached_response(
                    self.key,
                    self.response(status),
                )

                self.assertIsNone(
                    cache.get_cached_response(self.key)
                )

    def test_invalid_json_is_not_cached(self):
        cache.save_cached_response(
            self.key,
            self.response(body=b"invalid json"),
        )

        self.assertIsNone(
            cache.get_cached_response(self.key)
        )

    def test_cache_limit(self):
        with patch.object(
            cache, "MAX_CACHE_ENTRIES", 3
        ):
            now = time.time()

            with cache._database() as conn:
                conn.executemany(
                    "INSERT INTO cache VALUES (?, ?, ?, ?, ?)",
                    [
                        (
                            f"entry-{i}",
                            b"{}",
                            "utf-8",
                            now - 100 + i,
                            now + 3600,
                        )
                        for i in range(3)
                    ],
                )

            cache.save_cached_response(
                "new-entry", self.response()
            )

            with sqlite3.connect(
                cache.CACHE_FILE
            ) as conn:

                count = conn.execute(
                    "SELECT COUNT(*) FROM cache"
                ).fetchone()[0]

            self.assertEqual(count, 3)

            self.assertIsNone(
                cache.get_cached_response("entry-0")
            )

            self.assertIsNotNone(
                cache.get_cached_response("new-entry")
            )

    def test_database_failure_does_not_stop_search(self):
        with patch.object(
            cache, "CACHE_FILE", self.directory
        ), patch.object(
            client, "_next_request_at", 0.0
        ), patch.object(
            client.requests,
            "get",
            return_value=self.response(),
        ) as mock_get:

            result = client.musicbrainz_request(
                self.url, params=self.params
            )

            self.assertEqual(result.status_code, 200)
            mock_get.assert_called_once()

    def test_second_request_uses_cache(self):
        with patch.object(
            client, "_next_request_at", 0.0
        ), patch.object(
            client.requests,
            "get",
            return_value=self.response(),
        ) as mock_get:

            first = client.musicbrainz_request(
                self.url, params=self.params
            )

            second = client.musicbrainz_request(
                self.url, params=self.params
            )

            self.assertEqual(
                first.json(), second.json()
            )

            mock_get.assert_called_once()


if __name__ == "__main__":
    unittest.main()
