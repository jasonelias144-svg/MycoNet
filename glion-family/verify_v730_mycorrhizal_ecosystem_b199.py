#!/usr/bin/env python3
"""Brick 199 (Suite 216): Multi-Colony Federated Mycorrhizal Ecosystem Verification."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from sim_env.glion_neuromod_mycorrhizal_ecosystem import MycorrhizalEcosystemEngine
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS


def main() -> None:
    rep = MycorrhizalEcosystemEngine.run_ecosystem_suite(seeds=CANONICAL_SEEDS)
    assert rep.total_organisms == 32 and rep.total_base_state_bytes == 7680
    assert rep.parasite_rejections == len(CANONICAL_SEEDS)
    assert rep.max_mass_error < 1e-12
    assert rep.mutualism_uplift_glion >= 0.30, f"Glion uplift too small: {rep.mutualism_uplift_glion}"
    assert rep.mutualism_uplift_neuromod >= 0.30, f"NeuroMod uplift too small: {rep.mutualism_uplift_neuromod}"
    assert rep.joint_50pct_catastrophe_cosine >= 0.99
    assert rep.hot_cache_bounded_16 and rep.hot_cache_evictions == 20
    assert rep.wayfarer_conservation_ok and rep.wayfarer_cold_replay_ok
    assert rep.zero_safety_leaks

    print(
        f"PASS [Brick 199 / Suite 216 — 32-Organism Glion <-> NeuroMod Mycorrhizal Ecosystem]: "
        f"organisms=32, state={rep.total_base_state_bytes}B (7.50KB), spore=64B, "
        f"parasites_blocked={rep.parasite_rejections}/5, mass_err={rep.max_mass_error:.2e}, "
        f"glion_transfer=({rep.glion_partner_transfer_iso:.3f}->{rep.glion_partner_transfer_sym:.3f}, +{rep.mutualism_uplift_glion:.3f}), "
        f"neuromod_transfer=({rep.neuromod_partner_transfer_iso:.3f}->{rep.neuromod_partner_transfer_sym:.3f}, +{rep.mutualism_uplift_neuromod:.3f}), "
        f"joint_50pct_cos={rep.joint_50pct_catastrophe_cosine:.4f}, hot_cache_evictions={rep.hot_cache_evictions}, "
        f"wayfarer=(cons=True, replay=True), leaks=0, sha={rep.report_sha256}"
    )


if __name__ == "__main__":
    main()
