#!/usr/bin/env python3
"""Recreate the shared hard links listed in compositions/*/shared-assets.json.

Git does not preserve hard links, so run this after a clone, checkout or pull.
Dry-run by default; --apply makes changes. Safe to rerun. A file whose content differs
from the shared one is reported as a conflict and never overwritten.

Manifest: {"links": {"assets/logos/logo.png": "logos/logo.png"}}
  key    path in the composition, inside its assets/
  value  path in a shared asset folder (video-project.json "sharedAssets", first match wins)
"""

from __future__ import annotations

import argparse
from collections import Counter
import os
from pathlib import Path, PurePosixPath
import shutil
import sys

from _project import (ProjectError, file_id, find_path, is_within, label, media_files, read_json,
                      replace_with_link, same_content, shared_roots, use_safe_output)

MANIFEST = "shared-assets.json"


def check_relative(value: object, what: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise ProjectError(f"invalid {what}: {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ProjectError(f"{what} must stay inside its folder: {value!r}")
    return value


class Sync:
    def __init__(self, root: Path, apply: bool):
        self.root, self.apply = root, apply
        self.shared = shared_roots(root)
        self.sources = (root / "sources").resolve()
        self.footage_ids: set | None = None

    def is_footage(self, path: Path) -> bool:
        if is_within(path.resolve(), self.sources):
            return True
        if path.stat().st_nlink < 2:
            return False
        if self.footage_ids is None:
            self.footage_ids = {file_id(p) for p in media_files(self.sources)}
        return file_id(path) in self.footage_ids

    def entry(self, composition: Path, target_name: object, source_name: object) -> tuple[str, str]:
        """Return (status, detail) for one manifest line, making the change with --apply."""
        target_name = check_relative(target_name, "composition path")
        source_name = check_relative(source_name, "shared path")
        if PurePosixPath(target_name).parts[0] != "assets" or len(PurePosixPath(target_name).parts) < 2:
            raise ProjectError(f"composition path must be inside assets/: {target_name!r}")
        candidates = [find_path(folder, source_name) for folder in self.shared]
        source = next((p for p in candidates if p.is_file()), None)
        if source is None:
            return "missing", f"{source_name} is in no shared folder"
        source = source.resolve()  # link the real file, never a symlink
        if self.is_footage(source):
            return "refused", f"{source_name} is original footage: copy it instead"

        target = find_path(composition, target_name)
        if not is_within(target.parent.resolve(), composition.resolve()):
            return "refused", "a symlinked folder leads outside the composition"
        shown = label(source, self.root)
        exists = os.path.lexists(target)
        if exists:
            if target.is_symlink() or not target.is_file():
                return "conflict", "not a regular file; left untouched"
            if os.path.samefile(source, target):
                return "ok", shown
            if not same_content(source, target):
                return "conflict", f"content differs from {shown}; left untouched"

        parent = target.parent
        while not parent.exists():
            parent = parent.parent
        if parent.stat().st_dev != source.stat().st_dev:
            if exists:
                return "ok", f"{shown} (identical copy; other filesystem)"
            return self.copy(source, target, shown)
        if self.apply:
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                if exists:
                    replace_with_link(source, target)
                else:
                    os.link(source, target)  # fails rather than overwrites
            except FileExistsError:
                return "conflict", "appeared while syncing; left untouched"
            except OSError:  # the filesystem has no hard links
                return ("ok", f"{shown} (identical copy)") if exists else self.copy(source, target, shown)
        return "link", shown

    def copy(self, source: Path, target: Path, shown: str) -> tuple[str, str]:
        if self.apply:
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                with source.open("rb") as reader, target.open("xb") as writer:
                    shutil.copyfileobj(reader, writer)
            except FileExistsError:
                return "conflict", "appeared while syncing; left untouched"
            except OSError:
                target.unlink(missing_ok=True)
                raise
        return "copy", f"{shown} (hard link not possible here)"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", nargs="?", default=".", type=Path, help="project folder (default: current folder)")
    parser.add_argument("--apply", action="store_true", help="make the changes")
    args = parser.parse_args()
    use_safe_output()

    root = args.root.expanduser().resolve()
    manifests = sorted(root.glob(f"compositions/*/{MANIFEST}"))
    if not manifests:
        print(f"No compositions/*/{MANIFEST} in {root}: nothing to sync.")
        return 0
    sync = Sync(root, args.apply)
    totals: Counter = Counter()
    for manifest in manifests:
        try:
            links = read_json(manifest).get("links")
            if not isinstance(links, dict):
                raise ProjectError('expected {"links": {...}}')
        except ProjectError as error:
            print(f"error    {label(manifest, root)}: {error}")
            totals["error"] += 1
            continue
        for target, source in links.items():
            try:
                status, detail = sync.entry(manifest.parent, target, source)
            except (ProjectError, OSError) as error:
                status, detail = "error", str(error)
            totals[status] += 1
            print(f"{status:8} {label(manifest.parent, root)}/{target}: {detail}")

    problems = sum(totals[s] for s in ("conflict", "missing", "refused", "error"))
    changes = totals["link"] + totals["copy"]
    print(f"{changes} {'updated' if args.apply else 'to update'}, {totals['ok']} already in place, {problems} problem(s).")
    if changes and not args.apply:
        print("Dry-run: nothing changed. Re-run with --apply.")
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ProjectError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(2)
