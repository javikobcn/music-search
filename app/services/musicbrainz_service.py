from .musicbrainz_client import musicbrainz_request


BASE_URL = "https://musicbrainz.org/ws/2"


def search_release(
    artist: str,
    album: str,
) -> str | None:

    query = f'artist:"{artist}" AND release:"{album}"'

    response = musicbrainz_request(
        f"{BASE_URL}/release",
        params={
            "query": query,
            "fmt": "json",
            "limit": 1,
        },
        timeout=10,
    )

    response.raise_for_status()

    releases = response.json().get(
        "releases",
        [],
    )

    if not releases:
        return None

    return releases[0]["id"]


def get_album_tracks(
    artist: str,
    album: str,
):

    release_id = search_release(
        artist,
        album,
    )

    if release_id is None:
        return []

    response = musicbrainz_request(
        f"{BASE_URL}/release/{release_id}",
        params={
            "inc": "recordings",
            "fmt": "json",
        },
        timeout=10,
    )

    response.raise_for_status()

    data = response.json()

    tracks = []
    media = data.get("media", [])

    audio_formats = {
        "cd",
        "cd-r",
        "cd-rw",
        "sacd",
        "hybrid sacd",
        "digital media",
        "cassette",
        "vinyl",
        "dvd-audio",
        "blu-ray audio",
        "hdcd",
    }

    video_formats = {
        "dvd",
        "dvd-video",
        "blu-ray",
        "blu-ray video",
        "hd-dvd",
        "vcd",
        "svcd",
        "vhs",
        "laserdisc",
    }

    def medium_format(medium):
        return str(
            medium.get("format") or ""
        ).strip().casefold()

    has_audio_media = any(
        (
            medium_format(medium) in audio_formats
            or medium_format(medium).endswith(" vinyl")
        )
        and medium.get("tracks")
        for medium in media
    )

    for medium in media:
        # Skip supplementary video discs when audio
        # media are available in the same release.
        if (
            has_audio_media
            and medium_format(medium) in video_formats
        ):
            continue

        for track in medium.get("tracks", []):

            tracks.append(track["title"])

    return tracks