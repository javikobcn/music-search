import unittest

from concurrent.futures import ThreadPoolExecutor
from threading import Event

from app import monitor
from app.services import manual_playlist_service
from app.services import album_playlist_service

from app.services.playlist_lock import (
    PLAYLIST_LOCK,
    synchronized_playlist_operation,
)


class TestPlaylistLock(unittest.TestCase):

    def test_operations_are_serialized(self):
        started = Event()
        entered = Event()
        release = Event()

        @synchronized_playlist_operation
        def operation():
            entered.set()

        def run():
            started.set()
            operation()

        with ThreadPoolExecutor(max_workers=1) as pool:
            try:
                with PLAYLIST_LOCK:
                    future = pool.submit(run)

                    self.assertTrue(
                        started.wait(timeout=2)
                    )

                    self.assertFalse(
                        entered.wait(timeout=0.1)
                    )

                future.result(timeout=2)

                self.assertTrue(entered.is_set())

            finally:
                release.set()

    def test_nested_operations_are_allowed(self):
        @synchronized_playlist_operation
        def inner():
            return "OK"

        @synchronized_playlist_operation
        def outer():
            return inner()

        self.assertEqual(outer(), "OK")

    def test_lock_is_released_after_exception(self):
        @synchronized_playlist_operation
        def failing():
            raise ValueError("Simulated failure")

        @synchronized_playlist_operation
        def working():
            return True

        with self.assertRaises(ValueError):
            failing()

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(working)

            self.assertTrue(
                future.result(timeout=2)
            )

    def test_playlist_functions_are_wrapped(self):
        functions = [
            monitor.update_playlist_m3u,
            monitor.finalize_playlist_folder,
            manual_playlist_service.relocate_single_to_playlist,
            manual_playlist_service.create_manual_playlist,
            manual_playlist_service.add_paths_to_manual_playlist,
            album_playlist_service.organize_album_playlist,
        ]

        for function in functions:
            with self.subTest(
                function=function.__name__
            ):
                self.assertTrue(
                    hasattr(function, "__wrapped__")
                )


if __name__ == "__main__":
    unittest.main()
