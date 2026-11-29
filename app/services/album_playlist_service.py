from app.services.playlist_lock import synchronized_playlist_operation
import errno
import os
import shutil
from pathlib import Path

from . import manual_playlist_service as manual


LOSSLESS_EXTENSIONS = {
    ".flac", ".wav", ".alac", ".aiff",
}


def select_album_directory(
    playlist_name: str,
    local_paths: list[Path],
) -> Path:
    name = manual.sanitize_playlist_filename(
        playlist_name
    )

    normal = (
        manual.DOWNLOADS_ROOT
        / "normal" / "playlists" / name
    )

    lossless = (
        manual.DOWNLOADS_ROOT
        / "lossless" / "playlists" / name
    )

    suffix = " - lossless"

    if name.casefold().endswith(suffix):
        base_name = name[:-len(suffix)].strip()

        if not base_name:
            raise ValueError("Invalid lossless album name")

        canonical = (
            manual.DOWNLOADS_ROOT
            / "lossless" / "playlists" / base_name
        )

        legacy = lossless

        existing_lossless = [
            path for path in (canonical, legacy)
            if path.exists() or path.is_symlink()
        ]

        if len(existing_lossless) > 1:
            raise ValueError(
                "Ambiguous lossless album directories"
            )

        destination = (
            existing_lossless[0]
            if existing_lossless
            else canonical
        )

        if destination.resolve() != destination.absolute():
            raise ValueError("Unsafe album directory")

        if destination.exists() and not destination.is_dir():
            raise ValueError("Album destination is not a directory")

        return destination

    existing = [
        path for path in (normal, lossless)
        if path.exists() or path.is_symlink()
    ]

    if len(existing) > 1:
        raise ValueError(
            "Album exists in both quality directories"
        )

    if existing:
        destination = existing[0]

    else:
        lossless_count = sum(
            path.suffix.casefold()
            in LOSSLESS_EXTENSIONS
            for path in local_paths
        )

        mp3_count = sum(
            path.suffix.casefold() == ".mp3"
            for path in local_paths
        )

        destination = (
            lossless
            if lossless_count > mp3_count
            else normal
        )

    if destination.resolve() != destination.absolute():
        raise ValueError(
            "Unsafe album directory"
        )

    if destination.exists() and not destination.is_dir():
        raise ValueError(
            "Album destination is not a directory"
        )

    return destination


def same_audio_file(source: Path, destination: Path) -> bool:
    if source.samefile(destination):
        return True

    if source.stat().st_size != destination.stat().st_size:
        return False

    with source.open("rb") as left, destination.open("rb") as right:
        while True:
            first = left.read(1024 * 1024)
            second = right.read(1024 * 1024)

            if first != second:
                return False

            if not first:
                return True


def copy_single_exclusive(
    source: Path,
    destination: Path,
) -> None:
    # Exclusive creation: never overwrite existing audio.
    handle = destination.open("xb")

    try:
        with handle:
            with source.open("rb") as original:
                shutil.copyfileobj(original, handle)

        shutil.copystat(source, destination)

        if not same_audio_file(source, destination):
            raise OSError("Audio copy verification failed")

    except Exception:
        destination.unlink(missing_ok=True)
        raise


def link_single_to_album(
    source: Path,
    destination_dir: Path,
) -> Path:
    # Never relocate files from the general library
    # or from another playlist.
    if not manual.is_direct_slskd_single(source):
        return source

    if (
        source.resolve(strict=True) != source.absolute()
        or not source.is_file()
    ):
        raise ValueError("Unsafe source file")

    if destination_dir.resolve() != destination_dir.absolute():
        raise ValueError("Unsafe destination directory")

    destination_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    index = 1

    while True:
        filename = (
            source.name
            if index == 1
            else (
                f"{source.stem} "
                f"({index}){source.suffix}"
            )
        )

        destination = (
            destination_dir / filename
        )

        if destination.is_symlink():
            index += 1
            continue

        if destination.exists():
            if (
                destination.is_file()
                and same_audio_file(source, destination)
            ):
                return destination

            index += 1
            continue

        try:
            os.link(source, destination)

        except FileExistsError:
            continue

        except OSError as exc:
            unsupported = {
                errno.EXDEV,
                errno.EPERM,
                errno.ENOSYS,
                errno.EOPNOTSUPP,
            }

            if exc.errno not in unsupported:
                raise

            try:
                copy_single_exclusive(
                    source,
                    destination,
                )

            except FileExistsError:
                continue

        return destination


def retire_album_single(
    source: Path,
    target: Path,
    playlist_path: Path,
) -> bool:
    from .queue_service import (
        update_local_path_references,
    )

    if source == target:
        return False

    if not manual.is_direct_slskd_single(source):
        return False

    try:
        if (
            not source.is_file()
            or not target.is_file()
            or source.resolve(strict=True) != source
            or target.resolve(strict=True) != target
        ):
            return False

        if not same_audio_file(source, target):
            return False

        # Verify that the album references the new path
        # and no longer requires the original path.
        try:
            content = playlist_path.read_text(
                encoding="utf-8-sig"
            )
        except UnicodeDecodeError:
            content = playlist_path.read_text(
                encoding="latin-1"
            )

        target_referenced = False

        for line in content.splitlines():
            entry = line.strip()

            if not entry or entry.startswith("#"):
                continue

            candidate = manual.m3u_entry_to_local_path(
                entry
            )

            if candidate is None:
                return False

            if candidate == target:
                target_referenced = True
                continue

            if candidate == source:
                return False

            if candidate.is_file():
                if candidate.samefile(source):
                    return False

        if not target_referenced:
            return False

        # Keep the original if another known playlist
        # still references this audio file.
        references = manual.find_playlists_containing_path(
            str(source),
            strict=True,
        )

        if references.get("status") != "ok":
            return False

        for item in references.get("playlists", []):
            if item.get("filename") != playlist_path.name:
                return False

        # Persist the new history path before removing
        # the original directory entry.
        update_local_path_references(
            str(source),
            str(target),
        )

        # Check again immediately before unlinking.
        if (
            source.resolve(strict=True) != source
            or target.resolve(strict=True) != target
            or not same_audio_file(source, target)
        ):
            return False

        source.unlink()

        print(
            f"[ALBUM SINGLE RETIRED] "
            f"source={str(source)!r} | "
            f"target={str(target)!r}",
            flush=True,
        )

        return True

    except Exception as exc:
        print(
            f"[ALBUM SINGLE RETAINED] "
            f"source={str(source)!r} | "
            f"error={exc!r}",
            flush=True,
        )

        return False


@synchronized_playlist_operation
def organize_album_playlist(
    playlist_name: str,
    local_paths: list[str],
    create_if_missing: bool = False,
    retire_originals: bool = False,
) -> dict:
    import tempfile
    import stat

    try:
        if not playlist_name.strip():
            raise ValueError("Empty playlist name")

        if any(c in playlist_name for c in "\r\n\0"):
            raise ValueError("Invalid playlist name")

        safe_name = manual.sanitize_playlist_filename(
            playlist_name
        )

        playlist_path = (
            manual.find_playlist(playlist_name)
            or manual.find_playlist(safe_name)
        )

        if playlist_path is None:
            if not create_if_missing:
                return {"status": "not_found"}

            playlist_path = (
                manual.PLAYLISTS_ROOT
                / f"{safe_name}.m3u"
            )

        if playlist_path.is_symlink():
            raise ValueError("Unsafe playlist path")

        # Validate all requested files before making changes.
        sources = list(dict.fromkeys(
            Path(path) for path in local_paths
        ))

        if not sources:
            raise ValueError("No audio files supplied")

        for source in sources:
            if (
                not source.is_absolute()
                or not source.is_file()
                or source.resolve(strict=True) != source
                or source.suffix.casefold()
                not in manual.AUDIO_EXTENSIONS
                or not (
                    source.is_relative_to(
                        manual.DOWNLOADS_ROOT
                    )
                    or source.is_relative_to(
                        manual.LIBRARY_ROOT
                    )
                )
                or any(c in str(source) for c in "\r\n\0")
            ):
                raise ValueError(
                    f"Invalid audio path: {source}"
                )

        original = None

        if playlist_path.exists():
            original = playlist_path.read_bytes()

        if original is None:
            lines = ["#EXTM3U"]
        else:
            try:
                content = original.decode("utf-8-sig")
            except UnicodeDecodeError:
                content = original.decode("latin-1")

            lines = content.splitlines()

        destination_dir = select_album_directory(
            safe_name,
            sources,
        )

        replacements = {}
        targets = {}

        # Prepare destination files without deleting sources.
        for source in sources:
            target = link_single_to_album(
                source,
                destination_dir,
            )

            entry = manual.local_path_to_m3u_entry(
                str(target)
            )

            if not entry:
                raise ValueError(
                    f"Cannot create M3U entry: {target}"
                )

            replacements[source] = target
            targets[target] = entry

        output = []
        represented = set()

        # Rewrite existing references instead of appending
        # duplicate entries for the same selected files.
        for line in lines:
            stripped = line.strip()

            if not stripped or stripped.startswith("#"):
                output.append(line)
                continue

            previous = manual.m3u_entry_to_local_path(
                stripped
            )

            target = replacements.get(
                previous,
                previous,
            )

            if target not in targets:
                output.append(line)
                continue

            if target in represented:
                continue

            output.append(targets[target])
            represented.add(target)

        duplicates = len(represented)
        added = 0

        for target, entry in targets.items():
            if target in represented:
                continue

            output.append(entry)
            represented.add(target)
            added += 1

        if not output:
            output = ["#EXTM3U"]

        changed = (
            original is None
            or output != lines
        )

        if changed:
            playlist_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            temporary = None

            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=playlist_path.parent,
                    prefix=".album-playlist-",
                    suffix=".tmp",
                    delete=False,
                ) as handle:
                    temporary = Path(handle.name)
                    handle.write(
                        "\n".join(output) + "\n"
                    )

                # Avoid overwriting a playlist changed
                # while the links were being prepared.
                if original is not None:
                    if (
                        playlist_path.is_symlink()
                        or playlist_path.read_bytes()
                        != original
                    ):
                        raise ValueError(
                            "Playlist changed during operation"
                        )

                    os.chmod(
                        temporary,
                        stat.S_IMODE(
                            playlist_path.stat().st_mode
                        ),
                    )

                else:
                    if (
                        playlist_path.exists()
                        or playlist_path.is_symlink()
                    ):
                        raise ValueError(
                            "Playlist already created"
                        )

                    os.chmod(temporary, 0o644)

                os.replace(
                    temporary,
                    playlist_path,
                )

            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)

        stats = manual.get_playlist_stats(
            playlist_path
        )

        retired_originals = 0
        retained_originals = 0

        if retire_originals:
            for original_path, target_path in replacements.items():
                if original_path == target_path:
                    continue

                if retire_album_single(
                    original_path,
                    target_path,
                    playlist_path,
                ):
                    retired_originals += 1
                else:
                    retained_originals += 1

        return {
            "status": "updated" if changed else "unchanged",
            "playlist": playlist_path.stem,
            "added": added,
            "duplicates": duplicates,
            "invalid": 0,
            "organized": sum(
                source != target
                for source, target in replacements.items()
            ),
            "directory": str(destination_dir),
            "retired_originals": retired_originals,
            "retained_originals": retained_originals,
            **stats,
        }

    except (OSError, ValueError, RuntimeError) as exc:
        return {
            "status": "error",
            "error": str(exc),
        }
