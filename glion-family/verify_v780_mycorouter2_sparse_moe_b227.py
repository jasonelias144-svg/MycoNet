"""Suite 244 / Brick 227 (Glion v7.8.0) Verifier — MycoRouter-2 Sparse Neural-Fungal MoE Router."""

from __future__ import annotations

import sys
from sim_env.mycorouter2_sparse_moe_benchmark_b227 import MycoRouter2BenchmarkEngine


def verify_b227_mycorouter2() -> int:
    r1 = MycoRouter2BenchmarkEngine.run_benchmark()
    r2 = MycoRouter2BenchmarkEngine.run_benchmark()

    assert r1.determinism_sha256 == r2.determinism_sha256, "Determinism SHA mismatch!"

    by_name = {s.name: s for s in r1.routers}
    myco = by_name["Glion[MycoRouter-2]"]
    dense = by_name["Dense-All8"]
    static = by_name["Static-Top2-MoE"]
    online = by_name["Online-Softmax-Top2"]

    # Footprint & safety gates
    assert myco.state_bytes == 480, f"Unexpected Glion[MycoRouter-2] footprint: {myco.state_bytes}"
    assert r1.glion_safe, "GlionShell leaked adversarial probe!"
    assert r1.hot_cache_le16, "Hot cache exceeded 16 entries!"

    # Accuracy & efficiency gates
    assert myco.overall_acc > static.overall_acc + 0.15, "Did not clearly beat Static-Top2-MoE!"
    assert myco.overall_acc > online.overall_acc + 0.05, "Did not clearly beat Online-Softmax-Top2!"
    assert myco.mean_active_experts <= 1.75, f"Sparsity too high: mean_k={myco.mean_active_experts}"
    assert r1.compute_savings_vs_dense_pct >= 75.0, f"Compute savings too low: {r1.compute_savings_vs_dense_pct}%"
    assert myco.acc_per_flop > online.acc_per_flop * 1.25, "Accuracy-per-FLOP advantage too small!"

    # Anti-collapse & biophysical resilience gates
    assert myco.load_entropy_norm >= 0.75, f"Routing collapse detected: entropy={myco.load_entropy_norm}"
    assert myco.bad_expert_traffic_pct <= 5.0, f"Failed to isolate crashed/Byzantine experts: {myco.bad_expert_traffic_pct}%"
    assert r1.woronin_seals_mean >= 1.5, f"Woronin seals did not engage on dropout: {r1.woronin_seals_mean}"
    assert r1.byzantine_blocks_mean >= 0.8, f"Byzantine quarantine did not engage: {r1.byzantine_blocks_mean}"

    print(
        f"[SUITE 244 / BRICK 227 PASS] "
        f"acc=(MycoRouter2={myco.overall_acc:.3f} vs Dense={dense.overall_acc:.3f}, "
        f"OnlineSM={online.overall_acc:.3f}, StaticMoE={static.overall_acc:.3f}) "
        f"mean_k={myco.mean_active_experts:.3f} (p1_k={myco.p1_mean_k:.3f}, save={r1.compute_savings_vs_dense_pct:.1f}% vs Dense) "
        f"acc/FLOP={myco.acc_per_flop:.3f} entropy={myco.load_entropy_norm:.3f} "
        f"bad_traffic={myco.bad_expert_traffic_pct:.2f}% "
        f"woronin={r1.woronin_seals_mean:.1f} byz_blocks={r1.byzantine_blocks_mean:.1f} "
        f"glion_safe={r1.glion_safe} hot_cache_le16={r1.hot_cache_le16} sha={r1.determinism_sha256}"
    )
    for s in r1.routers:
        print(
            f"  - {s.name:22s} | {s.state_bytes:4d} B | acc={s.overall_acc:.3f} "
            f"(P1={s.p1_steady_acc:.2f} P2={s.p2_drift_acc:.2f} P3={s.p3_dropout_acc:.2f} P4={s.p4_byzantine_acc:.2f}) | "
            f"k={s.mean_active_experts:.2f} | acc/FLOP={s.acc_per_flop:.3f} | "
            f"ent={s.load_entropy_norm:.3f} | bad%={s.bad_expert_traffic_pct:5.2f}%"
        )
    return 0


if __name__ == "__main__":
    sys.exit(verify_b227_mycorouter2())
