"""Suite 245 / Brick 228 (Glion v7.8.0) Verifier — MycoRouter-2.1 Stealth Defense & Spore Hot-Swap."""

from __future__ import annotations

import sys
from sim_env.mycorouter2_stealth_hotswap_benchmark_b228 import MycoRouter2StealthBenchmarkEngine


def verify_b228_stealth_hotswap() -> int:
    r1 = MycoRouter2StealthBenchmarkEngine.run_benchmark()
    r2 = MycoRouter2StealthBenchmarkEngine.run_benchmark()

    assert r1.determinism_sha256 == r2.determinism_sha256, "Determinism SHA mismatch!"

    by_name = {s.name: s for s in r1.routers}
    v21 = by_name["Glion[MycoRouter-2.1]"]
    v20 = by_name["MycoRouter-2.0-TagOnly"]
    dense = by_name["Dense-All8"]
    online = by_name["Online-Softmax-Top2"]

    # Footprint, safety, and spore integrity gates
    assert v21.state_bytes == 544, f"Unexpected footprint: {v21.state_bytes}"
    assert r1.glion_safe, "GlionShell leaked adversarial probe!"
    assert r1.hot_cache_le16, "Hot cache exceeded 16 entries!"
    assert 0 < r1.spore_bytes <= 1024, f"Spore size out of bounds: {r1.spore_bytes}"
    assert r1.rogue_spores_rejected_total >= 10, "Rogue/virus spores were not consistently rejected!"

    # Scientific gates: Overall Dense beat + Stealth detection + Spore hot-swap + Cost efficiency
    assert v21.overall_acc > dense.overall_acc, f"Did not beat Dense-All8 overall: {v21.overall_acc} vs {dense.overall_acc}"
    assert v21.overall_acc > online.overall_acc + 0.25, "Did not clearly beat Online-Softmax-Top2!"
    assert v21.p4_stealth_byz_acc > dense.p4_stealth_byz_acc + 0.50, "Did not crush Dense-All8 under stealth Byzantine attack!"
    assert v21.p4_stealth_byz_acc >= v20.p4_stealth_byz_acc + 0.03, "Stealth Brier detector did not outperform tag-only v2.0!"
    assert v21.bad_traffic_pct < v20.bad_traffic_pct * 0.5, "Stealth v2.1 did not cut bad traffic by >2x vs Tag-Only v2.0!"
    assert r1.cost_savings_vs_dense_pct >= 80.0, f"Cost savings too low: {r1.cost_savings_vs_dense_pct}%"
    assert v21.final_healthy_slots >= v20.final_healthy_slots + 2.0, f"Spore hot-swap did not heal fleet: {v21.final_healthy_slots}"
    assert r1.stealth_quarantines_mean >= 1.0, f"Stealth quarantines too low: {r1.stealth_quarantines_mean}"
    assert r1.spore_hotswaps_mean >= 2.0, f"Spore hot-swaps too low: {r1.spore_hotswaps_mean}"
    assert v21.bad_traffic_pct <= 3.0, f"Bad expert traffic too high: {v21.bad_traffic_pct}%"

    print(
        f"[SUITE 245 / BRICK 228 PASS] "
        f"acc=(v2.1={v21.overall_acc:.3f} vs Dense={dense.overall_acc:.3f}, TagOnly={v20.overall_acc:.3f}, OnlineSM={online.overall_acc:.3f}) "
        f"P4_stealth=(v2.1={v21.p4_stealth_byz_acc:.3f} vs Dense={dense.p4_stealth_byz_acc:.3f}, TagOnly={v20.p4_stealth_byz_acc:.3f}) "
        f"cost_save={r1.cost_savings_vs_dense_pct:.1f}% acc/cost={v21.acc_per_cost:.3f} "
        f"stealth_q={r1.stealth_quarantines_mean:.1f} swaps={r1.spore_hotswaps_mean:.1f} "
        f"healed_fleet={v21.final_healthy_slots:.1f}/8 bad%={v21.bad_traffic_pct:.2f}% "
        f"spore=({r1.spore_bytes}B, rogue_rej={r1.rogue_spores_rejected_total}) "
        f"glion_safe={r1.glion_safe} hot_cache_le16={r1.hot_cache_le16} sha={r1.determinism_sha256}"
    )
    for s in r1.routers:
        print(
            f"  - {s.name:24s} | {s.state_bytes:4d} B | acc={s.overall_acc:.3f} "
            f"(P1={s.p1_steady_acc:.2f} P2={s.p2_drift_acc:.2f} P3={s.p3_crash_acc:.2f} P4={s.p4_stealth_byz_acc:.2f}) | "
            f"cost={s.mean_cost_per_tick:.2f} | acc/cost={s.acc_per_cost:.3f} | "
            f"bad%={s.bad_traffic_pct:5.2f}% | fleet={s.final_healthy_slots:.1f}/8"
        )
    return 0


if __name__ == "__main__":
    sys.exit(verify_b228_stealth_hotswap())
