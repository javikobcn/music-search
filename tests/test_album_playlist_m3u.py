import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from app.services import manual_playlist_service as manual
from app.services.album_playlist_service import (
    organize_album_playlist,
)


class TestAlbumPlaylistM3U(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.base = Path(self.temp.name).resolve()
        self.downloads = self.base / "downloads"
        self.library = self.base / "library"
        self.playlists = self.library / "PLAYLISTS"
        self.normal = self.downloads / "normal"

        self.normal.mkdir(parents=True)
        self.playlists.mkdir(parents=True)

        patches = [
            patch.object(
                manual,
                "DOWNLOADS_ROOT",
                self.downloads,
            ),
            patch.object(
                manual,
                "LIBRARY_ROOT",
                self.library,
            ),
            patch.object(
                manual,
                "PLAYLISTS_ROOT",
                self.playlists,
            ),
            patch.object(
                manual,
                "get_m3u_downloads_prefix",
                return_value="../slskd",
            ),
            patch.object(
                manual,
                "get_playlist_stats",
                return_value={},
            ),
        ]

        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)

        self.song = self.normal / "song.mp3"
        self.song.write_bytes(b"test audio")

        self.m3u = self.playlists / "Artist - Album.m3u"

        self.target = (
            self.normal
            / "playlists"
            / "Artist - Album"
            / "song.mp3"
        )

        self.old_entry = "../slskd/normal/song.mp3"

        self.new_entry = (
            "../slskd/normal/playlists/"
            "Artist - Album/song.mp3"
        )

    def organize(self):
        return organize_album_playlist(
            "Artist - Album",
            [str(self.song)],
            create_if_missing=True,
        )

    def test_create_playlist_and_album_directory(self):
        result = self.organize()

        self.assertEqual(result["status"], "updated")
        self.assertEqual(result["added"], 1)

        self.assertTrue(self.target.is_file())
        self.assertTrue(self.song.samefile(self.target))

        self.assertEqual(
            self.m3u.read_text().splitlines(),
            ["#EXTM3U", self.new_entry],
        )

    def test_existing_m3u_is_rewritten(self):
        self.m3u.write_text(
            "#EXTM3U\n"
            "# Existing comment\n"
            + self.old_entry + "\n"
        )

        result = self.organize()

        self.assertEqual(result["status"], "updated")
        self.assertEqual(result["added"], 0)

        self.assertEqual(
            self.m3u.read_text().splitlines(),
            [
                "#EXTM3U",
                "# Existing comment",
                self.new_entry,
            ],
        )

    def test_repeated_operation_is_idempotent(self):
        self.organize()
        result = self.organize()

        self.assertEqual(result["status"], "unchanged")
        self.assertEqual(result["added"], 0)
        self.assertEqual(result["duplicates"], 1)

        self.assertEqual(
            len(list(self.target.parent.iterdir())),
            1,
        )

    def test_other_playlist_keeps_original_reference(self):
        other = self.playlists / "Other.m3u"

        original = (
            "#EXTM3U\n"
            + self.old_entry + "\n"
        )

        other.write_text(original)

        self.organize()

        self.assertEqual(
            other.read_text(),
            original,
        )

        self.assertTrue(self.song.is_file())
        self.assertTrue(self.target.is_file())

    def test_invalid_source_does_not_change_playlist(self):
        original = (
            "#EXTM3U\n"
            + self.old_entry + "\n"
        )

        self.m3u.write_text(original)

        result = organize_album_playlist(
            "Artist - Album",
            [
                str(self.song),
                str(self.normal / "missing.mp3"),
            ],
            create_if_missing=True,
        )

        self.assertEqual(result["status"], "error")
        self.assertEqual(self.m3u.read_text(), original)
        self.assertFalse(self.target.exists())

    def test_hardlink_failure_preserves_original(self):
        original = (
            "#EXTM3U\n"
            + self.old_entry + "\n"
        )

        self.m3u.write_text(original)

        with patch(
            "app.services.album_playlist_service.os.link",
            side_effect=OSError("Hardlink unavailable"),
        ):
            result = self.organize()

        self.assertEqual(result["status"], "error")
        self.assertTrue(self.song.is_file())

        self.assertEqual(
            self.m3u.read_text(),
            original,
        )


    def organize_and_retire(self):
        return organize_album_playlist(
            "Artist - Album",
            [str(self.song)],
            create_if_missing=True,
            retire_originals=True,
        )

    def test_retire_original_after_history_update(self):
        with patch(
            "app.services.queue_service.update_local_path_references",
            return_value=1,
        ) as update:
            result = self.organize_and_retire()

        self.assertEqual(result["status"], "updated")
        self.assertEqual(result["retired_originals"], 1)
        self.assertEqual(result["retained_originals"], 0)

        self.assertFalse(self.song.exists())
        self.assertTrue(self.target.is_file())

        self.assertEqual(
            self.target.read_bytes(),
            b"test audio",
        )

        update.assert_called_once_with(
            str(self.song),
            str(self.target),
        )

    def test_shared_single_is_not_retired(self):
        other = self.playlists / "Other.m3u"

        other.write_text(
            "#EXTM3U\n" + self.old_entry + "\n"
        )

        with patch(
            "app.services.queue_service.update_local_path_references",
        ) as update:
            result = self.organize_and_retire()

        self.assertEqual(result["retired_originals"], 0)
        self.assertEqual(result["retained_originals"], 1)

        self.assertTrue(self.song.is_file())
        self.assertTrue(self.target.is_file())

        update.assert_not_called()

    def test_history_failure_preserves_original(self):
        with patch(
            "app.services.queue_service.update_local_path_references",
            side_effect=OSError("History save failed"),
        ):
            result = self.organize_and_retire()

        self.assertEqual(result["retired_originals"], 0)
        self.assertEqual(result["retained_originals"], 1)

        self.assertTrue(self.song.is_file())
        self.assertTrue(self.target.is_file())

    def test_missing_target_prevents_retirement(self):
        from app.services.album_playlist_service import (
            retire_album_single,
        )

        with patch(
            "app.services.queue_service.update_local_path_references",
        ) as update:
            result = retire_album_single(
                self.song,
                self.target,
                self.m3u,
            )

        self.assertFalse(result)
        self.assertTrue(self.song.is_file())
        update.assert_not_called()

    def test_different_content_prevents_retirement(self):
        from app.services.album_playlist_service import (
            retire_album_single,
        )

        self.target.parent.mkdir(parents=True)
        self.target.write_bytes(b"different audio")

        self.m3u.write_text(
            "#EXTM3U\n" + self.new_entry + "\n"
        )

        with patch(
            "app.services.queue_service.update_local_path_references",
        ) as update:
            result = retire_album_single(
                self.song,
                self.target,
                self.m3u,
            )

        self.assertFalse(result)
        self.assertTrue(self.song.is_file())
        update.assert_not_called()

    def test_old_m3u_reference_prevents_retirement(self):
        from app.services.album_playlist_service import (
            retire_album_single,
        )

        self.organize()

        self.m3u.write_text(
            "#EXTM3U\n"
            + self.new_entry + "\n"
            + self.old_entry + "\n"
        )

        with patch(
            "app.services.queue_service.update_local_path_references",
        ) as update:
            result = retire_album_single(
                self.song,
                self.target,
                self.m3u,
            )

        self.assertFalse(result)
        self.assertTrue(self.song.is_file())
        update.assert_not_called()


    def test_strict_missing_playlist_directory(self):
        with patch.object(
            manual,
            "PLAYLISTS_ROOT",
            self.base / "missing",
        ):
            with self.assertRaises(FileNotFoundError):
                manual.find_playlists_containing_path(
                    str(self.song),
                    strict=True,
                )

    def test_unreadable_playlist_prevents_retirement(self):
        other = self.playlists / "Unreadable.m3u"
        other.write_text("#EXTM3U\n" + self.old_entry + "\n")

        original_read = Path.read_text

        def guarded_read(path, *args, **kwargs):
            if path == other:
                raise PermissionError("Cannot read playlist")

            return original_read(path, *args, **kwargs)

        with patch.object(
            Path,
            "read_text",
            guarded_read,
        ), patch(
            "app.services.queue_service.update_local_path_references",
        ) as update:

            result = self.organize_and_retire()

        self.assertEqual(result["status"], "updated")
        self.assertEqual(result["retired_originals"], 0)
        self.assertEqual(result["retained_originals"], 1)
        self.assertTrue(self.song.is_file())
        self.assertTrue(self.target.is_file())

        update.assert_not_called()

    def test_unrecognized_entry_prevents_retirement(self):
        other = self.playlists / "Unknown.m3u"
        unknown_entry = "unsupported-reference"

        other.write_text(
            "#EXTM3U\n" + unknown_entry + "\n"
        )

        original_parser = manual.m3u_entry_to_local_path

        def parse(entry):
            if entry == unknown_entry:
                return None

            return original_parser(entry)

        with patch.object(
            manual,
            "m3u_entry_to_local_path",
            side_effect=parse,
        ), patch(
            "app.services.queue_service.update_local_path_references",
        ) as update:

            result = self.organize_and_retire()

        self.assertEqual(result["status"], "updated")
        self.assertEqual(result["retired_originals"], 0)
        self.assertTrue(self.song.is_file())
        self.assertTrue(self.target.is_file())

        update.assert_not_called()

    def test_renamed_hardlink_prevents_retirement(self):
        alias = self.normal / "different-name.mp3"
        alias.hardlink_to(self.song)

        other = self.playlists / "Other.m3u"
        other.write_text(
            "#EXTM3U\n"
            "../slskd/normal/different-name.mp3\n"
        )

        with patch(
            "app.services.queue_service.update_local_path_references",
        ) as update:
            result = self.organize_and_retire()

        self.assertEqual(result["retired_originals"], 0)
        self.assertEqual(result["retained_originals"], 1)
        self.assertTrue(self.song.is_file())
        self.assertTrue(self.target.is_file())
        self.assertTrue(alias.is_file())

        update.assert_not_called()


if __name__ == "__main__":
    unittest.main()
