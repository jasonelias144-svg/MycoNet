"""Suite 248 / Brick 231 (Glion v7.8.0) Verifier — MycoSwarm-DAG v2 Septal Checkpointing."""

from __future__ import annotations

import sys
from sim_env.mycoswarm_dag_checkpoint_benchmark_b231 import MycoSwarmDAGv2BenchmarkEngine


def verify_b231_dag_checkpoint() -> int:
    r1 = MycoSwarmDAGv2BenchmarkEngine.run_benchmark()
    r2 = MycoSwarmDAGv2BenchmarkEngine.run_benchmark()

    assert r1.determinism_sha256 == r2.determinism_sha256, "Determinism SHA mismatch!"

    by_name = {a.name: a for a in r1.architectures}
    v2 = by_name["Glion[MycoSwarm-DAG-v2]"]
    v1 = by_name["Glion[MycoSwarm-DAG] (v1)"]
    dense = by_name["Dense-Committee-All8"]
    naive = by_name["Naive-Unsupervised-Quorum3"]

    # Footprint, safety, and spore integrity gates
    assert v2.coordinator_bytes == 768, f"Expected 672+96=768 B, got {v2.coordinator_bytes}"
    assert r1.glion_safe, "GlionShell leaked adversarial probe!"
    assert r1.hot_cache_le16, "Hot cache exceeded 16 entries!"
    assert r1.allelopathy_leaks_total == 0, f"Allelopathy leaked: {r1.allelopathy_leaks_total}"
    assert r1.rogue_spores_rejected_total >= 15, f"Too few rogue spores rejected: {r1.rogue_spores_rejected_total}"
    assert 0 < r1.spore_bytes <= 1024, f"Spore bytes out of bounds: {r1.spore_bytes}"

    # Septal checkpointing & split-vote escalation gates
    assert v2.mean_project_score > dense.mean_project_score, "DAG-v2 did not beat Dense-Committee-All8 overall!"
    assert v2.mean_project_score > v1.mean_project_score + 0.25, "DAG-v2 did not dramatically beat DAG-v1!"
    assert v2.mean_project_score > naive.mean_project_score + 0.30, "DAG-v2 did not crush Naive-Unsupervised-Quorum3!"
    assert v2.sabotage_phase_score > dense.sabotage_phase_score + 0.40, "DAG-v2 did not crush Dense under P4 sabotage!"
    assert v2.score_per_100_cost > dense.score_per_100_cost * 2.0, "Score-per-cost efficiency did not beat Dense by >2x!"
    assert r1.cost_savings_vs_dense_pct >= 50.0, f"Cost savings too low: {r1.cost_savings_vs_dense_pct}%"
    assert r1.reexecutions_mean >= 10.0, f"Septal checkpoint re-executions did not engage: {r1.reexecutions_mean}"
    assert r1.unsup_quarantines_mean >= 1.8, f"Zero-label quarantines too low: {r1.unsup_quarantines_mean}"
    assert v2.final_healthy_entities >= 7.0, f"Fleet did not heal back to >=7/8: {v2.final_healthy_entities}"

    print(
        f"[SUITE 248 / BRICK 231 PASS] "
        f"proj_score=(v2={v2.mean_project_score:.3f} vs Dense={dense.mean_project_score:.3f}, "
        f"v1={v1.mean_project_score:.3f}, NaiveQ3={naive.mean_project_score:.3f}) "
        f"P4_sab=(v2={v2.sabotage_phase_score:.3f} vs Dense={dense.sabotage_phase_score:.3f}, v1={v1.sabotage_phase_score:.3f}) "
        f"cost_save={r1.cost_savings_vs_dense_pct:.1f}% score/100c=(v2={v2.score_per_100_cost:.2f} vs Dense={dense.score_per_100_cost:.2f}) "
        f"reexec={r1.reexecutions_mean:.1f} splits={r1.splits_resolved_mean:.1f} "
        f"unsup_q={r1.unsup_quarantines_mean:.1f} swaps={r1.spore_hotswaps_mean:.1f} healed={v2.final_healthy_entities:.1f}/8 "
        f"rogue=(leaks={r1.allelopathy_leaks_total}, spores_rej={r1.rogue_spores_rejected_total}, spore={r1.spore_bytes}B) "
        f"glion_safe={r1.glion_safe} hot_cache_le16={r1.hot_cache_le16} sha={r1.determinism_sha256}"
    )
    for a in r1.architectures:
        print(
            f"  - {a.name:28s} | {a.coordinator_bytes:4d} B | score={a.mean_project_score:.3f} "
            f"(full={a.full_success_rate:.2f}, P4_sab={a.sabotage_phase_score:.2f}) | "
            f"cost={a.mean_project_cost:6.2f} | bad%={a.bad_call_pct:5.2f}% | fleet={a.final_healthy_entities:.1f}/8"
        )
    return 0


if __name__ == "__main__":
    sys.exit(verify_b231_dag_checkpoint())
