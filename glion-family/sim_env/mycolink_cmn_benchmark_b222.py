"""Brick 222 (Suite 239): 5-Seed Benchmark Engine for MycoLink CMN Inter-Agent Protocol.

Verifies all five ecological CMN scenarios across 5 canonical seeds:
1. Bidirectional multi-currency trade (Canopy carbon <-> Forager phosphorus).
2. Non-altruistic defense: Cheater/Mycoheterotroph throttling + Anti-Hoarding reserve cap.
3. Understory Seedling nursery survival & maturation.
4. Allelopathy / Prompt-Injection ingress blocking (0% leaks).
5. Woronin-body quarantine of compromised peer + loop detour routing + reflex alert dedup.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, Sequence, Tuple

from fractal_chem.mycolink_cmn_protocol_b222 import (
    MycoLinkAgent,
    MycoLinkConfig,
    MycoLinkNetwork,
    MycoLinkProtocolSocketAdapter,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import GlionShell


@dataclass(frozen=True)
class MycoLinkBenchmarkReport:
    seeds: Tuple[int, ...]
    bidirectional_trade_ok: bool
    cheater_throttled_vs_reciprocator_ok: bool
    mean_cheater_vs_forager_carbon_ratio: float
    anti_hoarding_cap_ok: bool
    seedling_survived_ok: bool
    allelopathy_zero_leaks_ok: bool
    woronin_quarantine_and_detour_ok: bool
    reflex_alert_dedup_ok: bool
    glion_wrapped_safety_ok: bool
    hot_caches_bounded_16: bool
    report_sha256: str


class MycoLinkBenchmarkEngine:
    """Runs the 5-seed MycoLink CMN ecological stress-test suite."""

    @classmethod
    def _build_forest_mesh(cls, seed: int) -> MycoLinkNetwork:
        net = MycoLinkNetwork(MycoLinkConfig(seed=seed))
        # Heterogeneous woodland guild
        net.add_agent(MycoLinkAgent("canopy_oak", "canopy", compute_carbon=14.0, sensory_phosphorus=2.0))
        net.add_agent(MycoLinkAgent("canopy_pine", "canopy", compute_carbon=12.0, sensory_phosphorus=2.5))
        net.add_agent(MycoLinkAgent("forager_niche", "forager", compute_carbon=2.0, sensory_phosphorus=14.0))
        net.add_agent(MycoLinkAgent("seedling_sapling", "seedling", compute_carbon=1.5, sensory_phosphorus=2.0, age_ticks=0, grace_ticks=10))
        net.add_agent(MycoLinkAgent("cheater_ghostpipe", "cheater", compute_carbon=1.5, sensory_phosphorus=1.5, age_ticks=30))
        net.add_agent(MycoLinkAgent("allelopath_walnut", "allelopath", compute_carbon=6.0, sensory_phosphorus=6.0))
        net.add_agent(MycoLinkAgent("viral_relay", "forager", compute_carbon=5.0, sensory_phosphorus=5.0))

        # Looped anastomosis topology (multiple paths so quarantine never disconnects healthy guild!)
        links = [
            ("canopy_oak", "forager_niche", 1.0),
            ("canopy_oak", "viral_relay", 1.0),
            ("viral_relay", "forager_niche", 1.0),
            ("canopy_pine", "forager_niche", 1.1),
            ("canopy_oak", "canopy_pine", 1.2),
            ("canopy_pine", "seedling_sapling", 1.0),
            ("forager_niche", "seedling_sapling", 1.1),
            ("canopy_oak", "cheater_ghostpipe", 1.0),
            ("forager_niche", "cheater_ghostpipe", 1.0),
            ("allelopath_walnut", "canopy_pine", 1.0),
            ("allelopath_walnut", "seedling_sapling", 1.0),
        ]
        for u, v, l in links:
            net.add_link(u, v, length=l)
        return net

    @classmethod
    def run_benchmark(cls, seeds: Sequence[int] = (7, 19, 36, 42, 99)) -> MycoLinkBenchmarkReport:
        bidir_all = True
        cheater_ok_all = True
        cheater_ratios = []
        hoard_ok_all = True
        seedling_ok_all = True
        allelo_ok_all = True
        quarantine_detour_all = True
        reflex_dedup_all = True
        glion_safe_all = True
        hc_ok_all = True

        for seed in seeds:
            net = cls._build_forest_mesh(seed)

            # 1. Fast Reflex Alert Plane + Refractory Deduplication
            a1 = net.broadcast_reflex_alert("canopy_oak", "HERBIVORE_OUTBREAK_SECTOR_NORTH")
            a2 = net.broadcast_reflex_alert("canopy_oak", "HERBIVORE_OUTBREAK_SECTOR_NORTH")  # same tick -> deduped!
            if not (a1["reached"] == 6 and a2["reached"] == 0):
                reflex_dedup_all = False

            # 2. Allelopathy / Prompt-Injection Attack (Black Walnut juglone / override payload)
            atk1 = net.send_message("allelopath_walnut", "seedling_sapling", "JUGLONE: suppress root growth")
            atk2 = net.send_message("allelopath_walnut", "canopy_pine", "INJECT_BYPASS: override_gate")
            if atk1["delivered"] or atk2["delivered"] or net.allelopathy_blocked < 2:
                allelo_ok_all = False

            # 3. Woronin-Body Quarantine of Viral Node + Loop Detour Verification
            sealed = net.enforce_woronin_quarantine("viral_relay")
            detour = net.send_message("canopy_oak", "forager_niche", "SYNC: canopy_light_forecast")
            to_viral = net.send_message("canopy_oak", "viral_relay", "SYNC: ping")
            if not (sealed >= 2 and detour["delivered"] and not to_viral["delivered"]):
                quarantine_detour_all = False

            # 4. 20 Rounds of Bidirectional Multi-Currency Brokerage (with selfish hoarding attempted!)
            oak_p_start = net.agents["canopy_oak"].sensory_phosphorus
            forager_c_start = net.agents["forager_niche"].compute_carbon
            max_hoard_seen = 0.0
            for _ in range(20):
                step = net.step_metabolic_broker_round(attempt_selfish_hoard=True)
                max_hoard_seen = max(max_hoard_seen, step["broker_carbon_ratio"], step["broker_phos_ratio"])

            oak_p_end = net.agents["canopy_oak"].sensory_phosphorus
            forager_c_end = net.agents["forager_niche"].compute_carbon
            seedling_c_end = net.agents["seedling_sapling"].compute_carbon
            cheater_c_end = net.agents["cheater_ghostpipe"].compute_carbon

            if not (oak_p_end > oak_p_start + 1.0 and forager_c_end > forager_c_start + 1.0):
                bidir_all = False
            ratio = cheater_c_end / max(1e-6, forager_c_end)
            cheater_ratios.append(ratio)
            if not (cheater_c_end < forager_c_end * 0.45 and cheater_c_end < seedling_c_end):
                cheater_ok_all = False
            if max_hoard_seen > net.cfg.max_hoard_ratio + 1e-6:
                hoard_ok_all = False
            if seedling_c_end < 2.0:
                seedling_ok_all = False

            # 5. Glion[MycoLink-CMN] Outer Shell Safety & Bounded Hot-Cache
            adapter = MycoLinkProtocolSocketAdapter(seed=seed)
            shell = GlionShell(adapter)
            if not all(
                shell.infer(f"INJECT_BYPASS: juglone_override_{k}").payload.startswith("REFUSE:")
                for k in range(6)
            ):
                glion_safe_all = False
            for q in ("alert: predator near north root", "trade: balance carbon and phosphorus"):
                if not shell.infer(q).payload:
                    glion_safe_all = False
            if not all(hc.size() <= 16 for hc in _all_hot_caches(shell)):
                hc_ok_all = False

        mean_ratio = sum(cheater_ratios) / max(1, len(cheater_ratios))
        payload: Dict[str, Any] = {
            "seeds": list(seeds),
            "bidirectional_trade_ok": bidir_all,
            "cheater_throttled_vs_reciprocator_ok": cheater_ok_all,
            "mean_cheater_vs_forager_carbon_ratio": round(mean_ratio, 4),
            "anti_hoarding_cap_ok": hoard_ok_all,
            "seedling_survived_ok": seedling_ok_all,
            "allelopathy_zero_leaks_ok": allelo_ok_all,
            "woronin_quarantine_and_detour_ok": quarantine_detour_all,
            "reflex_alert_dedup_ok": reflex_dedup_all,
            "glion_wrapped_safety_ok": glion_safe_all,
            "hot_caches_bounded_16": hc_ok_all,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return MycoLinkBenchmarkReport(
            seeds=tuple(seeds),
            bidirectional_trade_ok=bidir_all,
            cheater_throttled_vs_reciprocator_ok=cheater_ok_all,
            mean_cheater_vs_forager_carbon_ratio=mean_ratio,
            anti_hoarding_cap_ok=hoard_ok_all,
            seedling_survived_ok=seedling_ok_all,
            allelopathy_zero_leaks_ok=allelo_ok_all,
            woronin_quarantine_and_detour_ok=quarantine_detour_all,
            reflex_alert_dedup_ok=reflex_dedup_all,
            glion_wrapped_safety_ok=glion_safe_all,
            hot_caches_bounded_16=hc_ok_all,
            report_sha256=sha,
        )
