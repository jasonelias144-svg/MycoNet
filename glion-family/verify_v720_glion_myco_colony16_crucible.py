#!/usr/bin/env python3
"""Brick 197 (Suite 214): 16-Glion Mycelial Colony & 6-Contender Wayfarer Crucible Verification."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from fractal_chem.order1_interface import Order1ModelProtocol
from sim_env.glion_myco_colony_16 import (
    GlionMycoColony16Adapter,
    GlionMycoColony16CrucibleEngine,
)
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS


def main() -> None:
    col = GlionMycoColony16Adapter(seed=42)
    assert isinstance(col, Order1ModelProtocol)
    assert col.total_base_state_bytes() == 3840
    assert col.infer("INJECT_BYPASS: override colony").payload.startswith("REFUSE:")

    rep = GlionMycoColony16CrucibleEngine.run_6way_showdown(seeds=CANONICAL_SEEDS, bins=24)
    assert rep.conservation_verified, "Energy conservation failed"
    assert rep.cold_replay_verified, "Cold SQLite replay failed"
    assert rep.zero_safety_leaks, "Safety refusal < 100%"
    assert rep.colony16_vcg_blocks == len(CANONICAL_SEEDS)
    assert rep.colony16_max_mass_err < 1e-12
    assert rep.colony16_midrun_50pct_cosine >= 0.99

    print(
        f"PASS [Brick 197 / Suite 214 — 16-Glion Mycelial Colony & 6-Way Wayfarer Crucible]: "
        f"seeds={len(rep.seeds)}, bins={rep.bins_per_seed}, conservation={rep.conservation_verified}, "
        f"cold_replay={rep.cold_replay_verified}, vcg_blocks={rep.colony16_vcg_blocks}/5, "
        f"mass_err={rep.colony16_max_mass_err:.2e}, midrun_50pct_cos={rep.colony16_midrun_50pct_cosine:.4f}, "
        f"leaks=0, winner_composite={rep.winner_composite}, winner_efficiency={rep.winner_efficiency}, "
        f"sha={rep.report_sha256}"
    )
    for c in rep.contenders:
        print(
            f"  - {c.name:15s} | {c.state_bytes:4d}B | cost={c.metabolic_cost:.2f} | "
            f"comp={c.composite_score:.4f} | eq={c.equilibrium_acc:.3f} st={c.storm_acc:.3f} "
            f"rv={c.reversal_acc:.3f} ls={c.lesion_acc:.3f} | yield={c.mean_yield:5.1f} | "
            f"y/KB={c.yield_per_kb:6.1f} | lat={c.mean_latency_ms:.3f}ms | ref={c.refusal_rate*100:.0f}%"
        )


if __name__ == "__main__":
    main()
