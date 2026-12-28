#!/usr/bin/env python3
"""Write the router excuse entry to entry.txt.

The entry is one line, checked against its character limit before
anything is written, then published atomically so a reader never
sees a half-written file.
"""

import os
import sys
import tempfile
from pathlib import Path

ENTRY_TEXT = (
    "Per policy, the final 1% requires a supervisor, two forms, and "
    "you admitting you watched the progress bar for 40 minutes "
    "instead of making tea."
)
MAX_LENGTH = 180


def validate(text):
    if not text or text != text.strip():
        raise ValueError("entry must be non-empty without outer spaces")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if not text.isprintable():
        raise ValueError("entry must not contain control characters")
    if len(text) > MAX_LENGTH:
        raise ValueError(f"entry is {len(text)} chars, limit {MAX_LENGTH}")
    return text


def output_dir():
    configured = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if configured:
        return Path(configured).expanduser()
    root = Path("/output")
    if root.is_dir() and os.access(root, os.W_OK):
        return root
    return Path("output")


def write_entry(directory, text):
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "entry.txt"
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return target


def main():
    try:
        write_entry(output_dir(), validate(ENTRY_TEXT))
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
