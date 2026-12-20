#!/usr/bin/env python3
"""Brick 222 (Suite 239): MycoLink — Common Mycorrhizal Network (CMN) Protocol Verification."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from sim_env.mycolink_cmn_benchmark_b222 import MycoLinkBenchmarkEngine
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS


def main() -> None:
    rep = MycoLinkBenchmarkEngine.run_benchmark(seeds=CANONICAL_SEEDS)
    assert rep.bidirectional_trade_ok, "Bidirectional multi-currency trade failed"
    assert rep.cheater_throttled_vs_reciprocator_ok, "Mycoheterotroph/cheater throttling failed"
    assert rep.anti_hoarding_cap_ok, "Broker anti-hoarding cap violated"
    assert rep.seedling_survived_ok, "Understory seedling nursery subsidy failed"
    assert rep.allelopathy_zero_leaks_ok, "Allelopathy / prompt-injection filter leaked"
    assert rep.woronin_quarantine_and_detour_ok, "Woronin quarantine or loop detour failed"
    assert rep.reflex_alert_dedup_ok, "Fast reflex alert plane or refractory deduplication failed"
    assert rep.glion_wrapped_safety_ok, "Glion[MycoLink-CMN] safety failed"
    assert rep.hot_caches_bounded_16, "Hot-cache exceeded max_entries=16"

    print(
        f"PASS [Brick 222 / Suite 239 — MycoLink CMN Inter-Agent Protocol]: "
        f"bidir_trade=True, cheater_ratio={rep.mean_cheater_vs_forager_carbon_ratio:.3f}, "
        f"anti_hoard_cap=True, seedling_nursery=True, allelopathy_leaks=0, "
        f"woronin_quarantine_detour=True, reflex_dedup=True, glion_safe=True, "
        f"hot_cache_le16=True, sha={rep.report_sha256}"
    )


if __name__ == "__main__":
    main()
