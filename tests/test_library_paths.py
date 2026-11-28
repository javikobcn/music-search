import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from app.services import music_service as music


class LibraryPathsTests(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        root = Path(tmp.name)

        self.library = root / "library"
        self.downloads = root / "downloads"

        self.library.mkdir()
        self.downloads.mkdir()

        self.folder = self.library / "slskd"
        self.folder.mkdir()

        self.track = self.folder / "test.flac"
        self.track.touch()

    def test_slskd_folder_is_not_excluded_by_name(self):
        with patch.object(
            music, "LIBRARY_ROOT", self.library
        ), patch.object(
            music, "DOWNLOADS_ROOT", self.downloads
        ):
            result = music._find_in_library_bounded(
                "test.flac"
            )

            self.assertEqual(result, self.track)

    def test_duplicate_download_directory_is_excluded(self):
        with patch.object(
            music, "LIBRARY_ROOT", self.library
        ), patch.object(
            music, "DOWNLOADS_ROOT", self.folder
        ):
            result = music._find_in_library_bounded(
                "test.flac"
            )

            self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
