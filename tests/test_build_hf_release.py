"""The Hugging Face release folder builds safely, and its card and manifest hold."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "build_hf_release.py"
LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?")


def load_script():
    spec = importlib.util.spec_from_file_location("build_hf_release", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def relative_links(card: str) -> list[str]:
    text = re.sub(r"```.*?```", "", card, flags=re.S)
    text = re.sub(r"`[^`]*`", "", text)
    return [t for t in LINK.findall(text) if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t) and not t.startswith("#")]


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
            (t / "clone").mkdir()
            (t / "clone" / ".git").mkdir()
            (t / "clone" / "HF_RELEASE.json").write_text("{}")
            with self.assertRaises(mod.BuildError):
                mod.check_out(t / "clone")
            (t / "earlier").mkdir()
            (t / "earlier" / "HF_RELEASE.json").write_text("{}")
            mod.check_out(t / "earlier")

    def test_unsafe_destinations_refused(self) -> None:
        mod = load_script()
        for bad in ("../x", "/abs", "a/../b", "a//b", ""):
            with self.assertRaises(mod.BuildError):
                mod.safe_dest(bad)


class BuildHFRelease(unittest.TestCase):
    def test_build(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "hf"
            subprocess.run([sys.executable, "-I", str(SCRIPT), "--out", str(out), "--owner", "example-owner"],
                           check=True, cwd=ROOT, capture_output=True)
            folder = out / "MycoNet"
            card = (folder / "README.md").read_text(encoding="utf-8")
            self.assertTrue(card.startswith("---\nlicense: cc0-1.0\n"))
            self.assertIn("untrained", card)
            self.assertIn("https://huggingface.co/example-owner/Glion-MycoNet", card)
            self.assertNotIn("{OWNER}", card)
            for name in ("AGENTS.md", "CLAUDE.md", "STATUS.md", "hf", ".github"):
                self.assertFalse((folder / name).exists(), name)
            for name in ("LICENSE", ".gitignore", "myconet/core.py"):
                self.assertTrue((folder / name).exists(), name)
            for target in relative_links(card):
                path = target.partition("#")[0].rstrip("/")
                self.assertTrue((folder / path).exists(), target)
            m = json.loads((folder / "HF_RELEASE.json").read_text(encoding="utf-8"))
            for e in m["files"]:
                self.assertEqual(hashlib.sha256((folder / e["path"]).read_bytes()).hexdigest(), e["sha256"], e["path"])
            on_disk = {str(p.relative_to(folder)) for p in folder.rglob("*")
                       if p.is_file() and p.name != "HF_RELEASE.json"}
            self.assertEqual({e["path"] for e in m["files"]}, on_disk)
            again = Path(tmp) / "again"
            subprocess.run([sys.executable, "-I", str(SCRIPT), "--out", str(again), "--owner", "example-owner"],
                           check=True, cwd=ROOT, capture_output=True)
            self.assertEqual((folder / "HF_RELEASE.json").read_bytes(),
                             (again / "MycoNet" / "HF_RELEASE.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
