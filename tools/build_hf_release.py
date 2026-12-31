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

The build stops, and writes nothing, if a card has a relative link that does
not resolve inside its folder. It replaces an output folder only if that
folder is empty or holds an earlier build (an HF_RELEASE.json and no .git);
it never touches this repository's own folder or any folder above it.

Run from the repository root:

    python3 -I tools/build_hf_release.py --out dist/hf --owner OWNER

OWNER is the Hugging Face account the folders will go to. It is written into
the cards' links; leave it as OWNER until that account is decided.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FENCE = re.compile(r"^\s*(```|~~~)")
CODE_SPAN = re.compile(r"(`+)(?:.+?)\1")
INLINE = re.compile(r"(!?)(\[[^\]]*\])\(\s*(<[^>]*>|[^)\s]+)((?:\s+\"[^\"]*\")?\s*)\)")
REFDEF = re.compile(r"^(\s*\[[^\]]+\]:\s*)(<[^>]*>|\S+)(.*)$")


class BuildError(Exception):
    pass


def git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True).stdout


def show(commit: str, path: str) -> bytes:
    return git("show", f"{commit}:{path}")


def excluded(path: str, rules: list) -> bool:
    return any(path.startswith(r) if r.endswith("/") else path == r for r in rules)


def check_out(out: Path) -> None:
    """Refuse an output folder that a rebuild must not clear."""
    out = out.resolve()
    if out == ROOT or out in ROOT.parents:
        raise BuildError(f"refusing to build into {out}: it holds this repository")
    if out.exists():
        if not out.is_dir():
            raise BuildError(f"refusing to replace {out}: it is not a folder")
        if (out / ".git").exists():
            raise BuildError(f"refusing to replace {out}: it is a git checkout")
        if any(out.iterdir()) and not (out / "HF_RELEASE.json").is_file():
            raise BuildError(f"refusing to replace {out}: it is not empty and holds no earlier build")


def safe_dest(dest: str) -> str:
    parts = dest.split("/")
    if not dest or dest.startswith("/") or any(p in ("", ".", "..") for p in parts):
        raise BuildError(f"unsafe destination path: {dest!r}")
    return dest


def kept_target(path: str, kept: set) -> bool:
    return path in kept or any(k.startswith(path + "/") for k in kept)


def relink(text: str, kept: set, github: str, commit: str, unresolved: list) -> str:
    """Point relative links to left-out files at GitHub; skip code; note links that can't resolve."""

    def target_of(raw: str) -> tuple[str, str] | None:
        t = raw[1:-1] if raw.startswith("<") and raw.endswith(">") else raw
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t) or t.startswith(("#", "/")):
            return None
        path, _, anchor = t.partition("#")
        path = posixpath.normpath(path[2:] if path.startswith("./") else path)
        return path, ("#" + anchor if anchor else "")

    def fix(raw: str, image: bool) -> str:
        tgt = target_of(raw)
        if tgt is None:
            return raw
        path, anchor = tgt
        if path.startswith(".."):
            unresolved.append(raw)
            return raw
        if kept_target(path, kept):
            return raw
        kind = "raw" if image else "blob"
        return f"https://github.com/{github}/{kind}/{commit}/{path}{anchor}"

    def outside_code(line: str) -> str:
        pieces, last = [], 0
        for m in CODE_SPAN.finditer(line):
            pieces.append(INLINE.sub(lambda x: f"{x.group(1)}{x.group(2)}({fix(x.group(3), x.group(1) == '!')}{x.group(4)})",
                                     line[last:m.start()]))
            pieces.append(m.group(0))
            last = m.end()
        pieces.append(INLINE.sub(lambda x: f"{x.group(1)}{x.group(2)}({fix(x.group(3), x.group(1) == '!')}{x.group(4)})",
                                 line[last:]))
        out = "".join(pieces)
        m = REFDEF.match(out)
        if m:
            out = m.group(1) + fix(m.group(2), False) + m.group(3)
        return out

    lines, in_fence = [], False
    for line in text.split("\n"):
        if FENCE.match(line):
            in_fence = not in_fence
            lines.append(line)
        elif in_fence:
            lines.append(line)
        else:
            lines.append(outside_code(line))
    return "\n".join(lines)


def build(rel: dict, github: str, out: Path, owner: str, commit: str) -> dict:
    tracked = [p for p in git("ls-tree", "-r", "-z", "--name-only", commit).decode().split("\0") if p]
    plan = {}  # destination -> source path in the commit
    if "only" in rel:
        pre = rel["only"]
        if not pre.endswith("/"):
            raise BuildError(f"'only' must name a folder ending in '/': {pre!r}")
        plan.update({p[len(pre):]: p for p in tracked if p.startswith(pre)})
        plan.update(rel.get("extra", {}))
    else:
        plan.update({p: p for p in tracked if not excluded(p, rel.get("exclude", []))})
    plan.pop("README.md", None)
    for dest in plan:
        safe_dest(dest)
    subs = {"{OWNER}": owner, "{COMMIT}": commit, "{GITHUB}": github}
    front = show(commit, rel["front_matter"]).decode().strip()
    intro = show(commit, rel["intro"]).decode().strip()
    for k, v in subs.items():
        intro = intro.replace(k, v)
    unresolved: list = []
    body = relink(intro, set(plan), github, commit, unresolved)
    if rel.get("readme"):
        body += "\n\n" + relink(show(commit, rel["readme"]).decode(), set(plan), github, commit, unresolved)
    if unresolved:
        raise BuildError(f"{rel['name']}: links that do not resolve: {sorted(set(unresolved))}")
    card = f"---\n{front}\n---\n\n{body.rstrip()}\n"
    check_out(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    root = out.resolve()
    for dest, src in sorted(plan.items()):
        target = (out / dest).resolve()
        if not target.is_relative_to(root):
            raise BuildError(f"{dest!r} would be written outside {root}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(show(commit, src))
    (out / "README.md").write_bytes(card.encode("utf-8"))
    entries = []
    for p in sorted(list(plan) + ["README.md"]):
        b = (out / p).read_bytes()
        entries.append({"path": p, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
    manifest = {"name": rel["name"], "source": f"https://github.com/{github}", "commit": commit,
                "licence": "CC0-1.0", "files": entries}
    (out / "HF_RELEASE.json").write_bytes((json.dumps(manifest, indent=1) + "\n").encode("utf-8"))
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
    try:
        for rel in config["releases"]:
            out = Path(a.out) / rel["name"]
            out = out if out.is_absolute() else ROOT / out
            m = build(rel, config["github"], out.resolve(), a.owner, commit)
            print(f"built {out.resolve()} from {commit[:7]}: {len(m['files'])} files")
    except BuildError as e:
        print(f"build_hf_release: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
