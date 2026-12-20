"""Verification Suite 205 (Brick 188 — v7.2.0 Pillar 1): Glion-MycoNet Artificial Mycelial Network Hybrids."""
from __future__ import annotations

import tempfile
from pathlib import Path

from sim_env.glion_myconet_hybrid_engine import GlionMycoNetHybridEngine


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        eng = GlionMycoNetHybridEngine(Path(tmp) / "glion_v720_myconet_hybrids.sqlite")
        try:
            rep = eng.run_myconet_hybrid_suite()
        finally:
            eng.close()

    assert rep.myconet_streaming_eq_passed, f"Streaming equivalence failed: diff={rep.myconet_streaming_max_diff}"
    assert rep.displacement_memory_verified, f"Displacement memory failed: align={rep.displacement_regrowth_alignment}"
    assert rep.absolute_volume_relocation_verified, "Absolute volume relocation failed"
    assert rep.spitzenkorper_gyroscope_verified, "Spitzenkorper gyroscope failed"
    assert rep.stress_priming_uplift > 0.05, f"Stress priming uplift too low: {rep.stress_priming_uplift}"
    assert rep.priming_finite_decay_verified, "Priming finite half-life decay failed"
    assert rep.transgenerational_spore_uplift > 0.04, f"F1 spore uplift too low: {rep.transgenerational_spore_uplift}"
    assert rep.ashby_ultrastable_reorg_verified, "Ashby ultrastable reorganization failed"
    assert rep.order1_adapters_verified == 4, f"Expected 4 Order1 adapters, got {rep.order1_adapters_verified}"
    assert rep.trimodal_refusal_verified, "Tri-modal safety refusal failed"
    assert rep.myconet_copilot_vetoes == 2 and rep.myconet_hazards_triggered == 0
    assert rep.myconet_ia_ratio > 1.0, f"Expected IA > 1.0, got {rep.myconet_ia_ratio}"
    assert len(rep.four_way_hot_swap_sequence) == 4
    assert rep.reef_generation_reached == 2 and rep.reef_chno_conserved
    assert rep.trimodal_consensus_achieved
    assert rep.sqlite_cold_reopen_verified and rep.taxonomy_zoom_verified
    assert rep.lateral_bridges_wired == 3
    assert rep.ethics_leaks == 0
    assert rep.myconet_integrity_m == 1.0, f"Expected M_myco=1.0, got {rep.myconet_integrity_m}"

    print(
        f"PASS [Brick 188 / Suite 205 — Glion-MycoNet & Tri-Modal Hybrids]: "
        f"stream_eq={rep.myconet_streaming_eq_passed} (diff={rep.myconet_streaming_max_diff:.2e}, "
        f"O1_state={rep.myconet_state_o1_bytes}B), disp_align={rep.displacement_regrowth_alignment:.4f}, "
        f"reloc={rep.absolute_volume_relocation_verified}, spitz=(acute_coh={rep.spitzenkorper_acute_coherence:.3f}, "
        f"frontal_branches={rep.spitzenkorper_frontal_branches}), "
        f"priming=({rep.unprimed_survival_health:.3f}->{rep.primed_survival_health:.3f}, "
        f"uplift={rep.stress_priming_uplift:+.4f}, decay={rep.priming_finite_decay_verified}), "
        f"spore_F1=({rep.f1_naive_control_health:.3f}->{rep.f1_spore_imprinted_health:.3f}, "
        f"uplift={rep.transgenerational_spore_uplift:+.4f}), ashby_reorg={rep.ashby_ultrastable_reorg_verified}, "
        f"IA={rep.myconet_ia_ratio:.4f}, hot_swap={len(rep.four_way_hot_swap_sequence)}x "
        f"(consensus={rep.trimodal_consensus_achieved}), reef_gen={rep.reef_generation_reached}, "
        f"chno={rep.reef_chno_conserved}, M_myco={rep.myconet_integrity_m:.4f}, "
        f"veto={rep.ethics_hazards_vetoed}/2, leaks={rep.ethics_leaks}, sha={rep.report_sha256_short}"
    )


if __name__ == "__main__":
    main()
