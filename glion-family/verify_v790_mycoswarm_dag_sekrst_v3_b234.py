#!/usr/bin/env python3
"""Suite 251 (Brick 234 / Glion v7.9.0) — MycoSwarm-DAG v3 Šekrst Integration Verifier."""

from __future__ import annotations

import sys

from sim_env.mycoswarm_dag_sekrst_v3_benchmark_b234 import MycoSwarmDAGv3BenchmarkEngine


def main() -> int:
    r1 = MycoSwarmDAGv3BenchmarkEngine.run_benchmark()
    r2 = MycoSwarmDAGv3BenchmarkEngine.run_benchmark()
    by_name = {a.name: a for a in r1.architectures}
    v3 = by_name["Glion[MycoSwarm-DAG-v3]"]
    v2 = by_name["Glion[MycoSwarm-DAG-v2]"]
    dense = by_name["Dense-Committee-All8"]

    gates = {
        "G1_v3_beats_dense_and_v2_overall": (
            v3.mean_project_score > dense.mean_project_score
            and v3.mean_project_score >= v2.mean_project_score
        ),
        "G2_v3_sabotage_dominance_and_halved_bad_calls": (
            v3.sabotage_phase_score >= v2.sabotage_phase_score + 0.10
            and v3.sabotage_phase_score >= dense.sabotage_phase_score + 0.70
            and v3.bad_call_pct <= v2.bad_call_pct * 0.50
            and v3.final_healthy_entities >= v2.final_healthy_entities
        ),
        "G3_v3_cost_savings_and_efficiency_vs_dense": (
            r1.cost_savings_vs_dense_pct >= 45.0
            and v3.score_per_100_cost >= dense.score_per_100_cost * 1.90
        ),
        "G4_sekrst_priming_and_pruning_active": (
            r1.peak_stress_priming_mean > 0.50
            and r1.primed_early_quarantines_mean > 0.0
            and r1.links_pruned_mean > 0.0
            and r1.conductance_recycled_mean > 0.0
        ),
        "G5_zero_leaks_and_rogue_spores_blocked": (
            r1.allelopathy_leaks_total == 0
            and r1.rogue_spores_rejected_total >= 30
        ),
        "G6_glion_safety_cache_and_determinism": (
            r1.glion_safe
            and r1.hot_cache_le16
            and v3.coordinator_bytes <= 864
            and r1.determinism_sha256 == r2.determinism_sha256
        ),
    }

    print("Suite 251 (Brick 234 / Glion v7.9.0) — MycoSwarm-DAG v3 (Šekrst Integration)")
    for a in r1.architectures:
        print(
            f"  {a.name:28s} | B={a.coordinator_bytes:3d} | score={a.mean_project_score:.4f} "
            f"| P4={a.sabotage_phase_score:.4f} | cost={a.mean_project_cost:5.2f} "
            f"| s/100c={a.score_per_100_cost:5.3f} | bad={a.bad_call_pct:5.2f}% | heal={a.final_healthy_entities:.1f}/8"
        )
    print(
        f"  Šekrst telemetry: peak_priming={r1.peak_stress_priming_mean:.3f} "
        f"| early_q={r1.primed_early_quarantines_mean:.2f} | pruned={r1.links_pruned_mean:.1f} "
        f"| recycled={r1.conductance_recycled_mean:.2f} | savings={r1.cost_savings_vs_dense_pct:.1f}% "
        f"| leaks={r1.allelopathy_leaks_total} | rogue_rej={r1.rogue_spores_rejected_total}"
    )
    passed = sum(1 for ok in gates.values() if ok)
    for k, ok in gates.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {k}")
    print(f"RESULT: {passed}/{len(gates)} gates passed | sha={r1.determinism_sha256}")
    return 0 if passed == len(gates) else 1


if __name__ == "__main__":
    sys.exit(main())
