import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from app import monitor
from app.services import manual_playlist_service as manual
from app.services.album_playlist_service import (
    select_album_directory,
)


class TestPlaylistCompatibility(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.base = Path(self.temp.name).resolve()
        self.downloads = self.base / "downloads"
        self.playlists = self.base / "m3u"

        self.folder = (
            self.downloads / "lossless"
            / "playlists" / "Album"
        )

        self.folder.mkdir(parents=True)
        self.playlists.mkdir()

        self.song = self.folder / "song.flac"
        self.song.write_bytes(b"test audio")

        patches = [
            patch.object(
                manual,
                "DOWNLOADS_ROOT",
                self.downloads,
            ),
            patch.object(
                monitor,
                "DOWNLOADS_ROOT",
                self.downloads,
            ),
            patch.object(
                monitor,
                "PLAYLIST_FILES_ROOT",
                self.playlists,
            ),
            patch.object(
                monitor,
                "get_m3u_downloads_prefix",
                return_value="../slskd",
            ),
        ]

        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_lossless_album_reuses_existing_folder(self):
        result = select_album_directory(
            "Album - lossless",
            [self.song],
        )

        self.assertEqual(result, self.folder)

    def test_new_lossless_folder_has_no_suffix(self):
        result = select_album_directory(
            "New Album - lossless",
            [self.song],
        )

        self.assertEqual(
            result,
            self.downloads / "lossless"
            / "playlists" / "New Album",
        )

    def test_monitor_does_not_duplicate_suffix(self):
        result = monitor.update_playlist_m3u(
            "Album - lossless",
            self.folder,
        )

        self.assertIsNotNone(result)

        self.assertEqual(
            result.name,
            "Album - lossless.m3u",
        )

    def test_monitor_preserves_existing_entries(self):
        playlist = (
            self.playlists / "Album - lossless.m3u"
        )

        original = [
            "#EXTM3U",
            "# Existing comment",
            "../Other Artist/existing.flac",
        ]

        playlist.write_text(
            "\n".join(original) + "\n"
        )

        for _ in range(2):
            result = monitor.update_playlist_m3u(
                "Album",
                self.folder,
            )

            self.assertIsNotNone(result)

        self.assertEqual(
            playlist.read_text().splitlines(),
            original + [
                "../slskd/lossless/playlists/Album/song.flac"
            ],
        )


if __name__ == "__main__":
    unittest.main()
