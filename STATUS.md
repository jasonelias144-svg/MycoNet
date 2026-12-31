# Status: MycoNet

**What this is:** Gemini's artificial mycelial network (README.md).
**State:** brought together 2026-12-20; standalone package and Glion family both
pass their checks. **Updated:** 2026-12-31 UTC by Claude (AI).

## Now

- `myconet/`: Gemini's standalone v1.2.0, with v1.0.0 and v1.1.0 as its
  history. Its tests and `verify_myconet_all.py` pass.
- `glion-family/`: the later MycoNet-2, MycoLink, MycoRouter and MycoSwarm
  work from Glion at 6fe06a4. Run inside a copy of Glion, its 19 test modules
  and 20 verifiers pass.
- `hf/` and `tools/build_hf_release.py`: the Hugging Face release folder,
  untrained and as it stands, at Jason's word (2026-12-31). Built in CI;
  nothing is uploaded until he gives the go and names the account. Packages
  stay on the Drive (OP-Hugging-Face/Ready/) at his word ("Let's leave them in
  the drive for now"). MycoNet's is built from `c7374fd`, the merge of #7,
  under the handbook's P6 rules (OP-Hugging-Face/Ready/MycoNet); the first
  build, from `655f272`, is in OP-Hugging-Face/Superseded. If main changes
  what the package holds, it is rebuilt before any post.

## Next

1. Connect MycoNet with Mycelia, the mycelial network Jason built with DeepSeek
   from the same paper (https://github.com/jasonelias144-svg/mycelia). (OP-46)
2. If the family should run without Glion: move Glion's shared core into a
   package both repositories use. (OP-47)

## Open questions

- For Jason: the Hugging Face account, and the go to post. (asked 2026-12-31)

## Log

- 2026-12-31 UTC · Claude (AI) rebuilt the MycoNet package from `c7374fd` and staged it on the Drive in place of the `655f272` build (P6 rules 9 to 11). Inside the built folder, its tests and `verify_myconet_all.py` passed on Python 3.11.18 and 3.13.18, and Glion's `compose.py` ran at depth 3 against it on both. A privacy scan with a positive control (13 of 13 planted kinds found) found no personal data or keys: its hits were the public GitHub account name in links (91) and the word "Marine" in a comment. Packed with the handbook's `tools/pack_hf_release.py` at `271ec93`: `MycoNet-1.2.0-c7374fd.zip`, SHA-256 `2011950c…`.
- 2026-12-31 UTC · Claude (AI) took the two Honest Crucible percentages off the README, which the Hugging Face card includes, and the test run times beside the Glion family's test count (#7). The handbook's P6 rule 6, merged after review round 3 added the moving-average figure, keeps results off cards unless they are verified and listed in the handbook's STATUS, and these are not; the technical lead's readings of decision 0023, which rule 6 applies to cards, keep the hours of a run off by default. The two percentages side by side also implied a comparison that was never tested: Gemini's report calls MycoNet slightly ahead, but the benchmark has no paired test of its controller against the moving average. The README now says both come close to the Bayes-optimal ceiling, and points to Gemini's report in Glion, whose section 4.1 (with `results.json`) keeps each score and its interval. Rebuilt from `cb56b90` first: the package's tests and `verify_myconet_all.py` passed inside the built folder (Python 3.11 and 3.13), and a privacy scan with a positive control found no personal data or keys. Two independent reviewers checked the change, and their notes are taken.
- 2026-12-31 UTC · Claude (AI) reworded the card's pointer to Glion-MycoNet: MycoNet's base network inside Glion's shell, a one-way composite architecture (the wording the founder approved) and the simplest demonstration of how the project's models compose, as Glion's card for it says (Glion #11, after an independent check). The pointer also says that the README's "MycoNet inside Glion" files are Glion's copies of MycoNet's modules, its base network among them, and the experiments Glion built on them, and that the Glion-MycoNet folder is not among them.
- 2026-12-31 UTC · Claude (AI) took review round 4's notes (both reviewers approved): the shared script also refuses destinations under README.md or HF_RELEASE.json, reads unquoted HTML src and href, replaces an earlier build only if its files are unchanged (by SHA-256), and refuses release names that repeat ignoring case; its docstring names the link forms it checks; the test clone no longer prints git's detached-head note. A short check of that commit approved, with notes, also taken: reserved names are compared ignoring case, HTML links are read only inside tags, and the docstring says files under .cache/ need not be listed and are cleared with the rest. A second short check approved that commit's code; its notes are taken too: Markdown autolinks are not read as HTML tags, an attribute inside a code span is skipped, and the tests cover two link attributes in one tag.
- 2026-12-31 UTC · Claude (AI) took review round 3's notes: the shared script refuses clashing destinations, repeated release names and a folder holding files its earlier build didn't write; one fence rule for rewriting and checking; links whose text is code are links; HTML src and href are checked; the README's Honest Crucible figure now stands beside the benchmark's one-parameter moving average (98.61%, same seeds, Glion's `benchmarks/honest-crucible/results.json`).
- 2026-12-31 UTC · Claude (AI) took review round 2's notes on the release build, in the script shared with Glion: every release planned and checked before any is written, card links checked at build time, sources checked before clearing, release names validated, fences and link definitions handled more strictly, and a shared test file (guard, a whole run against a link to a throwaway clone, safe paths, link rules). Post a built folder with `hf upload OWNER/MycoNet dist/hf/MycoNet`.
- 2026-12-31 UTC · Claude (AI) took review round 1's findings on the release build: the script now refuses to clear any folder it did not build (this checkout, its parents, git checkouts, folders without an earlier build), keeps every file inside the output folder, leaves links in code alone, and stops if a card has a link that does not resolve; `.gitignore` is kept in the release; the README's MycoNet-2 figure is removed, keeping the explanation (decision 0023).
- 2026-12-31 UTC · Claude (AI) added the Hugging Face release build (`hf/`, `tools/build_hf_release.py`, its test and a CI job), after Jason asked to post Glion, MycoNet and Glion[MycoNet] untrained, as they stand, for others to train. Nothing is uploaded.
- 2026-12-21 UTC · Claude (AI): the Next items name their task-board IDs (P11).
- 2026-12-20 UTC · Claude (AI) pointed the benchmark note to Gemini's Honest Crucible in Glion, which measures the v1.1 parts with the regime hidden.
- 2026-12-20 UTC · Claude (AI): added "What the benchmarks measure" to the README, after checking
  the comparisons in the Glion conversation record against the code. No code changed.

- 2026-12-20 UTC · Claude (AI): Jason asked for MycoNet, MycoLink and the rest
  of Gemini's mycelial work in this repository, separate from Glion, under CC0.
  Imported Gemini's three standalone versions from the project Drive and the
  Glion family from Glion, with provenance, and ran their checks.
