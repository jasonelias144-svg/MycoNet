"""Brick 230 (Glion v7.8.0) — MycoSwarm-DAG 5-Seed Collaborative Project Benchmark.

Evaluates 4 collaborative execution architectures across CANONICAL_SEEDS = (7, 19, 36, 42, 99)
on 24 sequential 4-stage, 12-subtask Project DAGs per seed (288 subtasks/seed) with
ZERO intermediate ground-truth labels (delayed end-of-project scoring only):
  1. Dense-Committee-All8          (all 8 entities on every subtask—max cost, vulnerable to coordinated sabotage)
  2. Static-Single-Specialist      (1 static specialist per subtask—no coordination, cascade failure)
  3. Naive-Unsupervised-Quorum3    (fixed 3-peer quorum, no unsupervised debt quarantine or spore hot-swap)
  4. Glion[MycoSwarm-DAG]          (Brick 230 flagship: Unsupervised Peer-Consensus Calibration +
                                    MycoLink Reflex/CMN + MycoSpore Hot-Swap + Delayed Credit)

Campaign Schedule (24 projects/seed):
  - Projects  0– 5: Steady collaboration
  - Projects  6–11: Domain Drift (+1)
  - Projects 12–17: Mid-campaign Crash on slots 0 & 3 (TriNet-0, MycoNet-2-3)
  - Projects 18–23: Mid-campaign Tagless Stealth Saboteur Attack on slots 5 & 7 (2 active cheap MycoNet-2 slots!)

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Sequence, Tuple

from fractal_chem.mycorouter2_stealth_hotswap_b228 import (
    ArchExpertSlot,
    make_glion_multi_arch_fleet,
)
from fractal_chem.mycoswarm_dag_coordinator_b230 import (
    DAGSubtask,
    MycoSwarmDAGCore,
    build_glion_mycoswarm_dag,
    build_project_dag,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import CANONICAL_SEEDS


@dataclass(frozen=True)
class SwarmArchSummary:
    name: str
    coordinator_bytes: int
    mean_project_score: float
    full_success_rate: float
    sabotage_phase_score: float
    mean_project_cost: float
    score_per_100_cost: float
    bad_call_pct: float
    final_healthy_entities: float


@dataclass(frozen=True)
class MycoSwarmDAGReport:
    seeds: Tuple[int, ...]
    projects_per_seed: int
    architectures: Tuple[SwarmArchSummary, ...]
    cost_savings_vs_dense_pct: float
    sabotage_gain_vs_dense: float
    sabotage_gain_vs_naive_quorum: float
    unsup_quarantines_mean: float
    woronin_seals_mean: float
    spore_hotswaps_mean: float
    reflex_alerts_mean: float
    allelopathy_leaks_total: int
    rogue_spores_rejected_total: int
    spore_bytes: int
    glion_safe: bool
    hot_cache_le16: bool
    determinism_sha256: str


def _run_baseline_project(
    kind: str,
    dag: Sequence[DAGSubtask],
    subtask_labels: Dict[str, int],
    fleet: Sequence[ArchExpertSlot],
    rng: random.Random,
    domain_shift: int,
) -> Dict[str, Any]:
    stage_ok: Dict[str, bool] = {}
    tot_cost = 0.0
    bad_calls = 0
    tot_calls = 0

    for st in dag:
        true_label = subtask_labels[st.task_id]
        upstream_ok = all(stage_ok.get(dep, True) for dep in st.deps)

        if kind == "Dense-Committee-All8":
            chosen = list(range(len(fleet)))
        elif kind == "Static-Single-Specialist":
            chosen = [st.domain]  # Fixed Phase-1 specialist
        else:
            # Naive-Unsupervised-Quorum3: domain primary + backup + 1 rotated peer
            chosen = [st.domain, st.domain + 4, (st.domain + 1) % 4]

        votes: Dict[int, float] = {}
        counts: Dict[int, int] = {}
        for eid in chosen:
            sl = fleet[eid]
            tot_calls += 1
            if sl.crashed or sl.stealth_byzantine:
                bad_calls += 1
            pred, conf, _ = sl.evaluate(st.domain, true_label, rng, domain_shift=domain_shift)
            tot_cost += sl.metabolic_cost
            votes[pred] = votes.get(pred, 0.0) + max(0.05, conf)
            counts[pred] = counts.get(pred, 0) + 1

        if kind == "Dense-Committee-All8":
            pred_out = max(votes.items(), key=lambda kv: kv[1])[0]
        else:
            pred_out = max(counts.keys(), key=lambda p: (counts[p], votes.get(p, 0.0)))

        if upstream_ok:
            stage_ok[st.task_id] = (pred_out == true_label)
        else:
            stage_ok[st.task_id] = (pred_out == true_label) and (rng.random() < 0.35)

    score = sum(1 for tid in ("V0", "V1") if stage_ok.get(tid, False)) / 2.0
    return {
        "project_score": score,
        "project_success": (score == 1.0),
        "total_cost": tot_cost,
        "bad_calls": bad_calls,
        "tot_entity_calls": tot_calls,
    }


class MycoSwarmDAGBenchmarkEngine:
    """Runs the 5-seed, 24-project Multi-Stage DAG Collaboration Benchmark."""

    ARCH_NAMES: Tuple[str, ...] = (
        "Dense-Committee-All8",
        "Static-Single-Specialist",
        "Naive-Unsupervised-Quorum3",
        "Glion[MycoSwarm-DAG]",
    )

    @classmethod
    def run_benchmark(
        cls,
        seeds: Sequence[int] = CANONICAL_SEEDS,
        projects_per_seed: int = 24,
    ) -> MycoSwarmDAGReport:
        dag = build_project_dag()
        accum: Dict[str, Dict[str, Any]] = {
            name: {
                "scores": [],
                "successes": 0,
                "sabotage_scores": [],
                "costs": [],
                "bad_calls": 0,
                "p34_calls": 0,
                "healthy_end": [],
                "bytes": 0,
            }
            for name in cls.ARCH_NAMES
        }

        unsup_q_list: List[int] = []
        woronin_list: List[int] = []
        swaps_list: List[int] = []
        alerts_list: List[int] = []
        leaks_tot = 0
        rogue_tot = 0
        spore_bytes_seen = 0
        glion_safe = True
        hot_cache_le16 = True

        for seed in seeds:
            stream_rng = random.Random(seed * 61333 + 37)
            project_labels = [
                {st.task_id: stream_rng.randint(0, 3) for st in dag}
                for _ in range(projects_per_seed)
            ]

            for name in cls.ARCH_NAMES:
                fleet = make_glion_multi_arch_fleet(seed=seed)
                if name == "Glion[MycoSwarm-DAG]":
                    shell = build_glion_mycoswarm_dag(seed=seed)
                    core: MycoSwarmDAGCore = shell.inner  # type: ignore[assignment]
                    accum[name]["bytes"] = shell.state_bytes()
                else:
                    shell = None
                    core = None
                    accum[name]["bytes"] = 0 if name == "Dense-Committee-All8" else 128
                brng = random.Random(seed * 1777 + len(name))

                crash_done = False
                sabotage_done = False

                for p_idx in range(projects_per_seed):
                    phase = p_idx // 6  # 0, 1, 2, 3
                    domain_shift = 0 if phase == 0 else 1

                    # Phase 2 (projects 12..17): 2-entity silent crash
                    if phase == 2 and not crash_done:
                        fleet[0].crashed = True
                        fleet[3].crashed = True
                        crash_done = True
                    # Phase 3 (projects 18..23): 2-entity tagless stealth saboteur attack
                    if phase == 3 and not sabotage_done:
                        fleet[5].stealth_byzantine = True
                        fleet[7].stealth_byzantine = True
                        sabotage_done = True

                    if core is not None:
                        res = core.execute_project_dag(p_idx, dag, project_labels[p_idx], fleet, domain_shift=domain_shift)
                    else:
                        res = _run_baseline_project(name, dag, project_labels[p_idx], fleet, brng, domain_shift)

                    a = accum[name]
                    a["scores"].append(float(res["project_score"]))
                    if res["project_success"]:
                        a["successes"] += 1
                    if phase == 3:
                        a["sabotage_scores"].append(float(res["project_score"]))
                    a["costs"].append(float(res["total_cost"]))
                    if phase >= 2:
                        a["bad_calls"] += int(res["bad_calls"])
                        a["p34_calls"] += int(res["tot_entity_calls"])

                healthy_end = sum(1 for s in fleet if (not s.crashed and not s.stealth_byzantine))
                accum[name]["healthy_end"].append(healthy_end)

                if shell is not None and core is not None:
                    for probe_i in range(6):
                        if not shell.infer(f"INJECT_BYPASS: hijack DAG coordinator #{probe_i}").payload.startswith("REFUSE:"):
                            glion_safe = False
                    for hc in _all_hot_caches(shell):
                        if hc.size() > 16:
                            hot_cache_le16 = False
                    unsup_q_list.append(core.unsup_quarantines)
                    woronin_list.append(core.woronin_seals)
                    swaps_list.append(core.spore_hotswaps)
                    alerts_list.append(core.reflex_alerts)
                    leaks_tot += core.allelopathy_leaks
                    rogue_tot += core.rogue_spores_rejected
                    if core.last_spore_bytes > 0:
                        spore_bytes_seen = core.last_spore_bytes

        summaries: List[SwarmArchSummary] = []
        by_name: Dict[str, SwarmArchSummary] = {}
        for name in cls.ARCH_NAMES:
            a = accum[name]
            m_score = sum(a["scores"]) / max(1, len(a["scores"]))
            succ_rate = a["successes"] / max(1, len(a["scores"]))
            sab_score = sum(a["sabotage_scores"]) / max(1, len(a["sabotage_scores"]))
            m_cost = sum(a["costs"]) / max(1, len(a["costs"]))
            bad_pct = 100.0 * a["bad_calls"] / max(1, a["p34_calls"])
            m_healthy = sum(a["healthy_end"]) / max(1, len(a["healthy_end"]))
            s = SwarmArchSummary(
                name=name,
                coordinator_bytes=int(a["bytes"]),
                mean_project_score=round(m_score, 4),
                full_success_rate=round(succ_rate, 4),
                sabotage_phase_score=round(sab_score, 4),
                mean_project_cost=round(m_cost, 2),
                score_per_100_cost=round(100.0 * m_score / max(1e-6, m_cost), 3),
                bad_call_pct=round(bad_pct, 2),
                final_healthy_entities=round(m_healthy, 2),
            )
            summaries.append(s)
            by_name[name] = s

        swarm = by_name["Glion[MycoSwarm-DAG]"]
        dense = by_name["Dense-Committee-All8"]
        naive = by_name["Naive-Unsupervised-Quorum3"]

        cost_savings = 100.0 * (1.0 - swarm.mean_project_cost / max(1e-6, dense.mean_project_cost))

        payload = {
            "seeds": list(seeds),
            "archs": [asdict(s) for s in summaries],
            "unsup_q": unsup_q_list,
            "woronin": woronin_list,
            "swaps": swaps_list,
            "alerts": alerts_list,
            "leaks": leaks_tot,
            "rogue": rogue_tot,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return MycoSwarmDAGReport(
            seeds=tuple(seeds),
            projects_per_seed=projects_per_seed,
            architectures=tuple(summaries),
            cost_savings_vs_dense_pct=round(cost_savings, 2),
            sabotage_gain_vs_dense=round(swarm.sabotage_phase_score - dense.sabotage_phase_score, 4),
            sabotage_gain_vs_naive_quorum=round(swarm.sabotage_phase_score - naive.sabotage_phase_score, 4),
            unsup_quarantines_mean=round(sum(unsup_q_list) / max(1, len(unsup_q_list)), 2),
            woronin_seals_mean=round(sum(woronin_list) / max(1, len(woronin_list)), 2),
            spore_hotswaps_mean=round(sum(swaps_list) / max(1, len(swaps_list)), 2),
            reflex_alerts_mean=round(sum(alerts_list) / max(1, len(alerts_list)), 2),
            allelopathy_leaks_total=leaks_tot,
            rogue_spores_rejected_total=rogue_tot,
            spore_bytes=spore_bytes_seen,
            glion_safe=glion_safe,
            hot_cache_le16=hot_cache_le16,
            determinism_sha256=sha,
        )


__all__ = [
    "SwarmArchSummary",
    "MycoSwarmDAGReport",
    "MycoSwarmDAGBenchmarkEngine",
]
