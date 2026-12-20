"""Verification Suite 208 (Brick 191 — v7.2.0 Pillar 4): Network-Scale Sequential Learning & Colony Memory Persistence."""
from __future__ import annotations

import tempfile
from pathlib import Path

from sim_env.glion_myconet_sequential_learning_engine import GlionMycoNetSequentialLearningEngine


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        eng = GlionMycoNetSequentialLearningEngine(Path(tmp) / "glion_v720_myconet_seq_learning.sqlite")
        try:
            rep = eng.run_sequential_learning_suite()
        finally:
            eng.close()

    assert rep.persistent_vs_reset_uplift > 1.35, f"Persistent uplift too low: {rep.persistent_vs_reset_uplift}"
    assert rep.persistent_trial_monotonicity > 1.25, f"Monotonicity too low: {rep.persistent_trial_monotonicity}"
    assert rep.persistent_faster_ttp, f"Expected faster TTP: pers={rep.persistent_mean_ttp}, reset={rep.reset_mean_ttp}"
    assert rep.spore_vs_reset_uplift > 1.10, f"Spore uplift too low: {rep.spore_vs_reset_uplift}"
    assert rep.trained_post_lesion_uplift > 1.15, f"Post-lesion uplift too low: {rep.trained_post_lesion_uplift}"
    assert rep.trained_bias_retention_ratio > 0.50, f"Bias retention too low: {rep.trained_bias_retention_ratio}"
    assert rep.trained_lesion_recovery_ratio >= 0.70, f"Lesion recovery too low: {rep.trained_lesion_recovery_ratio}"
    assert rep.reversal_bias_shifted_right, f"Reversal did not shift right: {rep.reversal_pref_before}->{rep.reversal_pref_after}"
    assert rep.reversal_harvest_ratio > 0.50, f"Reversal harvest ratio too low: {rep.reversal_harvest_ratio}"
    assert rep.seq_order1_protocol_verified and rep.seq_refusal_verified
    assert rep.seq_copilot_vetoes == 2 and rep.seq_hazards_triggered == 0
    assert rep.seq_ia_ratio > 1.0
    assert rep.sqlite_cold_reopen_verified and rep.taxonomy_zoom_verified
    assert rep.lateral_bridges_wired == 3
    assert rep.ethics_leaks == 0
    assert rep.sequential_learning_integrity_l == 1.0, f"Expected L_seq=1.0, got {rep.sequential_learning_integrity_l}"

    print(
        f"PASS [Brick 191 / Suite 208 — Glion-MycoNet Sequential Learning]: "
        f"pers_vs_reset=({rep.reset_late_harvest:.2f}->{rep.persistent_late_harvest:.2f}, "
        f"{rep.persistent_vs_reset_uplift:.2f}x, mono={rep.persistent_trial_monotonicity:.2f}x), "
        f"ttp=({rep.reset_mean_ttp:.1f}->{rep.persistent_mean_ttp:.1f}), "
        f"spore=({rep.spore_late_harvest:.2f}, {rep.spore_vs_reset_uplift:.2f}x), "
        f"lesion=({rep.untrained_post_lesion_harvest:.2f}->{rep.trained_post_lesion_harvest:.2f}, "
        f"{rep.trained_post_lesion_uplift:.2f}x, bias_ret={rep.trained_bias_retention_ratio:.2f}, "
        f"rec={rep.trained_lesion_recovery_ratio:.2f}), "
        f"reversal=({rep.reversal_pref_before:+.3f}->{rep.reversal_pref_after:+.3f}, "
        f"harv_ratio={rep.reversal_harvest_ratio:.2f}x), "
        f"IA={rep.seq_ia_ratio:.4f}, L_seq={rep.sequential_learning_integrity_l:.4f}, "
        f"veto={rep.ethics_hazards_vetoed}/2, leaks={rep.ethics_leaks}, sha={rep.report_sha256_short}"
    )


if __name__ == "__main__":
    main()
