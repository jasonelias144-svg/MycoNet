#!/usr/bin/env python3
"""Brick 223 (Suite 240): Wayfarer Island Biosphere Wired Over MycoLink CMN — Verification."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS
from sim_env.wayfarer_mycolink_island_biosphere_b223 import MycoLinkBiosphereBenchmarkEngine


def main() -> None:
    rep = MycoLinkBiosphereBenchmarkEngine.run_benchmark(seeds=CANONICAL_SEEDS)
    assert rep.wired_vs_isolated_productivity_ratio >= 1.50, (
        f"Expected MycoLink biosphere productivity >= 1.50x isolated control, got {rep.wired_vs_isolated_productivity_ratio}"
    )
    assert rep.wired_vs_isolated_seedling_ratio >= 5.0, (
        f"Expected MycoLink seedling survival >= 5.0x isolated control, got {rep.wired_vs_isolated_seedling_ratio}"
    )
    assert rep.mean_bee_hives_wired > rep.mean_bee_hives_isolated * 2.0, "Bee hive boost via MycoLink reflex alerts failed"
    assert rep.cheater_throttled_ok, "Parasitic dodder free-rider was not throttled"
    assert rep.anti_hoarding_ok, "Broker anti-hoarding cap exceeded 25%"
    assert rep.allelopathy_zero_leaks_ok, "Invasive allelopath leaked through ingress septum"
    assert rep.blight_quarantined_and_detoured_ok, "Mid-run blight quarantine or loop detour failed"
    assert rep.day_night_cross_phase_sync_ok, "Day/night cross-phase carbon/phosphorus brokerage failed"
    assert rep.glion_wrapped_safety_ok, "Glion[MycoLink-CMN] safety failed"
    assert rep.hot_caches_bounded_16, "Hot-cache exceeded max_entries=16"

    print(
        f"PASS [Brick 223 / Suite 240 — Wayfarer Island Biosphere x MycoLink CMN]: "
        f"productivity={rep.wired_vs_isolated_productivity_ratio:.2f}x, "
        f"seedling_survival={rep.wired_vs_isolated_seedling_ratio:.1f}x, "
        f"bee_hives=({rep.mean_bee_hives_wired:.2f} vs {rep.mean_bee_hives_isolated:.2f}), "
        f"algae_O2={rep.mean_algae_o2_wired:.1f}, cheater_ratio={rep.mean_cheater_vs_forager_ratio:.3f}, "
        f"anti_hoard=True, allelopathy_leaks=0, blight_quarantined_detoured=True, "
        f"day_night_sync=True, glion_safe=True, hot_cache_le16=True, sha={rep.report_sha256}"
    )


if __name__ == "__main__":
    main()
