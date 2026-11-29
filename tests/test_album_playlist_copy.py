import errno
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from app.services import manual_playlist_service as manual
from app.services.album_playlist_service import (
    link_single_to_album,
)


class TestAlbumPlaylistCopy(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(
            self.temp.name
        ).resolve() / "downloads"

        self.normal = self.root / "normal"
        self.normal.mkdir(parents=True)

        self.source = self.normal / "song.mp3"
        self.source.write_bytes(b"test audio data")

        self.folder = (
            self.normal / "playlists" / "Album"
        )

        patcher = patch.object(
            manual,
            "DOWNLOADS_ROOT",
            self.root,
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def test_copy_when_hardlink_is_unavailable(self):
        with patch(
            "app.services.album_playlist_service.os.link",
            side_effect=OSError(
                errno.EXDEV,
                "Cross-device link",
            ),
        ):
            result = link_single_to_album(
                self.source,
                self.folder,
            )

        self.assertTrue(self.source.is_file())
        self.assertTrue(result.is_file())
        self.assertFalse(self.source.samefile(result))

        self.assertEqual(
            result.read_bytes(),
            self.source.read_bytes(),
        )

    def test_existing_identical_copy_is_reused(self):
        with patch(
            "app.services.album_playlist_service.os.link",
            side_effect=OSError(
                errno.EXDEV,
                "Cross-device link",
            ),
        ) as link:
            first = link_single_to_album(
                self.source,
                self.folder,
            )

            second = link_single_to_album(
                self.source,
                self.folder,
            )

        self.assertEqual(first, second)
        self.assertEqual(link.call_count, 1)
        self.assertEqual(
            len(list(self.folder.iterdir())),
            1,
        )

    def test_failed_copy_preserves_source(self):
        with patch(
            "app.services.album_playlist_service.os.link",
            side_effect=OSError(
                errno.EXDEV,
                "Cross-device link",
            ),
        ), patch(
            "app.services.album_playlist_service.shutil.copyfileobj",
            side_effect=OSError(
                errno.ENOSPC,
                "No space left",
            ),
        ):
            with self.assertRaises(OSError):
                link_single_to_album(
                    self.source,
                    self.folder,
                )

        self.assertTrue(self.source.is_file())

        self.assertEqual(
            self.source.read_bytes(),
            b"test audio data",
        )

        self.assertFalse(
            (self.folder / self.source.name).exists()
        )


if __name__ == "__main__":
    unittest.main()
