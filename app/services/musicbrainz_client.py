import logging
import threading
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

from .musicbrainz_cache import (
    make_cache_key,
    get_cached_response,
    save_cached_response,
)


logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "music-search/1.0 "
        "(https://github.com/javikobcn/music-search)"
    )
}

MIN_REQUEST_INTERVAL = 1.1
MAX_ATTEMPTS = 5

RETRYABLE_STATUS = (
    429,
    502,
    503,
    504,
)

_request_lock = threading.Lock()
_next_request_at = 0.0


def get_retry_after(response):

    value = response.headers.get("Retry-After")

    if not value:
        return 0.0

    try:
        return max(0.0, float(int(value)))
    except ValueError:
        pass

    try:
        retry_date = parsedate_to_datetime(value)

        if retry_date.tzinfo is None:
            retry_date = retry_date.replace(
                tzinfo=timezone.utc
            )

        return max(
            0.0,
            (
                retry_date
                - datetime.now(timezone.utc)
            ).total_seconds(),
        )

    except (ValueError, TypeError, OverflowError):
        return 0.0


def musicbrainz_request(
    url: str,
    *,
    params: dict,
    timeout: int = 15,
) -> requests.Response:

    global _next_request_at

    cache_key = make_cache_key(url, params)

    cached = get_cached_response(cache_key)

    if cached is not None:
        return cached

    for attempt in range(MAX_ATTEMPTS):

        with _request_lock:

            cached = get_cached_response(cache_key)

            if cached is not None:
                return cached

            delay = (
                _next_request_at
                - time.monotonic()
            )

            if delay > 0:
                time.sleep(delay)

            _next_request_at = (
                time.monotonic()
                + MIN_REQUEST_INTERVAL
            )

            response = requests.get(
                url,
                params=params,
                headers=HEADERS,
                timeout=timeout,
            )

            if response.status_code == 200:

                save_cached_response(
                    cache_key,
                    response,
                )

                return response

            if (
                response.status_code
                not in RETRYABLE_STATUS
            ):
                return response

            wait_seconds = max(
                2 ** (attempt + 1),
                get_retry_after(response),
            )

            _next_request_at = max(
                _next_request_at,
                time.monotonic() + wait_seconds,
            )

            if attempt == MAX_ATTEMPTS - 1:
                return response

            logger.warning(
                f"[MUSICBRAINZ RETRY] "
                f"status={response.status_code} | "
                f"attempt={attempt + 1}/{MAX_ATTEMPTS} | "
                f"wait={wait_seconds:.1f}s | "
                f"url={url}"
            )

            response.close()
