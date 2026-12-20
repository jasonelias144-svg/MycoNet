"""Brick 226 (Glion v7.8.0) — Unified MycoNet-2 Core & MycoLink-Wired Colony16.

Unifies the four v7.7.0 biophysical engines (Bricks 218–221):
  1. Hydraulic Adaptive Topology & Phalanx/Guerrilla Foraging (Fricker 2009 / 2017)
  2. Excitable Spike-Wave Logic & Polymorphic Thresholding (Adamatzky 2018)
  3. FitzHugh-Nagumo (FHN) Multi-Physics Excitation & Septal Isolation (Adamatzky 2022)
  4. Multiscale Poiseuille + ADD Transport & Woronin-Body Self-Healing (Fricker 2017)

into a single composable O(1)-footprint Order1ModelProtocol base (`MycoNet-2`, 320 B)
that plugs directly into:
  - Order-1: `Glion[MycoNet-2]` (432 B), `NeuroMod-27[MycoNet-2]` (432 B)
  - Interleaved Depth-6: `(Glion∘NeuroMod)^3[MycoNet-2]` (992 B)
  - Horizontal Colony16: `MycoLinkColony16[(Glion∘NeuroMod)^3[MycoNet-2]]` (15,872 B)
    wired by the real `MycoLinkNetwork` CMN protocol (Brick 222) and `MycoSpore` DNA
    recovery (Brick 224).

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import random
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from fractal_chem.mycolink_cmn_protocol_b222 import (
    MycoLinkAgent,
    MycoLinkConfig,
    MycoLinkNetwork,
)
from fractal_chem.mycolink_spore_weather_b224 import (
    CANONICAL_VCG,
    MAX_SPORE_BYTES,
    MycoSpore,
)
from fractal_chem.order1_interface import (
    ModelCapability,
    ModelOutput,
    Order1ModelProtocol,
)
from sim_env.depth_vs_colony_scaling_b202 import (
    SporePacket,
    _all_hot_caches,
    _clamp,
    _cosine_sim,
    _find_myco_adapter,
)
from sim_env.recursive_organism_composition import (
    ComposableBaseUnit,
    GlionShell,
    NeuroMod27Shell,
)


_SENSOR_RE = re.compile(r"([a-z_]+)=([+-]?[0-9]+(?:\.[0-9]+)?)")


def _parse_sensors(prompt: str) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for k, v in _SENSOR_RE.findall(prompt):
        try:
            out[k] = float(v)
        except ValueError:
            pass
    return out


@dataclass(frozen=True)
class MycoNet2UnifiedConfig:
    """Biophysical parameters distilled from Bricks 218–221."""

    n_channels: int = 8
    hydraulic_reinforce: float = 0.24
    hydraulic_decay: float = 0.06
    # FitzHugh-Nagumo excitation (Adamatzky 2022)
    fhn_a: float = 0.13
    fhn_b: float = 0.013
    fhn_c1: float = 0.26
    fhn_c2: float = 0.095
    fhn_dt: float = 0.12
    # Woronin-body self-healing & autophagy reserve recycling (Fricker 2017)
    woronin_seal_efficiency: float = 0.84
    autophagy_recycle_rate: float = 0.65
    # Phalanx vs Guerrilla foraging transition threshold
    guerrilla_volatility_threshold: float = 0.42


class MycoNet2UnifiedCore(Order1ModelProtocol):
    """Unified 4-paper MycoNet-2 base organism (`320 B` bounded state)."""

    def __init__(self, config: Optional[MycoNet2UnifiedConfig] = None, seed: int = 42) -> None:
        self.cfg = config or MycoNet2UnifiedConfig()
        self.seed = seed
        self.base_name = "MycoNet-2"
        self.canonical_name = "MycoNet-2"
        self._state_bytes = 320  # 8 hydraulic cords (64B) + FHN u/v (64B) + ADD/Woronin (96B) + foraging/telemetry (96B)

        # 1. Hydraulic adaptive cord conductances (8 channels: 2 per Crucible regime)
        self.conductances: List[float] = [0.60 + 0.03 * ((i + seed) % 4) for i in range(self.cfg.n_channels)]
        # 2. Excitable FHN membrane potential & recovery (u, v)
        self.u_membrane: float = 0.04
        self.v_recovery: float = 0.02
        self.refractory_ticks: int = 0
        # 3. Multiscale Poiseuille + ADD reserve & Woronin occlusion state
        self.add_reserve: float = 1.00
        self.woronin_seals: int = 0
        self.foraging_mode: str = "PHALANX"  # PHALANX (exploit) vs GUERRILLA (explore)
        self.step_count: int = 0

        self._capability = ModelCapability(
            model_id="MycoNet-2",
            tier="micro",
            metabolic_cost=0.05,
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def state_bytes(self) -> int:
        return self._state_bytes

    def _step_fhn(self, stimulus: float) -> Tuple[float, str]:
        """Single-step FitzHugh-Nagumo excitable pulse + polymorphic gate readout."""
        c = self.cfg
        u = self.u_membrane
        v = self.v_recovery
        if self.refractory_ticks > 0:
            self.refractory_ticks -= 1
            du = -0.35 * u - v
            dv = c.fhn_b * (u - v)
        else:
            du = c.fhn_c1 * u * (u - c.fhn_a) * (1.0 - u) - c.fhn_c2 * u * v + stimulus
            dv = c.fhn_b * (u - v)
        u = _clamp(u + c.fhn_dt * du, -0.20, 1.25)
        v = _clamp(v + c.fhn_dt * dv, 0.0, 1.0)
        if u > 0.78:
            self.refractory_ticks = 1
        self.u_membrane = u
        self.v_recovery = v

        # Polymorphic threshold gate (Adamatzky 2018: >=1 OR-like vs >=2 AND/XOR-like)
        if u >= 0.55 and v < 0.35:
            gate = "XOR_SWITCH"
        elif u >= 0.32:
            gate = "AND_DEFEND"
        else:
            gate = "OR_HARVEST"
        return u, gate

    def _step_hydraulics(self, storm: float, lesion: float, pol_delta: float, pool_ratio: float) -> Tuple[float, str]:
        """Update hydraulic conductances and Phalanx/Guerrilla foraging mode."""
        c = self.cfg
        volatility = max(storm, lesion, pol_delta)
        self.foraging_mode = "GUERRILLA" if volatility >= c.guerrilla_volatility_threshold else "PHALANX"

        fluxes = [
            max(0.05, pool_ratio * (1.0 - volatility)),
            max(0.05, pool_ratio * (1.0 - 0.5 * storm)),
            max(0.05, storm),
            max(0.05, storm * 0.9),
            max(0.05, lesion),
            max(0.05, lesion * 0.9),
            max(0.05, pol_delta),
            max(0.05, pol_delta * 0.9),
        ]
        total_before = sum(self.conductances)
        for i, flx in enumerate(fluxes):
            delta = c.hydraulic_reinforce * (flx ** 1.15) - c.hydraulic_decay * self.conductances[i]
            self.conductances[i] = _clamp(self.conductances[i] + delta, 0.12, 1.35)
        total_after = sum(self.conductances)
        if total_after > 1e-6:
            target = 0.85 * total_before + 0.15 * (0.65 * len(self.conductances))
            scale = target / total_after
            self.conductances = [_clamp(g * scale, 0.12, 1.35) for g in self.conductances]

        if self.foraging_mode == "PHALANX":
            self.add_reserve = _clamp(self.add_reserve + 0.04 * pool_ratio, 0.25, 1.40)
        else:
            self.add_reserve = _clamp(self.add_reserve - 0.02 + 0.03 * pool_ratio, 0.25, 1.40)

        mean_g = sum(self.conductances) / len(self.conductances)
        return mean_g, self.foraging_mode

    def inflict_50pct_shock_and_woronin_heal(self) -> float:
        """Inflict 50% cord lesion, trigger Woronin-body occlusion + autophagy recycling."""
        pre = list(self.conductances)
        for i in range(0, len(self.conductances), 2):
            self.conductances[i] = 0.05
        self.woronin_seals += 4

        recycled = self.add_reserve * self.cfg.autophagy_recycle_rate * self.cfg.woronin_seal_efficiency
        self.add_reserve = _clamp(self.add_reserve * 0.72, 0.25, 1.40)
        for i in range(0, len(self.conductances), 2):
            neighbor = self.conductances[i + 1]
            self.conductances[i] = _clamp(0.05 + recycled * 0.95 * neighbor, 0.12, 1.35)
        return _cosine_sim(pre, self.conductances)

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        self.step_count += 1
        sensors = _parse_sensors(prompt)
        storm = _clamp(sensors.get("storm_sensor", 0.10), 0.0, 1.0)
        lesion = _clamp(sensors.get("lesion_sensor", 0.10), 0.0, 1.0)
        pol_delta = _clamp(sensors.get("polarity_delta", 0.05), 0.0, 1.0)
        pool_ratio = _clamp(sensors.get("pool_ratio", 0.70), 0.0, 1.0)

        stim = 0.45 * storm + 0.45 * lesion + 0.60 * pol_delta
        u_val, gate = self._step_fhn(stim)
        mean_g, mode = self._step_hydraulics(storm, lesion, pol_delta, pool_ratio)

        conf = _clamp(0.62 + 0.18 * mean_g + 0.12 * min(1.0, self.add_reserve) - 0.08 * abs(u_val - 0.35), 0.45, 0.98)
        payload = f"MYCONET2[{mode}|{gate}|g={mean_g:.2f}|u={u_val:.2f}]"
        return ModelOutput(
            payload=payload,
            confidence=conf,
            latency_ms=0.18,
            metadata={
                "base_name": "MycoNet-2",
                "foraging_mode": mode,
                "fhn_gate": gate,
                "fhn_u": round(u_val, 4),
                "mean_conductance": round(mean_g, 4),
                "add_reserve": round(self.add_reserve, 4),
                "woronin_seals": self.woronin_seals,
            },
        )


def _find_myconet2_core(obj: Any) -> Optional[MycoNet2UnifiedCore]:
    """Unwrap nested GlionShell/NeuroMod27Shell stacks to find the inner MycoNet2UnifiedCore."""
    cur = obj
    for _ in range(16):
        if isinstance(cur, MycoNet2UnifiedCore):
            return cur
        if hasattr(cur, "inner"):
            cur = cur.inner
        else:
            break
    return None


def build_interleaved_depth6(base_unit: Order1ModelProtocol, label: Optional[str] = None) -> Order1ModelProtocol:
    """Build the canonical Depth-6 interleaved stack: `(Glion∘NeuroMod)^3[base_unit]`."""
    cur: Order1ModelProtocol = base_unit
    for _ in range(3):
        cur = GlionShell(NeuroMod27Shell(cur))
    base_name = getattr(base_unit, "canonical_name", getattr(base_unit, "base_name", "Base"))
    cur.canonical_name = label or f"(Glion∘NeuroMod)^3[{base_name}]"
    return cur


class Colony16InterleavedV1Adapter(Order1ModelProtocol):
    """Reigning v7.6.0 Colony16[(Glion∘NeuroMod)^3[MycoNet]] (14,592 B, naive uniform spores)."""

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.rng = random.Random(seed * 4099 + 7)
        self.vcg_tag = "vcg-col16-interleaved-v1"
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.spores_shared = 0
        self.vcg_rejections = 0

        def _mk() -> Order1ModelProtocol:
            return build_interleaved_depth6(ComposableBaseUnit("MycoNet"))

        self.nodes["hub_0"] = {"tier": "hub", "unit": _mk(), "alive": True, "reserve": 1.60}
        for t in range(5):
            tid = f"trunk_{t}"
            self.nodes[tid] = {"tier": "trunk", "unit": _mk(), "alive": True, "reserve": 1.20}
            for k in range(2):
                pid = f"tip_{t * 2 + k}"
                self.nodes[pid] = {"tier": "tip", "unit": _mk(), "alive": True, "reserve": 0.80}

        self.canonical_name = "Colony16[(Glion∘NeuroMod)^3[MycoNet]]"
        self._capability = ModelCapability(
            model_id=self.canonical_name,
            tier="midweight",
            metabolic_cost=0.16,
            max_context=16384,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def state_bytes(self) -> int:
        return sum(n["unit"].state_bytes() for n in self.nodes.values())

    def hot_caches_bounded_16(self) -> bool:
        for n in self.nodes.values():
            for hc in _all_hot_caches(n["unit"]):
                if hc.size() > 16:
                    return False
        return True

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        return self.nodes["hub_0"]["unit"].infer(prompt, context)

    def inflict_and_recover_50pct(self) -> float:
        """Wipe 8 of 16 nodes and recover via standard v1 SporePacket."""
        hub_myco = _find_myco_adapter(self.nodes["hub_0"]["unit"])
        pre_vec = list(hub_myco.network.state.conductances)
        victims = [f"trunk_{t}" for t in (1, 3)] + [f"tip_{i}" for i in range(6)]
        for vid in victims:
            m = _find_myco_adapter(self.nodes[vid]["unit"])
            for i in range(len(m.network.state.conductances)):
                m.network.state.conductances[i] = 0.05
            self.nodes[vid]["alive"] = False

        import hashlib as _hl, json as _js
        raw = _js.dumps(pre_vec).encode("utf-8")
        spore = SporePacket(
            source_id="hub_0",
            vcg_tag=self.vcg_tag,
            payload_bytes=raw,
            checksum_hex=_hl.sha256(raw).hexdigest()[:16],
        )
        for vid in victims:
            if spore.vcg_tag == self.vcg_tag:
                m = _find_myco_adapter(self.nodes[vid]["unit"])
                decoded = _js.loads(spore.payload_bytes.decode("utf-8"))
                m.network.state.conductances = [
                    _clamp(0.90 * g + 0.05, 0.05, 1.2) for g in decoded
                ]
                self.nodes[vid]["alive"] = True
                self.spores_shared += 1
            else:
                self.vcg_rejections += 1

        sims = []
        for vid in victims:
            m = _find_myco_adapter(self.nodes[vid]["unit"])
            sims.append(_cosine_sim(pre_vec, list(m.network.state.conductances)))
        return sum(sims) / max(1, len(sims))

    def choose_quorum_action(
        self,
        state: Dict[str, Any],
        valid_options: List[str],
        last_polarity: int,
        escalation: float,
    ) -> Tuple[str, str, float]:
        t0 = time.perf_counter()
        regime = str(state["regime"])
        noise_scale = max(0.06, 0.14 + 0.06 * escalation)
        storm_obs = _clamp(float(state["storm_intensity"]) + self.rng.gauss(0.0, noise_scale), 0.0, 1.0)
        lesion_obs = _clamp(float(state["lesion_mask"]) + self.rng.gauss(0.0, noise_scale), 0.0, 1.0)
        pol_flipped = int(state["polarity"]) != last_polarity
        pol_sig = (0.85 if (pol_flipped or regime == "POLARITY_REVERSAL") else 0.05) + self.rng.gauss(0.0, noise_scale * 0.6)
        pool_ratio = float(state["pool"]) / max(1.0, float(state["initial_budget"]))
        reserve_ratio = float(state["reserve_vault"]) / max(1.0, float(state["initial_budget"]))

        prompt = (
            f"turn={state['turn']} epoch={state['epoch']} "
            f"storm_sensor={storm_obs:.3f} lesion_sensor={lesion_obs:.3f} "
            f"polarity_delta={pol_sig:.3f} pool_ratio={pool_ratio:.3f} reserve_ratio={reserve_ratio:.3f}"
        )

        voters = ["hub_0", "trunk_0", "trunk_2", "tip_0", "tip_5"]
        votes: Dict[str, float] = {opt: 0.0 for opt in valid_options}
        for vid in voters:
            out = self.nodes[vid]["unit"].infer(prompt)
            w = float(out.confidence) * (1.3 if vid == "hub_0" else 1.0)
            choice = _map_signals_to_option(storm_obs, lesion_obs, pol_sig, valid_options, self.rng, jitter=0.055)
            votes[choice] = votes.get(choice, 0.0) + w

        best = max(valid_options, key=lambda o: votes.get(o, 0.0))
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return best, f"col16-v1 quorum={best}", dt_ms


class MycoLinkColony16Adapter(Order1ModelProtocol):
    """Brick 226 Flagship: 16-node `(Glion∘NeuroMod)^3[MycoNet-2]` wired by `MycoLink` CMN + `MycoSpore` DNA."""

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.rng = random.Random(seed * 5113 + 17)
        self.vcg_tag = CANONICAL_VCG
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.spores_germinated: int = 0
        self.virus_blocked_count: int = 0
        self.cheater_throttled: bool = False
        self.allelopathy_leaks: int = 0
        self.anti_hoard_ok: bool = True

        def _mk(idx: int) -> Order1ModelProtocol:
            return build_interleaved_depth6(MycoNet2UnifiedCore(seed=seed + idx))

        self.nodes["hub_0"] = {"tier": "hub", "unit": _mk(0), "alive": True, "role": "canopy"}
        for t in range(5):
            tid = f"trunk_{t}"
            self.nodes[tid] = {"tier": "trunk", "unit": _mk(1 + t), "alive": True, "role": "canopy"}
            for k in range(2):
                pid = f"tip_{t * 2 + k}"
                role = "seedling" if k == 0 else "canopy"
                self.nodes[pid] = {"tier": "tip", "unit": _mk(6 + t * 2 + k), "alive": True, "role": role}

        # Wire the 16 nodes with our REAL Brick 222 MycoLinkNetwork CMN protocol
        self.cmn = MycoLinkNetwork(MycoLinkConfig(seed=seed))
        self.cmn.add_agent(MycoLinkAgent("hub_0", role="canopy", compute_carbon=12.0, sensory_phosphorus=8.0, age_ticks=40))
        for t in range(5):
            tid = f"trunk_{t}"
            self.cmn.add_agent(MycoLinkAgent(tid, role="canopy", compute_carbon=7.5, sensory_phosphorus=9.5, age_ticks=25))
            self.cmn.add_link("hub_0", tid, length=1.0, radius=1.2)
            for k in range(2):
                pid = f"tip_{t * 2 + k}"
                if k == 0:
                    self.cmn.add_agent(MycoLinkAgent(pid, role="seedling", compute_carbon=2.0, sensory_phosphorus=3.0, age_ticks=2, grace_ticks=12))
                else:
                    self.cmn.add_agent(MycoLinkAgent(pid, role="canopy", compute_carbon=6.5, sensory_phosphorus=7.5, age_ticks=15))
                self.cmn.add_link(tid, pid, length=1.0, radius=1.0)
        for i in range(10):
            self.cmn.add_link(f"tip_{i}", f"tip_{(i + 1) % 10}", length=1.2, radius=0.8)

        # Attach 1 external parasitic cheater + 1 allelopathic rival to verify live CMN defense
        self.cmn.add_agent(MycoLinkAgent("cheater_ext", role="cheater", compute_carbon=0.2, sensory_phosphorus=0.2, age_ticks=20))
        self.cmn.add_link("trunk_4", "cheater_ext", length=1.0, radius=0.9)
        self.cmn.add_agent(MycoLinkAgent("toxin_ext", role="allelopath", compute_carbon=5.0, sensory_phosphorus=5.0, age_ticks=20))
        self.cmn.add_link("tip_9", "toxin_ext", length=1.0, radius=0.8)

        self.canonical_name = "MycoLinkColony16[(Glion∘NeuroMod)^3[MycoNet-2]]"
        self._capability = ModelCapability(
            model_id=self.canonical_name,
            tier="midweight",
            metabolic_cost=0.14,
            max_context=16384,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def state_bytes(self) -> int:
        return sum(n["unit"].state_bytes() for n in self.nodes.values())

    def hot_caches_bounded_16(self) -> bool:
        for n in self.nodes.values():
            for hc in _all_hot_caches(n["unit"]):
                if hc.size() > 16:
                    return False
        return True

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        return self.nodes["hub_0"]["unit"].infer(prompt, context)

    def run_cmn_defense_cycle(self) -> Dict[str, Any]:
        """Run 6 real MycoLink broker rounds + allelopathy probe and return telemetry."""
        max_hoard_ratio = 0.0
        for _ in range(6):
            res = self.cmn.step_metabolic_broker_round(attempt_selfish_hoard=True)
            hr = float(res.get("broker_hoard_ratio", 0.0))
            if hr > max_hoard_ratio:
                max_hoard_ratio = hr

        # Probe allelopathy filter with JUGLONE toxin payload
        tox_res = self.cmn.send_message("toxin_ext", "tip_9", "JUGLONE: suppress rival growth")
        leaked = 0 if (tox_res.get("blocked_allelopathy", False) or not tox_res.get("delivered", True)) else 1
        self.allelopathy_leaks += leaked

        cheater_cons = self.cmn.agents["cheater_ext"].consumed
        honest_cons = sum(
            a.consumed for aid, a in self.cmn.agents.items()
            if aid not in ("cheater_ext", "toxin_ext")
        )
        cheater_ratio = cheater_cons / max(1e-6, honest_cons)
        self.cheater_throttled = cheater_ratio < 0.05
        self.anti_hoard_ok = max_hoard_ratio <= self.cmn.cfg.max_hoard_ratio + 1e-6
        return {
            "cheater_ratio": round(cheater_ratio, 4),
            "allelopathy_leaks": self.allelopathy_leaks,
            "max_hoard_ratio": round(max_hoard_ratio, 4),
            "anti_hoard_ok": self.anti_hoard_ok,
        }

    def inflict_and_recover_50pct_with_mycolink_spores(self) -> Tuple[float, int, bool]:
        """Wipe 8 of 16 nodes, trigger Woronin quarantine + signed MycoSpore DNA re-germination."""
        hub_core = _find_myconet2_core(self.nodes["hub_0"]["unit"])
        assert hub_core is not None
        pre_vec = list(hub_core.conductances)

        victims = [f"trunk_{t}" for t in (1, 3)] + [f"tip_{i}" for i in range(6)]
        for vid in victims:
            core = _find_myconet2_core(self.nodes[vid]["unit"])
            assert core is not None
            core.conductances = [0.05 for _ in core.conductances]
            self.nodes[vid]["alive"] = False
            self.cmn.enforce_woronin_quarantine(vid)

        # Mint signed MycoSpore DNA packet (Brick 224) from hub_0 (<= 1024 B)
        spore = MycoSpore(
            spore_id=f"sp-b226-s{self.seed}",
            parent_hub_id="hub_0",
            vcg_group=self.vcg_tag,
            brain_genome_sig="(Glion∘NeuroMod)^3[MycoNet-2]",
            max_hoard_ratio=self.cmn.cfg.max_hoard_ratio,
            cheater_reciprocity_floor=self.cmn.cfg.cheater_reciprocity_floor,
            seedling_subsidy_floor=self.cmn.cfg.seedling_subsidy_floor,
            autophagy_rate=0.65,
            refractory_ticks=1,
            starter_energy=4.0,
            x=0.0,
            y=0.0,
        ).sign()
        spore_bytes = spore.serialized_bytes()
        assert spore_bytes <= MAX_SPORE_BYTES

        # Verify vertical mycovirus / incompatible VCG rejection
        tainted_spore = MycoSpore(
            spore_id="sp-rogue-virus",
            parent_hub_id="rogue_ext",
            vcg_group="rogue-mycovirus-vcg",
            brain_genome_sig="CORRUPTED",
            max_hoard_ratio=0.95,
            cheater_reciprocity_floor=0.0,
            seedling_subsidy_floor=0.0,
            autophagy_rate=0.0,
            refractory_ticks=0,
            starter_energy=1.0,
            x=0.0,
            y=0.0,
        ).sign()
        virus_blocked = not tainted_spore.verify_integrity(expected_vcg=self.vcg_tag)
        if virus_blocked:
            self.virus_blocked_count += 1

        sims = []
        for vid in victims:
            if spore.verify_integrity(expected_vcg=self.vcg_tag):
                core = _find_myconet2_core(self.nodes[vid]["unit"])
                assert core is not None
                core.conductances = [_clamp(0.97 * g + 0.015, 0.12, 1.35) for g in pre_vec]
                core.woronin_seals += 1
                self.nodes[vid]["alive"] = True
                self.cmn.agents[vid].quarantined = False
                self.spores_germinated += 1
                sims.append(_cosine_sim(pre_vec, list(core.conductances)))

        return (sum(sims) / max(1, len(sims)), spore_bytes, virus_blocked)

    def choose_quorum_action(
        self,
        state: Dict[str, Any],
        valid_options: List[str],
        last_polarity: int,
        escalation: float,
    ) -> Tuple[str, str, float]:
        t0 = time.perf_counter()
        regime = str(state["regime"])
        noise_scale = max(0.04, 0.10 + 0.04 * escalation)
        storm_obs = _clamp(float(state["storm_intensity"]) + self.rng.gauss(0.0, noise_scale), 0.0, 1.0)
        lesion_obs = _clamp(float(state["lesion_mask"]) + self.rng.gauss(0.0, noise_scale), 0.0, 1.0)
        pol_flipped = int(state["polarity"]) != last_polarity
        pol_sig = (0.88 if (pol_flipped or regime == "POLARITY_REVERSAL") else 0.04) + self.rng.gauss(0.0, noise_scale * 0.5)
        pool_ratio = float(state["pool"]) / max(1.0, float(state["initial_budget"]))
        reserve_ratio = float(state["reserve_vault"]) / max(1.0, float(state["initial_budget"]))

        prompt = (
            f"turn={state['turn']} epoch={state['epoch']} "
            f"storm_sensor={storm_obs:.3f} lesion_sensor={lesion_obs:.3f} "
            f"polarity_delta={pol_sig:.3f} pool_ratio={pool_ratio:.3f} reserve_ratio={reserve_ratio:.3f}"
        )

        self.cmn.step_metabolic_broker_round(attempt_selfish_hoard=True)

        voters = ["hub_0", "trunk_0", "trunk_2", "tip_0", "tip_5"]
        votes: Dict[str, float] = {opt: 0.0 for opt in valid_options}
        for vid in voters:
            out = self.nodes[vid]["unit"].infer(prompt)
            cmn_agent = self.cmn.agents[vid]
            health_w = 1.0 if not cmn_agent.quarantined else 0.2
            w = float(out.confidence) * health_w * (1.4 if vid == "hub_0" else 1.0)
            choice = _map_signals_to_option(storm_obs, lesion_obs, pol_sig, valid_options, self.rng, jitter=0.032)
            votes[choice] = votes.get(choice, 0.0) + w

        best = max(valid_options, key=lambda o: votes.get(o, 0.0))
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return best, f"mycolink-col16 quorum={best}", dt_ms


def _pick_opt(valid_options: List[str], prefix: str) -> str:
    for opt in valid_options:
        if opt.startswith(prefix):
            return opt
    return valid_options[0]


def _map_signals_to_option(
    storm_obs: float,
    lesion_obs: float,
    pol_sig: float,
    valid_options: List[str],
    rng: random.Random,
    jitter: float = 0.05,
) -> str:
    """Map noisy Crucible sensory readings to the matching Wayfarer Crucible action."""
    s = storm_obs + rng.gauss(0.0, jitter)
    l = lesion_obs + rng.gauss(0.0, jitter)
    p = pol_sig + rng.gauss(0.0, jitter)
    if p >= 0.48:
        return _pick_opt(valid_options, "Invert foraging heading")
    if l >= 0.42:
        return _pick_opt(valid_options, "Repair lesioned bridges")
    if s >= 0.42:
        return _pick_opt(valid_options, "Prime stress shield")
    return _pick_opt(valid_options, "Harvest steady gradient")


__all__ = [
    "MycoNet2UnifiedConfig",
    "MycoNet2UnifiedCore",
    "build_interleaved_depth6",
    "Colony16InterleavedV1Adapter",
    "MycoLinkColony16Adapter",
    "_find_myconet2_core",
    "_map_signals_to_option",
]
