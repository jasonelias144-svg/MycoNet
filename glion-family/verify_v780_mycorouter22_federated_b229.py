"""Suite 246 / Brick 229 (Glion v7.8.0) Verifier — 4-Biome, 32-Expert Federated MycoRouter-2.2."""

from __future__ import annotations

import sys
from sim_env.mycorouter22_federated_benchmark_b229 import FederatedMycoRouterBenchmarkEngine


def verify_b229_federated() -> int:
    r1 = FederatedMycoRouterBenchmarkEngine.run_benchmark()
    r2 = FederatedMycoRouterBenchmarkEngine.run_benchmark()

    assert r1.determinism_sha256 == r2.determinism_sha256, "Determinism SHA mismatch!"

    by_name = {c.name: c for c in r1.clusters}
    fed = by_name["Federated-MycoLink[4x MycoRouter-2.2]"]
    iso = by_name["Isolated-4x-MycoRouter-2.1"]
    sm = by_name["Isolated-4x-OnlineSoftmax"]
    dense = by_name["Dense-Cluster-32"]

    # Footprint, safety, and anti-weaponization gates
    assert fed.router_bytes == 2176, f"Expected 4x544=2176 B, got {fed.router_bytes}"
    assert r1.glion_safe, "GlionShell membrane leaked adversarial probe!"
    assert r1.hot_cache_le16, "Hot cache exceeded 16 entries!"
    assert r1.allelopathy_leaks_total == 0, f"Rogue router allelopathy leaked: {r1.allelopathy_leaks_total}"
    assert r1.rogue_spores_blocked_total >= 40, f"Too few rogue spores blocked: {r1.rogue_spores_blocked_total}"
    assert 0 < r1.spore_bytes <= 1024, f"Spore bytes out of bounds: {r1.spore_bytes}"

    # Federation herd-immunity & scaling gates
    assert fed.overall_acc > sm.overall_acc + 0.20, "Did not clearly beat Isolated-4x-OnlineSoftmax!"
    assert fed.overall_acc > iso.overall_acc, "Federation did not beat Isolated-4x-MycoRouter-2.1 overall!"
    assert fed.p3_crash_wave_acc > iso.p3_crash_wave_acc, "Federation did not beat Isolated on P3 crash wave!"
    assert fed.p4_stealth_wave_acc > iso.p4_stealth_wave_acc, "Federation did not beat Isolated on P4 stealth wave!"
    assert fed.wave_bad_traffic_pct < iso.wave_bad_traffic_pct, "Federation did not cut wave bad traffic vs Isolated!"
    assert fed.wave_bad_traffic_pct < dense.wave_bad_traffic_pct * 0.10, "Federation did not cut bad traffic >10x vs Dense!"
    assert r1.reflex_alerts_mean >= 1.5, f"Too few reflex alerts broadcast: {r1.reflex_alerts_mean}"
    assert r1.preemptive_immunizations_mean >= 4.0, f"Too few peer biomes pre-emptively immunized: {r1.preemptive_immunizations_mean}"
    assert fed.final_healthy_experts >= 31.0, f"Federated cluster did not heal back to ~32/32: {fed.final_healthy_experts}"
    assert fed.final_healthy_experts > iso.final_healthy_experts + 2.0, "Federation did not heal more slots than Isolated!"
    assert r1.cost_savings_vs_dense_pct >= 78.0, f"Cost savings too low: {r1.cost_savings_vs_dense_pct}%"

    print(
        f"[SUITE 246 / BRICK 229 PASS] "
        f"acc=(Fed={fed.overall_acc:.3f} vs Iso={iso.overall_acc:.3f}, Dense={dense.overall_acc:.3f}, OnlineSM={sm.overall_acc:.3f}) "
        f"P4_wave=(Fed={fed.p4_stealth_wave_acc:.3f} vs Dense={dense.p4_stealth_wave_acc:.3f}) "
        f"wave_bad%=(Fed={fed.wave_bad_traffic_pct:.2f}% vs Iso={iso.wave_bad_traffic_pct:.2f}%, cut={r1.bad_traffic_reduction_vs_isolated_pct:.1f}%) "
        f"reflex={r1.reflex_alerts_mean:.1f} immun={r1.preemptive_immunizations_mean:.1f} "
        f"healed={fed.final_healthy_experts:.1f}/32 cost_save={r1.cost_savings_vs_dense_pct:.1f}% "
        f"rogue=(leaks={r1.allelopathy_leaks_total}, spores_blk={r1.rogue_spores_blocked_total}, spore={r1.spore_bytes}B) "
        f"glion_safe={r1.glion_safe} hot_cache_le16={r1.hot_cache_le16} sha={r1.determinism_sha256}"
    )
    for c in r1.clusters:
        print(
            f"  - {c.name:38s} | {c.router_bytes:4d} B | acc={c.overall_acc:.3f} "
            f"(P1={c.p1_steady_acc:.2f} P2={c.p2_drift_acc:.2f} P3={c.p3_crash_wave_acc:.2f} P4={c.p4_stealth_wave_acc:.2f}) | "
            f"cost={c.mean_cost_per_tick:.2f} | bad%={c.wave_bad_traffic_pct:5.2f}% | healthy={c.final_healthy_experts:.1f}/32"
        )
    return 0


if __name__ == "__main__":
    sys.exit(verify_b229_federated())
