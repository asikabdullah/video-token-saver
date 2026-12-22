#!/usr/bin/env python3
"""video-token-saver (vts): keep video work from filling an AI chat.

Standard library only. ffmpeg and ffprobe are needed for `probe` and `sheet`.
Token figures are ESTIMATES: text = UTF-8 bytes / 4, image = width x height / 750.
"""
import argparse, ast, json, math, os, re, subprocess, sys, tempfile, time
from pathlib import Path

HOME = Path(os.environ.get("VTS_DIR", ".vts"))
ERR = re.compile(r"error|traceback|exception|failed|invalid|no such file|not found|"
                 r"unable to|cannot|killed|out of memory", re.I)
WARN = re.compile(r"warn|deprecat|clipp", re.I)
PROGRESS = re.compile(r"^\s*(frame=|size=|\[?download\]?\s+[\d.]+%|.*\d+%\|)|^\s*(rendered|rendering|frame)\s+\d+", re.I)
BANNER = re.compile(r"^\s*(ffmpeg version|ffprobe version|built with|configuration:|lib(av|sw|post)\w+\s+\d)")


# Encoder statistics and tags: useful in the full log, noise in a chat.
CHATTER = re.compile(r"^\s*\[(lib\w+|aac|mp4|mov)\b[^\]]*\]|^\s*(Metadata:|handler_name|vendor_id|"
                     r"major_brand|minor_version|compatible_brands|encoder|creation_time|Side data:|cpb:|Press \[q\])")


def tokens(text):
    return math.ceil(len(text.encode("utf-8", "replace")) / 4)


def image_tokens(w, h):
    return math.ceil(w * h / 750)


def log_saving(kind, before, after):
    HOME.mkdir(exist_ok=True)
    with open(HOME / "stats.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": int(time.time()), "kind": kind,
                            "before": before, "after": after}) + "\n")


def compact(text, code=0, limit=25):
    """Shorten a log. Errors are kept first; what was cut is always counted."""
    lines = [l.rstrip() for l in re.split(r"[\r\n]+", text) if l.strip()]
    last_progress, body = None, []
    for l in lines:
        if BANNER.match(l) or (CHATTER.match(l) and not ERR.search(l) and not WARN.search(l)):
            continue
        if PROGRESS.search(l) and not ERR.search(l):
            last_progress = l
            continue
        body.append(l)
    out, seen = [], {}
    for l in body:                       # fold lines that differ only in numbers
        key = l if ERR.search(l) else re.sub(r"\d+(\.\d+)?", "#", l)
        if key in seen:
            seen[key][1] += 1
        else:
            seen[key] = [l, 1]
            out.append(key)
    rows = [seen[k][0] + (f"  (x{seen[k][1]} similar)" if seen[k][1] > 1 else "") for k in out]
    if code:
        limit *= 2                       # a failure deserves more room
    if len(rows) > limit:
        tail = set(range(len(rows) - limit // 2, len(rows)))
        pick = set(tail)
        for rx in (ERR, WARN):
            for i, r in enumerate(rows):
                if len(pick) < limit and rx.search(r):
                    pick.add(i)
        for i in range(len(rows)):
            if len(pick) >= limit:
                break
            pick.add(i)
        cut = len(rows) - len(pick)
        rows = [rows[i] for i in sorted(pick)] + [f"... {cut} more lines are in the full log"]
    rows = [r if len(r) <= 400 else r[:390] + " ...[cut]" for r in rows]
    if last_progress:
        rows.append("last progress: " + last_progress.strip()[:200])
    return "\n".join(rows)


def cmd_run(a):
    cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not cmd:
        sys.exit("usage: vts.py run -- COMMAND ...")
    HOME.mkdir(exist_ok=True)
    start = time.time()
    fd, name = tempfile.mkstemp(prefix=time.strftime("%m%d-%H%M%S-"), suffix=".log", dir=HOME)
    path = Path(name)
    with os.fdopen(fd, "wb") as f:
        try:
            code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT,
                                  stdin=subprocess.DEVNULL).returncode
        except OSError as e:
            f.write(str(e).encode())
            code = 127
    raw = path.read_bytes().decode("utf-8", "replace")
    status = "OK" if code == 0 else f"FAILED (exit {code})"
    head = f"{status} in {time.time()-start:.1f}s | full log: {path}"
    small = head + "\n" + compact(raw, code, a.lines)
    if len(small) >= len(raw) + len(head):
        small = head + "\n" + raw.strip()
    print(small)
    log_saving("run", tokens(raw), tokens(small))
    return code if code >= 0 else 128 - code


def ffprobe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                        "-of", "json", str(path)], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr.strip() or "ffprobe failed")
    return r.stdout, json.loads(r.stdout)


def cmd_probe(a):
    for p in a.files:
        raw, d = ffprobe(p)
        f, bits = d["format"], []
        for s in d["streams"]:
            if s["codec_type"] == "video":
                n, m = (s.get("avg_frame_rate") or "0/1").split("/")
                fps = float(n) / float(m) if float(m) else 0
                bits.append(f"{s['width']}x{s['height']} {fps:.2f}fps {s['codec_name']} "
                            f"{s.get('pix_fmt', '')}")
            elif s["codec_type"] == "audio":
                bits.append(f"{s['codec_name']} {s.get('sample_rate')}Hz {s.get('channels')}ch")
            else:
                bits.append(s["codec_type"])
        line = (f"{Path(p).name}: {float(f.get('duration', 0)):.2f}s | " + " | ".join(bits)
                + f" | {int(f.get('size', 0))/1e6:.1f}MB")
        print(line)
        log_saving("probe", tokens(raw), tokens(line))


def cmd_sheet(a):
    """Several moments in ONE small picture, instead of one full picture each."""
    _, d = ffprobe(a.video)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not v:
        sys.exit("no video stream")
    dur = float(d["format"]["duration"])
    if a.at:
        times = [float(x) for x in a.at.split(",")]
    else:
        times = [dur * (i + .5) / a.count for i in range(a.count)]
    bad = [t for t in times if not 0 <= t < dur]
    if bad:
        sys.exit(f"outside the video (0-{dur:.2f}s): {bad}")
    n, w, h = len(times), v["width"], v["height"]
    cols = a.cols or min(n, max(1, round(math.sqrt(n * h / w)) if w >= h else math.ceil(math.sqrt(n * h / w))))
    rows = math.ceil(n / cols)
    tw = a.width // cols // 2 * 2
    th = round(tw * h / w / 2) * 2
    if th * rows > 1500:
        k = 1500 / (th * rows)
        tw, th = int(tw * k) // 2 * 2, int(th * k) // 2 * 2
    out = Path(a.output or Path(a.video).stem + "_sheet.jpg")
    with tempfile.TemporaryDirectory() as td:
        for i, t in enumerate(times):
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(a.video),
                                "-frames:v", "1", "-vf", f"scale={tw}:{th},setsar=1",
                                f"{td}/{i:03d}.png"], capture_output=True, text=True)
            if r.returncode or not Path(f"{td}/{i:03d}.png").exists():
                sys.exit(f"could not read the frame at {t:.2f}s: {r.stderr.strip()}")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{td}/%03d.png",
                            "-vf", f"tile={cols}x{rows}", "-frames:v", "1", "-q:v", "3", str(out)],
                           capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr.strip())
    k = min(1, 1568 / max(w, h))         # big pictures are scaled down before counting
    before, after = n * image_tokens(w * k, h * k), image_tokens(tw * cols, th * rows)
    print(f"{out} {tw*cols}x{th*rows}, left to right, top to bottom: "
          + ", ".join(f"{t:.1f}s" for t in times))
    log_saving("sheet", before, after)


def cmd_outline(a):
    """List a Python file's functions with line ranges, or print just one."""
    src = Path(a.file).read_text(encoding="utf-8")
    lines, items = src.splitlines(), []

    def walk(nodes, prefix=""):
        for n in nodes:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                first = min([n.lineno] + [x.lineno for x in n.decorator_list])
                items.append((prefix + n.name, first, n.end_lineno))
                if isinstance(n, ast.ClassDef):
                    walk(n.body, n.name + ".")
    walk(ast.parse(src).body)
    if a.show:
        span = re.fullmatch(r"(\d+)-(\d+)", a.show)
        hit = ([(a.show, max(1, int(span[1])), min(len(lines), int(span[2])))] if span
               else [i for i in items if i[0] == a.show])
        if not hit:
            sys.exit(f"no function called {a.show}")
        text = "\n".join(f"{k}\t{lines[k-1]}" for _, s, e in hit for k in range(s, e + 1))
    else:
        text = f"{a.file}: {len(lines)} lines\n" + "\n".join(f"{s}-{e} {n}" for n, s, e in items)
    print(text)
    log_saving("outline", tokens(src), tokens(text))


def cmd_note(a):
    """PROJECT.md: the short note a new chat reads instead of the old history."""
    p = Path("PROJECT.md")
    text = p.read_text(encoding="utf-8") if p.exists() else (
        "# Video project note\n\n## rule\n\n## done\n\n## file\n\n## next\n")
    if a.kind:
        if not a.text:
            sys.exit("usage: vts.py note rule|done|file|next TEXT")
        head = f"## {a.kind}\n"
        if head not in text:
            text = text.rstrip() + f"\n\n{head}"
        pre, post = text.split(head, 1)
        cut = post.find("\n## ")
        sec, rest = (post, "") if cut < 0 else (post[:cut], post[cut:])
        old = [] if a.kind == "next" else [l for l in sec.splitlines() if l.strip()]
        new = "- " + " ".join(a.text)
        if new not in old:
            old.append(new)
        text = pre + head + "\n".join(old) + "\n" + rest
        p.write_text(text, encoding="utf-8")
        print(f"saved in {p} (~{tokens(text)} tokens)")
    else:
        print(text)


def cmd_stats(a):
    p, by = HOME / "stats.jsonl", {}
    if not p.exists():
        print("nothing measured yet")
        return
    for l in p.read_text(encoding="utf-8").splitlines():
        r = json.loads(l)
        x = by.setdefault(r["kind"], [0, 0, 0])
        x[0] += 1; x[1] += r["before"]; x[2] += r["after"]
    by["TOTAL"] = [sum(v[i] for v in by.values()) for i in range(3)]
    print(f"{'kind':<9}{'uses':>5}{'before':>10}{'after':>9}{'saved':>8}   (estimated tokens)")
    for k, (n, b, c) in by.items():
        print(f"{k:<9}{n:>5}{b:>10}{c:>9}{(1-c/b)*100 if b else 0:>7.0f}%")
    print("Covers tool output only, not the whole chat.")


def main():
    ap = argparse.ArgumentParser(prog="vts", description=__doc__.splitlines()[0])
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("run", help="run a command, print a short result, keep the full log")
    p.add_argument("--lines", type=int, default=25)
    p.add_argument("command", nargs=argparse.REMAINDER); p.set_defaults(fn=cmd_run)
    p = s.add_parser("probe", help="one line per media file")
    p.add_argument("files", nargs="+"); p.set_defaults(fn=cmd_probe)
    p = s.add_parser("sheet", help="many frames in one small picture")
    p.add_argument("video"); p.add_argument("--at", help="seconds, e.g. 2,15.5,40")
    p.add_argument("--count", type=int, default=9); p.add_argument("--cols", type=int)
    p.add_argument("--width", type=int, default=1200); p.add_argument("-o", "--output")
    p.set_defaults(fn=cmd_sheet)
    p = s.add_parser("outline", help="functions of a Python file, or part with --show")
    p.add_argument("file"); p.add_argument("--show", help="function name or lines, e.g. 24-31"); p.set_defaults(fn=cmd_outline)
    p = s.add_parser("note", help="keep PROJECT.md for the next chat")
    p.add_argument("kind", nargs="?", choices=["rule", "done", "file", "next"])
    p.add_argument("text", nargs="*"); p.set_defaults(fn=cmd_note)
    s.add_parser("stats", help="estimated tokens saved").set_defaults(fn=cmd_stats)
    a = ap.parse_args()
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()
