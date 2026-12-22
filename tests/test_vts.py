import os, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import vts


def call(cwd, *a):
    return subprocess.run([sys.executable, str(ROOT / "vts.py"), *a], cwd=cwd,
                          capture_output=True, text=True)


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = self.t.name
    def tearDown(self):
        self.t.cleanup()
    def test_error_in_middle_survives(self):
        log = "\n".join(f"step{chr(97+i%26)}{chr(97+i//26)} fine" for i in range(300))
        log = log[:1500] + "\nValueError: bad cue 42\n" + log[1500:]
        self.assertIn("ValueError: bad cue 42", vts.compact(log, 1))
    def test_different_errors_not_folded(self):
        out = vts.compact("Error in shot 3\nError in shot 7")
        self.assertIn("shot 3", out); self.assertIn("shot 7", out)
    def test_progress_collapses(self):
        out = vts.compact("\r".join(f"frame= {i} fps=30" for i in range(500)))
        self.assertEqual(out, "last progress: frame= 499 fps=30")
    def test_codec_error_kept_chatter_dropped(self):
        out = vts.compact("[libx264 @ 0x1] kb/s:640\n[libx264 @ 0x1] Error: bad width")
        self.assertEqual(out, "[libx264 @ 0x1] Error: bad width")
    def test_exit_code_and_full_log(self):
        r = call(self.d, "run", "--", sys.executable, "-c", "print('hello');raise SystemExit(3)")
        self.assertEqual(r.returncode, 3); self.assertIn("FAILED (exit 3)", r.stdout)
        self.assertIn("hello", next(Path(self.d, ".vts").glob("*.log")).read_text())
    def test_missing_command(self):
        self.assertEqual(call(self.d, "run", "--", "no-such-cmd-x").returncode, 127)
    def test_note(self):
        for a in (("rule", "logo", "right"), ("next", "one"), ("next", "two")):
            self.assertEqual(call(self.d, "note", *a).returncode, 0)
        t = Path(self.d, "PROJECT.md").read_text()
        self.assertIn("- logo right", t); self.assertIn("- two", t); self.assertNotIn("- one", t)
    def test_outline(self):
        Path(self.d, "x.py").write_text("def a():\n  return 1\n\ndef b():\n  return 2\n")
        self.assertIn("4-5 b", call(self.d, "outline", "x.py").stdout)
        self.assertNotIn("return 1", call(self.d, "outline", "x.py", "--show", "b").stdout)
        self.assertEqual(call(self.d, "outline", "x.py", "--show", "4-5").stdout, "4\tdef b():\n5\t  return 2\n")


if __name__ == "__main__":
    unittest.main()
