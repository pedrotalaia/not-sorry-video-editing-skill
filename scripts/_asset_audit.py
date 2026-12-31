"""Read-only project media inventory, including versioned work and previews."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import re

from _project import ProjectError, digest, file_id, label, media_files, read_json, shared_roots

IMAGES = set(".png .jpg .jpeg .webp .avif .bmp .tiff .tif .gif .heic".split())
MEDIA = IMAGES | set((".svg .pdf .mp4 .mov .m4v .mkv .webm .avi .mts .mxf .mpg .mpeg "
                      ".wav .mp3 .m4a .aac .flac .ogg .aif .aiff .ttf .otf .woff .woff2 .srt .vtt").split())


def image_size(path):
    if path.suffix.lower() == ".png":
        with path.open("rb") as f:
            data = f.read(24)
        if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) == 24:
            return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:], "big")
        return None
    try:
        from PIL import Image
        with Image.open(path) as image:
            return image.size
    except (ImportError, OSError):
        return None


def audit(root: Path) -> int:
    if not root.is_dir():
        raise ProjectError(f"No project folder: {root}")
    shared = {p for folder in shared_roots(root) for p in media_files(folder)}
    sizes, images = defaultdict(list), defaultdict(list)
    for path in sorted(set(media_files(root)) | shared):
        if path.suffix.lower() not in MEDIA:
            continue
        sizes[path.stat().st_size].append(path)
        if path.suffix.lower() in IMAGES and root / "sources" not in path.parents:
            stem = path.stem.casefold()
            slide = re.fullmatch(r"(?:s|p|slide|page)[-_]?(\d+)(?:-\1)?", stem)
            key = "page " + str(int(slide[1])) if slide else re.sub(r"[-_]\d+x\d+$", "", stem)
            images[key].append(path)

    manifests = {}
    copies = potential = linked = sources = missing = 0
    for size, paths in sizes.items():
        if len(paths) < 2:
            continue
        ids, groups = defaultdict(list), defaultdict(list)
        for path in paths:
            ids[file_id(path)].append(path)
        for names in ids.values():
            if len(names) > 1:
                linked += len(names) - 1
                print("linked  ", " = ".join(label(p, root) for p in names))
                if any(root / "sources" in p.parents for p in names):
                    print("WARNING  hard link involving original media")
            groups[digest(names[0]) if len(ids) > 1 else None].append(names)
        for group in groups.values():
            files = [p for names in group for p in names]
            if any(p in shared for p in files):
                for p in files:
                    if root / "compositions" not in p.parents:
                        continue
                    parts = p.relative_to(root / "compositions").parts
                    if len(parts) < 3 or parts[1] != "assets":
                        continue
                    comp = root / "compositions" / parts[0]
                    if comp not in manifests:
                        manifest = comp / "shared-assets.json"
                        manifests[comp] = read_json(manifest).get("links", {}) if manifest.exists() else {}
                    if not isinstance(manifests[comp], dict):
                        raise ProjectError(f"Invalid links in {comp / 'shared-assets.json'}")
                    if p.relative_to(comp).as_posix() not in manifests[comp]:
                        missing += 1
                        print("no-manifest-entry ", label(p, root))
            if len(group) < 2:
                continue
            if any(root / "sources" in p.parents for p in files):
                sources += sum(all(root / "sources" not in p.parents for p in names) for names in group)
                kind = "source-match"
            else:
                copies += len(group) - 1
                # One physical file must remain. External links can prevent freeing others.
                potential += size * min(len(group) - 1, sum(
                    len(names) == names[0].stat().st_nlink for names in group))
                if all(root / "work" in p.parents for p in files):
                    kind = "work-repeat"
                elif all("exports" in p.parts for p in files):
                    kind = "export-repeat"
                else:
                    kind = "exact"
            print(kind, " == ".join(label(names[0], root) for names in group))

    for key, paths in images.items():
        if len(paths) < 2:
            continue
        dimensions = {p: image_size(p) for p in paths}
        if len(set(dimensions.values()) - {None}) > 1:
            print("possible-variant", key, ", ".join(
                f"{label(p, root)} ({s[0]}x{s[1]})" for p, s in dimensions.items() if s))
    print(f"Read-only: {sum(map(len, sizes.values()))} media paths, {copies} extra identical files "
          f"(up to {potential:,} bytes before filesystem sharing), {linked} additional hard links, "
          f"{sources} source matches, {missing} missing manifest entries.")
    return 0
