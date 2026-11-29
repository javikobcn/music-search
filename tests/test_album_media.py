import unittest

from unittest.mock import Mock, patch

from app.services.musicbrainz_service import (
    get_album_tracks,
)


class TestAlbumMedia(unittest.TestCase):

    def get_tracks(self, media):
        response = Mock()
        response.json.return_value = {
            "media": media,
        }

        with patch(
            "app.services.musicbrainz_service.search_release",
            return_value="test-release",
        ), patch(
            "app.services.musicbrainz_service.musicbrainz_request",
            return_value=response,
        ):
            return get_album_tracks(
                "Test Artist",
                "Test Album",
            )

    def medium(self, format_name, titles):
        return {
            "format": format_name,
            "tracks": [
                {"title": title}
                for title in titles
            ],
        }

    def test_three_cds_and_bonus_dvd(self):
        media = [
            self.medium("CD", [
                f"Track {n}" for n in range(1, 18)
            ]),
            self.medium("CD", [
                f"Track {n}" for n in range(18, 32)
            ]),
            self.medium("CD", [
                f"Track {n}" for n in range(32, 40)
            ]),
            self.medium("DVD", [
                f"Track {n}" for n in range(1, 32)
            ]),
        ]

        tracks = self.get_tracks(media)

        self.assertEqual(
            tracks,
            [f"Track {n}" for n in range(1, 40)],
        )

    def test_digital_album(self):
        self.assertEqual(
            self.get_tracks([
                self.medium(
                    "Digital Media",
                    ["Song A", "Song B"],
                ),
            ]),
            ["Song A", "Song B"],
        )

    def test_dvd_audio_is_preserved(self):
        self.assertEqual(
            self.get_tracks([
                self.medium("CD", ["Song A"]),
                self.medium("DVD-Audio", ["Song B"]),
            ]),
            ["Song A", "Song B"],
        )

    def test_unknown_format_fallback(self):
        self.assertEqual(
            self.get_tracks([
                self.medium(None, ["Song A"]),
            ]),
            ["Song A"],
        )

    def test_same_title_on_audio_discs(self):
        self.assertEqual(
            self.get_tracks([
                self.medium("CD", ["Song A"]),
                self.medium("CD", ["Song A"]),
            ]),
            ["Song A", "Song A"],
        )


if __name__ == "__main__":
    unittest.main()
