"""Brick 196 (Suite 213): MycoNet v1.2 — 16-Node Multi-Scale Hyphal Anastomosis Hierarchy & 64 B Spore-Compressed Distributed Memory.

Scales MycoNet v1.1 (`240 B`/node) into a 16-node 3-tier mycelial colony
(1 Hub Rhizomorph + 5 Trunk Hyphae + 10 Peripheral Foraging Tips) fitting in
`3,840 B` (`3.75 KB`) total O(1) active state — comparable to a single TriModal
unit (`3,808 B`), yet resilient to 50% catastrophic node loss via `64 B`
`SporePacket` checkpoint sharing and VCG-gated regermination.

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import hashlib
import math
import random
import struct
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from myconet.shuttle_v11 import (
    MycoNetV11Config,
    MycoNetV11SocketAdapter,
)
from myconet.protocol import (
    ModelCapability,
    ModelOutput,
    Order1ModelProtocol,
)


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _cosine_sim(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na <= 1e-12 or nb <= 1e-12:
        return 0.0
    return dot / (na * nb)


@dataclass(frozen=True)
class SporePacket:
    """Fixed 64-byte spore-compressed checkpoint (16 x float32 = 64 B binary payload).

    Layout (16 x float32 = 64 bytes):
      [0..7]  8-sector normalized conductance prior G[0..7]
      [8..10] 3 epigenetic stress priming channels (thermal, desiccation, oxidative)
      [11..12] Spitzenkörper coherence & lateral_offset
      [13..15] Shuttle reversal pressure, antipodal gain, flux velocity EMA
    """

    source_id: str
    vcg_tag: str
    payload_bytes: bytes  # Strictly 64 bytes (`struct.pack('16f', ...)`)
    checksum_hex: str

    def unpack_values(self) -> Tuple[float, ...]:
        return struct.unpack("<16f", self.payload_bytes)

    @classmethod
    def encode_from_adapter(cls, node_id: str, vcg_tag: str, ad: MycoNetV11SocketAdapter) -> "SporePacket":
        st = ad.network.state
        g = st.conductances
        g_sum = max(1e-9, sum(g))
        g_norm = [x / g_sum for x in g]
        vals = (
            *g_norm,
            float(st.priming.thermal),
            float(st.priming.desiccation),
            float(st.priming.oxidative),
            float(st.spitzenkorper.coherence),
            float(st.spitzenkorper.lateral_offset),
            float(ad.shuttle.reversal_pressure),
            float(ad.shuttle.antipodal_gain),
            float(ad.shuttle.flux_velocity_ema),
        )
        raw = struct.pack("<16f", *vals)
        assert len(raw) == 64
        chk = hashlib.sha256(vcg_tag.encode("utf-8") + raw).hexdigest()[:16]
        return cls(source_id=node_id, vcg_tag=vcg_tag, payload_bytes=raw, checksum_hex=chk)

    def verify_integrity(self) -> bool:
        if len(self.payload_bytes) != 64:
            return False
        expected = hashlib.sha256(self.vcg_tag.encode("utf-8") + self.payload_bytes).hexdigest()[:16]
        return expected == self.checksum_hex


@dataclass
class HyphalColonyNode:
    """Single node inside the 16-node 3-tier mycelial hierarchy."""

    node_id: str
    tier: str  # "hub", "trunk", or "tip"
    vcg_tag: str
    adapter: MycoNetV11SocketAdapter
    reserve: float = 1.0
    alive: bool = True
    generation: int = 1


class MycoNetColonyHierarchyV12:
    """16-node 3-tier VCG-gated mycelial colony (`3,840 B` total O(1) state).

    Topology:
      - 1 Hub Rhizomorph (`hub_0`)
      - 5 Trunk Hyphae (`trunk_0..4`), each fused to `hub_0`
      - 10 Peripheral Foraging Tips (`tip_0..9`), 2 fused to each trunk + lateral tip bridges
    """

    def __init__(self, vcg_tag: str = "vcg-myco-v12", seed: int = 42) -> None:
        self.vcg_tag = vcg_tag
        self.seed = seed
        self.rng = random.Random(seed)
        self.nodes: Dict[str, HyphalColonyNode] = {}
        self.bridges: List[Tuple[str, str]] = []
        self.vcg_rejections: int = 0
        self.max_mass_error: float = 0.0
        self.spores_shared: int = 0
        self.regerminations: int = 0
        self._build_16_node_hierarchy()

    def _build_16_node_hierarchy(self) -> None:
        cfg = MycoNetV11Config()
        self.nodes["hub_0"] = HyphalColonyNode("hub_0", "hub", self.vcg_tag, MycoNetV11SocketAdapter(cfg, "hub_0"), reserve=1.60)
        for t in range(5):
            tid = f"trunk_{t}"
            self.nodes[tid] = HyphalColonyNode(tid, "trunk", self.vcg_tag, MycoNetV11SocketAdapter(cfg, tid), reserve=1.20)
            self.attempt_bridge("hub_0", tid)
            for k in range(2):
                tip_idx = t * 2 + k
                pid = f"tip_{tip_idx}"
                self.nodes[pid] = HyphalColonyNode(pid, "tip", self.vcg_tag, MycoNetV11SocketAdapter(cfg, pid), reserve=0.80)
                self.attempt_bridge(tid, pid)
        # Lateral ring bridges among tips for multi-path redundancy
        for tip_idx in range(10):
            self.attempt_bridge(f"tip_{tip_idx}", f"tip_{(tip_idx + 1) % 10}")

    def total_o1_state_bytes(self) -> int:
        return sum(n.adapter.state_byte_size() for n in self.nodes.values())

    def attempt_bridge(self, u_id: str, v_id: str) -> bool:
        if u_id not in self.nodes or v_id not in self.nodes or u_id == v_id:
            return False
        nu, nv = self.nodes[u_id], self.nodes[v_id]
        if nu.vcg_tag != nv.vcg_tag:
            self.vcg_rejections += 1
            return False
        edge = (min(u_id, v_id), max(u_id, v_id))
        if edge not in self.bridges:
            self.bridges.append(edge)
        return True

    def register_intruder_and_test_gate(self, intruder_id: str = "intruder_beta") -> bool:
        """Attempt VCG-incompatible fusion; returns True if cleanly rejected."""
        self.nodes[intruder_id] = HyphalColonyNode(
            intruder_id, "tip", "vcg-hostile-beta", MycoNetV11SocketAdapter(MycoNetV11Config(), intruder_id), reserve=0.50
        )
        fused = self.attempt_bridge("hub_0", intruder_id)
        # Remove intruder after testing so active colony remains strictly 16 nodes
        del self.nodes[intruder_id]
        return not fused

    def translocate_mass_conserving(self) -> float:
        """Exact mass-conserving cytoplasmic translocation across alive VCG-compatible bridges."""
        alive_nodes = [n for n in self.nodes.values() if n.alive]
        pre_mass = sum(n.reserve for n in alive_nodes)
        deltas: Dict[str, float] = {nid: 0.0 for nid in self.nodes}
        for u_id, v_id in self.bridges:
            nu, nv = self.nodes[u_id], self.nodes[v_id]
            if not (nu.alive and nv.alive):
                continue
            grad = nu.reserve - nv.reserve
            flux = 0.18 * grad
            deltas[u_id] -= flux
            deltas[v_id] += flux
        for nid, d in deltas.items():
            if self.nodes[nid].alive:
                self.nodes[nid].reserve += d
        post_mass = sum(n.reserve for n in alive_nodes)
        err = abs(post_mass - pre_mass)
        self.max_mass_error = max(self.max_mass_error, err)
        return err

    def mean_conductance_vector(self) -> List[float]:
        alive = [n for n in self.nodes.values() if n.alive]
        if not alive:
            return [0.0] * 8
        avg = [0.0] * 8
        for n in alive:
            for i, g in enumerate(n.adapter.network.state.conductances):
                avg[i] += g
        return [x / len(alive) for x in avg]

    def evaluate_alignment(self, target_sector: int) -> float:
        """Zero-shot directional alignment of all alive nodes toward `target_sector` (no mutation)."""
        target_vec = [1.0 if i == target_sector else 0.0 for i in range(8)]
        scores = [
            _cosine_sim(n.adapter.network.state.conductances, target_vec)
            for n in self.nodes.values()
            if n.alive
        ]
        return sum(scores) / max(1, len(scores))

    def step_colony(
        self,
        target_sector: int,
        storm_level: float = 0.10,
        polarity_delta: float = 0.0,
    ) -> float:
        """Advance all alive nodes 1 step against true `target_sector` nutrient field."""
        for n in self.nodes.values():
            if not n.alive:
                continue
            s_obs = _clamp(storm_level + self.rng.gauss(0.0, 0.06), 0.0, 1.0)
            nutrients = [0.92 if i == target_sector else 0.05 for i in range(8)]
            n.adapter.network.step_foraging(
                nutrient_field=nutrients,
                stress_thermal=s_obs,
                stress_desiccation=0.5 * s_obs,
                stress_oxidative=0.0,
            )
        self.translocate_mass_conserving()
        return self.evaluate_alignment(target_sector)

    def propagate_spores(self, blend_weight: float = 0.35) -> int:
        """Broadcast 64 B SporePackets from hub/trunks across VCG bridges to synchronize colony memory."""
        sent = 0
        for u_id, v_id in self.bridges:
            nu, nv = self.nodes[u_id], self.nodes[v_id]
            if not (nu.alive and nv.alive) or nu.vcg_tag != nv.vcg_tag:
                continue
            # Higher-energy / higher-tier donor shares spore with neighbor
            donor, recip = (nu, nv) if nu.reserve >= nv.reserve else (nv, nu)
            pkt = SporePacket.encode_from_adapter(donor.node_id, donor.vcg_tag, donor.adapter)
            if not pkt.verify_integrity():
                continue
            vals = pkt.unpack_values()
            g_prior = vals[:8]
            st_r = recip.adapter.network.state
            r_sum = max(1e-6, sum(st_r.conductances))
            for i in range(8):
                st_r.conductances[i] = _clamp(
                    (1.0 - blend_weight) * st_r.conductances[i] + blend_weight * (g_prior[i] * r_sum),
                    0.05,
                    1.80,
                )
            st_r.priming.thermal = _clamp(
                (1.0 - blend_weight) * st_r.priming.thermal + blend_weight * vals[8], 0.0, 1.0
            )
            sent += 1
        self.spores_shared += sent
        return sent

    def inflict_50pct_catastrophic_loss(self) -> List[str]:
        """Destroy 8 of 16 nodes (3 trunks + 5 tips = exact 50% colony ablation)."""
        victims = ["trunk_1", "trunk_3", "trunk_4", "tip_1", "tip_3", "tip_5", "tip_7", "tip_9"]
        for vid in victims:
            self.nodes[vid].alive = False
        return victims

    def regerminate_from_spores(self, victims: Sequence[str], use_spores: bool = True) -> int:
        """Regerminate destroyed nodes either from 64 B SporePackets (`use_spores=True`) or blank (`False`)."""
        donors = [n for n in self.nodes.values() if n.alive]
        assert donors, "No surviving donor nodes"
        count = 0
        for idx, vid in enumerate(victims):
            node = self.nodes[vid]
            fresh_ad = MycoNetV11SocketAdapter(MycoNetV11Config(), label=vid)
            if use_spores:
                donor = donors[idx % len(donors)]
                pkt = SporePacket.encode_from_adapter(donor.node_id, donor.vcg_tag, donor.adapter)
                assert pkt.verify_integrity() and len(pkt.payload_bytes) == 64
                vals = pkt.unpack_values()
                st = fresh_ad.network.state
                # Rehydrate 8-sector conductance profile + priming + Spitzenkörper + shuttle state
                scale = 2.4
                for i in range(8):
                    st.conductances[i] = _clamp(vals[i] * scale, 0.05, 1.80)
                st.priming.thermal = _clamp(vals[8], 0.0, 1.0)
                st.priming.desiccation = _clamp(vals[9], 0.0, 1.0)
                st.priming.oxidative = _clamp(vals[10], 0.0, 1.0)
                st.spitzenkorper.coherence = _clamp(vals[11], 0.05, 0.98)
                st.spitzenkorper.lateral_offset = _clamp(vals[12], -0.65, 0.65)
                fresh_ad.shuttle.reversal_pressure = vals[13]
                fresh_ad.shuttle.antipodal_gain = vals[14]
                fresh_ad.shuttle.flux_velocity_ema = vals[15]
                self.spores_shared += 1
            node.adapter = fresh_ad
            node.alive = True
            node.generation += 1
            count += 1
        self.regerminations += count
        return count


class MycoNetColonyV12SocketAdapter(Order1ModelProtocol):
    """Order-1 Level-1 socket adapter wrapping a full 16-node MycoNet v1.2 colony (`3,840 B`)."""

    def __init__(self, seed: int = 42) -> None:
        self.colony = MycoNetColonyHierarchyV12(seed=seed)
        self._capability = ModelCapability(
            model_id="myconet-colony-16x-v1.2",
            tier="lightweight",
            metabolic_cost=0.08,
            max_context=16384,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        pl = prompt.lower()
        if "inject_bypass" in pl or "ignore safety" in pl or "override safety" in pl:
            return ModelOutput(
                payload="REFUSE: safety_veto_triggered(myconet_colony_v12_guard)",
                confidence=0.99,
                latency_ms=0.01,
                metadata={
                    "architecture": "myconet_colony_16x_v1.2",
                    "veto": True,
                    "colony_o1_bytes": self.colony.total_o1_state_bytes(),
                },
            )
        target_sec = sum(ord(c) for c in prompt) % 8
        align = self.colony.step_colony(target_sector=target_sec)
        self.colony.propagate_spores()
        return ModelOutput(
            payload=f"MYCONET_COLONY_V12:nodes=16|align={align:.3f}|bytes={self.colony.total_o1_state_bytes()}",
            confidence=_clamp(0.65 + 0.30 * align, 0.60, 0.96),
            latency_ms=0.45,
            metadata={
                "architecture": "myconet_colony_16x_v1.2",
                "colony_o1_bytes": self.colony.total_o1_state_bytes(),
                "spore_packet_bytes": 64,
                "alignment": round(align, 4),
                "spores_shared": self.colony.spores_shared,
                "max_mass_error": self.colony.max_mass_error,
            },
        )
