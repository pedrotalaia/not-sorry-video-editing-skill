"""Project-local incremental builds for video-editing generators. See references/reuse.md."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile

from _project import ProjectError, digest, is_within, read_json


class AssetCache:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        self.index = self._folder("work/cache") / "index.json"
        if self.index.is_symlink():
            raise ProjectError("Cache index must not be a symlink")
        self.records = read_json(self.index) if self.index.exists() else {}
        self.hashes = {}

    def _folder(self, folder):
        path = self.root / folder
        parts = path.relative_to(self.root).parts
        if ".." in parts or path.resolve() != path or is_within(path, (self.root / "sources").resolve()):
            raise ProjectError(f"Unsafe cache path: {path}")
        return path

    def _hash(self, path):
        st = path.stat()
        key = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        if key not in self.hashes:
            self.hashes[key] = digest(path)
        return self.hashes[key]

    def _recipe(self, folder, suffix, version, inputs, settings):
        directory = self._folder(folder)
        parts = directory.relative_to(self.root).parts
        if not (parts[:2] in (("work", "cache"), ("work", "previews"), ("work", "review"),
                              ("assets", "generated")) or parts[:1] == ("transcripts",)
                or (len(parts) >= 3 and parts[0] == "compositions" and parts[2] == "assets")):
            raise ProjectError(f"Unsupported output directory: {directory}")
        if not isinstance(inputs, (list, tuple)):
            raise ValueError("Provide inputs as an ordered list of paths")
        if not suffix.startswith(".") or not suffix[1:].isalnum() or not version:
            raise ValueError("Provide a file extension and generator version")
        record = {"generator": version, "settings": settings,
                  "inputs": [self._hash(self.root / p) for p in inputs]}
        encoded = json.dumps(record, sort_keys=True, allow_nan=False).encode()
        path = directory / (hashlib.sha256(encoded).hexdigest() + suffix)
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ProjectError(f"Unsafe cache target: {path}")
        return path, json.loads(encoded)

    def lookup(self, **recipe):
        """Return the verified output path, or None without writing anything."""
        path, _ = self._recipe(**recipe)
        entry = self.records.get(path.relative_to(self.root).as_posix())
        if entry and path.is_file() and path.stat().st_size and self._hash(path) == entry["sha256"]:
            return path
        return None

    def build(self, render, *, force=False, **recipe):
        """Call render(temporary_path) only on a miss. Raise on generation failure."""
        if not force:
            hit = self.lookup(**recipe)
            if hit:
                return hit
        path, record = self._recipe(**recipe)
        relative = path.relative_to(self.root).as_posix()
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent, prefix=".build-") as directory:
            tmp = Path(directory) / path.name
            render(tmp)
            if tmp.is_symlink() or not tmp.is_file() or not tmp.stat().st_size or tmp.stat().st_nlink != 1:
                raise ProjectError(f"Expected a new nonempty file for {relative}")
            if self._recipe(**recipe)[0] != path:
                raise ProjectError("Inputs changed during generation")
            record["sha256"] = digest(tmp)
            self._publish(tmp, path, relative, record)
        return path

    def _publish(self, tmp, path, relative, record):
        # Serialize only publication. Never overwrite another writer's index snapshot.
        self.index.parent.mkdir(parents=True, exist_ok=True)
        lock = self.index.with_suffix(".lock")
        try:
            lock.mkdir()
        except FileExistsError:
            raise ProjectError(f"Cache writer active or interrupted: {lock}. Retry after checking it.")
        try:
            records = read_json(self.index) if self.index.exists() else {}
            if path.exists() and digest(path) == record["sha256"]:
                pass  # An unindexed output was independently verified by regeneration.
            elif path.exists() and relative not in records:
                raise ProjectError(f"Unmanaged file conflicts with generated output: {path}")
            else:
                os.replace(tmp, path)
            records[relative] = record
            with tempfile.TemporaryDirectory(dir=self.index.parent, prefix=".index-") as directory:
                pending = Path(directory) / self.index.name
                pending.write_text(json.dumps(records, indent=2, allow_nan=False) + "\n", encoding="utf-8")
                os.replace(pending, self.index)
            self.records = records
        finally:
            lock.rmdir()
