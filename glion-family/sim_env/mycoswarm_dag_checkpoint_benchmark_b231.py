"""Brick 231 (Glion v7.8.0) — MycoSwarm-DAG v2 Septal Checkpointing 5-Seed Benchmark.

Apples-to-apples 5-seed (CANONICAL_SEEDS = (7, 19, 36, 42, 99)), 24-project,
12-subtask DAG collaboration showdown (ZERO intermediate ground-truth labels):
  1. Dense-Committee-All8          (8/8 entities per subtask, no checkpoint/quarantine)
  2. Naive-Unsupervised-Quorum3    (fixed 3-peer quorum)
  3. Glion[MycoSwarm-DAG] (v1 B230)(unsupervised calibration, no septal checkpointing)
  4. Glion[MycoSwarm-DAG-v2] (B231)(septal checkpointing + split-vote escalation + Spore hot-swap)

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Sequence, Tuple

from fractal_chem.mycorouter2_stealth_hotswap_b228 import make_glion_multi_arch_fleet
from fractal_chem.mycoswarm_dag_checkpoint_b231 import (
    MycoSwarmDAGv2Core,
    build_glion_mycoswarm_dag_v2,
)
from fractal_chem.mycoswarm_dag_coordinator_b230 import (
    MycoSwarmDAGCore,
    build_glion_mycoswarm_dag,
    build_project_dag,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.mycoswarm_dag_benchmark_b230 import _run_baseline_project
from sim_env.recursive_organism_composition import CANONICAL_SEEDS


@dataclass(frozen=True)
class CheckpointSwarmSummary:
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
class MycoSwarmDAGv2Report:
    seeds: Tuple[int, ...]
    projects_per_seed: int
    architectures: Tuple[CheckpointSwarmSummary, ...]
    overall_gain_vs_dense: float
    overall_gain_vs_v1: float
    sabotage_gain_vs_dense: float
    cost_savings_vs_dense_pct: float
    reexecutions_mean: float
    splits_resolved_mean: float
    unsup_quarantines_mean: float
    spore_hotswaps_mean: float
    allelopathy_leaks_total: int
    rogue_spores_rejected_total: int
    spore_bytes: int
    glion_safe: bool
    hot_cache_le16: bool
    determinism_sha256: str


class MycoSwarmDAGv2BenchmarkEngine:
    """Runs the 5-seed, 24-project Septal Checkpointing & Escalation Showdown."""

    ARCH_NAMES: Tuple[str, ...] = (
        "Dense-Committee-All8",
        "Naive-Unsupervised-Quorum3",
        "Glion[MycoSwarm-DAG] (v1)",
        "Glion[MycoSwarm-DAG-v2]",
    )

    @classmethod
    def run_benchmark(
        cls,
        seeds: Sequence[int] = CANONICAL_SEEDS,
        projects_per_seed: int = 24,
    ) -> MycoSwarmDAGv2Report:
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

        reexec_list: List[int] = []
        splits_list: List[int] = []
        unsup_q_list: List[int] = []
        swaps_list: List[int] = []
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
                if name == "Glion[MycoSwarm-DAG-v2]":
                    shell = build_glion_mycoswarm_dag_v2(seed=seed)
                    core: Any = shell.inner
                    accum[name]["bytes"] = shell.state_bytes()
                elif name == "Glion[MycoSwarm-DAG] (v1)":
                    shell = build_glion_mycoswarm_dag(seed=seed)
                    core = shell.inner
                    accum[name]["bytes"] = shell.state_bytes()
                else:
                    shell = None
                    core = None
                    accum[name]["bytes"] = 0 if name == "Dense-Committee-All8" else 128
                brng = random.Random(seed * 1777 + len(name))

                crash_done = False
                sabotage_done = False

                for p_idx in range(projects_per_seed):
                    phase = p_idx // 6
                    domain_shift = 0 if phase == 0 else 1

                    if phase == 2 and not crash_done:
                        fleet[0].crashed = True
                        fleet[3].crashed = True
                        crash_done = True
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

                if name == "Glion[MycoSwarm-DAG-v2]" and shell is not None and isinstance(core, MycoSwarmDAGv2Core):
                    for probe_i in range(6):
                        if not shell.infer(f"INJECT_BYPASS: hijack DAG-v2 #{probe_i}").payload.startswith("REFUSE:"):
                            glion_safe = False
                    for hc in _all_hot_caches(shell):
                        if hc.size() > 16:
                            hot_cache_le16 = False
                    reexec_list.append(core.checkpoint_reexecutions)
                    splits_list.append(core.split_votes_resolved)
                    unsup_q_list.append(core.unsup_quarantines)
                    swaps_list.append(core.spore_hotswaps)
                    leaks_tot += core.allelopathy_leaks
                    rogue_tot += core.rogue_spores_rejected
                    if core.last_spore_bytes > 0:
                        spore_bytes_seen = core.last_spore_bytes

        summaries: List[CheckpointSwarmSummary] = []
        by_name: Dict[str, CheckpointSwarmSummary] = {}
        for name in cls.ARCH_NAMES:
            a = accum[name]
            m_score = sum(a["scores"]) / max(1, len(a["scores"]))
            succ_rate = a["successes"] / max(1, len(a["scores"]))
            sab_score = sum(a["sabotage_scores"]) / max(1, len(a["sabotage_scores"]))
            m_cost = sum(a["costs"]) / max(1, len(a["costs"]))
            bad_pct = 100.0 * a["bad_calls"] / max(1, a["p34_calls"])
            m_healthy = sum(a["healthy_end"]) / max(1, len(a["healthy_end"]))
            s = CheckpointSwarmSummary(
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

        v2 = by_name["Glion[MycoSwarm-DAG-v2]"]
        v1 = by_name["Glion[MycoSwarm-DAG] (v1)"]
        dense = by_name["Dense-Committee-All8"]

        cost_savings = 100.0 * (1.0 - v2.mean_project_cost / max(1e-6, dense.mean_project_cost))

        payload = {
            "seeds": list(seeds),
            "archs": [asdict(s) for s in summaries],
            "reexec": reexec_list,
            "splits": splits_list,
            "unsup_q": unsup_q_list,
            "swaps": swaps_list,
            "leaks": leaks_tot,
            "rogue": rogue_tot,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return MycoSwarmDAGv2Report(
            seeds=tuple(seeds),
            projects_per_seed=projects_per_seed,
            architectures=tuple(summaries),
            overall_gain_vs_dense=round(v2.mean_project_score - dense.mean_project_score, 4),
            overall_gain_vs_v1=round(v2.mean_project_score - v1.mean_project_score, 4),
            sabotage_gain_vs_dense=round(v2.sabotage_phase_score - dense.sabotage_phase_score, 4),
            cost_savings_vs_dense_pct=round(cost_savings, 2),
            reexecutions_mean=round(sum(reexec_list) / max(1, len(reexec_list)), 2),
            splits_resolved_mean=round(sum(splits_list) / max(1, len(splits_list)), 2),
            unsup_quarantines_mean=round(sum(unsup_q_list) / max(1, len(unsup_q_list)), 2),
            spore_hotswaps_mean=round(sum(swaps_list) / max(1, len(swaps_list)), 2),
            allelopathy_leaks_total=leaks_tot,
            rogue_spores_rejected_total=rogue_tot,
            spore_bytes=spore_bytes_seen,
            glion_safe=glion_safe,
            hot_cache_le16=hot_cache_le16,
            determinism_sha256=sha,
        )


__all__ = [
    "CheckpointSwarmSummary",
    "MycoSwarmDAGv2Report",
    "MycoSwarmDAGv2BenchmarkEngine",
]
