import json
from pathlib import Path

DATA_FILE = Path("/app/data/downloads.json")

MAX_HISTORY = 500

def save_downloads(downloads):
    import os
    import stat
    import tempfile
    from pathlib import Path

    DATA_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    history = downloads[-MAX_HISTORY:]
    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=DATA_FILE.parent,
            prefix=".downloads-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)

            json.dump(
                [job.to_dict() for job in history],
                handle,
                indent=2,
                ensure_ascii=False,
            )

            handle.flush()
            os.fsync(handle.fileno())

        if DATA_FILE.exists():
            os.chmod(
                temporary,
                stat.S_IMODE(DATA_FILE.stat().st_mode),
            )

        os.replace(temporary, DATA_FILE)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def load_downloads():

    if not DATA_FILE.exists():
        return []

    with DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)
    