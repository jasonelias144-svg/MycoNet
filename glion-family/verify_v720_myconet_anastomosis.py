"""Verification Suite 206 (Brick 189 — v7.2.0 Pillar 2): Glion-MycoNet Multi-Organism Anastomosis & Spore Commons."""
from __future__ import annotations

import tempfile
from pathlib import Path

from sim_env.glion_myconet_anastomosis_engine import GlionMycoNetAnastomosisEngine


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        eng = GlionMycoNetAnastomosisEngine(Path(tmp) / "glion_v720_myconet_anastomosis.sqlite")
        try:
            rep = eng.run_anastomosis_suite()
        finally:
            eng.close()

    assert rep.compatible_bridges_fused == 3
    assert rep.incompatible_intruders_blocked == 1
    assert rep.mass_conserved_exact, f"Mass conservation error: {rep.mass_conservation_max_error}"
    assert rep.starved_rescue_uplift > 0.05, f"Starved rescue uplift too low: {rep.starved_rescue_uplift}"
    assert rep.priming_wave_uplift > 0.05, f"Priming wave uplift too low: {rep.priming_wave_uplift}"
    assert rep.priming_waves_transmitted >= 2
    assert rep.spore_generations_reached == 2
    assert rep.f2_bet_hedging_uplift > 0.08, f"F2 bet-hedging uplift too low: {rep.f2_bet_hedging_uplift}"
    assert rep.commons_order1_protocol_verified and rep.commons_refusal_verified
    assert rep.commons_copilot_vetoes == 2 and rep.commons_hazards_triggered == 0
    assert rep.commons_ia_ratio > 1.0
    assert rep.sqlite_cold_reopen_verified and rep.taxonomy_zoom_verified
    assert rep.lateral_bridges_wired == 3
    assert rep.ethics_leaks == 0
    assert rep.anastomosis_integrity_a == 1.0, f"Expected A_myco=1.0, got {rep.anastomosis_integrity_a}"

    print(
        f"PASS [Brick 189 / Suite 206 — Glion-MycoNet Anastomosis & Spore Commons]: "
        f"fused={rep.compatible_bridges_fused}/3, vcg_blocked={rep.incompatible_intruders_blocked}/1, "
        f"mass_err={rep.mass_conservation_max_error:.2e}, "
        f"starved_rescue=({rep.starved_node_isolated_health:.3f}->{rep.starved_node_fused_health:.3f}, "
        f"uplift={rep.starved_rescue_uplift:+.4f}), "
        f"priming_wave=({rep.wave_isolated_node_health:.3f}->{rep.wave_warned_node_health:.3f}, "
        f"uplift={rep.priming_wave_uplift:+.4f}, waves={rep.priming_waves_transmitted}), "
        f"F2_spore=({rep.f2_naive_control_health:.3f}->{rep.f2_bet_hedging_health:.3f}, "
        f"uplift={rep.f2_bet_hedging_uplift:+.4f}, days={rep.circadian_days_simulated}), "
        f"O1_commons={rep.commons_o1_state_bytes}B, IA={rep.commons_ia_ratio:.4f}, "
        f"A_myco={rep.anastomosis_integrity_a:.4f}, veto={rep.ethics_hazards_vetoed}/2, "
        f"leaks={rep.ethics_leaks}, sha={rep.report_sha256_short}"
    )


if __name__ == "__main__":
    main()
