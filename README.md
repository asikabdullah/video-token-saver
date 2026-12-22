# video-token-saver

Making a video with an AI assistant fills the chat with render logs, full-size frames and
re-read source files, and that history is read again on later turns. `vts.py` is a small
command-line tool, and a Claude skill, that keeps this material on disk and puts only the
useful part in the chat.

It needs Python 3.9+ (no packages), plus ffmpeg and ffprobe for `probe` and `sheet`.
It makes no network calls and needs no API key.

## Commands

```bash
python3 vts.py run -- python3 render.py      # short result; the full log is kept in .vts/
python3 vts.py probe final.mp4               # one line instead of ffprobe JSON
python3 vts.py sheet final.mp4 --count 9     # 9 moments in one picture
python3 vts.py sheet final.mp4 --at 2,15,40  # moments you choose
python3 vts.py outline scenes.py             # functions and line ranges
python3 vts.py outline scenes.py --show 24-31
python3 vts.py note rule "Logo stays bottom right"
python3 vts.py note next "Render scene 4"
python3 vts.py note                          # show PROJECT.md
python3 vts.py stats                         # estimated savings
```

## Measured on a real 13-minute 1080p documentary and its 2-minute reel

| Step | Before | After | Smaller by |
|---|---|---|---|
| ffprobe on 2 files | 2,230 | 52 | 98% |
| 9 frames (one sheet, not 9 full frames) | 16,596 | 2,128 | 87% |
| 2 ffmpeg runs (one failed on purpose) | 2,229 | 334 | 85% |
| A 250-line file (outline, then one function) | 12,150 | 247 | 98% |

**Read these numbers with care.**
- They are estimates: text is bytes / 4, an image is width x height / 750. Real counts differ by model.
- "Before" assumes the raw output, the whole file (each time) or every full-size frame went into the chat.
- They cover tool output only. System prompts, your messages, the assistant's writing and
  thinking are not reduced, so the whole-chat saving is smaller. It has not been measured.

## Use it as a Claude skill

Zip this folder as `video-token-saver.skill`, with `SKILL.md` inside, and add it to your skills.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Limits

- `run` shortens logs by rules. Errors come first, but if something looks missing, open the full log.
- `run` prints nothing until the command ends.
- `.vts/` holds full logs, which can contain private paths. It is in `.gitignore`; keep it there.

## Author

**Abdullah Al Jubair**  
GitHub: [@asikabdullah](https://github.com/asikabdullah)

## License

MIT License. See [LICENSE](LICENSE).
