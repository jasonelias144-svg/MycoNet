"""tools/build_hf_release.py: the output guard, safe paths and link handling.

The same file is in MycoNet and Glion, beside the same script.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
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
            (t / "earlier" / "a.py").write_text("x")
            x = hashlib.sha256(b"x").hexdigest()
            (t / "earlier" / "HF_RELEASE.json").write_text(json.dumps({"files": [{"path": "a.py", "sha256": x}]}))
            mod.check_out(t / "earlier")
            (t / "earlier" / "a.py").write_text("x, edited by hand")
            with self.assertRaisesRegex(mod.BuildError, "has changed"):
                mod.check_out(t / "earlier")
            (t / "earlier" / "a.py").write_text("x")
            (t / "earlier" / "trained.db").write_text("someone's own work")
            with self.assertRaisesRegex(mod.BuildError, "did not write"):
                mod.check_out(t / "earlier")
            (t / "old").mkdir()
            (t / "old" / "a.py").write_text("x")
            (t / "old" / "HF_RELEASE.json").write_text(json.dumps({"files": [{"path": "a.py"}]}))
            with self.assertRaisesRegex(mod.BuildError, "can't be read"):
                mod.check_out(t / "old")

    def test_unsafe_destinations_refused(self) -> None:
        mod = load_script()
        for bad in ("../x", "/abs", "a/../b", "a//b", "a/./b", ""):
            with self.assertRaises(mod.BuildError):
                mod.safe_dest(bad)
        self.assertEqual(mod.safe_dest("a/b.py"), "a/b.py")

    def test_clashing_destinations_refused(self) -> None:
        mod = load_script()
        with self.assertRaises(mod.BuildError):
            mod.plan_release({"name": "X", "only": "a/", "extra": {"HF_RELEASE.json": "a/x"}}, "o/r", "OWNER", "c0ffee", ["a/x"])
        with self.assertRaises(mod.BuildError):
            mod.plan_release({"name": "X", "only": "a/", "extra": {"b": "a/x"}}, "o/r", "OWNER", "c0ffee", ["a/b/c", "a/x"])
        for reserved in ("README.md/x", "HF_RELEASE.json/x", "readme.md", "Hf_Release.json/x"):
            with self.assertRaisesRegex(mod.BuildError, "clashes"):
                mod.plan_release({"name": "X", "only": "a/", "extra": {reserved: "a/x"}}, "o/r", "OWNER", "c0ffee", ["a/x"])
        with self.assertRaises(mod.BuildError):
            mod.plan_release({"name": "../X", "only": "a/"}, "o/r", "OWNER", "c0ffee", ["a/x"])

    def test_release_names_repeat_ignoring_case(self) -> None:
        mod = load_script()
        mod.check_names(["Glion", "Glion-MycoNet"])
        with self.assertRaises(mod.BuildError):
            mod.check_names(["Glion", "glion"])

    @unittest.skipUnless(in_git_checkout() and hasattr(os, "symlink"), "needs a git checkout and symlinks")
    def test_whole_run_refuses_a_link_to_the_checkout(self) -> None:
        # Run from a throwaway clone, so that a broken guard could only harm the clone.
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / "clone"
            subprocess.run(["git", "-c", "advice.detachedHead=false", "clone", "-q", "--no-hardlinks", str(ROOT), str(clone)],
                           check=True)
            head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], check=True,
                                  capture_output=True, text=True).stdout.strip()
            subprocess.run(["git", "-C", str(clone), "-c", "advice.detachedHead=false", "checkout", "-q", head],
                           check=True)
            shutil.copyfile(SCRIPT, clone / "tools" / "build_hf_release.py")  # test the script as it is now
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

    def test_code_span_as_link_text_is_a_link(self) -> None:
        out, bad = self.relink("See [`STATUS.md`](STATUS.md).")
        self.assertEqual(out, "See [`STATUS.md`](https://github.com/o/r/blob/c0ffee/STATUS.md).")
        self.assertEqual(bad, [])

    def test_inline_triple_backticks_are_not_a_fence(self) -> None:
        out, _ = self.relink("```x``` is inline code\n[s](STATUS.md)")
        self.assertTrue(out.endswith("[s](https://github.com/o/r/blob/c0ffee/STATUS.md)"))

    def test_block_quote_definition(self) -> None:
        out, _ = self.relink("> [s]: STATUS.md")
        self.assertEqual(out, "> [s]: https://github.com/o/r/blob/c0ffee/STATUS.md")

    def test_card_links_include_html(self) -> None:
        mod = load_script()
        links = mod.card_links('<a href="STATUS.md">s</a> <img src=\'docs/x.png\'> <a href=up.md>u</a> `<a href="no.md">`'
                               ' [w](https://e.org/p?href=docs) use src=foo <https://e.org/?href=auto>'
                               ' if a <b then `<a href="no2.md">` <a href="two.md" src="three.md">')
        self.assertEqual(links, ["STATUS.md", "docs/x.png", "up.md", "two.md", "three.md"])

    def test_unresolvable_links_reported(self) -> None:
        _, bad = self.relink("[up](../x.md) [gone](missing.md)")
        self.assertEqual(sorted(bad), ["../x.md", "missing.md"])


if __name__ == "__main__":
    unittest.main()
