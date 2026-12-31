"""The Hugging Face release folder builds safely, and its card and manifest hold."""
from __future__ import annotations

import hashlib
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


def relative_links(card: str) -> list[str]:
    text = re.sub(r"```.*?```", "", card, flags=re.S)
    text = re.sub(r"`[^`]*`", "", text)
    return [t for t in LINK.findall(text) if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t) and not t.startswith("#")]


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
