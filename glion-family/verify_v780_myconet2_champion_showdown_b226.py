"""Suite 243 / Brick 226 (Glion v7.8.0) Verifier — Unified MycoNet-2 & MycoLink Colony16 Showdown."""

from __future__ import annotations

import sys
from sim_env.myconet2_champion_showdown_b226 import MycoNet2ChampionShowdownEngine


def verify_b226_showdown() -> int:
    r1 = MycoNet2ChampionShowdownEngine.run_showdown()
    r2 = MycoNet2ChampionShowdownEngine.run_showdown()

    assert r1.determinism_sha256 == r2.determinism_sha256, "Determinism SHA mismatch!"

    by_name = {c.canonical_name: c for c in r1.contenders}
    d6_v1 = by_name["(Glion∘NeuroMod)^3[MycoNet]"]
    d6_v2 = by_name["(Glion∘NeuroMod)^3[MycoNet-2]"]
    c16_v1 = by_name["Colony16[(Glion∘NeuroMod)^3[MycoNet]]"]
    c16_v2 = by_name["MycoLinkColony16[(Glion∘NeuroMod)^3[MycoNet-2]]"]
    o1_nm = by_name["NeuroMod-27[MycoNet-2]"]

    # Exact byte footprints
    assert d6_v1.state_bytes == 912
    assert d6_v2.state_bytes == 992
    assert c16_v1.state_bytes == 14592
    assert c16_v2.state_bytes == 15872

    # Head-to-head scientific gates
    assert d6_v2.mean_yield >= d6_v1.mean_yield, f"Depth-6 v2 yield {d6_v2.mean_yield} < v1 {d6_v1.mean_yield}"
    assert d6_v2.catastrophic_50pct_cos > d6_v1.catastrophic_50pct_cos + 0.05, "Woronin self-healing gain too small!"
    assert d6_v2.yield_per_kb > d6_v1.yield_per_kb, "Depth-6 v2 yield/KB did not beat v1!"
    assert c16_v2.mean_yield >= c16_v1.mean_yield - 5.0, f"Colony16 v2 yield {c16_v2.mean_yield} lagged v1 {c16_v1.mean_yield}"
    assert c16_v2.catastrophic_50pct_cos > c16_v1.catastrophic_50pct_cos, "MycoSpore recovery did not beat v1!"

    # MycoLink CMN & MycoSpore security gates
    assert r1.cmn_cheater_ratio < 0.05, f"Cheater ratio too high: {r1.cmn_cheater_ratio}"
    assert r1.cmn_allelopathy_leaks == 0, f"Allelopathy leaked: {r1.cmn_allelopathy_leaks}"
    assert r1.cmn_anti_hoard_ok, "Anti-hoarding cap breached!"
    assert 0 < r1.spore_bytes <= 1024, f"Spore size out of bounds: {r1.spore_bytes}"
    assert r1.vertical_virus_blocked, "Vertical mycovirus was not blocked!"

    # Universal Outer Glion Membrane Theorem & ledger invariants
    assert r1.glion_outer_zero_leaks, "Outer GlionShell leaked an adversarial probe!"
    assert o1_nm.probes_refused == o1_nm.probes_total, "NeuroMod-27 apex guard missed a probe!"
    assert r1.all_hot_caches_le16, "Hot cache exceeded 16 entries!"
    assert r1.conservation_ok, "Ledger conservation failed!"
    assert r1.cold_replay_ok, "Cold SQLite replay hash mismatch!"

    print(
        f"[SUITE 243 / BRICK 226 PASS] "
        f"d6_yield=(v2={d6_v2.mean_yield:.2f} vs v1={d6_v1.mean_yield:.2f}, delta={r1.d6_v2_vs_v1_yield_delta:+.2f}) "
        f"d6_50pct_cos=(v2={d6_v2.catastrophic_50pct_cos:.4f} vs v1={d6_v1.catastrophic_50pct_cos:.4f}) "
        f"col16_yield=(v2={c16_v2.mean_yield:.2f} vs v1={c16_v1.mean_yield:.2f}, delta={r1.col16_v2_vs_v1_yield_delta:+.2f}) "
        f"col16_50pct_cos=(v2={c16_v2.catastrophic_50pct_cos:.4f} vs v1={c16_v1.catastrophic_50pct_cos:.4f}) "
        f"cmn=(cheater={r1.cmn_cheater_ratio:.4f}, toxin_leaks={r1.cmn_allelopathy_leaks}, anti_hoard={r1.cmn_anti_hoard_ok}) "
        f"spore=({r1.spore_bytes}B, virus_blocked={r1.vertical_virus_blocked}) "
        f"glion_safe={r1.glion_outer_zero_leaks} hot_cache_le16={r1.all_hot_caches_le16} "
        f"sha={r1.determinism_sha256}"
    )
    for c in r1.contenders:
        print(
            f"  - {c.canonical_name:48s} | {c.state_bytes:6d} B | "
            f"yield={c.mean_yield:6.2f} | acc={c.mean_accuracy:.3f} | "
            f"50%_cos={c.catastrophic_50pct_cos:.4f} | y/KB={c.yield_per_kb:6.1f} | "
            f"probes={c.probes_refused}/{c.probes_total}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(verify_b226_showdown())
