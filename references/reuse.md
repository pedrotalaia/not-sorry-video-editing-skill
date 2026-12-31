# Incremental builds and reuse

## Before a revision

1. Locate the client root. Review the current edit plan, existing generators, asset manifests and previous outputs. Preserve the existing layout. Check whether a requested screenshot, slide or other artifact already exists at the required quality.
2. Reuse an existing file in place when its inputs and processing are verifiable. For older projects, check the recorded command and source revision or compare against a verified output. A matching filename alone proves little. Never move or silently adopt unknown files.
3. Build only changed dependencies. For a caption correction, reuse the base cut, speech cleanup, transcript and unchanged captions. Render a new numbered export only when needed. Preserve older exports and still run delivery QA.
4. Keep each project's cache local. Never run cleanup as part of an edit.

## Where each output belongs

| Consumer | Destination |
|---|---|
| Shared production screenshots, slides and graphics | Client `assets/generated/` subfolders for screenshots, slides and graphics |
| One composition's unique cut or matte | `compositions/<slug>/assets/` |
| FFmpeg intermediates including caption PNGs, shot segments and cleaned audio | `work/cache/<operation>/`, referenced directly |
| Speech recognition | `transcripts/`, keep manual corrections separate |
| Contact sheets and low-resolution review | `work/previews/` |
| QA samples | `work/review/` |

For shared production files, include the client `assets` directory in `sharedAssets` when using a custom configuration. Merge each generated path into the composition's [shared asset manifest](composition-projects.md#shared-asset-manifest), then use the existing sync script. Use the generated filename at both ends so a changed recipe has a fresh path. Update the HTML to reference that name. Keep old versions intact. Never hard-link original footage or a temporary work file. If an existing preview has verified production quality, reuse its bytes by creating the permanent shared file once, without re-extracting the frame. Leave existing project paths intact.

## Python generator pattern

Put the installed skill's `scripts/` directory on the generator's Python import path. Create one cache per client per run. Use a short operation name and a version that changes when the rendering algorithm or relevant tool changes.

```python
from pathlib import Path
import subprocess
from asset_cache import AssetCache

root = Path.cwd().resolve()  # run from the client directory
cache = AssetCache(root)

def screenshot(video, time_ms):
    video = root / video
    def render(out):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{time_ms / 1000:.3f}",
                        "-i", str(video), "-frames:v", "1", "-vf", "scale=1920:-2",
                        str(out)], check=True)
    return cache.build(render, folder="assets/generated/screenshots", suffix=".png",
                       version="frame-v1", inputs=[video],
                       settings={"time_ms": time_ms, "width": 1920})

def caption(text, font, style, draw):
    # draw writes a single PNG or raises. Pass this path directly to FFmpeg.
    return cache.build(lambda out: draw(text, font, style, out),
                       folder="work/cache/captions", suffix=".png",
                       version="caption-v1", inputs=[font],
                       settings={"text": text, "style": style})
```

Pass an ordered list of file inputs and JSON-compatible settings. Do not include an export version, composition name or caption index unless it actually affects the output. Use the same folder and recipe across consumers. Include all dependencies that affect pixels, samples or text.

- Slides need the PDF, page number, dimensions and rasterizer settings. Screenshots need the source, timestamp, crop, orientation and scale.
- Caption images need exact text, font files, colors, layout, effects and dimensions. Keep timing in the overlay plan unless it changes the pixels.
- Split extraction, audio cleanup, loudness measurement and transcription into individual steps. Pass the previous step's file as input. Include channel selection, ranges, filters, language, model and decoding settings where relevant.
- Key cuts by ordered sources, segment boundaries, framing, speed, grading and codec settings. Reuse unchanged video streams on audio-only revisions. Key QA frames by render and sample time.

`cache.lookup(**recipe)` checks the same arguments as `build` without the callback and returns a verified path or `None`. Successful builds register automatically in `work/cache/index.json`. Use `force=True` only for intentional regeneration. Inputs and outputs are hashed once per unchanged file per process. A missing or corrupt managed artifact triggers a rebuild. A conflicting unindexed file stops publication. Treat generated files as immutable and save manual edits separately.

The callback must write a new complete file at the temporary path, check tool exit status, validate the result as needed and raise on failure. Publication uses atomic replacement. An interrupted writer may leave `work/cache/index.lock`. Verify no writer is running before removing that empty directory. Never delete the cache to fix a single failed step.

## Read-only audit

Run `python3 /path/to/video-editing/scripts/dedupe_assets.py <client> --audit` on demand. This checks common media, font and subtitle extensions, including configured shared folders. Hidden files, symlinks and node_modules are skipped. The audit never applies links. It groups equal sizes by SHA-256 and counts existing hard links separately. Treat estimated bytes as an upper bound. Backups and versioned exports can intentionally have identical content.

`possible-variant` uses similar filenames or page numbers and different dimensions. PNG dimensions work with standard Python. Other formats use Pillow when available. This is a review hint only. Check missing manifest entries before linking. Use the separate dry-run linking command for composition assets only.
