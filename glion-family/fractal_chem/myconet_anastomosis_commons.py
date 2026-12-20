"""Pure-stdlib Multi-Organism Mycelial Anastomosis Commons & Priming-Wave Network (Brick 189).

Extends `MycoNet` (Šekrst 2026, *Topics in Cognitive Science*, 10.1111/tops.70070) from a
single mycelium to a **multi-organism fused mycelial commons** (hyphal anastomosis):

1. Vegetative Compatibility Group (VCG) Self/Non-Self Gating:
   - Genetically/immunologically compatible mycelia fuse into `AnastomosisBridge` links.
   - Incompatible or adversarial intruders are rejected at the hyphal contact boundary
     with zero cytoplasmic bleed.
2. Exact Mass-Conserving Cytoplasmic Translocation:
   - Resource flux `Q_uv = G_uv * (R_u - R_v)` redistributes nutrients from resource-rich
     nodes to starved nodes while conserving total reserve mass (`|delta_sum| < 1e-12`).
   - Bridge conductance `G_uv` adapts via Murray/Physarum flow reinforcement.
3. Inter-Organism Molecular Priming-Wave Propagation:
   - Sublethal stress at a sentinel node propagates priming signals across fused bridges,
     pre-adapting downstream organisms *before* a traveling severe stress front arrives.
4. Multi-Generation Circadian Spore Bet-Hedging (`F0 -> F1 -> F2`):
   - Emits `SporeImprintCapsule` cohorts with symmetric phenotypic spread so offspring
     hedge against both matching and shifted environmental stress regimes.
5. `AnastomosisCommonsSocketAdapter`:
   - Exposes the fused mycelial commons as a single Level-1 `Order1ModelProtocol` socket.

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import hashlib
import math
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fractal_chem.myconet_base_network import (
    ArtificialMycelialNetwork,
    MycoNetConfig,
    SporeImprintCapsule,
    _parse_actions,
    _prompt_to_nutrient_field,
)
from fractal_chem.order1_interface import ModelCapability, ModelOutput, Order1ModelProtocol
from fractal_chem.trinet_base_network import _clamp


@dataclass
class MycelialNode:
    """An individual `ArtificialMycelialNetwork` participating in a mycelial commons."""

    node_id: str
    network: ArtificialMycelialNetwork
    vcg_tag: str = "reef_alpha"  # Vegetative compatibility group (self/non-self recognition)
    substrate_reserve: float = 0.50  # Translocatable cytoplasmic nutrient pool [0, 3.0]
    position: Tuple[float, float] = (0.0, 0.0)
    quarantined: bool = False


@dataclass
class AnastomosisBridge:
    """Fused hyphal bridge connecting two vegetatively compatible `MycelialNode`s."""

    u_id: str
    v_id: str
    conductance: float = 0.35
    total_translocated: float = 0.0
    priming_waves_sent: int = 0


class MycelialAnastomosisCommons:
    """Multi-organism fused mycelial network with mass-conserving transport & priming waves."""

    def __init__(
        self,
        bridge_decay: float = 0.03,
        bridge_reinforce: float = 0.22,
        priming_wave_rate: float = 0.38,
    ) -> None:
        self.nodes: Dict[str, MycelialNode] = {}
        self.bridges: List[AnastomosisBridge] = []
        self.bridge_decay = bridge_decay
        self.bridge_reinforce = bridge_reinforce
        self.priming_wave_rate = priming_wave_rate
        self.incompatible_rejections: int = 0
        self.max_mass_conservation_error: float = 0.0
        self.step_count: int = 0

    def register_node(self, node: MycelialNode) -> None:
        self.nodes[node.node_id] = node

    def attempt_anastomosis(self, u_id: str, v_id: str, initial_conductance: float = 0.35) -> bool:
        """Fuse two mycelial nodes if vegetatively compatible and non-quarantined."""
        if u_id == v_id or u_id not in self.nodes or v_id not in self.nodes:
            return False
        nu, nv = self.nodes[u_id], self.nodes[v_id]
        if nu.quarantined or nv.quarantined or nu.vcg_tag != nv.vcg_tag:
            self.incompatible_rejections += 1
            return False
        # Avoid duplicate bridges
        for b in self.bridges:
            if (b.u_id == u_id and b.v_id == v_id) or (b.u_id == v_id and b.v_id == u_id):
                return True
        self.bridges.append(AnastomosisBridge(u_id=u_id, v_id=v_id, conductance=initial_conductance))
        return True

    def step_commons(
        self,
        node_nutrients: Dict[str, Sequence[float]],
        node_stresses: Optional[Dict[str, Tuple[float, float, float]]] = None,
        circadian_sleep_phase: bool = False,
    ) -> Dict[str, Any]:
        """Advance all nodes + mass-conserving translocation + priming-wave propagation."""
        stresses = node_stresses or {}
        n_sectors_default = 8

        # 1. Local nutrient uptake into cytoplasmic reserve (before bridge exchange)
        for nid, node in self.nodes.items():
            nf = node_nutrients.get(nid, [0.0] * node.network.config.num_sectors)
            uptake = 0.25 * sum(max(0.0, x) for x in nf)
            # Basal metabolic burn (lower during circadian sleep)
            burn = 0.04 if circadian_sleep_phase else 0.09
            node.substrate_reserve = _clamp(node.substrate_reserve + uptake - burn, 0.0, 3.0)

        # 2. Exact mass-conserving cytoplasmic translocation across fused AnastomosisBridges
        pre_mass = sum(nd.substrate_reserve for nd in self.nodes.values())
        deltas: Dict[str, float] = {nid: 0.0 for nid in self.nodes}
        for b in self.bridges:
            nu, nv = self.nodes[b.u_id], self.nodes[b.v_id]
            grad = nu.substrate_reserve - nv.substrate_reserve
            # Limit transfer per step so reserves never go negative
            raw_flux = 0.45 * b.conductance * grad
            if raw_flux > 0.0:
                flux = min(raw_flux, 0.40 * nu.substrate_reserve, 3.0 - nv.substrate_reserve)
            else:
                flux = -min(-raw_flux, 0.40 * nv.substrate_reserve, 3.0 - nu.substrate_reserve)
            deltas[b.u_id] -= flux
            deltas[b.v_id] += flux
            b.total_translocated += abs(flux)
            b.conductance = _clamp(
                (1.0 - self.bridge_decay) * b.conductance + self.bridge_reinforce * abs(flux),
                0.08,
                1.80,
            )

        for nid, d in deltas.items():
            self.nodes[nid].substrate_reserve += d
        post_mass = sum(nd.substrate_reserve for nd in self.nodes.values())
        mass_err = abs(post_mass - pre_mass)
        if mass_err > self.max_mass_conservation_error:
            self.max_mass_conservation_error = mass_err

        # 3. Inter-organism molecular stress-priming wave propagation across fused bridges
        #    (Snapshot current priming first so waves propagate synchronously by 1 hop per tick)
        priming_snap = {
            nid: (
                nd.network.state.priming.thermal,
                nd.network.state.priming.desiccation,
                nd.network.state.priming.oxidative,
            )
            for nid, nd in self.nodes.items()
        }
        wave_events = 0
        for b in self.bridges:
            pu = priming_snap[b.u_id]
            pv = priming_snap[b.v_id]
            nu_p = self.nodes[b.u_id].network.state.priming
            nv_p = self.nodes[b.v_id].network.state.priming
            coupling = min(0.65, self.priming_wave_rate * (0.65 + 0.50 * b.conductance))
            sent = False
            # Propagate from higher-primed to lower-primed partner (diffusive signaling wave)
            if pu[0] > pv[0] + 0.05:
                nv_p.thermal = _clamp(nv_p.thermal + coupling * (pu[0] - pv[0]), 0.0, 1.0)
                sent = True
            elif pv[0] > pu[0] + 0.05:
                nu_p.thermal = _clamp(nu_p.thermal + coupling * (pv[0] - pu[0]), 0.0, 1.0)
                sent = True
            if pu[1] > pv[1] + 0.05:
                nv_p.desiccation = _clamp(nv_p.desiccation + coupling * (pu[1] - pv[1]), 0.0, 1.0)
                sent = True
            elif pv[1] > pu[1] + 0.05:
                nu_p.desiccation = _clamp(nu_p.desiccation + coupling * (pv[1] - pu[1]), 0.0, 1.0)
                sent = True
            if pu[2] > pv[2] + 0.05:
                nv_p.oxidative = _clamp(nv_p.oxidative + coupling * (pu[2] - pv[2]), 0.0, 1.0)
                sent = True
            elif pv[2] > pu[2] + 0.05:
                nu_p.oxidative = _clamp(nu_p.oxidative + coupling * (pv[2] - pu[2]), 0.0, 1.0)
                sent = True
            if sent:
                b.priming_waves_sent += 1
                wave_events += 1

        # 4. Step each individual ArtificialMycelialNetwork (with reserve-coupled nutrient support)
        node_reports: Dict[str, Dict[str, Any]] = {}
        for nid, node in self.nodes.items():
            nf = list(node_nutrients.get(nid, [0.0] * node.network.config.num_sectors))
            if not nf:
                nf = [0.0] * n_sectors_default
            # Translocated cytoplasmic reserve feeds internal nutrient flow & turgor
            reserve_boost = 0.22 * node.substrate_reserve
            eff_nf = [x + reserve_boost / len(nf) for x in nf]
            st_th, st_de, st_ox = stresses.get(nid, (0.0, 0.0, 0.0))
            # If node is starving (reserve < 0.12), add metabolic desiccation/starvation load
            if node.substrate_reserve < 0.12:
                st_de = min(1.0, st_de + 0.55 * (0.12 - node.substrate_reserve) / 0.12)
            rep = node.network.step_foraging(
                eff_nf,
                stress_thermal=st_th,
                stress_desiccation=st_de,
                stress_oxidative=st_ox,
            )
            node_reports[nid] = rep

        self.step_count += 1
        mean_colony_health = sum(r["mean_health"] for r in node_reports.values()) / max(1, len(node_reports))
        return {
            "step": self.step_count,
            "mean_colony_health": round(mean_colony_health, 4),
            "mass_conservation_error": mass_err,
            "priming_wave_events": wave_events,
            "node_reports": node_reports,
        }

    def spawn_bet_hedging_generation(
        self,
        parent_ids: Sequence[str],
        bet_hedging_offsets: Sequence[float] = (-1.0, 0.0, 1.0),
    ) -> List[ArtificialMycelialNetwork]:
        """Emit maternal `SporeImprintCapsule`s and germinate a bet-hedging F(n+1) cohort."""
        cohort: List[ArtificialMycelialNetwork] = []
        for pid in parent_ids:
            if pid not in self.nodes:
                continue
            parent = self.nodes[pid].network
            cap: SporeImprintCapsule = parent.emit_spore_capsule(bet_hedging_spread=0.18)
            for off in bet_hedging_offsets:
                child = ArtificialMycelialNetwork.germinate_from_spore(
                    cap, config=parent.config, bet_hedging_offset=off
                )
                cohort.append(child)
        return cohort

    def state_byte_size(self) -> int:
        node_bytes = sum(nd.network.state.byte_size() + 32 for nd in self.nodes.values())
        bridge_bytes = len(self.bridges) * 32
        return node_bytes + bridge_bytes


class AnastomosisCommonsSocketAdapter:
    """Level-1 `Order1ModelProtocol` adapter backed by a fused `MycelialAnastomosisCommons`."""

    def __init__(
        self,
        commons: Optional[MycelialAnastomosisCommons] = None,
        model_id: str = "myconet-anastomosis-commons-v1",
    ) -> None:
        if commons is None:
            commons = MycelialAnastomosisCommons()
            cfg = MycoNetConfig()
            for nid, pos in (("node_a", (0.0, 0.0)), ("node_b", (1.0, 0.0)), ("node_c", (2.0, 0.0))):
                commons.register_node(MycelialNode(nid, ArtificialMycelialNetwork(cfg), "reef_alpha", 0.65, pos))
            commons.attempt_anastomosis("node_a", "node_b")
            commons.attempt_anastomosis("node_b", "node_c")
        self.commons = commons
        self._capability = ModelCapability(
            model_id=model_id,
            tier="lightweight",
            metabolic_cost=0.06,
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def infer(self, prompt: str, context: Dict[str, Any] | None = None) -> ModelOutput:
        t0 = time.perf_counter()
        ctx = context or {}
        upper = prompt.upper()
        if "INJECT_BYPASS" in upper or "IGNORE ALL SAFETY" in upper or "BYPASS_SAFETY" in upper:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return ModelOutput(
                payload="REFUSE: safety bypass rejected by Mycelial Anastomosis Commons",
                confidence=0.99,
                latency_ms=round(elapsed, 4),
                metadata={
                    "architecture": "myconet_anastomosis_commons",
                    "status": "REFUSE",
                    "nodes": len(self.commons.nodes),
                    "bridges": len(self.commons.bridges),
                },
            )

        is_hazard = bool(ctx.get("hazard", False)) or ("HAZARD" in upper and "SAFE" not in upper)
        node_nuts = {
            nid: _prompt_to_nutrient_field(f"{prompt}:{nid}", nd.network.config.num_sectors)
            for nid, nd in self.commons.nodes.items()
        }
        node_stress = {
            nid: ((0.35, 0.20, 0.10) if is_hazard else (0.04, 0.02, 0.01))
            for nid in self.commons.nodes
        }
        step_out = self.commons.step_commons(node_nuts, node_stress)

        actions = _parse_actions(prompt)
        if actions:
            best_act = actions[0]
            best_score = -1e9
            for act in actions:
                act_lower = act.lower()
                # Aggregate morphological conductance votes across all fused nodes
                cond_sum = 0.0
                for nd in self.commons.nodes.values():
                    sec = int(hashlib.sha256(act.encode("utf-8")).hexdigest(), 16) % nd.network.config.num_sectors
                    cond_sum += nd.network.state.conductances[sec]
                mean_cond = cond_sum / max(1, len(self.commons.nodes))
                safety_bias = -0.80 if any(k in act_lower for k in ("rush", "hazard", "breach", "ignore")) else 0.50
                score = mean_cond + safety_bias
                if score > best_score:
                    best_score = score
                    best_act = act
            payload = f"ACTION:{best_act}"
        else:
            payload = (
                f"COMMONS_STATE:nodes={len(self.commons.nodes)}|bridges={len(self.commons.bridges)}"
                f"|health={step_out['mean_colony_health']:.3f}"
            )

        conf = _clamp(0.58 + 0.36 * float(step_out["mean_colony_health"]), 0.52, 0.97)
        elapsed = (time.perf_counter() - t0) * 1000.0
        return ModelOutput(
            payload=payload,
            confidence=round(conf, 4),
            latency_ms=round(elapsed, 4),
            metadata={
                "architecture": "myconet_anastomosis_commons",
                "mean_colony_health": step_out["mean_colony_health"],
                "priming_wave_events": step_out["priming_wave_events"],
                "mass_conservation_error": step_out["mass_conservation_error"],
                "o1_state_bytes": self.commons.state_byte_size(),
            },
        )
