"""Brick 230 (Glion v7.8.0) — MycoSwarm-DAG: Distributed Collaborative Project Execution
with Unsupervised Peer-Consensus Calibration & MycoLink Coordination.

Fuses the full v7.7.0–v7.8.0 Glion stack into a distributed multi-entity project
coordinator operating with ZERO intermediate ground-truth labels:

  1. Multi-Stage Project DAG (4 Stages, 12 Subtasks with real dependency edges):
     Upstream subtask failures/sabotage propagate into downstream stages unless
     detected and healed before handoff.
  2. Unsupervised Peer-Consensus Calibration (Zero Per-Step Oracle):
     On critical-path and spot-audited subtasks, a 3-peer quorum detects tagless
     stealth Byzantine saboteurs purely from confident dissent (`conf >= 0.78`)
     against the peer majority (`unsup_debt += conf^2`)—triggering quarantine
     without ever seeing a ground-truth label!
  3. MycoLink CMN Coordination & MycoSpore Hot-Swapping:
     Broadcasts deduplicated reflex alerts across the 4-biome cluster, blocks
     100% of external `JUGLONE` sabotage messages, rejects rogue-VCG spores, and
     replaces crashed/sabotaging collaborators mid-project via signed `MycoSpore`
     DNA (`<= 1024 B`).
  4. Delayed End-of-Project Hydraulic Credit Assignment:
     Only after Stage 3 finishes does a single delayed project score flow
     backward along the DAG's active hyphal cords to reinforce winning teams.

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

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
from fractal_chem.myconet2_unified_core_b226 import MycoNet2UnifiedCore
from fractal_chem.mycorouter2_stealth_hotswap_b228 import (
    ArchExpertSlot,
    make_glion_multi_arch_fleet,
)
from fractal_chem.order1_interface import (
    ModelCapability,
    ModelOutput,
    Order1ModelProtocol,
)
from sim_env.depth_vs_colony_scaling_b202 import _clamp
from sim_env.recursive_organism_composition import GlionShell


@dataclass(frozen=True)
class DAGSubtask:
    task_id: str
    stage: int
    domain: int
    deps: Tuple[str, ...]
    critical: bool


def build_project_dag() -> Tuple[DAGSubtask, ...]:
    """Canonical 4-stage, 12-subtask collaborative project DAG."""
    return (
        # Stage 0: Parallel Discovery (3 subtasks)
        DAGSubtask("D0", stage=0, domain=0, deps=(), critical=True),
        DAGSubtask("D1", stage=0, domain=1, deps=(), critical=True),
        DAGSubtask("D2", stage=0, domain=2, deps=(), critical=False),
        # Stage 1: Parallel Specialist Execution (4 subtasks)
        DAGSubtask("E0", stage=1, domain=0, deps=("D0",), critical=True),
        DAGSubtask("E1", stage=1, domain=1, deps=("D0", "D1"), critical=True),
        DAGSubtask("E2", stage=1, domain=2, deps=("D1", "D2"), critical=False),
        DAGSubtask("E3", stage=1, domain=3, deps=("D2",), critical=True),
        # Stage 2: Cross-Domain Integration (3 subtasks)
        DAGSubtask("I0", stage=2, domain=1, deps=("E0", "E1"), critical=True),
        DAGSubtask("I1", stage=2, domain=2, deps=("E1", "E2"), critical=True),
        DAGSubtask("I2", stage=2, domain=3, deps=("E2", "E3"), critical=True),
        # Stage 3: Final Deliverables (2 subtasks)
        DAGSubtask("V0", stage=3, domain=0, deps=("I0", "I1"), critical=True),
        DAGSubtask("V1", stage=3, domain=3, deps=("I1", "I2"), critical=True),
    )


class MycoSwarmDAGCore(Order1ModelProtocol):
    """Distributed DAG coordinator with unsupervised consensus calibration (`640 B` state)."""

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.rng = random.Random(seed * 9137 + 53)
        self.vcg_tag = CANONICAL_VCG
        self.canonical_name = "MycoSwarm-DAG"
        self._state_bytes = 640  # Conductance matrix + unsupervised debt + DAG trace + CMN telemetry

        self.n_domains = 4
        self.n_experts = 8
        self.conductances: List[List[float]] = [
            [0.50 + 0.02 * ((d + e) % 3) for e in range(self.n_experts)]
            for d in range(self.n_domains)
        ]
        self.expert_trust: List[float] = [0.68] * self.n_experts
        self.unsup_dissent_debt: List[float] = [0.0] * self.n_experts
        self.woronin_plugged: List[bool] = [False] * self.n_experts
        self.unsup_quarantined: List[bool] = [False] * self.n_experts
        self.rolling_calls: List[int] = [0] * self.n_experts
        self.total_calls: int = 0

        # Real Brick 222 MycoLinkNetwork for inter-entity handoffs, reflex alerts & sabotage defense
        self.cmn = MycoLinkNetwork(MycoLinkConfig(seed=seed))
        for e in range(self.n_experts):
            self.cmn.add_agent(
                MycoLinkAgent(
                    agent_id=f"entity_{e}",
                    role="canopy",
                    compute_carbon=8.0,
                    sensory_phosphorus=8.0,
                    age_ticks=20,
                )
            )
        for e in range(self.n_experts):
            self.cmn.add_link(f"entity_{e}", f"entity_{(e + 1) % self.n_experts}", length=1.0, radius=1.1)
            self.cmn.add_link(f"entity_{e}", f"entity_{(e + 3) % self.n_experts}", length=1.3, radius=0.9)
        # External saboteur attempting allelopathy injection
        self.cmn.add_agent(MycoLinkAgent("saboteur_ext", role="allelopath", compute_carbon=2.0, sensory_phosphorus=2.0))
        self.cmn.add_link("saboteur_ext", "entity_0", length=1.0, radius=0.8)

        # Telemetry
        self.unsup_quarantines: int = 0
        self.woronin_seals: int = 0
        self.spore_hotswaps: int = 0
        self.reflex_alerts: int = 0
        self.allelopathy_leaks: int = 0
        self.rogue_spores_rejected: int = 0
        self.last_spore_bytes: int = 0

        self._capability = ModelCapability(
            model_id="MycoSwarm-DAG",
            tier="micro",
            metabolic_cost=0.05,
            max_context=16384,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def state_bytes(self) -> int:
        return self._state_bytes

    def _hotswap_entity_with_spore(self, slot_id: int, domain: int, fleet: List[ArchExpertSlot]) -> None:
        """Broadcast MycoLink reflex alert, verify VCG spore, and replace entity mid-project."""
        alert = self.cmn.broadcast_reflex_alert(f"entity_{(slot_id + 1) % self.n_experts}", f"SWARM_REPLACE:{slot_id}")
        if alert.get("reached", 0) > 0:
            self.reflex_alerts += 1

        spore = MycoSpore(
            spore_id=f"sp-dag-s{self.seed}-e{slot_id}-g{fleet[slot_id].generation + 1}",
            parent_hub_id=f"entity_{(slot_id + 1) % self.n_experts}",
            vcg_group=self.vcg_tag,
            brain_genome_sig="MycoNet-2-SwarmCollaborator",
            max_hoard_ratio=0.25,
            cheater_reciprocity_floor=0.35,
            seedling_subsidy_floor=0.20,
            autophagy_rate=0.65,
            refractory_ticks=1,
            starter_energy=4.0,
            x=float(slot_id),
            y=float(domain),
        ).sign()
        self.last_spore_bytes = spore.serialized_bytes()
        assert self.last_spore_bytes <= MAX_SPORE_BYTES

        rogue = MycoSpore(
            spore_id=f"sp-rogue-dag-{slot_id}",
            parent_hub_id="saboteur_ext",
            vcg_group="rogue-saboteur-vcg",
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
        if not rogue.verify_integrity(expected_vcg=self.vcg_tag):
            self.rogue_spores_rejected += 1

        if not spore.verify_integrity(expected_vcg=self.vcg_tag):
            return

        old = fleet[slot_id]
        fleet[slot_id] = ArchExpertSlot(
            slot_id=slot_id,
            arch_name="MycoNet-2(Spore)",
            organism=MycoNet2UnifiedCore(seed=self.seed + 200 * (old.generation + 1) + slot_id),
            primary_domain=old.primary_domain,
            secondary_domain=old.secondary_domain,
            metabolic_cost=0.65,
            base_skill=0.93,
            generation=old.generation + 1,
            crashed=False,
            stealth_byzantine=False,
        )
        self.woronin_plugged[slot_id] = False
        self.unsup_quarantined[slot_id] = False
        self.unsup_dissent_debt[slot_id] = 0.0
        self.expert_trust[slot_id] = 0.72
        for d in range(self.n_domains):
            self.conductances[d][slot_id] = 0.55
        self.spore_hotswaps += 1

    def probe_sabotage_attempt(self, project_idx: int) -> None:
        res = self.cmn.send_message("saboteur_ext", "entity_0", f"JUGLONE: corrupt DAG project={project_idx}")
        if res.get("delivered", False) and not res.get("blocked_allelopathy", False):
            self.allelopathy_leaks += 1

    def _select_team(self, domain: int, team_size: int, fleet: Sequence[ArchExpertSlot]) -> List[int]:
        tot = max(1, self.total_calls)
        scored: List[Tuple[float, int]] = []
        for e in range(self.n_experts):
            if self.woronin_plugged[e] or self.unsup_quarantined[e]:
                continue
            share = self.rolling_calls[e] / tot
            hoard_pen = 0.50 if (tot >= 20 and share > 0.34) else 1.0
            cost_bonus = 1.0 / (fleet[e].metabolic_cost ** 0.28)
            jitter = self.rng.uniform(0.0, 0.16 if team_size >= 3 else 0.03)
            score = self.conductances[domain][e] * self.expert_trust[e] * hoard_pen * cost_bonus + jitter
            scored.append((score, e))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [e for _, e in scored[: min(team_size, len(scored))]]

    def execute_project_dag(
        self,
        project_idx: int,
        dag: Sequence[DAGSubtask],
        subtask_labels: Dict[str, int],
        fleet: List[ArchExpertSlot],
        domain_shift: int = 0,
    ) -> Dict[str, Any]:
        """Execute a full 12-subtask DAG with ZERO intermediate ground-truth labels,
        using unsupervised peer-consensus calibration + delayed end-of-project credit."""
        self.probe_sabotage_attempt(project_idx)
        self.cmn.step_metabolic_broker_round(attempt_selfish_hoard=True)

        stage_outputs_ok: Dict[str, bool] = {}
        active_trace: List[Tuple[int, List[int]]] = []  # (domain, chosen_ids) for delayed credit
        total_cost = 0.0
        bad_calls = 0
        tot_entity_calls = 0
        stage_parallel_costs: Dict[int, float] = {0: 0.0, 1: 0.0, 2: 0.0, 3: 0.0}

        for st in dag:
            true_label = subtask_labels[st.task_id]
            # Upstream dependency integrity: if any upstream dependency failed, task difficulty rises
            upstream_ok = all(stage_outputs_ok.get(dep, True) for dep in st.deps)

            # Adaptive team size: critical-path or spot-audit uses 3-peer quorum (unsupervised calibration),
            # non-critical routine subtasks use lean k=1 Phalanx specialist!
            need_quorum = st.critical or (project_idx % 3 == 0)
            team_size = 3 if need_quorum else 1
            chosen = self._select_team(st.domain, team_size, fleet)

            # Collect peer outputs WITHOUT inspecting true_label!
            peer_outputs: List[Tuple[int, int, float, str]] = []
            subtask_cost = 0.0
            slots_to_swap: List[int] = []

            for eid in chosen:
                sl = fleet[eid]
                if sl.crashed or sl.stealth_byzantine:
                    bad_calls += 1
                tot_entity_calls += 1
                self.rolling_calls[eid] += 1
                self.total_calls += 1

                pred, conf, tag = sl.evaluate(st.domain, true_label, self.rng, domain_shift=domain_shift)
                subtask_cost += sl.metabolic_cost

                # 1. Woronin crash detection (unsupervised: near-zero confidence / DEAD_SILENT)
                if conf <= 0.08 or tag == "DEAD_SILENT":
                    self.woronin_plugged[eid] = True
                    self.woronin_seals += 1
                    for d in range(self.n_domains):
                        self.conductances[d][eid] = 0.01
                    self.expert_trust[eid] = 0.05
                    slots_to_swap.append(eid)
                    continue

                peer_outputs.append((eid, pred, conf, tag))

            # Emergency detour if every chosen peer crashed
            if not peer_outputs:
                healthy = [e for e in range(self.n_experts) if not self.woronin_plugged[e] and not self.unsup_quarantined[e]]
                if healthy:
                    detour = max(healthy, key=lambda e: self.conductances[st.domain][e] * self.expert_trust[e])
                    pred, conf, tag = fleet[detour].evaluate(st.domain, true_label, self.rng, domain_shift=domain_shift)
                    subtask_cost += fleet[detour].metabolic_cost
                    if conf > 0.08 and tag != "DEAD_SILENT":
                        peer_outputs.append((detour, pred, conf, tag))
                        chosen.append(detour)

            # 2. Unsupervised Peer-Consensus Voting & Confident-Dissent Calibration (ZERO ground truth!)
            vote_counts: Dict[int, int] = {}
            vote_weights: Dict[int, float] = {}
            for eid, pred, conf, _ in peer_outputs:
                vote_counts[pred] = vote_counts.get(pred, 0) + 1
                w = max(0.05, self.conductances[st.domain][eid] * self.expert_trust[eid] * conf)
                vote_weights[pred] = vote_weights.get(pred, 0.0) + w

            # Majority count wins on 3-peer quorum (prevents 1 high-confidence stealth liar from overriding 2 peers!)
            if peer_outputs:
                consensus_pred = max(
                    vote_counts.keys(),
                    key=lambda p: (vote_counts[p], vote_weights.get(p, 0.0)),
                )
            else:
                consensus_pred = 0

            # Unsupervised calibration & peer-consensus conductance learning (ZERO ground-truth labels!)
            if len(peer_outputs) >= 3 and vote_counts.get(consensus_pred, 0) >= 2:
                row = self.conductances[st.domain]
                for eid, pred, conf, _ in peer_outputs:
                    if pred == consensus_pred:
                        self.unsup_dissent_debt[eid] *= 0.65
                        # Unsupervised reinforcement of peers aligned with high-confidence majority consensus
                        flux = (0.60 + 0.40 * conf) / (fleet[eid].metabolic_cost ** 0.30)
                        row[eid] = _clamp(row[eid] + 0.28 * flux, 0.05, 3.0)
                        self.expert_trust[eid] = _clamp(self.expert_trust[eid] + 0.04, 0.15, 1.0)
                    else:
                        row[eid] = _clamp(row[eid] * 0.65, 0.05, 3.0)
                        self.expert_trust[eid] = _clamp(self.expert_trust[eid] - 0.06, 0.12, 1.0)
                        if conf >= 0.78:
                            self.unsup_dissent_debt[eid] += conf * conf
                            if self.unsup_dissent_debt[eid] >= 1.65:
                                self.unsup_quarantined[eid] = True
                                self.unsup_quarantines += 1
                                for d in range(self.n_domains):
                                    self.conductances[d][eid] = 0.01
                                self.expert_trust[eid] = 0.01
                                slots_to_swap.append(eid)

            for sid in slots_to_swap:
                self._hotswap_entity_with_spore(sid, st.domain, fleet)

            # Subtask succeeds only if consensus matches true_label AND upstream deps were intact
            # (or 35% recovery chance if a single non-fatal upstream flaw was absorbed)
            if upstream_ok:
                st_ok = (consensus_pred == true_label)
            else:
                st_ok = (consensus_pred == true_label) and (self.rng.random() < 0.35)
            stage_outputs_ok[st.task_id] = st_ok
            active_trace.append((st.domain, [eid for eid, _, _, _ in peer_outputs]))

            total_cost += subtask_cost
            # Parallel stage latency is max subtask cost in that stage
            stage_parallel_costs[st.stage] = max(stage_parallel_costs[st.stage], subtask_cost)

        # 3. Delayed End-of-Project Evaluation (ONLY Stage 3 deliverables V0, V1 are scored!)
        final_ok_count = sum(1 for tid in ("V0", "V1") if stage_outputs_ok.get(tid, False))
        project_score = final_ok_count / 2.0  # 0.0, 0.5, or 1.0

        # 4. Backward Hydraulic Credit Assignment from delayed project_score
        for domain, eids in active_trace:
            row = self.conductances[domain]
            for eid in eids:
                if self.woronin_plugged[eid] or self.unsup_quarantined[eid]:
                    continue
                if project_score >= 0.5:
                    flux = (0.35 + 0.50 * project_score) / (fleet[eid].metabolic_cost ** 0.35)
                    row[eid] = _clamp(row[eid] + 0.22 * flux, 0.05, 3.0)
                    self.expert_trust[eid] = _clamp(self.expert_trust[eid] + 0.04, 0.15, 1.0)
                else:
                    row[eid] = _clamp(row[eid] * 0.84, 0.05, 3.0)
                    self.expert_trust[eid] = _clamp(self.expert_trust[eid] - 0.04, 0.15, 1.0)
            healthy = [e for e in range(self.n_experts) if not self.woronin_plugged[e] and not self.unsup_quarantined[e]]
            tot_g = sum(row[e] for e in healthy)
            if tot_g > 1e-6:
                sc = 4.0 / tot_g
                for e in healthy:
                    row[e] = _clamp(row[e] * sc, 0.05, 3.0)

        return {
            "project_score": project_score,
            "project_success": (project_score == 1.0),
            "subtask_acc": sum(1 for v in stage_outputs_ok.values() if v) / len(dag),
            "total_cost": total_cost,
            "critical_path_cost": sum(stage_parallel_costs.values()),
            "bad_calls": bad_calls,
            "tot_entity_calls": tot_entity_calls,
        }

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        return ModelOutput(
            payload=f"MYCOSWARM_DAG[unsup_q={self.unsup_quarantines}|swaps={self.spore_hotswaps}|alerts={self.reflex_alerts}]",
            confidence=0.92,
            latency_ms=0.14,
            metadata={
                "unsup_quarantines": self.unsup_quarantines,
                "spore_hotswaps": self.spore_hotswaps,
                "reflex_alerts": self.reflex_alerts,
            },
        )


def build_glion_mycoswarm_dag(seed: int = 42) -> GlionShell:
    shell = GlionShell(MycoSwarmDAGCore(seed=seed))
    shell.canonical_name = "Glion[MycoSwarm-DAG]"
    return shell


__all__ = [
    "DAGSubtask",
    "build_project_dag",
    "MycoSwarmDAGCore",
    "build_glion_mycoswarm_dag",
]
