import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from app.services import manual_playlist_service as manual

from app.services.album_playlist_service import (
    select_album_directory,
    link_single_to_album,
)


class TestAlbumPlaylist(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "downloads"

        self.normal = self.root / "normal"
        self.lossless = self.root / "lossless"

        self.normal.mkdir(parents=True)
        self.lossless.mkdir(parents=True)

        patcher = patch.object(
            manual,
            "DOWNLOADS_ROOT",
            self.root,
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def test_normal_album_directory(self):
        result = select_album_directory(
            "Artist - Album",
            [
                self.normal / "a.mp3",
                self.normal / "b.mp3",
            ],
        )

        self.assertEqual(
            result,
            self.normal / "playlists" / "Artist - Album",
        )

    def test_lossless_album_directory(self):
        result = select_album_directory(
            "Artist - Album",
            [
                self.lossless / "a.flac",
                self.lossless / "b.flac",
                self.normal / "c.mp3",
            ],
        )

        self.assertEqual(
            result,
            self.lossless / "playlists" / "Artist - Album",
        )

    def test_existing_directory_is_preserved(self):
        existing = (
            self.normal / "playlists" / "Album"
        )
        existing.mkdir(parents=True)

        result = select_album_directory(
            "Album",
            [self.lossless / "a.flac"],
        )

        self.assertEqual(result, existing)

    def test_single_is_linked_without_deleting_source(self):
        source = self.normal / "song.mp3"
        source.write_bytes(b"test audio")

        folder = (
            self.normal / "playlists" / "Album"
        )

        result = link_single_to_album(
            source,
            folder,
        )

        self.assertTrue(source.is_file())
        self.assertTrue(result.is_file())
        self.assertTrue(source.samefile(result))

    def test_existing_hardlink_is_reused(self):
        source = self.normal / "song.mp3"
        source.write_bytes(b"test audio")

        folder = (
            self.normal / "playlists" / "Album"
        )

        first = link_single_to_album(source, folder)
        second = link_single_to_album(source, folder)

        self.assertEqual(first, second)
        self.assertEqual(len(list(folder.iterdir())), 1)

    def test_different_file_is_not_overwritten(self):
        source = self.normal / "song.mp3"
        source.write_bytes(b"new audio")

        folder = (
            self.normal / "playlists" / "Album"
        )
        folder.mkdir(parents=True)

        existing = folder / "song.mp3"
        existing.write_bytes(b"original audio")

        result = link_single_to_album(
            source,
            folder,
        )

        self.assertEqual(
            existing.read_bytes(),
            b"original audio",
        )

        self.assertEqual(
            result.name,
            "song (2).mp3",
        )

        self.assertTrue(source.samefile(result))

    def test_library_file_is_not_relocated(self):
        source = self.base / "library-song.mp3"
        source.write_bytes(b"library audio")

        folder = (
            self.normal / "playlists" / "Album"
        )

        result = link_single_to_album(
            source,
            folder,
        )

        self.assertEqual(result, source)
        self.assertFalse(folder.exists())

    def test_ambiguous_destinations_are_rejected(self):
        for root in (self.normal, self.lossless):
            (
                root / "playlists" / "Album"
            ).mkdir(parents=True)

        with self.assertRaises(ValueError):
            select_album_directory(
                "Album",
                [],
            )


if __name__ == "__main__":
    unittest.main()
