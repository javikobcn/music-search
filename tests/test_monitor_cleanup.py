import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from app.monitor import cleanup_empty_directories


class TestMonitorCleanup(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "downloads"
        self.root.mkdir()

        patcher = patch(
            "app.monitor.DOWNLOADS_ROOT",
            self.root,
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def test_incomplete_root_is_preserved(self):
        incomplete = self.root / "incomplete"
        nested = incomplete / "user" / "artist" / "album"
        nested.mkdir(parents=True)

        cleanup_empty_directories(nested)

        self.assertFalse(nested.exists())
        self.assertFalse((incomplete / "user").exists())
        self.assertTrue(incomplete.is_dir())
        self.assertTrue(self.root.is_dir())

    def test_normal_root_is_preserved(self):
        folder = self.root / "normal"
        folder.mkdir()

        cleanup_empty_directories(folder)

        self.assertTrue(folder.is_dir())

    def test_lossless_root_is_preserved(self):
        folder = self.root / "lossless"
        folder.mkdir()

        cleanup_empty_directories(folder)

        self.assertTrue(folder.is_dir())

    def test_pending_root_is_preserved(self):
        folder = self.root / "playlists_pending"
        nested = folder / "test_playlist"
        nested.mkdir(parents=True)

        cleanup_empty_directories(nested)

        self.assertFalse(nested.exists())
        self.assertTrue(folder.is_dir())

    def test_playlist_roots_are_preserved(self):
        for quality in ("normal", "lossless"):
            folder = self.root / quality / "playlists"
            nested = folder / "test_playlist"
            nested.mkdir(parents=True)

            cleanup_empty_directories(nested)

            self.assertFalse(nested.exists())
            self.assertTrue(folder.is_dir())

    def test_downloads_root_is_preserved(self):
        cleanup_empty_directories(self.root)

        self.assertTrue(self.root.is_dir())

    def test_nonempty_directory_is_preserved(self):
        folder = self.root / "remote_user"
        folder.mkdir()

        audio = folder / "song.flac"
        audio.write_bytes(b"test")

        cleanup_empty_directories(folder)

        self.assertTrue(folder.is_dir())
        self.assertTrue(audio.is_file())

    def test_external_directory_is_preserved(self):
        outside = self.base / "outside"
        outside.mkdir()

        cleanup_empty_directories(outside)

        self.assertTrue(outside.is_dir())

    def test_symlink_is_not_followed(self):
        outside = self.base / "outside"
        outside.mkdir()

        nested = outside / "nested"
        nested.mkdir()

        link = self.root / "link"
        link.symlink_to(
            outside,
            target_is_directory=True,
        )

        cleanup_empty_directories(link / "nested")

        self.assertTrue(link.is_symlink())
        self.assertTrue(nested.is_dir())


if __name__ == "__main__":
    unittest.main()
