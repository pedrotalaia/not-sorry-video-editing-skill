```
███╗   ██╗  ██████╗  ████████╗     ███████╗  ██████╗  ██████╗  ██████╗  ██╗   ██╗
████╗  ██║ ██╔═══██╗ ╚══██╔══╝     ██╔════╝ ██╔═══██╗ ██╔══██╗ ██╔══██╗ ╚██╗ ██╔╝
██╔██╗ ██║ ██║   ██║    ██║        ███████╗ ██║   ██║ ██████╔╝ ██████╔╝  ╚████╔╝
██║╚██╗██║ ██║   ██║    ██║        ╚════██║ ██║   ██║ ██╔══██╗ ██╔══██╗   ╚██╔╝
██║ ╚████║ ╚██████╔╝    ██║        ███████║ ╚██████╔╝ ██║  ██║ ██║  ██║    ██║
╚═╝  ╚═══╝  ╚═════╝     ╚═╝        ╚══════╝  ╚═════╝  ╚═╝  ╚═╝ ╚═╝  ╚═╝    ╚═╝
                    ▶  V I D E O   E D I T I N G   S K I L L  ◀
```

<<<<<<< HEAD
An agent skill for Claude Code and Codex that turns raw footage into short vertical
videos (Reels, TikTok, Shorts): storyboarding, cropping, subtitles, audio cleanup,
and checked 1080 × 1920 exports. It also recognizes editable composition projects,
including nested HyperFrames projects with an `index.html` and `compositions/` folder.
=======
An agent skill for Claude Code and Codex that turns raw footage into short vertical videos (Reels, TikTok, Shorts): intake → footage review → storyboard → edit (crops, captions, audio cleanup) → checked 1080 × 1920 exports.

`SKILL.md` is what the agent reads. This file is for humans.

## Install
>>>>>>> b6859da (Restructure skill to match social-media-posts layout)

> [!IMPORTANT]
> **Requirements**
> - `ffmpeg` + `ffprobe` — cutting, cropping, audio cleanup, export, export checks
> - `python3` 3.9+ — bundled scripts
> - Speech-to-text — `faster-whisper` or `openai-whisper` (transcription & subtitles)
> - Optional Python libs — `numpy`, `opencv-python`, `mediapipe` (tracking, punch-ins, title-behind-head masks)
>
> Missing something? The agent checks and installs it for you (Python packages into a project `.venv`, system tools via pacman / apt / brew / winget). If `sudo` is needed, it shows you the exact command to run.

```bash
# dependencies
sudo pacman -S ffmpeg                    # or apt / brew / winget

# make the skill visible to Claude Code and Codex
python3 scripts/install-skill.py
```

The installer links Claude Code at `~/.claude/skills/video-editing` and Codex at `~/.agents/skills/video-editing`. If this folder already lives directly in `~/.agents/skills`, Codex already discovers it and no extra link is created. Existing files or links pointing elsewhere are preserved; rerunning is safe. Keep this folder in place while either app uses it.

Invoke `/video-editing` in Claude Code or `$video-editing` in Codex; both also pick it up automatically for video-editing requests. These paths are for local Claude Code and Codex, not the Claude web app. See the [Claude Code skill docs](https://code.claude.com/docs/en/skills) and [Codex skill docs](https://learn.chatgpt.com/docs/build-skills).

## Project folder layout

Run the agent inside one folder per client/shoot. For a new project, the skill can scaffold this with `scripts/init_project.sh` (creates only missing folders and never moves or overwrites files):

```
<project>/
├── brief.md                  # audience, goal, language, clips wanted
├── sources/                  # raw footage (never modified)
├── assets/
│   ├── logos/                # signature / logo
│   ├── fonts/
│   └── music/
├── references/               # example videos + notes.md
├── work/                     # derived media (proxies, cleaned audio, masks)
├── transcripts/
├── compositions/             # storyboards, edit records, project files
└── exports/                  # <topic>-reel-01-v01.mp4 + .srt
```

Projects with a different structure still work: the skill maps what's there and tells you what it will use.

## Scripts

| Script | What it does |
|---|---|
| `init_project.sh [dir]` | Create the folder layout above |
| `check-video-export.py video.mp4 [--width W --height H]` | Read-only geometry, timing and decode checks for an export |
| `install-skill.py [--home DIR]` | Link the skill into Claude Code and Codex |

## Docs

- `references/storyboard.md`: footage review, clip recommendation, storyboard fields
- `references/style.md`: references & assets, story and pacing, framing, titles, branding
- `references/formats.md`: export sizes and platform safe zones
- `references/captions.md`: caption rules
- `references/audio.md`: audio treatment
- `references/export.md`: export settings, verification checklist, delivery
- `references/ffmpeg-recipes.md`: inspect, cut, reframe, clean audio, burn captions
