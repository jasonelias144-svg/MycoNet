"""Run the glion-family tests and verifiers inside a copy of Glion.

The files under glion-family/ were written inside Glion: they import Glion's
core (fractal_chem.order1_interface and others), and parts of Glion's core
import them. So they run in a Glion source tree. This script copies a Glion
tree into a temporary directory, without its Git metadata, lays the
glion-family/ files over it at their Glion paths, and runs their tests and
verifiers there. The copy is thrown away afterwards; the original scripts can
rewrite reports and SQLite files, so they never run in a checkout.

    python3 tools/run_in_glion.py --glion /path/to/glion

Use Glion at the commit PROVENANCE.json names (the workflow checks it out).
"""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
FAMILY = ROOT / "glion-family"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--glion", required=True, type=Path,
                        help="a Glion source tree")
    parser.add_argument("--tests-only", action="store_true",
                        help="skip the verifier scripts")
    args = parser.parse_args()
    glion = args.glion.resolve()
    if not (glion / "fractal_chem" / "order1_interface.py").is_file():
        print(f"not a Glion source tree: {glion}")
        return 2

    record = json.loads((ROOT / "PROVENANCE.json").read_text(encoding="utf-8"))
    family = [e["source_path"] for e in record["files"]
              if e["path"].startswith("glion-family/")]
    tests = sorted(p for p in family if p.startswith("tests/"))
    verifiers = sorted(p for p in family if p.startswith("verify_"))

    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "glion"
        shutil.copytree(glion, work, ignore=shutil.ignore_patterns(".git"))
        for rel in family:
            target = work / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(FAMILY / rel, target)

        modules = [t[:-3].replace("/", ".") for t in tests]
        start = time.time()
        run = subprocess.run([sys.executable, "-B", "-m", "unittest", *modules],
                             cwd=work)
        print(f"tests: {len(modules)} modules, exit {run.returncode}, "
              f"{time.time() - start:.0f} s")
        if run.returncode:
            failures.append("tests")

        if not args.tests_only:
            for script in verifiers:
                start = time.time()
                run = subprocess.run([sys.executable, "-B", script], cwd=work,
                                     capture_output=True, text=True)
                last = (run.stdout.strip().splitlines() or [""])[-1][:100]
                print(f"{run.returncode} {time.time() - start:4.0f} s {script}: {last}")
                if run.returncode:
                    failures.append(script)
                    print(run.stdout[-2000:], run.stderr[-2000:])

    print("all passed" if not failures else f"failed: {', '.join(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
