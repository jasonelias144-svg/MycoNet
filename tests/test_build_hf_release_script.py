"""tools/build_hf_release.py: the output guard, safe paths and link handling.

The same file is in MycoNet and Glion, beside the same script.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "build_hf_release.py"


def load_script():
    spec = importlib.util.spec_from_file_location("build_hf_release", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def in_git_checkout() -> bool:
    try:
        subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], check=True, capture_output=True)
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


class OutputGuard(unittest.TestCase):
    def test_refuses_folders_it_must_not_clear(self) -> None:
        mod = load_script()
        for bad in (ROOT, ROOT.parent):
            with self.assertRaises(mod.BuildError):
                mod.check_out(bad)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            mod.check_out(t / "missing")
            (t / "empty").mkdir()
            mod.check_out(t / "empty")
            (t / "other").mkdir()
            (t / "other" / "notes.txt").write_text("keep me")
            with self.assertRaises(mod.BuildError):
                mod.check_out(t / "other")
            (t / "clone" / ".git").mkdir(parents=True)
            (t / "clone" / "HF_RELEASE.json").write_text("{}")
            with self.assertRaises(mod.BuildError):
                mod.check_out(t / "clone")
            (t / "earlier").mkdir()
            (t / "earlier" / "HF_RELEASE.json").write_text("{}")
            mod.check_out(t / "earlier")

    def test_unsafe_destinations_refused(self) -> None:
        mod = load_script()
        for bad in ("../x", "/abs", "a/../b", "a//b", "a/./b", ""):
            with self.assertRaises(mod.BuildError):
                mod.safe_dest(bad)
        self.assertEqual(mod.safe_dest("a/b.py"), "a/b.py")

    @unittest.skipUnless(in_git_checkout() and hasattr(os, "symlink"), "needs a git checkout and symlinks")
    def test_whole_run_refuses_a_link_to_the_checkout(self) -> None:
        # Run from a throwaway clone, so that a broken guard could only harm the clone.
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / "clone"
            subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(ROOT), str(clone)], check=True)
            head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], check=True,
                                  capture_output=True, text=True).stdout.strip()
            subprocess.run(["git", "-C", str(clone), "checkout", "-q", head], check=True)
            name = json.loads((clone / "hf" / "release.json").read_text())["releases"][0]["name"]
            out = Path(tmp) / "out"
            out.mkdir()
            os.symlink(clone, out / name)
            r = subprocess.run([sys.executable, "-I", str(clone / "tools" / "build_hf_release.py"), "--out", str(out)],
                               cwd=clone, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("holds this repository", r.stderr)
            self.assertTrue((clone / ".git").exists())


class Relink(unittest.TestCase):
    def relink(self, text: str, kept=("docs/a.md", "pkg/x.py"), tracked=("docs/a.md", "pkg/x.py", "STATUS.md", "img/p.png")):
        mod = load_script()
        bad: list = []
        out = mod.relink(text, set(kept), set(tracked), "o/r", "c0ffee", bad)
        return out, bad

    def test_left_out_file_points_to_github(self) -> None:
        out, bad = self.relink("See [status](STATUS.md#now).")
        self.assertEqual(out, "See [status](https://github.com/o/r/blob/c0ffee/STATUS.md#now).")
        self.assertEqual(bad, [])

    def test_kept_files_and_folders_unchanged(self) -> None:
        text = "[a](docs/a.md), [pkg](pkg/), [web](https://example.org), [top](#top)"
        self.assertEqual(self.relink(text), (text, []))

    def test_titles_angle_brackets_and_images(self) -> None:
        out, _ = self.relink("[s](<STATUS.md> 'title') ![p](img/p.png \"t\")")
        self.assertIn("(https://github.com/o/r/blob/c0ffee/STATUS.md 'title')", out)
        self.assertIn("(https://github.com/o/r/raw/c0ffee/img/p.png \"t\")", out)

    def test_code_is_left_alone(self) -> None:
        text = "Use `a[0](STATUS.md)`.\n```\n[x](STATUS.md)\n```\n~~~~\n```\n[y](STATUS.md)\n~~~~"
        self.assertEqual(self.relink(text), (text, []))

    def test_reference_definitions_but_not_footnotes_or_prose(self) -> None:
        out, _ = self.relink("[s]: STATUS.md \"Status\"\n[^1]: See the paper.\n[Note]: this matters")
        lines = out.split("\n")
        self.assertEqual(lines[0], "[s]: https://github.com/o/r/blob/c0ffee/STATUS.md \"Status\"")
        self.assertEqual(lines[1:], ["[^1]: See the paper.", "[Note]: this matters"])

    def test_unresolvable_links_reported(self) -> None:
        _, bad = self.relink("[up](../x.md) [gone](missing.md)")
        self.assertEqual(sorted(bad), ["../x.md", "missing.md"])


if __name__ == "__main__":
    unittest.main()
