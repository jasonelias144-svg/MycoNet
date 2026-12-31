"""The Hugging Face release folder builds, and its card and manifest hold."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class BuildHFRelease(unittest.TestCase):
    def test_build(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "hf"
            subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "build_hf_release.py"),
                            "--out", str(out), "--owner", "example-owner"], check=True, cwd=ROOT)
            folder = out / "MycoNet"
            card = (folder / "README.md").read_text(encoding="utf-8")
            self.assertTrue(card.startswith("---\nlicense: cc0-1.0\n"))
            self.assertIn("untrained", card)
            self.assertIn("https://huggingface.co/example-owner/Glion-MycoNet", card)
            self.assertNotIn("{OWNER}", card)
            for name in ("AGENTS.md", "CLAUDE.md", "STATUS.md", "hf"):
                self.assertFalse((folder / name).exists(), name)
            self.assertTrue((folder / "myconet" / "core.py").exists())
            self.assertTrue((folder / "LICENSE").exists())
            m = json.loads((folder / "HF_RELEASE.json").read_text(encoding="utf-8"))
            for e in m["files"]:
                b = (folder / e["path"]).read_bytes()
                self.assertEqual(hashlib.sha256(b).hexdigest(), e["sha256"], e["path"])
            listed = {e["path"] for e in m["files"]}
            on_disk = {str(p.relative_to(folder)) for p in folder.rglob("*")
                       if p.is_file() and p.name != "HF_RELEASE.json"}
            self.assertEqual(listed, on_disk)


if __name__ == "__main__":
    unittest.main()
