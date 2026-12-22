---
name: video-token-saver
description: Use when making, rendering, checking or editing a video in code or with ffmpeg, to keep logs, frames and old history from using up the chat's tokens.
---

# Video token saver

`vts.py` sits next to this file. Run it from the project folder: `python3 <skill-dir>/vts.py ...`

| Instead of | Do |
|---|---|
| running a render, install or ffmpeg directly | `run -- COMMAND` (short result, errors kept, full log on disk) |
| raw ffprobe | `probe FILE...` |
| opening frames one by one | `sheet VIDEO --at 2,15,40` or `--count 9`, then view that one picture |
| reading a whole Python file | `outline FILE`, then `outline FILE --show NAME` or `--show 24-31` |
| relying on old chat history | `note rule\|done\|file\|next TEXT`, kept in PROJECT.md |

## Rules
1. If PROJECT.md exists, read it first. Do not ask again for what it holds.
2. Work one stage at a time: script, voice, scenes, render. After each stage, record it with `note`.
3. Check a sheet of the busiest moments BEFORE the full render. Aim for one full render.
4. For a change, edit and render only the scene that changed, then join.
5. Open one full-size frame only when the sheet shows small text or a detail that needs it.
6. If a short log does not explain a failure, search the full log it names. Do not guess.
7. When a stage ends and the chat is long, tell the person that a new chat with PROJECT.md
   and the project files will cost less. Never drop a fact, a check or a rule to save tokens.
8. When asked what was saved, run `stats` and say that it is an estimate of tool output only.
