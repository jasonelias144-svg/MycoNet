#!/usr/bin/env python3
"""Build the Hugging Face release folder for this repository (CC0-1.0).

Copies the tracked files from a given commit, minus the repository's own
working files, into an output folder, and writes:

- README.md: the Hugging Face card, which is hf/card-front-matter.yml, then
  hf/card-intro.md, then this repository's README.md, with relative links to
  files that are left out pointed at GitHub instead;
- HF_RELEASE.json: the source repository, the commit, and every file's
  SHA-256 and size.

Nothing is uploaded. Run from the repository root:

    python3 -I tools/build_hf_release.py --out dist/hf --owner OWNER

OWNER is the Hugging Face account the folder will go to. It is written into
the card's links; leave it as OWNER until that account is decided.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "hf" / "release.json").read_text(encoding="utf-8"))


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True,
                          capture_output=True, text=True).stdout


def left_out(path: str) -> bool:
    for rule in CONFIG["exclude"]:
        if rule.endswith("/") and path.startswith(rule):
            return True
        if path == rule:
            return True
    return False


LINK = re.compile(r"\]\(([^)\s#]+)(#[^)\s]*)?\)")


def repoint(text: str, kept: set, commit: str) -> str:
    base = f"https://github.com/{CONFIG['github']}/blob/{commit}/"

    def fix(m: re.Match) -> str:
        target, anchor = m.group(1), m.group(2) or ""
        if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("/"):
            return m.group(0)
        clean = target[2:] if target.startswith("./") else target
        if clean.rstrip("/") in kept or any(k.startswith(clean.rstrip("/") + "/") for k in kept):
            return m.group(0)
        return f"]({base}{clean}{anchor})"

    return LINK.sub(fix, text)


def build(out: Path, owner: str, commit: str) -> dict:
    files = [p for p in git("ls-tree", "-r", "--name-only", commit).splitlines() if p]
    kept = sorted(p for p in files if not left_out(p) and p != "README.md")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for p in kept:
        data = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{p}"],
                              check=True, capture_output=True).stdout
        dest = out / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    readme = git("show", f"{commit}:README.md")
    front = (ROOT / "hf" / "card-front-matter.yml").read_text(encoding="utf-8").strip()
    intro = (ROOT / "hf" / "card-intro.md").read_text(encoding="utf-8").strip()
    intro = intro.replace("{OWNER}", owner).replace("{COMMIT}", commit)
    intro = intro.replace("{GITHUB}", CONFIG["github"])
    card = f"---\n{front}\n---\n\n{intro}\n\n{repoint(readme, set(kept), commit)}"
    (out / "README.md").write_text(card, encoding="utf-8")
    entries = []
    for p in sorted(kept + ["README.md"]):
        b = (out / p).read_bytes()
        entries.append({"path": p, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
    manifest = {"name": CONFIG["name"], "source": f"https://github.com/{CONFIG['github']}",
                "commit": commit, "licence": "CC0-1.0", "files": entries}
    (out / "HF_RELEASE.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="dist/hf")
    ap.add_argument("--owner", default="OWNER")
    ap.add_argument("--commit", default="HEAD")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", a.owner):
        print("--owner must be a Hugging Face account name", file=sys.stderr)
        return 2
    commit = git("rev-parse", a.commit).strip()
    out = (ROOT / a.out / CONFIG["name"]).resolve()
    m = build(out, a.owner, commit)
    print(f"built {out} from {commit[:7]}: {len(m['files'])} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
