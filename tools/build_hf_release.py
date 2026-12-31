#!/usr/bin/env python3
"""Build this repository's Hugging Face release folders (CC0-1.0).

hf/release.json lists the releases. For each one the script takes files from
a given commit and writes them to an output folder, with:

- README.md: the Hugging Face card. It is the release's front matter, then its
  introduction, then (if the release names one) a README from the commit, with
  relative links to files that are left out pointed at GitHub instead;
- HF_RELEASE.json: the source repository, the commit, and every file's
  SHA-256 and size.

A release either takes every tracked file except those it excludes, or, with
"only", the files under one folder, moved to the top, plus any "extra" files.
Everything is read from the commit, not the working tree. Nothing is uploaded.

Run from the repository root:

    python3 -I tools/build_hf_release.py --out dist/hf --owner OWNER

OWNER is the Hugging Face account the folders will go to. It is written into
the cards' links; leave it as OWNER until that account is decided.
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
LINK = re.compile(r"\]\(([^)\s#]+)(#[^)\s]*)?\)")


def git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True).stdout


def show(commit: str, path: str) -> bytes:
    return git("show", f"{commit}:{path}")


def excluded(path: str, rules: list) -> bool:
    return any(path.startswith(r) if r.endswith("/") else path == r for r in rules)


def repoint(text: str, kept: set, base: str) -> str:
    def fix(m: re.Match) -> str:
        target, anchor = m.group(1), m.group(2) or ""
        if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("/"):
            return m.group(0)
        clean = (target[2:] if target.startswith("./") else target).rstrip("/")
        if clean in kept or any(k.startswith(clean + "/") for k in kept):
            return m.group(0)
        return f"]({base}{clean}{anchor})"

    return LINK.sub(fix, text)


def build(rel: dict, github: str, out: Path, owner: str, commit: str) -> dict:
    tracked = [p for p in git("ls-tree", "-r", "--name-only", commit).decode().splitlines() if p]
    plan = {}  # destination -> source path in the commit
    if "only" in rel:
        pre = rel["only"]
        plan.update({p[len(pre):]: p for p in tracked if p.startswith(pre)})
        plan.update(rel.get("extra", {}))
    else:
        plan.update({p: p for p in tracked if not excluded(p, rel.get("exclude", []))})
    plan.pop("README.md", None)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for dest, src in sorted(plan.items()):
        target = out / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(show(commit, src))
    subs = {"{OWNER}": owner, "{COMMIT}": commit, "{GITHUB}": github}
    parts = [show(commit, rel["front_matter"]).decode().strip(), show(commit, rel["intro"]).decode().strip()]
    for k, v in subs.items():
        parts[1] = parts[1].replace(k, v)
    card = f"---\n{parts[0]}\n---\n\n{parts[1]}\n"
    if rel.get("readme"):
        base = f"https://github.com/{github}/blob/{commit}/"
        card += "\n" + repoint(show(commit, rel["readme"]).decode(), set(plan), base)
    (out / "README.md").write_text(card, encoding="utf-8")
    entries = []
    for p in sorted(list(plan) + ["README.md"]):
        b = (out / p).read_bytes()
        entries.append({"path": p, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
    manifest = {"name": rel["name"], "source": f"https://github.com/{github}", "commit": commit,
                "licence": "CC0-1.0", "files": entries}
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
    commit = git("rev-parse", a.commit).decode().strip()
    config = json.loads(show(commit, "hf/release.json"))
    for rel in config["releases"]:
        out = (ROOT / a.out / rel["name"]).resolve()
        m = build(rel, config["github"], out, a.owner, commit)
        print(f"built {out} from {commit[:7]}: {len(m['files'])} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
