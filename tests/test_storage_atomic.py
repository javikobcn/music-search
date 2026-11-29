import json
import tempfile
import unittest

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from app.services import storage_service
from app.services import queue_service


class TestAtomicHistory(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.folder = Path(self.temp.name)
        self.path = self.folder / "downloads.json"

        self.original = b'[{"track": "Original"}]'
        self.path.write_bytes(self.original)

        patcher = patch.object(
            storage_service,
            "DATA_FILE",
            self.path,
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def job(self, track):
        job = Mock()
        job.to_dict.return_value = {
            "track": track,
        }
        return job

    def test_atomic_save_preserves_history_limit(self):
        jobs = [
            self.job("First"),
            self.job("Second"),
            self.job("Third"),
        ]

        with patch.object(
            storage_service,
            "MAX_HISTORY",
            2,
        ):
            storage_service.save_downloads(jobs)

        self.assertEqual(
            json.loads(self.path.read_text()),
            [
                {"track": "Second"},
                {"track": "Third"},
            ],
        )

        self.assertEqual(
            list(self.folder.glob(".downloads-*.tmp")),
            [],
        )

    def test_partial_write_preserves_original(self):
        def broken_dump(data, handle, **kwargs):
            handle.write("[")
            raise OSError("Simulated write failure")

        with patch.object(
            storage_service.json,
            "dump",
            side_effect=broken_dump,
        ):
            with self.assertRaises(OSError):
                storage_service.save_downloads(
                    [self.job("New")]
                )

        self.assertEqual(
            self.path.read_bytes(),
            self.original,
        )

        self.assertEqual(
            list(self.folder.glob(".downloads-*.tmp")),
            [],
        )

    def test_failed_replace_preserves_original(self):
        with patch(
            "os.replace",
            side_effect=OSError("Replace failed"),
        ):
            with self.assertRaises(OSError):
                storage_service.save_downloads(
                    [self.job("New")]
                )

        self.assertEqual(
            self.path.read_bytes(),
            self.original,
        )

        self.assertEqual(
            list(self.folder.glob(".downloads-*.tmp")),
            [],
        )

    def test_history_paths_rollback_on_failure(self):
        old = "/downloads/normal/song.mp3"
        new = "/downloads/normal/playlists/Album/song.mp3"

        jobs = [
            SimpleNamespace(local_path=old),
            SimpleNamespace(local_path=old),
        ]

        with patch.object(
            queue_service,
            "_downloads",
            jobs,
        ), patch.object(
            queue_service,
            "save_downloads",
            side_effect=OSError("Save failed"),
        ):
            with self.assertRaises(OSError):
                queue_service.update_local_path_references(
                    old,
                    new,
                )

        self.assertEqual(
            [job.local_path for job in jobs],
            [old, old],
        )


if __name__ == "__main__":
    unittest.main()
