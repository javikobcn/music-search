import os
import posixpath


def get_m3u_downloads_prefix():
    value = os.getenv(
        "MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX",
        "../slskd",
    ).strip()

    if not value:
        value = "../slskd"

    prefix = posixpath.normpath(value)

    if (
        prefix in (".", "..")
        or prefix.startswith("/")
        or "\\" in value
    ):
        raise ValueError(
            "Invalid MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX"
        )

    return prefix
