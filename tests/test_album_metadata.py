import unittest

from types import SimpleNamespace
from unittest.mock import patch

from app.services import album_service


class TestAlbumMetadata(unittest.TestCase):

    def get_task(self, result):
        return {
            "test-task": {
                "task_id": "test-task",
                "artist": "Test Artist",
                "album": "Test Album",
                "status": "search_complete",
                "tracks_found": 1,
                "processed": 1,
                "results": [
                    {
                        "track": "Test Song",
                        "result": result,
                    }
                ],
                "error": None,
            }
        }

    def test_existing_track_metadata(self):
        tasks = self.get_task({
            "status": "completed",
            "download": {
                "local_path": "/downloads/normal/song.mp3",
                "length": 240,
                "local_size": 8000000,
            },
        })

        with patch.object(
            album_service,
            "_album_tasks",
            tasks,
        ):
            result = album_service.get_album_download_task(
                "test-task"
            )

        track = result["completed_tracks"][0]

        self.assertEqual(track["length"], 240)
        self.assertEqual(track["local_size"], 8000000)

    def test_newly_downloaded_track_metadata(self):
        tasks = self.get_task({
            "status": "queued",
            "job_id": "test-job",
        })

        job = SimpleNamespace(
            status="completed",
            local_path="/downloads/lossless/song.flac",
            length=300,
            local_size=35000000,
        )

        with patch.object(
            album_service,
            "_album_tasks",
            tasks,
        ), patch.object(
            album_service,
            "find_by_job_id",
            return_value=job,
        ):
            result = album_service.get_album_download_task(
                "test-task"
            )

        track = result["completed_tracks"][0]

        self.assertEqual(track["length"], 300)
        self.assertEqual(track["local_size"], 35000000)


if __name__ == "__main__":
    unittest.main()
