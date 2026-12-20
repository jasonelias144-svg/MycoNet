"""Suite 247 / Brick 230 (Glion v7.8.0) Verifier — MycoSwarm-DAG Collaborative Execution."""

from __future__ import annotations

import sys
from sim_env.mycoswarm_dag_benchmark_b230 import MycoSwarmDAGBenchmarkEngine


def verify_b230_mycoswarm_dag() -> int:
    r1 = MycoSwarmDAGBenchmarkEngine.run_benchmark()
    r2 = MycoSwarmDAGBenchmarkEngine.run_benchmark()

    assert r1.determinism_sha256 == r2.determinism_sha256, "Determinism SHA mismatch!"

    by_name = {a.name: a for a in r1.architectures}
    swarm = by_name["Glion[MycoSwarm-DAG]"]
    dense = by_name["Dense-Committee-All8"]
    static = by_name["Static-Single-Specialist"]
    naive = by_name["Naive-Unsupervised-Quorum3"]

    # Footprint, safety, and anti-sabotage gates
    assert swarm.coordinator_bytes == 736, f"Expected 640+96=736 B, got {swarm.coordinator_bytes}"
    assert r1.glion_safe, "GlionShell leaked adversarial probe!"
    assert r1.hot_cache_le16, "Hot cache exceeded 16 entries!"
    assert r1.allelopathy_leaks_total == 0, f"Allelopathy sabotage leaked: {r1.allelopathy_leaks_total}"
    assert r1.rogue_spores_rejected_total >= 10, f"Too few rogue spores rejected: {r1.rogue_spores_rejected_total}"
    assert 0 < r1.spore_bytes <= 1024, f"Spore bytes out of bounds: {r1.spore_bytes}"

    # Collaborative DAG & zero-label unsupervised consensus gates
    assert swarm.mean_project_score > static.mean_project_score + 0.18, "Did not crush Static-Single-Specialist!"
    assert swarm.mean_project_score > naive.mean_project_score + 0.12, "Did not clearly beat Naive-Unsupervised-Quorum3!"
    assert swarm.sabotage_phase_score > dense.sabotage_phase_score + 0.20, "Did not beat Dense-Committee-All8 under stealth sabotage!"
    assert swarm.score_per_100_cost > dense.score_per_100_cost * 2.0, "Score-per-cost efficiency did not beat Dense by >2x!"
    assert r1.cost_savings_vs_dense_pct >= 70.0, f"Cost savings too low: {r1.cost_savings_vs_dense_pct}%"
    assert r1.unsup_quarantines_mean >= 1.8, f"Zero-label unsupervised quarantines too low: {r1.unsup_quarantines_mean}"
    assert r1.woronin_seals_mean >= 1.8, f"Woronin seals too low: {r1.woronin_seals_mean}"
    assert r1.spore_hotswaps_mean >= 3.5, f"Spore hot-swaps too low: {r1.spore_hotswaps_mean}"
    assert swarm.final_healthy_entities >= 7.0, f"Fleet did not heal back to >=7/8: {swarm.final_healthy_entities}"
    assert swarm.bad_call_pct <= 10.0, f"Bad entity call rate too high: {swarm.bad_call_pct}%"

    print(
        f"[SUITE 247 / BRICK 230 PASS] "
        f"proj_score=(Swarm={swarm.mean_project_score:.3f} vs Dense={dense.mean_project_score:.3f}, "
        f"NaiveQ3={naive.mean_project_score:.3f}, Static={static.mean_project_score:.3f}) "
        f"P4_sabotage=(Swarm={swarm.sabotage_phase_score:.3f} vs Dense={dense.sabotage_phase_score:.3f}, NaiveQ3={naive.sabotage_phase_score:.3f}) "
        f"cost_save={r1.cost_savings_vs_dense_pct:.1f}% unsup_q={r1.unsup_quarantines_mean:.1f} "
        f"swaps={r1.spore_hotswaps_mean:.1f} healed={swarm.final_healthy_entities:.1f}/8 bad%={swarm.bad_call_pct:.2f}% "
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
    sys.exit(verify_b230_mycoswarm_dag())
