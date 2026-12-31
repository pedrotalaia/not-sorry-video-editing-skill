#!/usr/bin/env python3
"""Replace duplicate media in compositions/*/assets/ with hard links to one shared copy.

Dry-run by default; --apply makes changes. Files are compared by content. The kept copy
comes from the shared asset folders (default: assets/), then the first
composition. Composition files that match sources/ are reported and stay separate copies
even when shared copies exist. Nothing is ever linked to sources/. Repeats within a single
composition (often a backup beside its working file) are reported, not linked.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import sys

from _project import (ProjectError, digest, file_id, label, media_files, replace_with_link,
                      shared_roots, use_safe_output)


def composition_files(root: Path) -> list[Path]:
    base = root / "compositions"
    files = []
    for path in media_files(base):
        parts = path.relative_to(base).parts
        if len(parts) < 3 or parts[1] != "assets":
            continue
        if any(part.lower().startswith(("_pre-", "_backup", "backup", "bak.")) or
               part.lower().endswith((".bak", ".orig")) for part in parts[2:]):
            print(f"backup   {label(path, root)} (left alone)")
            continue
        files.append(path)
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", nargs="?", default=".", type=Path, help="project folder (default: current folder)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--audit", action="store_true", help="read-only inventory across the project, including work/ and revisions")
    mode.add_argument("--apply", action="store_true", help="make the changes")
    args = parser.parse_args()
    use_safe_output()

    root = args.root.expanduser().resolve()
    if args.audit:
        from _asset_audit import audit
        return audit(root)
    if not (root / "compositions").is_dir():
        raise ProjectError(f"No compositions/ in {root}")
    shared = []
    for folder in shared_roots(root):
        if folder.is_dir():
            shared += [p for p in media_files(folder)
                       if (root / "work").resolve() not in p.resolve().parents]
        else:
            print(f"note     shared folder not found: {label(folder, root)}")
    sources = media_files(root / "sources")
    if not (root / "sources").is_dir():
        print("note     sources/ not found: copies of original footage cannot be identified")
    footage_ids = {file_id(p) for p in sources}

    # Only files whose size matches another file need hashing, so footage is rarely read.
    in_compositions = composition_files(root)
    sizes = Counter(p.stat().st_size for p in in_compositions)
    shared = [p for p in shared if p.stat().st_size in sizes]
    sources = [p for p in sources if p.stat().st_size in sizes]
    for path in shared + sources:
        sizes[path.stat().st_size] += 1
    hashes: dict[tuple[int, int], str] = {}

    def group(paths: list[Path]) -> dict[str, list[Path]]:
        groups = defaultdict(list)
        for path in paths:
            if sizes[path.stat().st_size] > 1:
                key = file_id(path)
                if key not in hashes:
                    hashes[key] = digest(path)
                groups[hashes[key]].append(path)
        return groups

    shared_by_hash, source_by_hash = group(shared), group(sources)
    done = failed = footage = already = repeats = 0
    replaced: Counter = Counter()
    info = {}
    for key, files in group(in_compositions).items():
        originals = source_by_hash.get(key, [])
        keep = [p for p in shared_by_hash.get(key, []) if file_id(p) not in footage_ids]
        if originals:
            for path in files:
                footage += 1
                if file_id(path) in footage_ids:
                    print(f"WARNING  {label(path, root)} is hard-linked to {label(originals[0], root)}: replace it with a copy")
                else:
                    print(f"source   {label(path, root)} == {label(originals[0], root)} (stays a copy)")
            continue
        if not keep and len({p.relative_to(root / "compositions").parts[0] for p in files}) == 1:
            for path in files[1:]:
                if file_id(path) != file_id(files[0]):
                    repeats += 1
                    print(f"repeat   {label(path, root)} == {label(files[0], root)} (same composition, not linked)")
            continue
        keep = keep or files[:1]
        kept_ids = {file_id(p) for p in keep}
        for path in files:
            current = file_id(path)
            if current in kept_ids:
                already += path not in keep
                continue
            target = next((p for p in keep if file_id(p)[0] == current[0]), None)
            if target is None:
                print(f"skipped  {label(path, root)}: {label(keep[0], root)} is on another filesystem")
                failed += 1
                continue
            stat = path.stat()
            if args.apply:
                try:
                    replace_with_link(target, path)
                except OSError as error:
                    print(f"skipped  {label(path, root)}: {error.strerror}")
                    failed += 1
                    continue
            print(f"{'linked  ' if args.apply else 'dup     '} {label(path, root)} {'->' if args.apply else '=='} {label(target, root)}")
            done += 1
            replaced[current] += 1
            info[current] = (stat.st_size, stat.st_nlink)

    # Space comes back only when every link to the old copy is gone.
    freed = sum(info[i][0] for i, count in replaced.items() if count >= info[i][1]) / 1024 / 1024
    if args.apply:
        print(f"Linked {done} file(s), up to {freed:.1f} MB freed.", end=" ")
    else:
        print(f"{done} duplicate(s), up to {freed:.1f} MB reclaimable.", end=" ")
    print(f"{already} already linked, {footage} match sources/, {repeats} repeated in one composition, {failed} skipped.")
    if done and not args.apply:
        print("Dry-run: nothing changed. Re-run with --apply to hard-link the duplicates.")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ProjectError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(2)
