from functools import wraps
from threading import RLock


PLAYLIST_LOCK = RLock()


def synchronized_playlist_operation(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        with PLAYLIST_LOCK:
            return function(*args, **kwargs)

    return wrapper
