# Composition-based video projects

Use this reference when the current project is HTML-based or has an embedded edit under
`compositions/<slug>/`, rather than when the source is a single footage-only project.

## Identify the working root

First distinguish the campaign/project root from the composition working root.

**Conventionally:**

```text
<campaign>/
├── assets/
├── sources/
├── work/
├── exports/
└── compositions/
    └── <edit-name>/
```

**Inside a HyperFrames edit:**

```text
compositions/<edit-name>/
├── index.html
├── compositions/*.html
├── assets/
│   ├── audio/
│   ├── fonts/
│   ├── logos/
│   └── photos/
├── exports/
├── meta.json
├── hyperframes.json
├── shared-assets.json
├── package.json
├── SPEC.md
├── STORYLINES.md
└── REVIEW.md
```

For framework commands, use the directory containing `index.html` and `hyperframes.json`
as the working root. Do not run it from a parent directory unless the CLI documentation
requires that scope.

## Before changing anything

1. Read local `AGENTS.md` and `CLAUDE.md`.
2. Read `SPEC.md`, `STORYLINES.md`, and `REVIEW.md`.
3. Run `npx hyperframes info --json` and `npx hyperframes timeline --json`.
4. Run history/intake commands required by the installed HyperFrames CLI before editing.
5. Compare assets in the composition project with the parent project's `assets/`, `work/` and
   `sources/`. Preserve originals and provenance; hard-link shared files and copy files
   from `sources/`.

## Standard planning records

- `STORYLINES.md`: 2–3 materially different approaches in words, the reasons for them,
  and the selected approach. Do not invent alternatives merely to fill a document.
- `SPEC.md`: exact duration and frame count, canvas size and fps, brand colors, fonts,
  safe areas, shot boundaries, copy, motion conventions, sound timing, and QA points.
- `REVIEW.md`: export filename, dimensions and duration, creative calls, exact checks,
  snapshots reviewed, captured limitations, retained warnings, and next steps.

Planning records are most useful when values are measurable. Prefer frame/time boundaries
and file names over generic adjectives.

## HyperFrames version

Each composition pins its version in the `package.json` scripts. List the pins from the
project folder:

```bash
grep -Eo 'hyperframes@[0-9][0-9A-Za-z.+-]*' compositions/*/package.json | sort -u
```

- **One version:** use it for the new composition: run the HyperFrames launcher with
  `--cli-version <pin> init …`, which also writes the pin. Use the same option for later commands.
- **Different versions:** list them per composition and ask which one the new composition
  should use. Do not align the others.
- **No pin yet:** use the current release and pin it.
- **Existing compositions:** work with their own pin. The HyperFrames skill's
  `skill-lifecycle.md` says to apply an available upgrade when resuming a project. This rule
  overrides that: mention the newer version and upgrade only when the user agrees.
- If the launcher refuses an old pin, report it and ask.

## Asset handling

HyperFrames resolves `src` paths from the composition root, so every file a composition
loads must appear in its `assets/`. It should appear there once, not as a second copy.

Follow [incremental builds and reuse](reuse.md) before extracting a frame or generating a slide.
Use `assets/generated/` for reusable production renders and the manifest below for each consumer.
Pass the client root to the cache even when running HyperFrames from a nested directory.

1. **Clip-specific media** (base cut, matte, proxies used by one edit only): render directly
   into `compositions/<slug>/assets/`. Do not render to `work/` and copy.
2. **Shared media** (logos, brand outro, fonts, music, gradients): keep the single original in
   the campaign `assets/`, or another [shared folder](monorepo.md), and **hard-link** it into
   each composition through the [manifest](#shared-asset-manifest). Copy only if a hard link is
   not possible (different filesystem). Avoid symlinks: preview, render, and cloud upload may
   not follow them.
3. **Files from `sources/`** are the exception: copy them, never hard-link them, because an
   in-place edit would alter the original footage. Use a copy-on-write clone where supported;
   it takes no extra space until one side changes:
   - macOS (APFS): `/bin/cp -c ../../sources/photo.jpg assets/photo.jpg`
   - Linux (Btrfs, XFS): `cp --reflink=auto ../../sources/photo.jpg assets/photo.jpg`
4. Never keep the same file in both `work/` and a composition's `assets/`. `work/` is for
   intermediates no composition loads (resampled audio, ASR logs, verify frames, shot pulls).

> **Replace hard-linked files, never edit them in place.** Every link is the same file, so an
> in-place edit changes every composition using it, and the shared original. `ffmpeg -y`,
> `cp` onto an existing file and `>` all write in place. Write a new file, then `mv -f` it over
> the old name: that changes only this composition, so remove its manifest entry too.

### Shared asset manifest

List each shared file in `compositions/<slug>/shared-assets.json`, then create the links with
`scripts/sync_shared_assets.py` (dry-run) and `--apply`:

```json
{
  "links": {
    "assets/logos/logo.png": "logos/logo-navy.png",
    "assets/outro.mp4": "outro.mp4"
  }
}
```

The key is the path in the composition; the value is the path inside a shared folder. Commit
the manifest: Git does not preserve hard links, so rerun the sync after a clone or pull.
Statuses and conflicts: [restore links after Git](monorepo.md#restore-links-after-git).

### Find existing duplicates

Review `scripts/dedupe_assets.py <campaign> --audit` first. It includes revisions, previews and
work-only repeats. It never changes files. The linking command excludes work files and source matches.

Run `scripts/dedupe_assets.py <campaign>` (dry-run), then `--apply` to turn identical copies
into hard links. Renders are unaffected. Lines marked `source` match original footage and stay
copies. Keep original-media copies independent. Lines marked `repeat` are duplicates within one composition, often a
backup, and are left alone. Add a manifest entry for each file linked to a shared folder.
Files linked only between compositions have no shared original, so the sync cannot recreate
them: move one copy to the shared `assets/` first.

Example campaign layout (one shared copy, linked into each edit):

```text
<campaign>/
├── assets/logos/logo-navy.png        # original
├── assets/outro.mp4                  # original
├── work/                             # intermediates only
└── compositions/
    ├── clip-01-topic/assets/
    │   ├── base.mp4                  # rendered here (clip-specific)
    │   ├── matte.webm                # rendered here (clip-specific)
    │   └── logo-navy.png             # hard link → assets/logos/logo-navy.png
    └── clip-02-topic/assets/
        ├── base.mp4
        ├── logo-navy.png             # hard link
        └── outro.mp4                 # hard link → assets/outro.mp4
```

Also:

- Keep raw source footage under the campaign `sources/`; never move or re-encode originals.
- Use stable, readable asset names. Preserve provenance and licenses where known.
- For repeated photos, use deliberate crops or distinct clip ranges. Do not duplicate the
  same source node unless the timeline explicitly requires it.
- Separate real media from symbolic placeholders. Never present a placeholder,
  illustration, mockup, or invented screenshot as real user evidence.

## Composition structure

- Check for a reusable scene before building one: [video templates](video-templates.md).
- Keep the root composition focused on scene hosts, variables, music, and SFX.
- Put one coherent scene in each `compositions/<scene>.html` file.
- Give clips stable IDs and timed elements `class="clip"` with `data-start` and
  `data-duration`.
- Register one paused GSAP timeline per composition. Make sub-composition timelines
  seekable and deterministic.
- Put copy and swappable media behind variables or clearly named data attributes.
- Keep graphics, text, and photo framing inside the documented safe areas.
- Time words and signal bars to the music or to a demonstrated source cadence.
- Use the framework's media-treatment workflow for grade, grain, blur, vignette,
  cutout, or reveal changes; do not improvise equivalent CSS filters.

## Quality gate

Complete in this order:

1. `npx hyperframes lint`
2. `npx hyperframes check --json`
3. Fix every error and judge every warning.
4. `npx hyperframes snapshot` at thumbnails, scene centers, seams, transitions, and the
   final hold. Read the generated frames.
5. Preview the composition, or run the requested export.
6. Confirm the export duration and MP4 geometry.
7. Inspect decoded frames and, when audio is available, listen to the complete mix.
8. Update `REVIEW.md` with what passed and what could not be checked.

The existing edit's `REVIEW.md` is a handoff record. Revisions should update it rather than
leaving stale measurements and earlier export names behind.
