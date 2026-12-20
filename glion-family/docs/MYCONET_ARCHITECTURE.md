# Glion `MycoNet` — Artificial Mycelial Network Architecture Documentation

**Version:** Glion v7.2.0 Frozen (Bricks 188–192 validated, pure Python 3 stdlib, `dependencies = []`)  
**Primary Reference:** Šekrst, K. (2026). *Fungal Memory and Minimal Cognition*. *Topics in Cognitive Science*, e70070 (`10.1111/tops.70070`).  
**Cross-Lineage Synthesis:** Incorporates composable spatial-swarm, Spitzenkörper blend, wound-healing, and sequential-learning concepts from the parallel 8-brick design (`014-06-00-DPSK-Mycelium.txt`).

## Guiding Principles
- **Non-Representational Minimal Cognition**: No symbolic world map or central planner; memory lives in tube conductances, body-frame sensor biases, decaying molecular priming pools, and maternal spore capsules.
- **Zero-Dependency Composable Bricks**: Every brick implements Glion's Level-1 `Order1ModelProtocol` with strict `REFUSE` safety gating and zero external runtime libraries.

## Brick Index

| Brick | Suite | Module | Core Capability | Status |
| :--- | :--- | :--- | :--- | :--- |
| 188 | 205 | `fractal_chem/myconet_base_network.py` | $O(1)$ MycoNet core (4 Šekrst mechanisms) + `TriModal` socket | Validated (`M_myco=1.0`) |
| 189 | 206 | `fractal_chem/myconet_anastomosis_commons.py` | VCG self/non-self anastomosis, mass-conserving translocation, priming waves, `F0->F2` spores | Validated (`A_myco=1.0`) |
| 190 | 207 | `fractal_chem/myconet_spatial_swarm.py` | 2D continuous swarm, body-frame bias, Spitzenkörper blend, patterned wound healing | Validated (`W_heal=1.0`) |
| 191 | 208 | `fractal_chem/myconet_sequential_learning.py` | Rotated sequential learning, spore transfer, 30% lesion resilience, reversal plasticity | Validated (`L_seq=1.0`) |
| 192 | 209 | `sim_env/glion_base_network_suite_engine.py` | Unified v7.2.0 Control Plane, Dashboard, CLI (`--mode myconet`) & Release Freeze | Validated (`B_v720=1.0`) |

## Brick 188: `MycoNet` Core & Tri-Modal Base-Network Socket
- **Purpose**: Instantiates Šekrst's 4 operational criteria and 4 empirical fungal memory mechanisms in a `208 B` $O(1)$ state, plus `TriModalBaseNetSocketAdapter` unifying **TriNet + Involute Unit 0 + MycoNet**.
- **Interface**: `ArtificialMycelialNetwork.step_foraging(...)`, `emit_spore_capsule()`, `germinate_from_spore(...)`, `MycoNetSocketAdapter`, `TriModalBaseNetSocketAdapter`.
- **Composition Hooks**: `Order1ModelProtocol`, `SporeImprintCapsule`, `EssentialVariables` viability envelope.

## Brick 189: Multi-Organism Anastomosis & Circadian Spore Commons
- **Purpose**: Scales single mycelia into vegetatively compatible fused colonies (`MycelialAnastomosisCommons`) with exact mass-conserving cytoplasmic translocation (`mass_err ~ 4.44e-16`), multi-hop priming-wave early warning, and 3-day `F0 -> F1 -> F2` bet-hedging spore cohorts.
- **Interface**: `MycelialAnastomosisCommons`, `MycelialNode`, `AnastomosisBridge`, `AnastomosisCommonsSocketAdapter`.
- **Composition Hooks**: VCG quarantine boundary, `Order1ModelProtocol` (`784 B` $O(1)$ colony state).

## Brick 190: Spatial Swarm, Spitzenkörper Blend & Emergent Wound Healing
- **Purpose**: Adds a pure-stdlib 2D continuous-space hyphal swarm (`MycoNetSpatialSwarm`) with body-frame $\Delta(\text{sensed})$ directional bias, lateral-only branching, bidirectional tree transport, **Spitzenkörper Blend** persistence (`raw_turn + clip(-s * (intended - momentum))`) boosted by transport inflow and stress priming, and falsifiable emergent wound healing (`random`, `clustered`, `sector` + `freeze_branching_at_damage` control).
- **Interface**: `PureDynamicNutrientField`, `SpatialHyphalTip`, `MycoNetSpatialSwarm`, `SpatialSwarmSocketAdapter`.
- **Composition Hooks**: `Order1ModelProtocol` (`SpatialSwarmSocketAdapter`).

## Brick 191: Network-Scale Sequential Learning & Colony Memory Persistence
- **Purpose**: Proves non-representational colony-level learning across 4 rotated foraging corridors (`0, pi/2, pi, 3*pi/2`) where world `(x, y)` coordinates are invalidated every trial. Benchmarks **Colony-Persistent** vs. **Spore-Seeded** (`ColonyImprint`) vs. **Individual-Reset**, tests **Trained vs. Untrained 30% Clustered Lesion** resilience, and verifies **Reversal / Unlearning** plasticity.
- **Interface**: `ColonyImprint`, `TrialOutcome`, `SequentialCorridorArena`, `SequentialLearningMycoNet`, `SequentialLearningSocketAdapter`.
- **Composition Hooks**: `Order1ModelProtocol` (`SequentialLearningSocketAdapter`), ready for Control Plane `/base-networks` integration in **Brick 192 (Glion v7.2.0 Freeze)**.

## Brick 192: Glion v7.2.0 Unified Base-Networks & MycoNet Freeze
- **Purpose**: Unifies all 7 Base-Network pillars (`TriNet`, `Sleep`, `Involute`, `MycoNet Core`, `Anastomosis`, `Wound Healing`, `Sequential Learning`) into `GET/POST /base-networks`, HTML5 Dashboard, CLI (`--mode base-networks`, `--mode myconet`), and verified `< 150 MB` release archives (`glion_v7.2.0_hf_release.zip`, `glion_v7.2.0_full_suite.zip`).
