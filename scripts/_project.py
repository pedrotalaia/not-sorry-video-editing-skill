"""Shared helpers for dedupe_assets.py and sync_shared_assets.py (standard library only)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
import unicodedata

CONFIG_NAME = "video-project.json"
DEFAULT_SHARED = ["assets"]


class ProjectError(Exception):
    """A setup problem to show the user without a traceback."""


def use_safe_output() -> None:
    """Never crash printing an accented filename in a limited locale."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")


def is_within(path: Path, parent: Path) -> bool:
    return path == parent or parent in path.parents


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ProjectError(f"{path}: {error}") from error
    if not isinstance(data, dict):
        raise ProjectError(f"{path}: expected a JSON object")
    return data


def shared_roots(root: Path) -> list[Path]:
    """Shared asset folders, in lookup order. Paths in the config are relative to root."""
    config = root / CONFIG_NAME
    names = read_json(config).get("sharedAssets", DEFAULT_SHARED) if config.is_file() else DEFAULT_SHARED
    if not isinstance(names, list) or not names or not all(isinstance(n, str) and n for n in names):
        raise ProjectError(f"{config}: sharedAssets must be a non-empty list of folder paths")
    sources = (root / "sources").resolve()
    folders = []
    for name in names:
        folder = Path(os.path.normpath(root / name))
        real = folder.resolve()
        if is_within(real, sources) or is_within(sources, real):
            raise ProjectError(f"{config}: shared folder {name!r} overlaps sources/")
        if is_within((root / "compositions").resolve(), real) or is_within(real, (root / "compositions").resolve()):
            raise ProjectError(f"{config}: shared folder {name!r} overlaps compositions/")
        folders.append(folder)
    return folders


def media_files(folder: Path) -> list[Path]:
    """Regular, non-empty files. Skips symlinks, hidden files, caches and node_modules."""
    found = []
    for current, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "node_modules")
        for name in sorted(names):
            path = Path(current, name)
            if not name.startswith(".") and not path.is_symlink() and path.is_file() and path.stat().st_size:
                found.append(path)
    return found


def file_id(path: Path) -> tuple[int, int]:
    info = path.stat()
    return info.st_dev, info.st_ino


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def same_content(a: Path, b: Path) -> bool:
    return a.stat().st_size == b.stat().st_size and digest(a) == digest(b)


def find_path(folder: Path, relative: str) -> Path:
    """Join relative to folder, matching accents whether stored composed (NFC) or not (NFD)."""
    path = folder
    for part in Path(relative).parts:
        exact = path / part
        if not os.path.lexists(exact) and path.is_dir():
            wanted = unicodedata.normalize("NFC", part)
            exact = next((p for p in path.iterdir() if unicodedata.normalize("NFC", p.name) == wanted), exact)
        path = exact
    return path


def replace_with_link(source: Path, target: Path) -> None:
    """Swap target for a hard link to source. The target stays intact if linking fails."""
    temporary = target.with_name(f".link-tmp-{os.getpid()}")
    os.link(source, temporary)
    try:
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()


def label(path: Path, root: Path) -> str:
    return os.path.relpath(path, root)
