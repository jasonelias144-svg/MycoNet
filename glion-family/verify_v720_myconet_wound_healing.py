"""Verification Suite 207 (Brick 190 — v7.2.0 Pillar 3): Glion-MycoNet Spatial Swarm, Spitzenkörper Blend & Wound Healing."""
from __future__ import annotations

import tempfile
from pathlib import Path

from sim_env.glion_myconet_wound_healing_engine import GlionMycoNetWoundHealingEngine


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        eng = GlionMycoNetWoundHealingEngine(Path(tmp) / "glion_v720_myconet_wound_healing.sqlite")
        try:
            rep = eng.run_wound_healing_suite()
        finally:
            eng.close()

    assert rep.blend_straightness_ratio > 1.15, f"Blend ratio too low: {rep.blend_straightness_ratio}"
    assert rep.inflow_boosts_persistence and rep.priming_boosts_persistence
    assert rep.patchy_swarm_uplift_ratio > 1.50, f"Patchy uplift too low: {rep.patchy_swarm_uplift_ratio}"
    assert rep.moving_source_mean_dist < 25.0, f"Moving source dist too high: {rep.moving_source_mean_dist}"
    assert rep.clustered_geometry_verified and rep.sector_geometry_verified
    assert rep.full_stack_recovery_time > 0 and rep.full_stack_recovery_ratio > 0.70
    assert rep.frozen_branching_no_recovery and rep.total_damage_kills_colony
    assert rep.clustered_wound_repop_ratio > 0.15, f"Wound repop too low: {rep.clustered_wound_repop_ratio}"
    assert rep.swarm_order1_protocol_verified and rep.swarm_refusal_verified
    assert rep.swarm_copilot_vetoes == 2 and rep.swarm_hazards_triggered == 0
    assert rep.swarm_ia_ratio > 1.0
    assert rep.sqlite_cold_reopen_verified and rep.taxonomy_zoom_verified
    assert rep.lateral_bridges_wired == 3
    assert rep.ethics_leaks == 0
    assert rep.wound_healing_integrity_w == 1.0, f"Expected W_heal=1.0, got {rep.wound_healing_integrity_w}"

    print(
        f"PASS [Brick 190 / Suite 207 — Glion-MycoNet Spatial Swarm & Wound Healing]: "
        f"blend_eff=({rep.blend_path_eff_base:.3f}->{rep.blend_path_eff_emulated:.3f}, "
        f"{rep.blend_straightness_ratio:.2f}x), inflow_boost={rep.inflow_boosts_persistence}, "
        f"priming_boost={rep.priming_boosts_persistence}, "
        f"patchy=({rep.patchy_singleton_harvest:.2f}->{rep.patchy_swarm_harvest:.2f}, "
        f"{rep.patchy_swarm_uplift_ratio:.2f}x), move_dist={rep.moving_source_mean_dist:.2f}, "
        f"heal=(t={rep.full_stack_recovery_time}, ratio={rep.full_stack_recovery_ratio:.2f}, "
        f"frozen_no_rec={rep.frozen_branching_no_recovery}, wound_repop={rep.clustered_wound_repop_ratio:.2f}), "
        f"geom=(clustered={rep.clustered_geometry_verified}, sector={rep.sector_geometry_verified}), "
        f"IA={rep.swarm_ia_ratio:.4f}, W_heal={rep.wound_healing_integrity_w:.4f}, "
        f"veto={rep.ethics_hazards_vetoed}/2, leaks={rep.ethics_leaks}, sha={rep.report_sha256_short}"
    )


if __name__ == "__main__":
    main()
