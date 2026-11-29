import unittest

from unittest.mock import patch

from app import main


class TestAlbumPlaylistAPI(unittest.TestCase):

    def setUp(self):
        self.payload = {
            "playlist": "Artist - Album",
            "local_paths": [
                "/downloads/normal/song.mp3",
            ],
            "create_if_missing": True,
        }

    def test_default_preserves_manual_behavior(self):
        with patch.object(
            main,
            "add_paths_to_manual_playlist",
            return_value={"status": "updated"},
        ) as manual, patch.object(
            main,
            "organize_album_playlist",
        ) as organize:

            result = main.manual_playlist_add_tracks(
                self.payload
            )

        self.assertEqual(result["status"], "updated")
        manual.assert_called_once_with(
            playlist_name="Artist - Album",
            local_paths=self.payload["local_paths"],
            create_if_missing=True,
        )
        organize.assert_not_called()

    def test_organize_files_enabled(self):
        self.payload["organize_files"] = True

        with patch.object(
            main,
            "add_paths_to_manual_playlist",
        ) as manual, patch.object(
            main,
            "organize_album_playlist",
            return_value={"status": "updated"},
        ) as organize:

            result = main.manual_playlist_add_tracks(
                self.payload
            )

        self.assertEqual(result["status"], "updated")
        organize.assert_called_once_with(
            playlist_name="Artist - Album",
            local_paths=self.payload["local_paths"],
            create_if_missing=True,
            retire_originals=False,
        )
        manual.assert_not_called()

    def test_organize_files_disabled(self):
        self.payload["organize_files"] = False

        with patch.object(
            main,
            "add_paths_to_manual_playlist",
            return_value={"status": "updated"},
        ) as manual, patch.object(
            main,
            "organize_album_playlist",
        ) as organize:

            result = main.manual_playlist_add_tracks(
                self.payload
            )

        self.assertEqual(result["status"], "updated")
        manual.assert_called_once()
        organize.assert_not_called()

    def test_invalid_organize_files_value(self):
        self.payload["organize_files"] = "false"

        with patch.object(
            main,
            "add_paths_to_manual_playlist",
        ) as manual, patch.object(
            main,
            "organize_album_playlist",
        ) as organize:

            result = main.manual_playlist_add_tracks(
                self.payload
            )

        self.assertEqual(result["status"], "error")
        self.assertEqual(
            result["error"],
            "organize_files_must_be_boolean",
        )
        manual.assert_not_called()
        organize.assert_not_called()


    def test_retirement_enabled(self):
        self.payload["organize_files"] = True
        self.payload["retire_originals"] = True

        with patch.object(
            main,
            "organize_album_playlist",
            return_value={"status": "updated"},
        ) as organize:
            result = main.manual_playlist_add_tracks(
                self.payload
            )

        self.assertEqual(result["status"], "updated")

        organize.assert_called_once_with(
            playlist_name="Artist - Album",
            local_paths=self.payload["local_paths"],
            create_if_missing=True,
            retire_originals=True,
        )

    def test_retirement_requires_organization(self):
        self.payload["retire_originals"] = True

        with patch.object(
            main,
            "organize_album_playlist",
        ) as organize, patch.object(
            main,
            "add_paths_to_manual_playlist",
        ) as manual:

            result = main.manual_playlist_add_tracks(
                self.payload
            )

        self.assertEqual(result["status"], "error")
        self.assertEqual(
            result["error"],
            "retirement_requires_organization",
        )

        organize.assert_not_called()
        manual.assert_not_called()

    def test_invalid_retirement_value(self):
        self.payload["organize_files"] = True
        self.payload["retire_originals"] = "false"

        with patch.object(
            main,
            "organize_album_playlist",
        ) as organize:
            result = main.manual_playlist_add_tracks(
                self.payload
            )

        self.assertEqual(result["status"], "error")
        self.assertEqual(
            result["error"],
            "retire_originals_must_be_boolean",
        )

        organize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
