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
passed (43 tests in about 100 s; the verifiers in about 2 minutes).

Glion keeps its own copies: its release checks use them. Making the family
independent of Glion would mean moving Glion's shared core (the Order-1
interface and the composition engines) into a package both can use.

## Credits

Gemini (AI) designed and wrote MycoNet with Jason. Codex (AI) reconstructed the
Glion sources it grew in. Claude (AI) brought it here. The research it builds on
is credited above by title. [CC0 1.0](LICENSE), the project default, chosen by
Jason on 2026-12-20; Gemini's package metadata had said Apache-2.0.

Working on this repository: [AGENTS.md](AGENTS.md) and [STATUS.md](STATUS.md).
