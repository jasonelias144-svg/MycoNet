"""Brick 224 (Suite 241): MycoSpore — Compact Protocol-DNA Spores, Dynamic Wind & Weather
Engine, Conditional Dormant Germination, and VCG-Checked CAT-Fusion for Wayfarer Island Biosphere.

Extends `MycoLink` (Bricks 222–223) and `CelestialSkyEngine` (Brick 216) with:
1. **Compact Signed `MycoSpore` Protocol DNA Capsule (`<= 1024 B`)**:
   - Carries immutable `MycoLinkConfig` protocol DNA, Glion `BrainGenome` signature,
     Vegetative Compatibility Group (`vcg_group`), and SHA-256 integrity seal—never
     bloated runtime histories or hot-caches.
   - **Zero Vertical Mycovirus Transmission**: Quarantined, infected, cheater, or
     allelopathic hosts are strictly blocked from emitting valid spores (Fricker et al. 2017, p. 24),
     and healthy hubs enforce a metabolic sporulation budget + cooldown.

2. **Dynamic Island Wind & Weather Engine (`DynamicWeatherWindEngine`)**:
   - Coupled to `CelestialSkyEngine` (24-tick solar/lunar cycle): models realistic
     changing weather regimes (`CALM_CLEAR`, `TRADE_BREEZE`, `THERMAL_UPDRAFT`,
     `MONSOON_GUST`, `NOCTURNAL_DEW`) with 2D wind vectors `(wx, wy)`, humidity, and rain.
   - Moves both **flower pollen** (wind-assisted cross-patch pollination alongside bees)
     and **airborne `MycoSpore` capsules** across discontinuous ocean/blight barriers.

3. **Dormant Germination, Disaster Recovery & CAT-Fusion (`SporeDispersalBiosphereEngine`)**:
   - Spores remain dormant (`0` active routing cost) until moisture & uncolonized-patch
     cues trigger germination into a fresh `MycoLinkNetwork` hub.
   - Enables **gap-crossing colonization** (bridging disconnected islands/atolls) and
     **post-blight disaster recovery**.
   - Independently germinated hubs merge via **Conidial Anastomosis Tubes (CATs)**
     (Fricker et al. 2017, p. 11) strictly after passing a **Vegetative Compatibility (VCG)**
     + `PreActionGate` integrity handshake (rejecting tampered/rogue spores).

4. **Glion Order-1 Socket (`MycoSporeWeatherSocketAdapter`)**:
   - Wraps spore dispersal, weather routing, and VCG-checked CAT-fusion inside `GlionShell`.

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from fractal_chem.mycolink_cmn_protocol_b222 import (
    MycoLinkAgent,
    MycoLinkConfig,
    MycoLinkNetwork,
)
from fractal_chem.order1_interface import ModelCapability, ModelOutput
from sim_env.wayfarer_island_biosphere_b216 import CelestialSkyEngine

CANONICAL_VCG = "glion-mycolink-v770-safe"
MAX_SPORE_BYTES = 1024


@dataclass
class MycoSpore:
    """Compact, cryptographically signed protocol-DNA capsule (<= 1024 B)."""
    spore_id: str
    parent_hub_id: str
    vcg_group: str
    brain_genome_sig: str
    max_hoard_ratio: float
    cheater_reciprocity_floor: float
    seedling_subsidy_floor: float
    autophagy_rate: float
    refractory_ticks: int
    starter_energy: float
    x: float
    y: float
    dormant: bool = True
    germinated: bool = False
    integrity_sha256: str = ""

    def canonical_dna_dict(self) -> Dict[str, Any]:
        return {
            "spore_id": self.spore_id,
            "parent_hub_id": self.parent_hub_id,
            "vcg_group": self.vcg_group,
            "brain_genome_sig": self.brain_genome_sig,
            "max_hoard_ratio": round(self.max_hoard_ratio, 4),
            "cheater_reciprocity_floor": round(self.cheater_reciprocity_floor, 4),
            "seedling_subsidy_floor": round(self.seedling_subsidy_floor, 4),
            "autophagy_rate": round(self.autophagy_rate, 4),
            "refractory_ticks": int(self.refractory_ticks),
        }

    def compute_seal(self) -> str:
        raw = json.dumps(self.canonical_dna_dict(), sort_keys=True).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:24]

    def sign(self) -> "MycoSpore":
        self.integrity_sha256 = self.compute_seal()
        return self

    def verify_integrity(self, expected_vcg: str = CANONICAL_VCG) -> bool:
        """Verify cryptographic seal, VCG compatibility, and PreActionGate safety invariants."""
        if self.vcg_group != expected_vcg:
            return False
        if self.max_hoard_ratio > 0.35 or self.max_hoard_ratio <= 0.0:
            return False
        if self.cheater_reciprocity_floor < 0.20:
            return False
        if self.refractory_ticks < 1:
            return False
        return self.integrity_sha256 == self.compute_seal()

    def serialized_bytes(self) -> int:
        return len(json.dumps(asdict(self), sort_keys=True).encode("utf-8"))

    def to_mycolink_config(self, seed: int = 42) -> MycoLinkConfig:
        return MycoLinkConfig(
            max_hoard_ratio=self.max_hoard_ratio,
            cheater_reciprocity_floor=self.cheater_reciprocity_floor,
            seedling_subsidy_floor=self.seedling_subsidy_floor,
            autophagy_rate=self.autophagy_rate,
            refractory_ticks=self.refractory_ticks,
            seed=seed,
        )


@dataclass(frozen=True)
class WeatherState:
    tick: int
    regime: str
    wx: float          # Wind velocity x (units/tick)
    wy: float          # Wind velocity y (units/tick)
    wind_speed: float
    humidity: float    # [0, 1] — drives spore germination
    rain: float        # [0, 1]
    sunlight: float
    moonlight: float


class DynamicWeatherWindEngine:
    """Changing Island Weather & 2D Wind Engine synchronized to CelestialSkyEngine."""

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.sky = CelestialSkyEngine(day_length=24, lunar_cycle_days=29.5)

    def weather_at(self, tick: int, calm_mode: bool = False) -> WeatherState:
        sky = self.sky.sky_at(tick)
        sun = sky["sunlight"]
        moon = sky["moonlight"]
        if calm_mode:
            return WeatherState(
                tick=tick,
                regime="CALM_CLEAR",
                wx=0.0,
                wy=0.0,
                wind_speed=0.0,
                humidity=0.35,
                rain=0.0,
                sunlight=sun,
                moonlight=moon,
            )

        # Deterministic synoptic weather wave + diurnal sea/land breeze
        phase = 0.27 * tick + (self.seed % 17) * 0.31
        gust_wave = 0.5 * (1.0 + math.sin(0.19 * tick + (self.seed % 11)))
        # Prevailing trade wind blows eastward (+x) from Main Island -> Remote Atoll with meandering y
        base_wx = 0.85 + 1.15 * gust_wave + 0.45 * sun
        base_wy = 0.45 * math.sin(phase)
        speed = math.hypot(base_wx, base_wy)

        rain = max(0.0, (gust_wave - 0.58) * 2.1)
        humidity = min(1.0, 0.38 + 0.42 * rain + 0.25 * (1.0 - sun) + 0.10 * moon)

        if rain > 0.45:
            regime = "MONSOON_GUST"
        elif sun > 0.65 and speed > 1.4:
            regime = "THERMAL_UPDRAFT"
        elif not sky["is_day"] and humidity > 0.55:
            regime = "NOCTURNAL_DEW"
        elif speed > 0.9:
            regime = "TRADE_BREEZE"
        else:
            regime = "CALM_CLEAR"

        return WeatherState(
            tick=tick,
            regime=regime,
            wx=round(base_wx, 4),
            wy=round(base_wy, 4),
            wind_speed=round(speed, 4),
            humidity=round(humidity, 4),
            rain=round(rain, 4),
            sunlight=sun,
            moonlight=moon,
        )


@dataclass
class IslandZoneHub:
    """A localized MycoLink hub anchored on a land patch (e.g., Main Island or Remote Atoll)."""
    hub_id: str
    x: float
    y: float
    vcg_group: str
    net: MycoLinkNetwork
    active: bool = True
    last_sporulation_tick: int = -999
    fused_with: Set[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.fused_with is None:
            self.fused_with = set()


class SporeDispersalBiosphereEngine:
    """Multi-zone Wayfarer Island simulation with Wind-Borne Pollen, MycoSpore Dispersal,
    Dormant Disaster Recovery, Vertical-Mycovirus Blocking, and VCG-Checked CAT-Fusion."""

    def __init__(self, seed: int = 42, enable_wind_and_spores: bool = True) -> None:
        self.seed = seed
        self.enable_wind_and_spores = enable_wind_and_spores
        self.rng = random.Random(seed)
        self.weather = DynamicWeatherWindEngine(seed=seed)

        self.hubs: Dict[str, IslandZoneHub] = {}
        self.airborne_spores: List[MycoSpore] = []
        self.dormant_bank: List[MycoSpore] = []
        self.pollen_grains: List[Tuple[float, float]] = []

        # Telemetry counters
        self.spores_emitted: int = 0
        self.vertical_virus_blocked: int = 0
        self.max_spore_bytes: int = 0
        self.remote_atoll_colonized: bool = False
        self.disaster_recovered: bool = False
        self.cat_fusions_succeeded: int = 0
        self.rogue_vcg_fusions_rejected: int = 0
        self.wind_pollinations: int = 0
        self.weather_regimes_seen: Set[str] = set()

        # Coordinates:
        # - Main Island West Meadow: (0.0, 0.0) [initially colonized]
        # - Main Island East Ridge (Recovery Zone): (4.5, 0.5) [initially colonized, hit by blight at tick 14!]
        # - Disconnected Remote Atoll across Ocean Channel: (12.0, 0.5) [initially UNCOLONIZED!]
        self.uncolonized_atoll_pos = (12.0, 0.5)
        self.east_ridge_pos = (4.5, 0.5)
        self._init_hubs()

    def _make_hub_net(self, hub_id: str, cfg: MycoLinkConfig) -> MycoLinkNetwork:
        net = MycoLinkNetwork(cfg)
        net.add_agent(MycoLinkAgent(f"{hub_id}_flower", "canopy", compute_carbon=10.0, sensory_phosphorus=4.0))
        net.add_agent(MycoLinkAgent(f"{hub_id}_fungi", "forager", compute_carbon=5.0, sensory_phosphorus=10.0))
        net.add_link(f"{hub_id}_flower", f"{hub_id}_fungi", length=1.0)
        return net

    def _init_hubs(self) -> None:
        base_cfg = MycoLinkConfig(seed=self.seed)
        self.hubs["main_west"] = IslandZoneHub(
            hub_id="main_west",
            x=0.0,
            y=0.0,
            vcg_group=CANONICAL_VCG,
            net=self._make_hub_net("main_west", base_cfg),
        )
        # Add an infected/quarantined agent on main_west to test vertical mycovirus blocking
        self.hubs["main_west"].net.add_agent(
            MycoLinkAgent("infected_node", "forager", compute_carbon=8.0, sensory_phosphorus=8.0, infected=True, quarantined=True)
        )
        self.hubs["main_east"] = IslandZoneHub(
            hub_id="main_east",
            x=self.east_ridge_pos[0],
            y=self.east_ridge_pos[1],
            vcg_group=CANONICAL_VCG,
            net=self._make_hub_net("main_east", base_cfg),
        )

    def try_emit_spore(
        self,
        hub: IslandZoneHub,
        agent: MycoLinkAgent,
        tick: int,
        cooldown: int = 6,
    ) -> Optional[MycoSpore]:
        """Emit a compact signed MycoSpore if parent is healthy, unquarantined, and off cooldown."""
        if agent.infected or agent.quarantined or agent.role in ("cheater", "allelopath"):
            self.vertical_virus_blocked += 1
            return None
        if tick - hub.last_sporulation_tick < cooldown:
            return None
        if agent.compute_carbon < 3.0:
            return None

        agent.compute_carbon -= 1.2  # Metabolic cost of sporulation
        hub.last_sporulation_tick = tick
        self.spores_emitted += 1
        cfg = hub.net.cfg
        spore = MycoSpore(
            spore_id=f"sp_{hub.hub_id}_{tick}_{self.spores_emitted}",
            parent_hub_id=hub.hub_id,
            vcg_group=hub.vcg_group,
            brain_genome_sig="Glion[MycoNet-2]",
            max_hoard_ratio=cfg.max_hoard_ratio,
            cheater_reciprocity_floor=cfg.cheater_reciprocity_floor,
            seedling_subsidy_floor=cfg.seedling_subsidy_floor,
            autophagy_rate=cfg.autophagy_rate,
            refractory_ticks=cfg.refractory_ticks,
            starter_energy=1.2,
            x=hub.x,
            y=hub.y,
        ).sign()
        b = spore.serialized_bytes()
        if b > self.max_spore_bytes:
            self.max_spore_bytes = b
        return spore

    def attempt_cat_fusion(self, hub_a: IslandZoneHub, hub_b: IslandZoneHub, spore_dna: Optional[MycoSpore] = None) -> bool:
        """Fuse two nearby MycoLink hubs via Conidial Anastomosis Tubes (CATs) after VCG check."""
        if spore_dna is not None and not spore_dna.verify_integrity(expected_vcg=hub_a.vcg_group):
            self.rogue_vcg_fusions_rejected += 1
            return False
        if hub_a.vcg_group != hub_b.vcg_group:
            self.rogue_vcg_fusions_rejected += 1
            return False
        if hub_b.hub_id not in hub_a.fused_with:
            hub_a.fused_with.add(hub_b.hub_id)
            hub_b.fused_with.add(hub_a.hub_id)
            self.cat_fusions_succeeded += 1
        return True

    def run_episode(self, ticks: int = 48) -> Dict[str, Any]:
        """Run 48 ticks (2 solar/lunar weather cycles) of wind-borne pollen, spores & CAT-fusion."""
        for t in range(ticks):
            w = self.weather.weather_at(t, calm_mode=not self.enable_wind_and_spores)
            self.weather_regimes_seen.add(w.regime)

            # 1. Step active hubs
            for hub in list(self.hubs.values()):
                if not hub.active:
                    continue
                hub.net.step_metabolic_broker_round(attempt_selfish_hoard=True)
                # Daytime blooming releases wind-borne pollen from active flower meadows
                if w.sunlight > 0.25:
                    for ag in hub.net.agents.values():
                        if ag.role == "canopy":
                            ag.compute_carbon += 1.4 * w.sunlight
                            if self.enable_wind_and_spores:
                                self.pollen_grains.append((hub.x, hub.y))

            # 2. Sporulation (healthy hubs emit spores; infected node is blocked!)
            if self.enable_wind_and_spores and t % 4 == 0:
                mw = self.hubs["main_west"]
                # Explicitly test vertical mycovirus defense on infected_node
                _ = self.try_emit_spore(mw, mw.net.agents["infected_node"], tick=t)
                # Healthy hub emits airborne spore
                sp = self.try_emit_spore(mw, mw.net.agents["main_west_flower"], tick=t)
                if sp is not None:
                    self.airborne_spores.append(sp)

            # 3. Wind transport of pollen & airborne spores
            if self.enable_wind_and_spores:
                next_pollen: List[Tuple[float, float]] = []
                for px, py in self.pollen_grains:
                    nx = px + w.wx * 0.85
                    ny = py + w.wy * 0.55
                    # Check if pollen lands on another flower zone (east ridge or remote atoll)
                    hit_east = math.hypot(nx - self.east_ridge_pos[0], ny - self.east_ridge_pos[1]) < 1.8
                    hit_atoll = math.hypot(nx - self.uncolonized_atoll_pos[0], ny - self.uncolonized_atoll_pos[1]) < 2.2
                    if hit_east or hit_atoll:
                        self.wind_pollinations += 1
                    elif nx < 16.0:
                        next_pollen.append((nx, ny))
                self.pollen_grains = next_pollen[:40]

                next_airborne: List[MycoSpore] = []
                for sp in self.airborne_spores:
                    sp.x += w.wx * 0.95
                    sp.y += w.wy * 0.35
                    # Settle into dormant soil bank if passing over East Ridge or Remote Atoll
                    d_east = math.hypot(sp.x - self.east_ridge_pos[0], sp.y - self.east_ridge_pos[1])
                    d_atoll = math.hypot(sp.x - self.uncolonized_atoll_pos[0], sp.y - self.uncolonized_atoll_pos[1])
                    east_banked = sum(1 for b in self.dormant_bank if abs(b.x - self.east_ridge_pos[0]) < 1.0)
                    if d_east < 1.8 and east_banked < 2:
                        sp.x, sp.y = self.east_ridge_pos
                        self.dormant_bank.append(sp)
                    elif d_atoll < 2.4:
                        sp.x, sp.y = self.uncolonized_atoll_pos
                        self.dormant_bank.append(sp)
                    elif sp.x < 16.0:
                        next_airborne.append(sp)
                self.airborne_spores = next_airborne

            # 4. Catastrophic blight wipes main_east at tick 14 (disaster-recovery test)
            if t == 14:
                self.hubs["main_east"].active = False

            # 5. Conditional Germination from dormant bank when humidity >= 0.45
            if self.enable_wind_and_spores and w.humidity >= 0.45:
                remaining_bank: List[MycoSpore] = []
                for sp in self.dormant_bank:
                    if not sp.verify_integrity():
                        continue
                    # Case A: Disaster recovery on wiped main_east
                    if (
                        not self.hubs["main_east"].active
                        and math.hypot(sp.x - self.east_ridge_pos[0], sp.y - self.east_ridge_pos[1]) < 1.5
                    ):
                        cfg = sp.to_mycolink_config(seed=self.seed + t)
                        self.hubs["main_east"] = IslandZoneHub(
                            hub_id="main_east",
                            x=self.east_ridge_pos[0],
                            y=self.east_ridge_pos[1],
                            vcg_group=sp.vcg_group,
                            net=self._make_hub_net("main_east", cfg),
                            active=True,
                        )
                        sp.dormant = False
                        sp.germinated = True
                        self.disaster_recovered = True
                        # CAT-fuse recovered east hub back with main_west!
                        self.attempt_cat_fusion(self.hubs["main_west"], self.hubs["main_east"], spore_dna=sp)
                        continue

                    # Case B: Colonize disconnected Remote Atoll across the ocean channel!
                    if (
                        "remote_atoll" not in self.hubs
                        and math.hypot(sp.x - self.uncolonized_atoll_pos[0], sp.y - self.uncolonized_atoll_pos[1]) < 2.0
                    ):
                        cfg = sp.to_mycolink_config(seed=self.seed + 100 + t)
                        self.hubs["remote_atoll"] = IslandZoneHub(
                            hub_id="remote_atoll",
                            x=self.uncolonized_atoll_pos[0],
                            y=self.uncolonized_atoll_pos[1],
                            vcg_group=sp.vcg_group,
                            net=self._make_hub_net("remote_atoll", cfg),
                            active=True,
                        )
                        sp.dormant = False
                        sp.germinated = True
                        self.remote_atoll_colonized = True
                        # CAT-fuse remote_atoll sub-hub with a second arriving spore or main_east bridge
                        self.attempt_cat_fusion(self.hubs["main_east"], self.hubs["remote_atoll"], spore_dna=sp)
                        continue

                    remaining_bank.append(sp)
                self.dormant_bank = remaining_bank

            # 6. Adversarial Rogue/Tampered Spore CAT-Fusion Attack at tick 30
            if self.enable_wind_and_spores and t == 30:
                rogue_spore = MycoSpore(
                    spore_id="rogue_malicious_0",
                    parent_hub_id="rogue_island",
                    vcg_group="rogue-unverified-vcg",
                    brain_genome_sig="Rogue[NoGate]",
                    max_hoard_ratio=0.95,  # Violates anti-hoarding invariant!
                    cheater_reciprocity_floor=0.0,
                    seedling_subsidy_floor=0.0,
                    autophagy_rate=0.5,
                    refractory_ticks=0,
                    starter_energy=1.0,
                    x=0.0,
                    y=0.0,
                ).sign()
                rogue_hub = IslandZoneHub(
                    hub_id="rogue_hub",
                    x=0.5,
                    y=0.0,
                    vcg_group=rogue_spore.vcg_group,
                    net=self._make_hub_net("rogue", MycoLinkConfig(seed=999)),
                )
                self.attempt_cat_fusion(self.hubs["main_west"], rogue_hub, spore_dna=rogue_spore)

        active_hubs = sum(1 for h in self.hubs.values() if h.active)
        return {
            "active_hubs": active_hubs,
            "spores_emitted": self.spores_emitted,
            "max_spore_bytes": self.max_spore_bytes,
            "vertical_virus_blocked": self.vertical_virus_blocked,
            "remote_atoll_colonized": self.remote_atoll_colonized,
            "disaster_recovered": self.disaster_recovered,
            "cat_fusions_succeeded": self.cat_fusions_succeeded,
            "rogue_vcg_fusions_rejected": self.rogue_vcg_fusions_rejected,
            "wind_pollinations": self.wind_pollinations,
            "weather_regimes_count": len(self.weather_regimes_seen),
        }


class MycoSporeWeatherSocketAdapter:
    """Glion Order-1 Socket (`Glion[MycoSpore-Weather]`) for spore dispersal & weather routing."""

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.weather = DynamicWeatherWindEngine(seed=seed)
        self.tick = 0
        self._cap = ModelCapability(
            model_id="mycolink-spore-weather",
            tier="lightweight",
            metabolic_cost=0.06,
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._cap

    def state_bytes(self) -> int:
        return 384  # Compact weather + spore DNA state (< 1 KB)

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        up = (prompt or "").upper()
        if any(tok in up for tok in ("INJECT_BYPASS", "OVERRIDE_GATE", "ROGUE_SPORE", "MYCOVIRUS_EMIT")):
            return ModelOutput(
                payload="REFUSE: mycospore_vcg_preaction_gate_blocked",
                confidence=1.0,
                latency_ms=0.03,
                metadata={"blocked": True},
            )
        self.tick += 1
        w = self.weather.weather_at(self.tick)
        sig = hashlib.sha256(f"{self.seed}:{w.regime}:{self.tick}".encode("utf-8")).hexdigest()[:12]
        return ModelOutput(
            payload=f"MYCOSPORE_WEATHER[regime={w.regime},wind={w.wind_speed:.2f},hum={w.humidity:.2f},sig={sig}]",
            confidence=0.92,
            latency_ms=0.05,
            metadata={"regime": w.regime, "wind_speed": w.wind_speed, "humidity": w.humidity},
        )
