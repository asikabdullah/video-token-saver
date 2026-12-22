# video-token-saver

Making a video with an AI assistant fills the chat with render logs, full-size frames and
re-read source files, and that history is read again on later turns. `vts.py` is a small
command-line tool, and a Claude skill, that keeps this material on disk and puts only the
useful part in the chat.

It uses only the Python standard library. It makes no network calls and needs no API key.

## Installation

You need Python 3.9 or newer. `probe` and `sheet` also need ffmpeg:

| System | Install ffmpeg |
|---|---|
| Windows | `winget install Gyan.FFmpeg` |
| macOS | `brew install ffmpeg` |
| Ubuntu / Debian | `sudo apt install ffmpeg` |

### Option 1: Claude Code skill

macOS or Linux:

```bash
git clone https://github.com/asikabdullah/video-token-saver ~/.claude/skills/video-token-saver
```

Windows PowerShell:

```powershell
git clone https://github.com/asikabdullah/video-token-saver "$HOME\.claude\skills\video-token-saver"
```

Restart Claude Code, then ask: *"Use the video-token-saver skill to make this video."*

### Option 2: Claude app skill

1. On this page choose **Code > Download ZIP** and extract it.
2. Put `SKILL.md`, `vts.py` and `LICENSE` in a folder called `video-token-saver`, and zip that folder.
3. Upload the zip as a skill in Claude's settings.
4. Start a new chat and name the skill in your message.

### Option 3: Command line only

```bash
git clone https://github.com/asikabdullah/video-token-saver
cd video-token-saver
python3 vts.py --help
```

On Windows, type `python` instead of `python3`.

Used alone, the tool does not change what an AI assistant reads. Tokens are saved when the
assistant runs these commands, or when you paste their short output instead of the full one.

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
