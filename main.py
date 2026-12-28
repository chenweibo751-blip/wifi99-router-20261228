#!/usr/bin/env python3
"""Write the router's one-line excuse to ``entry.txt``.

Deliberately small and deterministic: validate before touching the
filesystem, choose an output directory in a documented order, and
publish with an atomic rename so no reader sees a partial file.
"""

from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path

ENTRY_TEXT: str = (
    "Per policy, the final 1% requires a supervisor, two forms, and "
    "you admitting you watched the progress bar for 40 minutes "
    "instead of making tea."
)

MIN_ENTRY_LENGTH: int = 1
MAX_ENTRY_LENGTH: int = 180

OUTPUT_ENV_VAR: str = "MAKEFUN_OUTPUT_DIR"
ENTRY_FILENAME: str = "entry.txt"
ROOT_OUTPUT_DIR: Path = Path("/output")
LOCAL_OUTPUT_DIR: Path = Path("output")
DIRECTORY_MODE: int = 0o755
FILE_MODE: int = 0o644


class EntryValidationError(ValueError):
    """Raised when the entry does not satisfy the one-line contract."""


def validate_entry(text: str) -> str:
    """Return ``text`` unchanged if it is a valid one-line entry.

    Explicit checks (not asserts, so they survive ``python -O``) cover
    embedded line breaks, surrounding whitespace, control characters,
    emptiness, and the length limit.
    """
    if not isinstance(text, str):
        raise EntryValidationError(f"entry must be str, got {type(text).__name__}")
    if "\n" in text or "\r" in text:
        raise EntryValidationError("entry must be a single line")
    if not text.isprintable():
        raise EntryValidationError("entry must not contain control characters")
    if text != text.strip():
        raise EntryValidationError("entry must not have leading or trailing whitespace")
    length = len(text)
    if length < MIN_ENTRY_LENGTH:
        raise EntryValidationError("entry must not be empty")
    if length > MAX_ENTRY_LENGTH:
        raise EntryValidationError(
            f"entry is {length} characters; the limit is {MAX_ENTRY_LENGTH}"
        )
    return text


def resolve_output_dir(environ: Mapping[str, str] | None = None) -> Path:
    """Choose where ``entry.txt`` goes: $MAKEFUN_OUTPUT_DIR, then a
    writable ``/output``, then ``./output``."""
    env: Mapping[str, str] = os.environ if environ is None else environ
    configured = env.get(OUTPUT_ENV_VAR, "").strip()
    if configured:
        return Path(configured).expanduser()
    if ROOT_OUTPUT_DIR.is_dir() and os.access(ROOT_OUTPUT_DIR, os.W_OK):
        return ROOT_OUTPUT_DIR
    return LOCAL_OUTPUT_DIR


def ensure_output_dir(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    if directory != ROOT_OUTPUT_DIR:
        os.chmod(directory, DIRECTORY_MODE)
    return directory


def write_entry_atomically(directory: Path, text: str) -> Path:
    target = directory / ENTRY_FILENAME
    payload = validate_entry(text) + "\n"
    handle, temp_name = tempfile.mkstemp(dir=directory, prefix=".entry-", suffix=".tmp")
    temp_path = Path(temp_name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(temp_path, FILE_MODE)
        os.replace(temp_path, target)
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise
    _fsync_directory(directory)
    return target


def _fsync_directory(directory: Path) -> None:
    try:
        dir_fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(dir_fd)
    except OSError:
        pass
    finally:
        os.close(dir_fd)


def main() -> int:
    try:
        text = validate_entry(ENTRY_TEXT)
        directory = ensure_output_dir(resolve_output_dir())
        write_entry_atomically(directory, text)
    except (EntryValidationError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
