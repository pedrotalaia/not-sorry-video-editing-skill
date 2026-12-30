# Shared folders, monorepos and Git

A single project needs no configuration: shared media is in `assets/` and templates are in `templates/video/`.

## Monorepo layout

```text
<repo>/
├── packages/
│   ├── brand/               # logos, fonts, music and sound effects shared by projects
│   └── video-templates/     # end-card/, captions/, intro/
└── projects/
    └── <client>/            # run the agent here
        ├── video-project.json
        ├── assets/          # shared by this client's edits only
        ├── sources/
        ├── compositions/<slug>/
        └── …                # the usual project folders
```

Run the agent and scripts from `projects/<client>/`. It is the project folder everywhere in this skill. If each client has its own brand, use `packages/brand/<client>/` and point only that client at it.

## `video-project.json`

```json
{
  "sharedAssets": ["assets", "../../packages/brand"],
  "videoTemplates": ["templates/video", "../../packages/video-templates"]
}
```

Both keys are optional lists of folders relative to the project folder. The first match wins, so a client file overrides the package file of the same name. The defaults are `["assets"]` and `["templates/video"]`. Shared folders cannot overlap `sources/` or `compositions/`.

Changing a file in `packages/` affects every client: say so and get the user's agreement first.

## Restore links after Git

Git stores hard-linked files as separate copies. After a clone, checkout or pull, run this from the client folder:

```bash
python3 /path/to/video-editing/scripts/sync_shared_assets.py           # dry-run
python3 /path/to/video-editing/scripts/sync_shared_assets.py --apply
```

It reads each composition's [`shared-assets.json`](composition-projects.md#shared-asset-manifest), creates missing files and relinks identical copies. It is safe to rerun.

| Status | Meaning |
| --- | --- |
| `ok` | Already in place |
| `link` / `copy` | Linked, or copied because a hard link is not possible there |
| `conflict` | Content differs from the shared file. Nothing was changed |
| `missing` | The shared file is in none of the shared folders |
| `refused` / `error` | It is original footage, or the entry or path is not valid |

A conflict usually means the shared file was replaced, or the composition has its own version. Show both to the user. To take the shared version, move the composition's file away and rerun; to keep its own, remove the manifest entry. The script exits with 1 while any problem remains.

## What to gitignore

```gitignore
sources/
exports/
.venv/
.hyperframes/
.transcode-cache/
.thumbnails/
.waveform-cache/
```

Back up `sources/` elsewhere, since Git will not hold it. Composition `assets/` is not ignored, so large base cuts would be committed: ask the user whether to use Git LFS or ignore those files.
