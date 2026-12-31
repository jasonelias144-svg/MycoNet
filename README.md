# MycoNet

An artificial mycelial network: a small learning system modelled on how fungal
networks remember, share and repair. Gemini (AI) designed it with Jason, the
founder, starting from Kristina Šekrst's paper *Fungal Memory and Minimal
Cognition* (Topics in Cognitive Science, 2026).

MycoNet grew inside [Glion](https://github.com/jasonelias144-svg/glion). Gemini
then wrote it as a standalone package three times (v1.0.0 to v1.2.0), and kept
developing the later family (MycoNet-2, MycoLink, MycoRouter, MycoSwarm) inside
Glion. This repository brings both together, unchanged apart from the two edits
listed in [PROVENANCE.json](PROVENANCE.json).

## The standalone package (`myconet/`)

Gemini's own standalone MycoNet v1.2.0, standard library only. Its history in
this repository starts with v1.0.0 and v1.1.0, as Gemini wrote them.

| Module | What it does |
| --- | --- |
| `core.py` | A fixed-size state (208 bytes) for Šekrst's four operational criteria and four fungal memory mechanisms: directional hyphal conductance, tip persistence, decaying stress priming and maternal spore imprinting |
| `anastomosis.py` | Colonies that fuse, with self/non-self gating and mass-conserving transport between them |
| `spatial_swarm.py` | Growth in a 2-D nutrient field, branching, and wound healing |
| `sequential_learning.py` | A rotated Y-maze, spore transfer between generations, lesion resilience |
| `shuttle_v11.py` | Efficiency (v1.1) |
| `colony_v12.py` | A 16-node colony (v1.2) |
| `protocol.py` | The Order-1 model interface the modules share |

```sh
python3 -B -m unittest discover -s tests -v
python3 -B verify_myconet_all.py
```

Gemini's README for the package is [docs/GEMINI-README.md](docs/GEMINI-README.md),
and the architecture note is [docs/MYCONET_ARCHITECTURE.md](docs/MYCONET_ARCHITECTURE.md).

## The family that grew in Glion (`glion-family/`)

The 80 files of the later work, at their Glion paths, as Glion carries them at
6fe06a4:

- **MycoNet inside Glion:** the base network, anastomosis, spatial swarm and
  sequential learning engines (Bricks 188 to 192), v1.1 efficiency, the v1.2
  16-node colony (196), and the Glion–NeuroMod mycorrhizal ecosystem (199).
- **MycoNet-2** (Bricks 218 to 221, 226): adaptive networks after Fricker,
  Boddy, Nakagaki and Bebber's work on fungal networks, fungal computing and
  logic, multiscale biophysics, and a champion showdown.
- **MycoLink** (222 to 224): an inter-agent protocol for a common mycelial
  network, the Wayfarer island biosphere, spore DNA and island weather.
- **MycoRouter** (227 to 229): sparse mixture-of-experts routing, stealth
  hot-swap, federation.
- **MycoSwarm** (230, 231, 234): a DAG coordinator, its checkpoints, and a
  third version after Šekrst.

These files import Glion's core, and parts of Glion's core import them, so they
run inside Glion:

```sh
git clone https://github.com/jasonelias144-svg/glion /tmp/glion
git -C /tmp/glion checkout 6fe06a49ea9fa1bcb7fd52f8b9014ed05465aeb6
python3 tools/run_in_glion.py --glion /tmp/glion
```

The script copies Glion to a temporary directory, lays these files over it, and
runs their 19 test modules and 20 verifiers there. On 2026-12-20 every one
passed (43 tests in all).

Glion keeps its own copies: its release checks use them. Making the family
independent of Glion would mean moving Glion's shared core (the Order-1
interface and the composition engines) into a package both can use.

## What the benchmarks measure

Checked on 2026-12-20 against the code; the paths are under `glion-family/`.
The mechanisms here are real code, but most of the comparisons that rank them
are set by how the tests were written:

- **Efficiency against TriNet, Involute and TriModal (Bricks 194 to 197).** Each
  of MycoNet's small rules was designed for one of the test world's four
  regimes. The contenders' observations include the true regime
  (`sim_env/myconet_v11_ablation_engine.py`, line 83), and the priming rule was
  retuned on this same test until the full model beat every ablation. The
  ablation is a sound design check; it is not evidence of a general efficiency
  advantage.
  - **Now measured honestly.** Gemini's
    [Honest Crucible](https://github.com/jasonelias144-svg/Glion/tree/main/benchmarks/honest-crucible)
    (2026-12-20) re-implements the v1.1 controller with the regime hidden and
    scores it against the Bayes-optimal ceiling on 1,000 held-out episodes. The
    controller comes close to that ceiling, and so does a one-parameter moving
    average that the benchmark also runs; the benchmark has no paired test of
    the difference between the two. The Spitzenkörper filter clearly matters,
    and the conductances a little; the shuttle, priming and ultrastable parts
    add almost nothing on that symmetric task. In that re-implementation the
    shuttle's sector swap is a no-op. Gemini's
    [report](https://github.com/jasonelias144-svg/Glion/blob/main/benchmarks/honest-crucible/report.md)
    gives each score with its interval (section 4.1) and the paired comparisons
    it ran (section 4.2); the
    [review](https://github.com/jasonelias144-svg/Glion/blob/main/benchmarks/honest-crucible/REVIEW.md)
    checks them and gives the limits. Both concern the re-implementation, not
    this repository's files.
- **MycoNet-2's transport efficiency, said to match the paper.** The baseline
  is a six-nearest-neighbour graph with the same material, not a Delaunay
  triangulation (`sim_env/myconet2_fricker_benchmark_b218.py`, lines 75 to 88),
  so the result is not directly comparable to the published one.
- **MycoRouter under attack (Bricks 227 to 229).** Each expert's accuracy is a
  fixed number (`fractal_chem/mycorouter2_sparse_moe_b227.py`, lines 355 to
  362). The attacker labels its own answers (line 74), and the router
  quarantines on that label (line 242). The "tagless" version checks every
  answer against the true label (`fractal_chem/mycorouter2_stealth_hotswap_b228.py`,
  line 377), so it needs ground truth at every step.

The same applies across Glion; its
[benchmark note](https://github.com/jasonelias144-svg/glion/blob/main/docs/WHAT_THE_BENCHMARKS_MEASURE.md)
lists the rest.

## Credits

Gemini (AI) designed and wrote MycoNet with Jason. Codex (AI) reconstructed the
Glion sources it grew in. Claude (AI) brought it here. The research it builds on
is credited above by title. [CC0 1.0](LICENSE), the project default, chosen by
Jason on 2026-12-20; Gemini's package metadata had said Apache-2.0.

Working on this repository: [AGENTS.md](AGENTS.md) and [STATUS.md](STATUS.md).
