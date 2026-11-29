import unittest

from types import SimpleNamespace
from unittest.mock import patch

from app.services import album_service


class TestAlbumProgress(unittest.TestCase):

    def completed(self, path):
        return {
            "status": "completed",
            "download": {
                "local_path": path,
                "length": 240,
                "local_size": 8000000,
            },
        }

    def get_task(self, results, jobs=None):
        entries = [
            {
                "track": f"Song {index}",
                "result": result,
            }
            for index, result in enumerate(results, 1)
        ]

        tasks = {
            "test-task": {
                "task_id": "test-task",
                "artist": "Test Artist",
                "album": "Test Album",
                "status": "search_complete",
                "tracks_found": len(entries),
                "processed": len(entries),
                "results": entries,
                "error": None,
            }
        }

        with patch.object(
            album_service,
            "_album_tasks",
            tasks,
        ), patch.object(
            album_service,
            "find_by_job_id",
            side_effect=(jobs or {}).get,
        ):
            return album_service.get_album_download_task(
                "test-task"
            )

    def test_distinct_paths(self):
        result = self.get_task([
            self.completed("/downloads/normal/a.mp3"),
            self.completed("/downloads/normal/b.mp3"),
        ])

        self.assertEqual(result["downloaded"], 2)
        self.assertEqual(result["unique_downloaded"], 2)
        self.assertEqual(result["duplicate_paths"], 0)
        self.assertEqual(result["finished"], 2)
        self.assertTrue(result["done"])

    def test_duplicate_paths_do_not_block_completion(self):
        result = self.get_task([
            self.completed("/downloads/normal/a.mp3"),
            self.completed("/downloads/normal/a.mp3"),
        ])

        self.assertEqual(result["downloaded"], 2)
        self.assertEqual(result["unique_downloaded"], 1)
        self.assertEqual(result["duplicate_paths"], 1)
        self.assertEqual(result["finished"], 2)
        self.assertTrue(result["done"])

    def test_existing_and_new_track_share_path(self):
        path = "/downloads/normal/a.mp3"

        job = SimpleNamespace(
            status="completed",
            local_path=path,
            length=240,
            local_size=8000000,
        )

        result = self.get_task(
            [
                self.completed(path),
                {
                    "status": "queued",
                    "job_id": "job-1",
                },
            ],
            jobs={"job-1": job},
        )

        self.assertEqual(result["unique_downloaded"], 1)
        self.assertEqual(result["duplicate_paths"], 1)
        self.assertEqual(result["finished"], 2)
        self.assertTrue(result["done"])

    def test_completed_without_path_is_failed(self):
        result = self.get_task([
            self.completed(None),
            self.completed("/downloads/normal/a.mp3"),
        ])

        self.assertEqual(result["unique_downloaded"], 1)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["finished"], 2)
        self.assertTrue(result["done"])


if __name__ == "__main__":
    unittest.main()
