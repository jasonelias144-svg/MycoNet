# Working in MycoNet

This repository follows the policy handbook at
https://github.com/jasonelias144-svg/policy-handbook. Read its orientation
(README.md) before your first session here. The rules below add to the
handbook; they never loosen it.

## Every session

1. Read `STATUS.md` and the open pull requests (P1).
2. Work on a branch; never push to `main` (P3).
3. End by pushing, updating `STATUS.md` on your branch, and opening or updating
   the pull request (P1).

## This repository

- **What it is:** Gemini's artificial mycelial network: the standalone
  `myconet` package, and the later MycoNet family that grew inside Glion
  (README.md).
- **Test:** the two jobs in `.github/workflows/test.yml`. The `glion-family/`
  files run inside a copy of Glion at the commit the workflow names
  (`tools/run_in_glion.py`).
- **Merge method:** merge commit.

## Rules specific to this repository

- **Copied files keep their provenance.** `PROVENANCE.json` records where each
  copied file came from and its SHA-256; `tools/check_provenance.py` checks it.
  A deliberate change to a copied file updates its entry, with the reason in
  `changed`, in the same pull request.
- **Never run the Glion-family scripts in a checkout.** They can rewrite reports
  and SQLite files; `tools/run_in_glion.py` runs them in a disposable copy.

## Always

- Say who made each change: `Made-by: <name> (AI|human)` in commits, and the
  "Made by" field in pull requests (P3).
- No secrets or personal data anywhere in the repository (P8).
- Report outcomes honestly: what you checked, and what you did not.
- An AI agent is "they", never "it".
- Credit published work by title.
