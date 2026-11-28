import os
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from app import monitor
from app.services import manual_playlist_service as manual
from app.services.m3u_paths import get_m3u_downloads_prefix


class M3UPathsTests(unittest.TestCase):

    def test_configurable_downloads_prefix(self):

        for prefix in (
            "../slskd",
            "../Soulseek",
            "../downloads",
            "../../downloads",
        ):
            with self.subTest(prefix=prefix):
                with tempfile.TemporaryDirectory() as tmp:

                    root = Path(tmp)
                    library = root / "library"
                    playlists = library / "PLAYLISTS"

                    playlists.mkdir(parents=True)

                    downloads = (
                        playlists / prefix
                    ).resolve()

                    destination = (
                        downloads
                        / "lossless"
                        / "playlists"
                        / "Demo"
                    )

                    destination.mkdir(parents=True)

                    track = destination / "test.flac"
                    track.touch()

                    expected = (
                        prefix
                        + "/lossless/playlists/Demo/test.flac"
                    )

                    with patch.dict(
                        os.environ,
                        {
                            "MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX":
                            prefix,
                        },
                    ), patch.object(
                        monitor, "DOWNLOADS_ROOT", downloads
                    ), patch.object(
                        monitor, "PLAYLIST_FILES_ROOT", playlists
                    ), patch.object(
                        manual, "DOWNLOADS_ROOT", downloads
                    ), patch.object(
                        manual, "LIBRARY_ROOT", library
                    ):

                        monitor.update_playlist_m3u(
                            "Demo", destination
                        )

                        m3u = (
                            playlists / "Demo - lossless.m3u"
                        )

                        self.assertIn(
                            expected,
                            m3u.read_text(
                                encoding="utf-8"
                            ).splitlines(),
                        )

                        self.assertEqual(
                            manual.local_path_to_m3u_entry(
                                str(track)
                            ),
                            expected,
                        )

                        self.assertEqual(
                            manual.m3u_entry_to_local_path(
                                expected
                            ),
                            track,
                        )

                        self.assertEqual(
                            (playlists / expected).resolve(),
                            track.resolve(),
                        )

    def test_default_prefix_preserves_compatibility(self):

        with patch.dict(os.environ):
            os.environ.pop(
                "MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX",
                None,
            )

            self.assertEqual(
                get_m3u_downloads_prefix(),
                "../slskd",
            )

    def test_invalid_prefix(self):

        for prefix in ("/downloads", ".", ".."):
            with self.subTest(prefix=prefix):
                with patch.dict(
                    os.environ,
                    {
                        "MUSIC_SEARCH_M3U_DOWNLOADS_PREFIX":
                        prefix,
                    },
                ):
                    with self.assertRaises(ValueError):
                        get_m3u_downloads_prefix()


if __name__ == "__main__":
    unittest.main()
