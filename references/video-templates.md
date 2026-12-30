# Shared video templates

Reusable scenes live in `templates/video/`, beside any other template types a project has.

## Before building a scene

For an end card, captions, an intro or any other recurring scene, look in this order and reuse the first good match:

1. The project's template folders: `videoTemplates` in `video-project.json`, default `templates/video/`.
2. Previous compositions: `compositions/*/compositions/*.html`, starting with the latest approved edit. In a monorepo, look at other clients' projects only when the user asks.
3. The generic starters in this skill's own `templates/video/`.
4. The HyperFrames registry (`/hyperframes-registry`), then a new scene.

Tell the user in one line what you are reusing or why nothing fitted. The project's brand and approved style take priority over a starter's look.

## Layout

```text
templates/video/
├── end-card/            # one folder per scene
│   ├── scene.html       # HyperFrames sub-composition
│   ├── README.md        # when to use it, variables, assets, versions it was checked with
│   └── assets/          # placeholders only
├── captions/
└── intro/
```

Use `end-card`, `captions` and `intro` as the base names, with a suffix for variants (`end-card-offer`). This skill ships a starter for `end-card` only; `captions` and `intro` are created from approved work.

## Scene rules

Follow the installed `hyperframes` skill for the format. In addition:

- The folder name, scene root `data-composition-id`, timeline key, host `id` and host `data-composition-id` are all the same.
- Copy, colours, logo and duration are variables declared on the scene root, with a short prefix (`ecTitle`) so they cannot clash with the project's. Defaults are neutral placeholders.
- HyperFrames variables cannot set a scene's length: the host's `data-duration` does. A `…Duration` variable tells the scene how long that slot is, so set both to the same value.
- Keep the final state readable for at least 2 seconds, inside the [safe zones](formats.md).
- **Captions:** the caption groups and their timings are data for one edit. Keep the styling and position as the template and fill the groups from that edit's transcript.
- **Intro:** the hook is the title variable. Footage and mattes are clip-specific, so leave a named slot for them.

## Use a template

1. Copy `scene.html` to `compositions/<slug>/compositions/<name>.html`. Copy it, do not hard-link it: scene files are edited in place.
2. Set `data-width` and `data-height` on the scene root to match the canvas.
3. Link the real logo and fonts through the [shared asset manifest](composition-projects.md#shared-asset-manifest).
4. Mount the scene and set its values with `data-variable-values`. Edit the scene file only when variables are not enough.
5. Lint, check and look at snapshots before delivery.

## After delivery

If a scene would be useful again, offer to save it as a template. Save it only when the user agrees:

1. Copy it to the project's template folder. Never save it to this skill unless the user asks for that.
2. Replace fixed copy, colours, logo and timing with variables, and media with placeholders.
3. Lint it in a temporary composition and note the HyperFrames version in its `README.md`.

A template in the client's own folder may keep brand defaults. One in `packages/video-templates` or this skill must contain no client names, claims, offers or media.
