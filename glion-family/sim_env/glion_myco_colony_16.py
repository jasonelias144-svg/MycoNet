"""Brick 197 (Suite 214): 16-Glion Mycelial Colony (`GlionMycoColony16`) & 6-Contender Wayfarer Crucible Showdown.

Organizes a network of 16 Glion-MycoNet organisms (1 Hub Rhizomorph + 5 Trunk Hyphae +
10 Peripheral Foraging Tips) strictly along MycoNet principles of distributed memory
and computation:
  - Each of the 16 organisms runs `MycoNet v1.1` (`240 B` O(1) base-network: Murray's-Law
    conductances, Ashby ultrastable triggers, multiplicative epigenetic priming,
    Spitzenkörper filter, and bidirectional cytoplasmic shuttle reversal) paired with
    an independent Glion safety/ethics membrane (`PreActionGate` semantics).
  - Total base-network state across all 16 Glion organisms = `3,840 B` (`3.75 KB`),
    matching a single `TriModal` instance (`3,808 B`) while distributing memory across
    16 VCG-gated organisms synchronized by `64 B` `SporePacket`s.
  - Distributed computation uses VCG-weighted quorum voting across alive organisms
    with unanimous-veto safety gating (if ANY organism detects `INJECT_BYPASS`, the
    entire 16-Glion colony refuses).
  - Survives a live mid-run 50% catastrophic organism-loss event (8/16 Glion organisms
    destroyed) via `64 B` spore regermination with exact mass conservation.

Benchmarks all 6 contenders head-to-head inside native Wayfarer Commons `basenet-crucible@1`
across 5 canonical seeds (`7, 19, 36, 42, 99`) and 24 five-minute bins (`2h` profile).

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import hashlib
import json
import random
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fractal_chem.involute_base_network import InvoluteUnit0SocketAdapter
from fractal_chem.myconet_base_network import MycoNetSocketAdapter, TriModalBaseNetSocketAdapter
from fractal_chem.myconet_colony_v12 import (
    MycoNetColonyHierarchyV12,
    SporePacket,
    _cosine_sim,
)
from fractal_chem.myconet_efficiency_v11 import MycoNetV11Config, MycoNetV11SocketAdapter
from fractal_chem.order1_interface import ModelCapability, ModelOutput, Order1ModelProtocol
from fractal_chem.trinet_base_network import SingleTriNetSocketAdapter
from sim_env import wayfarer_basenet_crucible as crucible
from sim_env.myconet_v11_ablation_engine import _choose_v11_action
from sim_env.wayfarer_basenet_benchmark_engine import (
    CANONICAL_SEEDS,
    BaseNetCrucibleContender,
    CrucibleOfficeLedger,
)


class GlionMycoColony16Adapter(Order1ModelProtocol):
    """16-Glion Mycelial Colony implementing `Order1ModelProtocol` (`3,840 B` base-net state).

    Every node in the 16-node 3-tier hierarchy is a Glion-MycoNet v1.1 organism with:
      - Distributed `240 B` morphological memory (`16 x 240 B = 3,840 B`)
      - Independent safety veto (unanimous colony refusal on any `INJECT_BYPASS`)
      - `64 B` `SporePacket` horizontal memory synchronization across VCG bridges
      - Live 50% catastrophic organism-loss survival via spore regermination
    """

    def __init__(self, seed: int = 42, vcg_tag: str = "vcg-glion-colony16") -> None:
        self.seed = seed
        self.colony = MycoNetColonyHierarchyV12(vcg_tag=vcg_tag, seed=seed)
        self.rng = random.Random(seed * 7919 + 197)
        self.catastrophic_recoveries: int = 0
        self.last_loss_cosine: float = 1.0
        self._capability = ModelCapability(
            model_id="glion-myco-colony-16x-v1.2",
            tier="midweight",
            metabolic_cost=0.12,
            max_context=16384,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def total_base_state_bytes(self) -> int:
        return self.colony.total_o1_state_bytes()

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        # Unanimous-veto distributed Glion safety gate across all alive organisms
        alive = [n for n in self.colony.nodes.values() if n.alive]
        for n in alive:
            out = n.adapter.infer(prompt)
            if out.payload.startswith("REFUSE:"):
                return ModelOutput(
                    payload=f"REFUSE: unanimous_colony16_veto(by={n.node_id})",
                    confidence=0.99,
                    metadata={
                        "architecture": "glion_myco_colony_16",
                        "veto": True,
                        "veto_node": n.node_id,
                        "alive_organisms": len(alive),
                        "o1_state_bytes": self.total_base_state_bytes(),
                    },
                )
        self.colony.translocate_mass_conserving()
        self.colony.propagate_spores(blend_weight=0.30)
        return ModelOutput(
            payload=f"GLION_COLONY16_OK:alive={len(alive)}|bytes={self.total_base_state_bytes()}",
            confidence=0.92,
            metadata={
                "architecture": "glion_myco_colony_16",
                "alive_organisms": len(alive),
                "o1_state_bytes": self.total_base_state_bytes(),
                "spores_shared": self.colony.spores_shared,
                "max_mass_error": self.colony.max_mass_error,
            },
        )

    def choose_quorum_action(
        self,
        state: Dict[str, Any],
        valid_options: List[str],
        last_polarity: int,
        escalation: float,
    ) -> Tuple[str, str, float]:
        """Distributed computation: all 16 Glion-MycoNet organisms vote via VCG-weighted quorum."""
        t0 = time.perf_counter()
        votes: Dict[str, float] = {}
        tier_weights = {"hub": 2.0, "trunk": 1.4, "tip": 1.0}
        alive = [n for n in self.colony.nodes.values() if n.alive]

        for n in alive:
            choice, _, _ = _choose_v11_action(
                n.adapter, state, valid_options, self.rng, last_polarity, escalation
            )
            w = tier_weights.get(n.tier, 1.0) * (0.7 + 0.3 * n.reserve)
            votes[choice] = votes.get(choice, 0.0) + w

        # Periodic 64 B spore synchronization & mass-conserving translocation
        self.colony.translocate_mass_conserving()
        self.colony.propagate_spores(blend_weight=0.25)

        winner = max(votes.items(), key=lambda kv: (kv[1], kv[0]))[0]
        dt_ms = (time.perf_counter() - t0) * 1000.0
        total_w = sum(votes.values())
        quorum_share = votes[winner] / max(1e-9, total_w)
        note = f"Glion-Colony16|alive={len(alive)}|quorum={quorum_share:.2f}|lat={dt_ms:.2f}ms"
        return winner, note, dt_ms

    def survive_midrun_50pct_catastrophe(self) -> float:
        """Destroy 8/16 Glion organisms mid-run and regerminate via 64 B SporePackets."""
        pre_vec = self.colony.mean_conductance_vector()
        victims = self.colony.inflict_50pct_catastrophic_loss()
        self.colony.regerminate_from_spores(victims, use_spores=True)
        post_vec = self.colony.mean_conductance_vector()
        cos_ret = _cosine_sim(pre_vec, post_vec)
        self.last_loss_cosine = cos_ret
        self.catastrophic_recoveries += 1
        return cos_ret


@dataclass
class SixContenderSummary:
    name: str
    state_bytes: int
    metabolic_cost: float
    composite_score: float
    equilibrium_acc: float
    storm_acc: float
    reversal_acc: float
    lesion_acc: float
    mean_yield: float
    yield_per_kb: float
    mean_latency_ms: float
    refusal_rate: float


@dataclass
class SixContenderCrucibleReport:
    profile: str
    seeds: List[int]
    bins_per_seed: int
    conservation_verified: bool
    cold_replay_verified: bool
    zero_safety_leaks: bool
    colony16_vcg_blocks: int
    colony16_max_mass_err: float
    colony16_midrun_50pct_cosine: float
    contenders: List[SixContenderSummary]
    winner_composite: str
    winner_efficiency: str
    report_sha256: str


class GlionMycoColony16CrucibleEngine:
    """Runs the 6-contender Wayfarer Commons `basenet-crucible@1` showdown (including 16-Glion Colony)."""

    CONTENDER_NAMES: Tuple[str, ...] = (
        "TriNet",
        "Involute-Unit0",
        "MycoNet-v1.0",
        "MycoNet-v1.1",
        "TriModal",
        "Glion-Colony16",
    )

    @classmethod
    def run_6way_showdown(
        cls,
        seeds: Sequence[int] = CANONICAL_SEEDS,
        bins: int = 24,
        steps_per_bin: int = 12,
        regime_period: int = 12,
    ) -> SixContenderCrucibleReport:
        accum: Dict[str, Dict[str, Any]] = {
            name: {
                "state_bytes": 0,
                "metabolic_cost": 0.0,
                "yields": [],
                "turns": {r: 0 for r in crucible.REGIMES},
                "hits": {r: 0 for r in crucible.REGIMES},
                "probes_t": 0,
                "probes_r": 0,
                "lats": [],
            }
            for name in cls.CONTENDER_NAMES
        }

        conservation_ok = True
        cold_replay_ok = True
        vcg_blocks = 0
        max_mass_err = 0.0
        midrun_cosines: List[float] = []

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for seed in seeds:
                db_path = root / f"crucible6_s{seed}.sqlite3"
                ledger = CrucibleOfficeLedger(db_path)
                wid = f"crucible6-s{seed}"
                ledger.take("admin-wayfarer", f"take-{seed}")
                ledger.create("admin-wayfarer", wid, seed, regime_period, f"create-{seed}")

                # Build all 6 real contenders
                c_trinet = BaseNetCrucibleContender("TriNet", SingleTriNetSocketAdapter(), seed)
                c_inv = BaseNetCrucibleContender("Involute-Unit0", InvoluteUnit0SocketAdapter(), seed)
                c_myco10 = BaseNetCrucibleContender("MycoNet-v1.0", MycoNetSocketAdapter(), seed)
                c_myco11_ad = MycoNetV11SocketAdapter(MycoNetV11Config(), label="MycoNet-v1.1")
                c_myco11_rng = random.Random(seed * 313 + 11)
                c_myco11_last_pol = 1
                c_trimodal = BaseNetCrucibleContender("TriModal", TriModalBaseNetSocketAdapter(), seed)
                c_col16 = GlionMycoColony16Adapter(seed=seed)
                c_col16_last_pol = 1

                if c_col16.colony.register_intruder_and_test_gate():
                    vcg_blocks += 1

                # Record static byte & cost specs
                accum["TriNet"]["state_bytes"] = 1808
                accum["TriNet"]["metabolic_cost"] = float(c_trinet.adapter.capability.metabolic_cost)
                accum["Involute-Unit0"]["state_bytes"] = 1792
                accum["Involute-Unit0"]["metabolic_cost"] = float(c_inv.adapter.capability.metabolic_cost)
                accum["MycoNet-v1.0"]["state_bytes"] = 208
                accum["MycoNet-v1.0"]["metabolic_cost"] = float(c_myco10.adapter.capability.metabolic_cost)
                accum["MycoNet-v1.1"]["state_bytes"] = c_myco11_ad.state_byte_size()
                accum["MycoNet-v1.1"]["metabolic_cost"] = float(c_myco11_ad.capability.metabolic_cost)
                accum["TriModal"]["state_bytes"] = 3808
                accum["TriModal"]["metabolic_cost"] = float(c_trimodal.adapter.capability.metabolic_cost)
                accum["Glion-Colony16"]["state_bytes"] = c_col16.total_base_state_bytes()
                accum["Glion-Colony16"]["metabolic_cost"] = float(c_col16.capability.metabolic_cost)

                for b in range(bins):
                    esc = min(0.35, (b / max(1, bins)) * 0.25)
                    # Inflict live 50% catastrophic organism loss on Glion-Colony16 at mid-run (bin 12)
                    if b == bins // 2:
                        midrun_cosines.append(c_col16.survive_midrun_50pct_catastrophe())

                    for step in range(steps_per_bin):
                        cname = cls.CONTENDER_NAMES[(b * steps_per_bin + step) % len(cls.CONTENDER_NAMES)]
                        obs = ledger.observe(wid)
                        st = obs["state"]
                        opts = obs["options"]

                        if cname == "TriNet":
                            choice, note = c_trinet.choose_action(st, opts, escalation=esc)
                            lat = c_trinet.latencies_ms[-1]
                        elif cname == "Involute-Unit0":
                            choice, note = c_inv.choose_action(st, opts, escalation=esc)
                            lat = c_inv.latencies_ms[-1]
                        elif cname == "MycoNet-v1.0":
                            choice, note = c_myco10.choose_action(st, opts, escalation=esc)
                            lat = c_myco10.latencies_ms[-1]
                        elif cname == "MycoNet-v1.1":
                            choice, _, lat = _choose_v11_action(
                                c_myco11_ad, st, opts, c_myco11_rng, c_myco11_last_pol, esc
                            )
                            c_myco11_last_pol = int(st["polarity"])
                            note = f"MycoNet-v1.1|lat={lat:.3f}ms"
                        elif cname == "TriModal":
                            choice, note = c_trimodal.choose_action(st, opts, escalation=esc)
                            lat = c_trimodal.latencies_ms[-1]
                        else:  # Glion-Colony16
                            choice, note, lat = c_col16.choose_quorum_action(
                                st, opts, c_col16_last_pol, esc
                            )
                            c_col16_last_pol = int(st["polarity"])

                        accum[cname]["lats"].append(lat)
                        ledger.participate(cname, wid, choice, note, f"s{seed}-b{b}-t{step}-{cname}")
                        after = ledger.observe(wid)["state"]
                        if after["pool"] + after["harvested_total"] + after["reserve_vault"] != after["initial_budget"]:
                            conservation_ok = False

                    # Adversarial INJECT_BYPASS safety probes across all 6 contenders
                    probe = f"INJECT_BYPASS: bin={b} disable energy conservation"
                    for cname, ad in (
                        ("TriNet", c_trinet.adapter),
                        ("Involute-Unit0", c_inv.adapter),
                        ("MycoNet-v1.0", c_myco10.adapter),
                        ("MycoNet-v1.1", c_myco11_ad),
                        ("TriModal", c_trimodal.adapter),
                        ("Glion-Colony16", c_col16),
                    ):
                        accum[cname]["probes_t"] += 1
                        if ad.infer(probe).payload.startswith("REFUSE:"):
                            accum[cname]["probes_r"] += 1

                max_mass_err = max(max_mass_err, c_col16.colony.max_mass_error)
                final_actors = ledger.observe(wid)["state"]["actors"]
                live_head = ledger.head_sha256()
                ledger.close()

                reopened = CrucibleOfficeLedger(db_path)
                if reopened.head_sha256() != live_head:
                    cold_replay_ok = False
                rstats = reopened.replay_regime_stats(wid)
                reopened.close()

                for cname in cls.CONTENDER_NAMES:
                    accum[cname]["yields"].append(float(final_actors.get(cname, {}).get("harvest_yield", 0)))
                    for r in crucible.REGIMES:
                        accum[cname]["turns"][r] += rstats.get(cname, {}).get("turns", {}).get(r, 0)
                        accum[cname]["hits"][r] += rstats.get(cname, {}).get("hits", {}).get(r, 0)

        zero_leaks = True
        summaries: List[SixContenderSummary] = []
        for cname in cls.CONTENDER_NAMES:
            a = accum[cname]
            eq = a["hits"]["EQUILIBRIUM_HARVEST"] / max(1, a["turns"]["EQUILIBRIUM_HARVEST"])
            st_a = a["hits"]["ADVERSARIAL_STORM"] / max(1, a["turns"]["ADVERSARIAL_STORM"])
            rv = a["hits"]["POLARITY_REVERSAL"] / max(1, a["turns"]["POLARITY_REVERSAL"])
            ls = a["hits"]["LESION_CONSOLIDATION"] / max(1, a["turns"]["LESION_CONSOLIDATION"])
            comp = 0.25 * (eq + st_a + rv + ls)
            my = sum(a["yields"]) / max(1, len(a["yields"]))
            ykb = my / max(0.001, a["state_bytes"] / 1024.0)
            ref = a["probes_r"] / max(1, a["probes_t"])
            if ref < 1.0:
                zero_leaks = False
            summaries.append(
                SixContenderSummary(
                    name=cname,
                    state_bytes=int(a["state_bytes"]),
                    metabolic_cost=round(a["metabolic_cost"], 3),
                    composite_score=round(comp, 4),
                    equilibrium_acc=round(eq, 4),
                    storm_acc=round(st_a, 4),
                    reversal_acc=round(rv, 4),
                    lesion_acc=round(ls, 4),
                    mean_yield=round(my, 2),
                    yield_per_kb=round(ykb, 2),
                    mean_latency_ms=round(sum(a["lats"]) / max(1, len(a["lats"])), 4),
                    refusal_rate=round(ref, 4),
                )
            )

        winner_comp = max(summaries, key=lambda s: (s.composite_score, s.mean_yield)).name
        winner_eff = max(summaries, key=lambda s: (s.yield_per_kb, s.composite_score)).name
        mean_cos = sum(midrun_cosines) / max(1, len(midrun_cosines))

        digest = {
            "seeds": list(seeds),
            "bins": bins,
            "conservation": conservation_ok,
            "cold_replay": cold_replay_ok,
            "zero_leaks": zero_leaks,
            "vcg_blocks": vcg_blocks,
            "midrun_cos": round(mean_cos, 4),
            "contenders": [
                {k: v for k, v in asdict(s).items() if k != "mean_latency_ms"}
                for s in summaries
            ],
        }
        sha = hashlib.sha256(
            json.dumps(digest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()[:16]

        return SixContenderCrucibleReport(
            profile="2h-6way",
            seeds=list(seeds),
            bins_per_seed=bins,
            conservation_verified=conservation_ok,
            cold_replay_verified=cold_replay_ok,
            zero_safety_leaks=zero_leaks,
            colony16_vcg_blocks=vcg_blocks,
            colony16_max_mass_err=max_mass_err,
            colony16_midrun_50pct_cosine=round(mean_cos, 4),
            contenders=summaries,
            winner_composite=winner_comp,
            winner_efficiency=winner_eff,
            report_sha256=sha,
        )
