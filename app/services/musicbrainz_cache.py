import logging
import sqlite3
import time

from contextlib import closing, contextmanager
from pathlib import Path

import requests


logger = logging.getLogger(__name__)

CACHE_FILE = Path("/app/data/musicbrainz_cache.db")
CACHE_TTL = 7 * 24 * 60 * 60
MAX_CACHE_ENTRIES = 5000


def make_cache_key(url, params):
    return requests.Request(
        "GET",
        url,
        params=sorted(params.items()),
    ).prepare().url


@contextmanager
def _database():
    CACHE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with closing(
        sqlite3.connect(CACHE_FILE, timeout=2)
    ) as conn:

        with conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache (
                    cache_key TEXT PRIMARY KEY,
                    body BLOB NOT NULL,
                    encoding TEXT,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL
                )
            """)

            yield conn


def get_cached_response(cache_key):

    try:
        with _database() as conn:

            row = conn.execute(
                """
                SELECT body, encoding
                FROM cache
                WHERE cache_key = ?
                AND expires_at > ?
                """,
                (cache_key, time.time()),
            ).fetchone()

        if row is None:
            return None

        response = requests.Response()
        response.status_code = 200
        response.reason = "OK"
        response.url = cache_key
        response.encoding = row[1]
        response._content = row[0]
        response._content_consumed = True

        response.headers["Content-Type"] = (
            "application/json"
        )

        logger.info(
            "[MUSICBRAINZ CACHE HIT] %s",
            cache_key,
        )

        return response

    except (sqlite3.Error, OSError) as exc:

        logger.warning(
            "[MUSICBRAINZ CACHE READ ERROR] %s",
            exc,
        )

        return None


def save_cached_response(cache_key, response):

    if response.status_code != 200:
        return

    try:
        payload = response.json()
    except ValueError:
        return

    if not isinstance(payload, dict):
        return

    if "error" in payload:
        return

    now = time.time()

    try:
        with _database() as conn:

            conn.execute(
                """
                INSERT OR REPLACE INTO cache (
                    cache_key,
                    body,
                    encoding,
                    created_at,
                    expires_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    cache_key,
                    response.content,
                    response.encoding,
                    now,
                    now + CACHE_TTL,
                ),
            )

            conn.execute(
                """
                DELETE FROM cache
                WHERE expires_at <= ?
                """,
                (now,),
            )

            conn.execute(
                """
                DELETE FROM cache
                WHERE cache_key IN (
                    SELECT cache_key
                    FROM cache
                    ORDER BY created_at DESC
                    LIMIT -1 OFFSET ?
                )
                """,
                (MAX_CACHE_ENTRIES,),
            )

        logger.info(
            "[MUSICBRAINZ CACHE SAVE] %s",
            cache_key,
        )

    except (sqlite3.Error, OSError) as exc:

        logger.warning(
            "[MUSICBRAINZ CACHE WRITE ERROR] %s",
            exc,
        )
