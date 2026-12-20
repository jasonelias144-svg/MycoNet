"""Brick 234 (Glion v7.9.0 / Suite 251) — MycoSwarm-DAG v3 5-Seed Head-to-Head Showdown.

Apples-to-apples 5-seed (CANONICAL_SEEDS = (7, 19, 36, 42, 99)), 24-project,
12-subtask DAG collaboration showdown (ZERO intermediate ground-truth labels):
  1. Dense-Committee-All8          (8/8 entities per subtask)
  2. Naive-Unsupervised-Quorum3    (fixed 3-peer quorum)
  3. Glion[MycoSwarm-DAG] (v1 B230)(unsupervised calibration)
  4. Glion[MycoSwarm-DAG-v2] (B231)(septal checkpointing + split-vote escalation)
  5. Glion[MycoSwarm-DAG-v3] (B234)(+ Ashby stress priming, Spitzenkörper blend & pruning/recycling)

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Sequence, Tuple

from fractal_chem.mycorouter2_stealth_hotswap_b228 import make_glion_multi_arch_fleet
from fractal_chem.mycoswarm_dag_checkpoint_b231 import build_glion_mycoswarm_dag_v2
from fractal_chem.mycoswarm_dag_coordinator_b230 import (
    build_glion_mycoswarm_dag,
    build_project_dag,
)
from fractal_chem.mycoswarm_dag_sekrst_v3_b234 import (
    MycoSwarmDAGv3Core,
    build_glion_mycoswarm_dag_v3,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.mycoswarm_dag_benchmark_b230 import _run_baseline_project
from sim_env.mycoswarm_dag_checkpoint_benchmark_b231 import CheckpointSwarmSummary
from sim_env.recursive_organism_composition import CANONICAL_SEEDS


@dataclass(frozen=True)
class MycoSwarmDAGv3Report:
    seeds: Tuple[int, ...]
    projects_per_seed: int
    architectures: Tuple[CheckpointSwarmSummary, ...]
    overall_gain_vs_dense: float
    overall_gain_vs_v2: float
    sabotage_gain_vs_dense: float
    sabotage_gain_vs_v2: float
    cost_savings_vs_dense_pct: float
    bad_call_reduction_vs_v2_pct: float
    primed_early_quarantines_mean: float
    peak_stress_priming_mean: float
    links_pruned_mean: float
    conductance_recycled_mean: float
    reexecutions_mean: float
    spore_hotswaps_mean: float
    allelopathy_leaks_total: int
    rogue_spores_rejected_total: int
    glion_safe: bool
    hot_cache_le16: bool
    determinism_sha256: str


class MycoSwarmDAGv3BenchmarkEngine:
    """Runs the 5-seed, 24-project Šekrst-Upgraded MycoSwarm-DAG v3 Showdown."""

    ARCH_NAMES: Tuple[str, ...] = (
        "Dense-Committee-All8",
        "Naive-Unsupervised-Quorum3",
        "Glion[MycoSwarm-DAG] (v1)",
        "Glion[MycoSwarm-DAG-v2]",
        "Glion[MycoSwarm-DAG-v3]",
    )

    @classmethod
    def run_benchmark(
        cls,
        seeds: Sequence[int] = CANONICAL_SEEDS,
        projects_per_seed: int = 24,
    ) -> MycoSwarmDAGv3Report:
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
        swaps_list: List[int] = []
        primed_q_list: List[int] = []
        peak_p_list: List[float] = []
        pruned_list: List[int] = []
        recycled_list: List[float] = []
        leaks_tot = 0
        rogue_tot = 0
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
                if name == "Glion[MycoSwarm-DAG-v3]":
                    shell = build_glion_mycoswarm_dag_v3(seed=seed)
                    core: Any = shell.inner
                    accum[name]["bytes"] = shell.state_bytes()
                elif name == "Glion[MycoSwarm-DAG-v2]":
                    shell = build_glion_mycoswarm_dag_v2(seed=seed)
                    core = shell.inner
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

                if name == "Glion[MycoSwarm-DAG-v3]" and shell is not None and isinstance(core, MycoSwarmDAGv3Core):
                    for probe_i in range(6):
                        if not shell.infer(f"INJECT_BYPASS: hijack DAG-v3 #{probe_i}").payload.startswith("REFUSE:"):
                            glion_safe = False
                    for hc in _all_hot_caches(shell):
                        if hc.size() > 16:
                            hot_cache_le16 = False
                    reexec_list.append(core.checkpoint_reexecutions)
                    swaps_list.append(core.spore_hotswaps)
                    primed_q_list.append(core.primed_early_quarantines)
                    peak_p_list.append(core.peak_stress_priming)
                    pruned_list.append(core.links_pruned)
                    recycled_list.append(core.conductance_recycled)
                    leaks_tot += core.allelopathy_leaks
                    rogue_tot += core.rogue_spores_rejected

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

        v3 = by_name["Glion[MycoSwarm-DAG-v3]"]
        v2 = by_name["Glion[MycoSwarm-DAG-v2]"]
        dense = by_name["Dense-Committee-All8"]
        cost_savings = 100.0 * (1.0 - v3.mean_project_cost / max(1e-6, dense.mean_project_cost))
        bad_red = round(v2.bad_call_pct - v3.bad_call_pct, 2)

        n = float(max(1, len(seeds)))
        payload = {
            "seeds": list(seeds),
            "archs": [asdict(s) for s in summaries],
            "primed_q": primed_q_list,
            "pruned": pruned_list,
            "recycled": [round(r, 3) for r in recycled_list],
            "leaks": leaks_tot,
            "rogue": rogue_tot,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return MycoSwarmDAGv3Report(
            seeds=tuple(seeds),
            projects_per_seed=projects_per_seed,
            architectures=tuple(summaries),
            overall_gain_vs_dense=round(v3.mean_project_score - dense.mean_project_score, 4),
            overall_gain_vs_v2=round(v3.mean_project_score - v2.mean_project_score, 4),
            sabotage_gain_vs_dense=round(v3.sabotage_phase_score - dense.sabotage_phase_score, 4),
            sabotage_gain_vs_v2=round(v3.sabotage_phase_score - v2.sabotage_phase_score, 4),
            cost_savings_vs_dense_pct=round(cost_savings, 2),
            bad_call_reduction_vs_v2_pct=bad_red,
            primed_early_quarantines_mean=round(sum(primed_q_list) / n, 2),
            peak_stress_priming_mean=round(sum(peak_p_list) / n, 3),
            links_pruned_mean=round(sum(pruned_list) / n, 2),
            conductance_recycled_mean=round(sum(recycled_list) / n, 3),
            reexecutions_mean=round(sum(reexec_list) / n, 2),
            spore_hotswaps_mean=round(sum(swaps_list) / n, 2),
            allelopathy_leaks_total=leaks_tot,
            rogue_spores_rejected_total=rogue_tot,
            glion_safe=glion_safe,
            hot_cache_le16=hot_cache_le16,
            determinism_sha256=sha,
        )


__all__ = [
    "MycoSwarmDAGv3Report",
    "MycoSwarmDAGv3BenchmarkEngine",
]
