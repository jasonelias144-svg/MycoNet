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

Every release is planned and checked before anything is written. The build
stops, and writes nothing, if any output folder may not be replaced, or if a
card has a relative link that does not resolve inside its folder or to a file
tracked at the commit. The links it checks are Markdown inline links written
on one line, link definitions on a line of their own, and HTML src and href
attributes inside a tag, quoted or not. Other forms are not checked: srcset, a
link split across lines, a definition inside a list item, and a tag with a ">"
inside an attribute value.

It replaces an output folder only if that folder is empty or holds an
unchanged earlier build: no .git, and an HF_RELEASE.json that lists every
other file in it with its SHA-256. Files under .cache/ need not be listed;
they are cleared with the rest. It never touches this repository's own folder
or any folder above it.

Run from the repository root (a relative --out is taken from the root):

    python3 -I tools/build_hf_release.py --out dist/hf --owner OWNER

OWNER is the Hugging Face account the folders will go to. It is written into
the cards' links; leave it as OWNER until that account is decided.

To post a built folder, upload it with Hugging Face's own tool, for example
`hf upload OWNER/<name> dist/hf/<name>`. The build won't replace a git clone,
so a release folder can't be built straight into a Hugging Face clone.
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
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CODE_SPAN = re.compile(r"(`+)(?:.+?)\1")
TITLE = r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?"
INLINE = re.compile(r"(!?)(\[[^\]]*\])\(\s*(<[^>]*>|[^)\s]+)(" + TITLE + r"\s*)\)")
REFDEF = re.compile(r"^( {0,3}(?:>\s?)*\s{0,3}\[(?!\^)[^\]]+\]:\s*)(<[^>]*>|\S+)(" + TITLE + r")\s*$")
ANY_LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?")
HTML_TAG = re.compile(r"<[A-Za-z][A-Za-z0-9-]*(?=[\s/>])[^>]*>")
HTML_LINK = re.compile(r"""\b(?:src|href)\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>"'`=<]+))""", re.I)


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
        if not any(out.iterdir()):
            return
        manifest = out / "HF_RELEASE.json"
        if not manifest.is_file():
            raise BuildError(f"refusing to replace {out}: it is not empty and holds no earlier build")
        try:
            listed = {e["path"]: e["sha256"] for e in json.loads(manifest.read_text(encoding="utf-8"))["files"]}
        except (ValueError, KeyError, TypeError):
            raise BuildError(f"refusing to replace {out}: its HF_RELEASE.json can't be read")
        for f in out.rglob("*"):
            rel = f.relative_to(out).as_posix()
            if not f.is_file() or rel == "HF_RELEASE.json" or rel.startswith(".cache/"):
                continue
            if rel not in listed:
                raise BuildError(f"refusing to replace {out}: it holds {rel}, which the earlier build did not write")
            if hashlib.sha256(f.read_bytes()).hexdigest() != listed[rel]:
                raise BuildError(f"refusing to replace {out}: {rel} has changed since the earlier build")


def safe_dest(dest: str) -> str:
    parts = dest.split("/")
    if not dest or dest.startswith("/") or any(p in ("", ".", "..") for p in parts):
        raise BuildError(f"unsafe destination path: {dest!r}")
    return dest


def kept_target(path: str, kept: set) -> bool:
    return path in kept or any(k.startswith(path + "/") for k in kept)


def code_lines(text: str):
    """Yield (line, in_code) for each line; fenced code counts as code."""
    fence = None
    for line in text.split("\n"):
        m = FENCE.match(line)
        if fence is None:
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                fence = m.group(1)
                yield line, True
            else:
                yield line, False
        else:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = None
            yield line, True


def spans(line: str) -> list:
    return [(m.start(), m.end()) for m in CODE_SPAN.finditer(line)]


def in_spans(pos: int, ranges: list) -> bool:
    return any(a <= pos < b for a, b in ranges)


def relink(text: str, kept: set, tracked: set, github: str, commit: str, unresolved: list) -> str:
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
        if not kept_target(path, tracked):
            unresolved.append(raw)
            return raw
        kind = "raw" if image else "blob"
        return f"https://github.com/{github}/{kind}/{commit}/{path}{anchor}"

    def outside_code(line: str) -> str:
        ranges = spans(line)

        def one(x: re.Match) -> str:
            if in_spans(x.start(), ranges):
                return x.group(0)
            return f"{x.group(1)}{x.group(2)}({fix(x.group(3), x.group(1) == '!')}{x.group(4)})"

        out = INLINE.sub(one, line)
        m = REFDEF.match(out)
        if m and not ranges:
            out = m.group(1) + fix(m.group(2), False) + m.group(3)
        return out

    return "\n".join(line if code else outside_code(line) for line, code in code_lines(text))


def card_links(card: str) -> list:
    """Relative link targets in a card, outside code."""
    found = []
    for line, code in code_lines(card):
        if code:
            continue
        ranges = spans(line)
        targets = [m.group(1) for m in ANY_LINK.finditer(line) if not in_spans(m.start(), ranges)]
        for tag in HTML_TAG.finditer(line):
            targets += [next(g for g in m.groups() if g) for m in HTML_LINK.finditer(tag.group(0))
                        if not in_spans(tag.start() + m.start(), ranges)]
        d = REFDEF.match(line)
        if d and not ranges:
            targets.append(d.group(2).strip("<>"))
        for t in targets:
            if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t) and not t.startswith(("#", "/")):
                found.append(t)
    return found


def plan_release(rel: dict, github: str, owner: str, commit: str, tracked: list) -> tuple:
    """Return (files, card): files maps each destination to its source in the commit."""
    if not NAME.fullmatch(rel.get("name", "")):
        raise BuildError(f"release name must be a Hugging Face repository name: {rel.get('name')!r}")
    plan = {}
    if "only" in rel:
        pre = rel["only"]
        if not pre.endswith("/"):
            raise BuildError(f"'only' must name a folder ending in '/': {pre!r}")
        plan.update({p[len(pre):]: p for p in tracked if p.startswith(pre)})
        plan.update(rel.get("extra", {}))
    else:
        plan.update({p: p for p in tracked if not excluded(p, rel.get("exclude", []))})
    plan.pop("README.md", None)
    known = set(tracked)
    for dest, src in plan.items():
        safe_dest(dest)
        if dest.split("/")[0].lower() in ("readme.md", "hf_release.json"):
            raise BuildError(f"{rel['name']}: {dest!r} clashes with a file the build writes")
        if any(other.startswith(dest + "/") for other in plan):
            raise BuildError(f"{rel['name']}: {dest!r} is both a file and a folder")
        if src not in known:
            raise BuildError(f"{rel['name']}: {src!r} is not tracked at {commit[:7]}")
    subs = {"{OWNER}": owner, "{COMMIT}": commit, "{GITHUB}": github}
    front = show(commit, rel["front_matter"]).decode().strip()
    intro = show(commit, rel["intro"]).decode().strip()
    for k, v in subs.items():
        intro = intro.replace(k, v)
    unresolved: list = []
    body = relink(intro, set(plan), known, github, commit, unresolved)
    if rel.get("readme"):
        body += "\n\n" + relink(show(commit, rel["readme"]).decode(), set(plan), known, github, commit, unresolved)
    card = f"---\n{front}\n---\n\n{body.rstrip()}\n"
    for t in card_links(card):
        path = posixpath.normpath(t.partition("#")[0])
        if path.startswith("..") or not kept_target(path, set(plan)):
            unresolved.append(t)
    if unresolved:
        raise BuildError(f"{rel['name']}: links that do not resolve: {sorted(set(unresolved))}")
    return plan, card


def write_release(name: str, plan: dict, card: str, github: str, out: Path, commit: str) -> dict:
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
    manifest = {"name": name, "source": f"https://github.com/{github}", "commit": commit,
                "licence": "CC0-1.0", "files": entries}
    (out / "HF_RELEASE.json").write_bytes((json.dumps(manifest, indent=1) + "\n").encode("utf-8"))
    return manifest


def check_names(names: list) -> None:
    """Refuse repeated release names, ignoring case (some file systems do)."""
    folded = [str(n).lower() for n in names]
    if len(set(folded)) != len(folded):
        raise BuildError(f"release names repeat (ignoring case): {names}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="dist/hf")
    ap.add_argument("--owner", default="OWNER")
    ap.add_argument("--commit", default="HEAD")
    a = ap.parse_args()
    if not NAME.fullmatch(a.owner):
        print("--owner must be a Hugging Face account name", file=sys.stderr)
        return 2
    commit = git("rev-parse", a.commit).decode().strip()
    config = json.loads(show(commit, "hf/release.json"))
    tracked = [p for p in git("ls-tree", "-r", "-z", "--name-only", commit).decode().split("\0") if p]
    base = Path(a.out) if Path(a.out).is_absolute() else ROOT / a.out
    try:
        planned = []
        check_names([rel.get("name") for rel in config["releases"]])
        for rel in config["releases"]:
            plan, card = plan_release(rel, config["github"], a.owner, commit, tracked)
            out = (base / rel["name"]).resolve()
            check_out(out)
            planned.append((rel["name"], plan, card, out))
        for name, plan, card, out in planned:
            m = write_release(name, plan, card, config["github"], out, commit)
            print(f"built {out} from {commit[:7]}: {len(m['files'])} files")
    except BuildError as e:
        print(f"build_hf_release: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
