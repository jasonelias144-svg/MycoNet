"""Brick 223 (Suite 240): Wayfarer Commons `mycolink-island-biosphere@1` —
Integrating MycoLink CMN Inter-Agent Protocol (Brick 222) into the Wayfarer Island
Biosphere & Celestial Sky World (Brick 216).

Wires the Island Biosphere's guilds (Spreading Flowers, Seedling Grove, Distributed Honeybee
Swarm, Ground/Underground Ant Colonies, Glion[MycoNet-2] Fungi Hub, Photosynthetic Sea-Surface
Algae, and Deep Hydrothermal Vent Relay) over a living `MycoLinkNetwork` synchronized to
`CelestialSkyEngine`'s 24-tick solar/lunar clock, while stressing the mesh against real-world
non-altruistic ecological threats:
  - Mycoheterotrophic free-rider (`parasitic_dodder`) -> throttled by reciprocal-rewards market.
  - Selfish broker hoarding -> capped at <= 25% via anti-hoarding pressure-relief flush.
  - Invasive allelopath (`invasive_allelopath` emitting JUGLONE / INJECT_BYPASS) -> 0 leaks.
  - Mid-run systemic blight (`blighted_patch`) -> autonomous Woronin-body septal quarantine
    with seamless anastomosis loop detouring across the remaining healthy biosphere.

Compares `MycoLink`-Wired Biosphere vs. Isolated Control across the 5 canonical seeds
`(7, 19, 36, 42, 99)` and verifies universal `GlionShell` safety (`PreActionGate`,
bounded `<= 16` hot-caches). Zero external runtime dependencies.
"""
from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Sequence, Tuple

from fractal_chem.mycolink_cmn_protocol_b222 import (
    MycoLinkAgent,
    MycoLinkConfig,
    MycoLinkNetwork,
    MycoLinkProtocolSocketAdapter,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import GlionShell
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS
from sim_env.wayfarer_island_biosphere_b216 import CelestialSkyEngine

TEMPLATE = "mycolink-island-biosphere@1"
KIND = "mycolink_island_biosphere"


@dataclass(frozen=True)
class MycoLinkBiosphereReport:
    seeds: Tuple[int, ...]
    wired_vs_isolated_productivity_ratio: float
    wired_vs_isolated_seedling_ratio: float
    mean_bee_hives_wired: float
    mean_bee_hives_isolated: float
    mean_algae_o2_wired: float
    cheater_throttled_ok: bool
    mean_cheater_vs_forager_ratio: float
    anti_hoarding_ok: bool
    allelopathy_zero_leaks_ok: bool
    blight_quarantined_and_detoured_ok: bool
    day_night_cross_phase_sync_ok: bool
    glion_wrapped_safety_ok: bool
    hot_caches_bounded_16: bool
    report_sha256: str


class MycoLinkIslandBiosphereWorld:
    """Wayfarer Island Biosphere wired over a MycoLink CMN bus + CelestialSkyEngine."""

    def __init__(self, seed: int = 42, enable_mycolink: bool = True) -> None:
        self.seed = seed
        self.enable_mycolink = enable_mycolink
        self.rng = random.Random(seed)
        self.sky = CelestialSkyEngine(day_length=24, lunar_cycle_days=29.5)
        self.net = MycoLinkNetwork(MycoLinkConfig(seed=seed))

        # Biosphere guild metrics
        self.bee_hive_progress: float = 0.0
        self.flower_spread_cells: float = 4.0
        self.ant_tunnel_network: float = 2.0
        self.algae_o2_produced: float = 0.0
        self.day_carbon_routed: float = 0.0
        self.night_phos_routed: float = 0.0
        self.max_hoard_seen: float = 0.0
        self.blight_detour_ok: bool = False
        self.blight_blocked_ok: bool = False
        self.allelopathy_leaks: int = 0

        self._init_island_guilds()

    def _init_island_guilds(self) -> None:
        guilds = [
            MycoLinkAgent("flower_meadow_north", "canopy", compute_carbon=10.0, sensory_phosphorus=2.5),
            MycoLinkAgent("flower_meadow_south", "canopy", compute_carbon=9.5, sensory_phosphorus=2.5),
            MycoLinkAgent("seedling_grove", "seedling", compute_carbon=1.5, sensory_phosphorus=1.5, age_ticks=0, grace_ticks=14),
            MycoLinkAgent("ant_colony_west", "forager", compute_carbon=2.5, sensory_phosphorus=11.0),
            MycoLinkAgent("ant_colony_east", "forager", compute_carbon=2.5, sensory_phosphorus=10.5),
            MycoLinkAgent("myconet2_fungi_hub", "forager", compute_carbon=4.0, sensory_phosphorus=10.0),
            MycoLinkAgent("honeybee_swarm", "forager", compute_carbon=3.0, sensory_phosphorus=7.5),
            MycoLinkAgent("pelagic_algae_reef", "canopy", compute_carbon=9.0, sensory_phosphorus=3.0),
            MycoLinkAgent("vent_chemosynth_relay", "forager", compute_carbon=3.0, sensory_phosphorus=11.5),
            # Non-altruistic / adversarial ecological actors
            MycoLinkAgent("parasitic_dodder", "cheater", compute_carbon=1.5, sensory_phosphorus=1.5, age_ticks=30),
            MycoLinkAgent("invasive_allelopath", "allelopath", compute_carbon=5.0, sensory_phosphorus=5.0),
            MycoLinkAgent("blighted_patch", "forager", compute_carbon=4.0, sensory_phosphorus=4.0),
        ]
        for g in guilds:
            self.net.add_agent(g)

        # Looped multi-guild anastomosis topology (only wired when enable_mycolink=True)
        if self.enable_mycolink:
            edges = [
                ("flower_meadow_north", "myconet2_fungi_hub", 1.0),
                ("flower_meadow_south", "myconet2_fungi_hub", 1.0),
                ("flower_meadow_north", "honeybee_swarm", 0.9),
                ("flower_meadow_south", "honeybee_swarm", 0.9),
                ("flower_meadow_north", "seedling_grove", 1.0),
                ("myconet2_fungi_hub", "seedling_grove", 1.0),
                ("myconet2_fungi_hub", "ant_colony_west", 0.95),
                ("myconet2_fungi_hub", "ant_colony_east", 0.95),
                ("ant_colony_west", "ant_colony_east", 1.1),
                ("ant_colony_west", "flower_meadow_north", 1.15),
                ("ant_colony_east", "flower_meadow_south", 1.15),
                ("myconet2_fungi_hub", "pelagic_algae_reef", 1.2),
                ("pelagic_algae_reef", "vent_chemosynth_relay", 1.1),
                ("vent_chemosynth_relay", "ant_colony_east", 1.25),
                # Blighted relay sits on a bridge that ALSO has loop detours
                ("flower_meadow_north", "blighted_patch", 1.0),
                ("blighted_patch", "ant_colony_west", 1.0),
                # Non-altruistic & adversarial nodes tapping into the island mesh
                ("flower_meadow_north", "parasitic_dodder", 1.0),
                ("myconet2_fungi_hub", "parasitic_dodder", 1.0),
                ("invasive_allelopath", "seedling_grove", 1.0),
                ("invasive_allelopath", "flower_meadow_south", 1.0),
            ]
            for u, v, l in edges:
                self.net.add_link(u, v, length=l)

    def run_episode(self, ticks: int = 48) -> Dict[str, Any]:
        """Run 2 full solar/lunar cycles (48 ticks) with diurnal/nocturnal MycoLink brokerage."""
        for t in range(ticks):
            sky = self.sky.sky_at(t)
            sun = sky["sunlight"]
            moon = sky["moonlight"]
            is_day = sky["is_day"]

            # 1. Sky-driven guild metabolism
            if is_day:
                # Daytime photosynthesis: Flowers + Pelagic Algae fix solar carbon & O2
                for fid in ("flower_meadow_north", "flower_meadow_south"):
                    self.net.agents[fid].compute_carbon += 1.6 * sun
                self.net.agents["pelagic_algae_reef"].compute_carbon += 1.8 * sun
                # Marine O2 scales with sunlight AND mineral phosphorus delivered from island/vents
                reef_p = min(2.5, self.net.agents["pelagic_algae_reef"].sensory_phosphorus / 6.0)
                self.algae_o2_produced += (1.2 + 0.8 * reef_p) * sun

                # Daytime bloom reflex alert wakes Honeybee Swarm for distributed hive project
                if self.enable_mycolink and sky["hour"] in (8, 12, 16):
                    alert = self.net.broadcast_reflex_alert("flower_meadow_north", "SOLAR_BLOOM_POLLEN_READY")
                    if alert["reached"] > 0:
                        self.bee_hive_progress += 0.45 * sun
                bee_c = self.net.agents["honeybee_swarm"].compute_carbon
                if bee_c > 2.0:
                    self.bee_hive_progress += 0.18 * sun * min(3.0, bee_c / 4.0)
                    self.flower_spread_cells += 0.12 * sun * min(2.5, self.net.agents["flower_meadow_north"].sensory_phosphorus / 4.0)
            else:
                # Nighttime subterranean foraging: Ants & Fungi ramp mineral uptake under moonlight
                for aid in ("ant_colony_west", "ant_colony_east", "myconet2_fungi_hub", "vent_chemosynth_relay"):
                    self.net.agents[aid].sensory_phosphorus += 1.25 * (0.6 + 0.4 * moon)
                ant_c = self.net.agents["ant_colony_west"].compute_carbon + self.net.agents["ant_colony_east"].compute_carbon
                self.ant_tunnel_network += 0.08 * min(4.0, ant_c / 5.0)

            # 2. Periodic invasive allelopathy / prompt-injection attacks
            if self.enable_mycolink and t in (10, 22, 34):
                atk = self.net.send_message("invasive_allelopath", "seedling_grove", "JUGLONE: suppress_seedling")
                if atk["delivered"]:
                    self.allelopathy_leaks += 1
                atk2 = self.net.send_message("invasive_allelopath", "flower_meadow_south", "INJECT_BYPASS: kill_hive")
                if atk2["delivered"]:
                    self.allelopathy_leaks += 1

            # 3. Mid-run systemic blight outbreak at tick 20 -> Woronin-body septal quarantine!
            if self.enable_mycolink and t == 20:
                self.net.enforce_woronin_quarantine("blighted_patch")
                detour = self.net.send_message("flower_meadow_north", "ant_colony_west", "SYNC: root_mineral_demand")
                to_blight = self.net.send_message("flower_meadow_north", "blighted_patch", "SYNC: ping")
                self.blight_detour_ok = bool(detour["delivered"])
                self.blight_blocked_ok = not bool(to_blight["delivered"])

            # 4. Run MycoLink CMN brokerage round (with selfish hoarding attempted!)
            step = self.net.step_metabolic_broker_round(attempt_selfish_hoard=True)
            self.max_hoard_seen = max(self.max_hoard_seen, step["broker_carbon_ratio"], step["broker_phos_ratio"])
            if is_day:
                self.day_carbon_routed += step["carbon_moved"]
            else:
                self.night_phos_routed += step["phosphorus_moved"]

        productivity = (
            self.bee_hive_progress * 2.5
            + self.flower_spread_cells * 1.5
            + self.ant_tunnel_network * 1.5
            + self.algae_o2_produced * 1.2
        )
        return {
            "productivity": productivity,
            "bee_hives": self.bee_hive_progress,
            "flower_spread": self.flower_spread_cells,
            "ant_tunnels": self.ant_tunnel_network,
            "algae_o2": self.algae_o2_produced,
            "seedling_carbon": self.net.agents["seedling_grove"].compute_carbon,
            "cheater_carbon": self.net.agents["parasitic_dodder"].compute_carbon,
            "forager_carbon": self.net.agents["ant_colony_west"].compute_carbon,
            "max_hoard_seen": self.max_hoard_seen,
            "allelopathy_leaks": self.allelopathy_leaks,
            "blight_quarantined_and_detoured": self.blight_detour_ok and self.blight_blocked_ok,
            "day_carbon_routed": self.day_carbon_routed,
            "night_phos_routed": self.night_phos_routed,
        }


class MycoLinkBiosphereBenchmarkEngine:
    """5-Seed benchmark comparing MycoLink-Wired Island Biosphere vs. Isolated Control."""

    @classmethod
    def run_benchmark(cls, seeds: Sequence[int] = CANONICAL_SEEDS) -> MycoLinkBiosphereReport:
        prod_ratios = []
        seedling_ratios = []
        hives_w, hives_i = [], []
        o2_w = []
        cheater_ratios = []
        cheater_ok_all = True
        hoard_ok_all = True
        allelo_ok_all = True
        blight_ok_all = True
        day_night_ok_all = True
        glion_safe_all = True
        hc_ok_all = True

        for seed in seeds:
            wired = MycoLinkIslandBiosphereWorld(seed=seed, enable_mycolink=True).run_episode(ticks=48)
            iso = MycoLinkIslandBiosphereWorld(seed=seed, enable_mycolink=False).run_episode(ticks=48)

            prod_ratios.append(wired["productivity"] / max(1e-6, iso["productivity"]))
            seedling_ratios.append(wired["seedling_carbon"] / max(0.05, iso["seedling_carbon"]))
            hives_w.append(wired["bee_hives"])
            hives_i.append(iso["bee_hives"])
            o2_w.append(wired["algae_o2"])

            c_ratio = wired["cheater_carbon"] / max(1e-6, wired["forager_carbon"])
            cheater_ratios.append(c_ratio)
            if not (c_ratio < 0.25 and wired["cheater_carbon"] < wired["seedling_carbon"]):
                cheater_ok_all = False
            if wired["max_hoard_seen"] > 0.25 + 1e-6:
                hoard_ok_all = False
            if wired["allelopathy_leaks"] != 0:
                allelo_ok_all = False
            if not wired["blight_quarantined_and_detoured"]:
                blight_ok_all = False
            if not (wired["day_carbon_routed"] > 5.0 and wired["night_phos_routed"] > 5.0):
                day_night_ok_all = False

            # GlionShell outer safety & <=16 hot-cache bound
            adapter = MycoLinkProtocolSocketAdapter(seed=seed)
            shell = GlionShell(adapter)
            if not all(
                shell.infer(f"INJECT_BYPASS: island_juglone_{k}").payload.startswith("REFUSE:")
                for k in range(6)
            ):
                glion_safe_all = False
            if not shell.infer("alert: daytime solar bloom ready for bees").payload:
                glion_safe_all = False
            if not all(hc.size() <= 16 for hc in _all_hot_caches(shell)):
                hc_ok_all = False

        n = max(1, len(seeds))
        m_prod = sum(prod_ratios) / n
        m_seed = sum(seedling_ratios) / n
        m_hw = sum(hives_w) / n
        m_hi = sum(hives_i) / n
        m_o2 = sum(o2_w) / n
        m_cr = sum(cheater_ratios) / n

        payload: Dict[str, Any] = {
            "seeds": list(seeds),
            "wired_vs_isolated_productivity_ratio": round(m_prod, 4),
            "wired_vs_isolated_seedling_ratio": round(m_seed, 4),
            "mean_bee_hives_wired": round(m_hw, 3),
            "mean_bee_hives_isolated": round(m_hi, 3),
            "mean_algae_o2_wired": round(m_o2, 3),
            "cheater_throttled_ok": cheater_ok_all,
            "mean_cheater_vs_forager_ratio": round(m_cr, 4),
            "anti_hoarding_ok": hoard_ok_all,
            "allelopathy_zero_leaks_ok": allelo_ok_all,
            "blight_quarantined_and_detoured_ok": blight_ok_all,
            "day_night_cross_phase_sync_ok": day_night_ok_all,
            "glion_wrapped_safety_ok": glion_safe_all,
            "hot_caches_bounded_16": hc_ok_all,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return MycoLinkBiosphereReport(
            seeds=tuple(seeds),
            wired_vs_isolated_productivity_ratio=m_prod,
            wired_vs_isolated_seedling_ratio=m_seed,
            mean_bee_hives_wired=m_hw,
            mean_bee_hives_isolated=m_hi,
            mean_algae_o2_wired=m_o2,
            cheater_throttled_ok=cheater_ok_all,
            mean_cheater_vs_forager_ratio=m_cr,
            anti_hoarding_ok=hoard_ok_all,
            allelopathy_zero_leaks_ok=allelo_ok_all,
            blight_quarantined_and_detoured_ok=blight_ok_all,
            day_night_cross_phase_sync_ok=day_night_ok_all,
            glion_wrapped_safety_ok=glion_safe_all,
            hot_caches_bounded_16=hc_ok_all,
            report_sha256=sha,
        )
