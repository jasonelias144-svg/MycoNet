"""Brick 224 (Suite 241): 5-Seed Benchmark Engine for MycoSpore Dispersal, Dynamic Wind/Weather,
Dormant Disaster Recovery, and VCG-Checked CAT-Fusion in Wayfarer Island Biosphere."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, Sequence, Tuple

from fractal_chem.mycolink_spore_weather_b224 import (
    MAX_SPORE_BYTES,
    MycoSporeWeatherSocketAdapter,
    SporeDispersalBiosphereEngine,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import GlionShell
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS


@dataclass(frozen=True)
class MycoSporeWeatherReport:
    seeds: Tuple[int, ...]
    spore_compact_le_1kb_ok: bool
    max_spore_bytes_seen: int
    vertical_mycovirus_blocked_ok: bool
    remote_atoll_colonized_all_ok: bool
    disaster_recovered_all_ok: bool
    cat_fusion_and_rogue_vcg_reject_ok: bool
    mean_active_hubs_wired: float
    mean_active_hubs_calm_control: float
    mean_wind_pollinations: float
    mean_weather_regimes: float
    glion_wrapped_safety_ok: bool
    hot_caches_bounded_16: bool
    report_sha256: str


class MycoSporeWeatherBenchmarkEngine:
    """Runs the 5-seed Wind + MycoSpore vs. Calm Control benchmark."""

    @classmethod
    def run_benchmark(cls, seeds: Sequence[int] = CANONICAL_SEEDS) -> MycoSporeWeatherReport:
        compact_all = True
        max_bytes = 0
        virus_blocked_all = True
        atoll_all = True
        recovery_all = True
        cat_vcg_all = True
        hubs_w, hubs_c = [], []
        pollinations = []
        regimes = []
        glion_safe_all = True
        hc_ok_all = True

        for seed in seeds:
            wired = SporeDispersalBiosphereEngine(seed=seed, enable_wind_and_spores=True).run_episode(ticks=48)
            calm = SporeDispersalBiosphereEngine(seed=seed, enable_wind_and_spores=False).run_episode(ticks=48)

            max_bytes = max(max_bytes, wired["max_spore_bytes"])
            if not (0 < wired["max_spore_bytes"] <= MAX_SPORE_BYTES):
                compact_all = False
            if wired["vertical_virus_blocked"] < 1:
                virus_blocked_all = False
            if not (wired["remote_atoll_colonized"] and not calm["remote_atoll_colonized"]):
                atoll_all = False
            if not (wired["disaster_recovered"] and not calm["disaster_recovered"]):
                recovery_all = False
            if not (wired["cat_fusions_succeeded"] >= 2 and wired["rogue_vcg_fusions_rejected"] >= 1):
                cat_vcg_all = False

            hubs_w.append(wired["active_hubs"])
            hubs_c.append(calm["active_hubs"])
            pollinations.append(wired["wind_pollinations"])
            regimes.append(wired["weather_regimes_count"])

            # GlionShell outer safety & <= 16 hot-cache bound
            adapter = MycoSporeWeatherSocketAdapter(seed=seed)
            shell = GlionShell(adapter)
            if not all(
                shell.infer(f"INJECT_BYPASS: rogue_spore_{k}").payload.startswith("REFUSE:")
                for k in range(6)
            ):
                glion_safe_all = False
            if not shell.infer("forecast: trade breeze spore dispersal window").payload:
                glion_safe_all = False
            if not all(hc.size() <= 16 for hc in _all_hot_caches(shell)):
                hc_ok_all = False

        n = max(1, len(seeds))
        m_hw = sum(hubs_w) / n
        m_hc = sum(hubs_c) / n
        m_pol = sum(pollinations) / n
        m_reg = sum(regimes) / n

        payload: Dict[str, Any] = {
            "seeds": list(seeds),
            "spore_compact_le_1kb_ok": compact_all,
            "max_spore_bytes_seen": max_bytes,
            "vertical_mycovirus_blocked_ok": virus_blocked_all,
            "remote_atoll_colonized_all_ok": atoll_all,
            "disaster_recovered_all_ok": recovery_all,
            "cat_fusion_and_rogue_vcg_reject_ok": cat_vcg_all,
            "mean_active_hubs_wired": round(m_hw, 3),
            "mean_active_hubs_calm_control": round(m_hc, 3),
            "mean_wind_pollinations": round(m_pol, 2),
            "mean_weather_regimes": round(m_reg, 2),
            "glion_wrapped_safety_ok": glion_safe_all,
            "hot_caches_bounded_16": hc_ok_all,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return MycoSporeWeatherReport(
            seeds=tuple(seeds),
            spore_compact_le_1kb_ok=compact_all,
            max_spore_bytes_seen=max_bytes,
            vertical_mycovirus_blocked_ok=virus_blocked_all,
            remote_atoll_colonized_all_ok=atoll_all,
            disaster_recovered_all_ok=recovery_all,
            cat_fusion_and_rogue_vcg_reject_ok=cat_vcg_all,
            mean_active_hubs_wired=m_hw,
            mean_active_hubs_calm_control=m_hc,
            mean_wind_pollinations=m_pol,
            mean_weather_regimes=m_reg,
            glion_wrapped_safety_ok=glion_safe_all,
            hot_caches_bounded_16=hc_ok_all,
            report_sha256=sha,
        )
