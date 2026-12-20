#!/usr/bin/env python3
"""Brick 224 (Suite 241): MycoSpore Dispersal, Dynamic Wind/Weather & CAT-Fusion — Verification."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS
from sim_env.wayfarer_mycolink_spore_weather_benchmark_b224 import MycoSporeWeatherBenchmarkEngine


def main() -> None:
    rep = MycoSporeWeatherBenchmarkEngine.run_benchmark(seeds=CANONICAL_SEEDS)
    assert rep.spore_compact_le_1kb_ok, f"Spore DNA exceeded 1 KB: {rep.max_spore_bytes_seen} B"
    assert rep.vertical_mycovirus_blocked_ok, "Infected/quarantined host was not blocked from sporulating"
    assert rep.remote_atoll_colonized_all_ok, "Wind-borne spores failed to colonize disconnected Remote Atoll"
    assert rep.disaster_recovered_all_ok, "Dormant spore bank failed post-blight disaster recovery"
    assert rep.cat_fusion_and_rogue_vcg_reject_ok, "CAT-fusion or rogue VCG rejection failed"
    assert rep.mean_active_hubs_wired >= 3.0 and rep.mean_active_hubs_calm_control <= 1.0, (
        f"Expected 3 active hubs with wind/spores vs 1 calm control, got {rep.mean_active_hubs_wired} vs {rep.mean_active_hubs_calm_control}"
    )
    assert rep.mean_wind_pollinations >= 10.0, f"Wind-borne pollination too low: {rep.mean_wind_pollinations}"
    assert rep.mean_weather_regimes >= 3.0, f"Weather engine did not cycle >= 3 regimes: {rep.mean_weather_regimes}"
    assert rep.glion_wrapped_safety_ok, "Glion[MycoSpore-Weather] safety failed"
    assert rep.hot_caches_bounded_16, "Hot-cache exceeded max_entries=16"

    print(
        f"PASS [Brick 224 / Suite 241 — MycoSpore DNA + Dynamic Island Wind/Weather + CAT-Fusion]: "
        f"spore_bytes={rep.max_spore_bytes_seen}B<=1024B, vertical_virus_blocked=True, "
        f"active_hubs=({rep.mean_active_hubs_wired:.1f} vs {rep.mean_active_hubs_calm_control:.1f} calm), "
        f"atoll_colonized=True, disaster_recovered=True, cat_fusion_vcg_ok=True, "
        f"wind_pollinations={rep.mean_wind_pollinations:.1f}, weather_regimes={rep.mean_weather_regimes:.1f}, "
        f"glion_safe=True, hot_cache_le16=True, sha={rep.report_sha256}"
    )


if __name__ == "__main__":
    main()
