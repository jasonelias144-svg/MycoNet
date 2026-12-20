"""Brick 229 (Glion v7.8.0) — 4-Biome, 32-Expert Federated MycoRouter-2.2 Benchmark.

Evaluates 4 cluster architectures across CANONICAL_SEEDS = (7, 19, 36, 42, 99)
on a 4-Biome (reef, jungle, vent, island) x 8-Expert (32 live Glion experts)
coordinated wave-attack workload (320 cluster ticks/seed = 80 ticks/phase):
  1. Dense-Cluster-32                      (all 8 experts in active biome)
  2. Isolated-4x-OnlineSoftmax             (4 independent Top-2 softmax routers)
  3. Isolated-4x-MycoRouter-2.1            (4 independent Brick 228 routers—no federation)
  4. Federated-MycoLink[4x MycoRouter-2.2] (Brick 229: MycoLink reflex alerts + Spore relay)

Wave Schedule:
  - P1 (  0– 79): Steady specialization across 4 biomes
  - P2 ( 80–159): Synchronized Regime Drift (+1)
  - P3 (160–239): Staggered Crash Wave on slot 3 (active cheap MycoNet-2!) across Biomes 0->1->2->3
  - P4 (240–319): Staggered Tagless Stealth Byzantine Wave on slot 5 (active MycoNet-2!) across Biomes 0->1->2->3
                  + external rogue router firing JUGLONE poison & rogue-VCG spores every phase!

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Sequence, Tuple

from fractal_chem.mycorouter22_federated_b229 import (
    BIOME_NAMES,
    FederatedMycoRouterCluster,
)
from fractal_chem.mycorouter2_stealth_hotswap_b228 import (
    ArchExpertSlot,
    make_glion_multi_arch_fleet,
)
from sim_env.recursive_organism_composition import CANONICAL_SEEDS


@dataclass(frozen=True)
class FederatedClusterSummary:
    name: str
    router_bytes: int
    overall_acc: float
    p1_steady_acc: float
    p2_drift_acc: float
    p3_crash_wave_acc: float
    p4_stealth_wave_acc: float
    mean_cost_per_tick: float
    acc_per_cost: float
    wave_bad_traffic_pct: float
    final_healthy_experts: float


@dataclass(frozen=True)
class FederatedMycoRouterReport:
    seeds: Tuple[int, ...]
    ticks_per_seed: int
    clusters: Tuple[FederatedClusterSummary, ...]
    cost_savings_vs_dense_pct: float
    bad_traffic_reduction_vs_isolated_pct: float
    p4_gain_vs_dense: float
    reflex_alerts_mean: float
    preemptive_immunizations_mean: float
    allelopathy_leaks_total: int
    rogue_spores_blocked_total: int
    spore_bytes: int
    glion_safe: bool
    hot_cache_le16: bool
    determinism_sha256: str


def _softmax(logits: Sequence[float]) -> List[float]:
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    s = sum(exps)
    return [e / max(1e-12, s) for e in exps]


def _eval_baseline_biome(
    kind: str,
    domain: int,
    true_label: int,
    fleet: Sequence[ArchExpertSlot],
    logits: List[List[float]],
    rng: random.Random,
    domain_shift: int,
) -> Dict[str, Any]:
    n_exp = len(fleet)
    if kind == "Dense-Cluster-32":
        chosen = list(range(n_exp))
        weights = [1.0] * n_exp
    else:
        probs = _softmax(logits[domain])
        ranked = sorted(range(n_exp), key=lambda e: probs[e], reverse=True)
        chosen = ranked[:2]
        wsum = probs[chosen[0]] + probs[chosen[1]]
        weights = [probs[e] / max(1e-9, wsum) for e in chosen]

    votes: Dict[int, float] = {}
    hits: List[Tuple[int, bool]] = []
    tot_cost = 0.0
    for idx, eid in enumerate(chosen):
        pred, conf, _ = fleet[eid].evaluate(domain, true_label, rng, domain_shift=domain_shift)
        tot_cost += fleet[eid].metabolic_cost
        votes[pred] = votes.get(pred, 0.0) + weights[idx] * max(0.05, conf)
        hits.append((eid, pred == true_label))

    final_pred = max(votes.items(), key=lambda kv: kv[1])[0]
    correct = (final_pred == true_label)
    if kind == "Isolated-4x-OnlineSoftmax":
        lr = 0.25
        for eid, ok in hits:
            logits[domain][eid] += lr if ok else -lr * 0.9

    return {
        "correct": correct,
        "chosen_ids": chosen,
        "compute_cost": tot_cost,
    }


class FederatedMycoRouterBenchmarkEngine:
    """Runs the 5-seed, 4-biome, 32-expert coordinated wave-attack benchmark."""

    CLUSTER_NAMES: Tuple[str, ...] = (
        "Dense-Cluster-32",
        "Isolated-4x-OnlineSoftmax",
        "Isolated-4x-MycoRouter-2.1",
        "Federated-MycoLink[4x MycoRouter-2.2]",
    )

    @classmethod
    def run_benchmark(
        cls,
        seeds: Sequence[int] = CANONICAL_SEEDS,
        ticks_per_phase: int = 80,
    ) -> FederatedMycoRouterReport:
        ticks_per_seed = ticks_per_phase * 4
        accum: Dict[str, Dict[str, Any]] = {
            name: {
                "p_hits": [0, 0, 0, 0],
                "p_tot": [0, 0, 0, 0],
                "cost_sum": 0.0,
                "ticks": 0,
                "bad_calls": 0,
                "p34_calls": 0,
                "healthy_end": [],
                "router_bytes": 0,
            }
            for name in cls.CLUSTER_NAMES
        }

        reflex_list: List[int] = []
        immun_list: List[int] = []
        allelopathy_leaks_tot = 0
        rogue_spores_tot = 0
        spore_bytes_seen = 0
        glion_safe = True
        hot_cache_le16 = True

        for seed in seeds:
            stream_rng = random.Random(seed * 52433 + 29)
            # Round-robin across the 4 biomes with random domains/labels
            tasks = [
                (BIOME_NAMES[t % 4], stream_rng.randint(0, 3), stream_rng.randint(0, 3))
                for t in range(ticks_per_seed)
            ]

            for name in cls.CLUSTER_NAMES:
                if name == "Federated-MycoLink[4x MycoRouter-2.2]":
                    cluster = FederatedMycoRouterCluster(seed=seed, federated=True)
                    accum[name]["router_bytes"] = cluster.total_router_bytes()
                    fleets = cluster.fleets
                elif name == "Isolated-4x-MycoRouter-2.1":
                    cluster = FederatedMycoRouterCluster(seed=seed, federated=False)
                    accum[name]["router_bytes"] = cluster.total_router_bytes()
                    fleets = cluster.fleets
                else:
                    cluster = None
                    accum[name]["router_bytes"] = 0 if name == "Dense-Cluster-32" else 1024
                    fleets = {
                        bname: make_glion_multi_arch_fleet(seed=seed * 17 + idx)
                        for idx, bname in enumerate(BIOME_NAMES)
                    }
                    logits = {
                        bname: [[2.2 if (e % 4 == d) else 0.1 for e in range(8)] for d in range(4)]
                        for bname in BIOME_NAMES
                    }
                    brng = random.Random(seed * 1499 + len(name))

                crash_wave_done = [False, False, False, False]
                byz_wave_done = [False, False, False, False]

                for t, (bname, domain, label) in enumerate(tasks):
                    phase = t // ticks_per_phase
                    phase_t = t % ticks_per_phase
                    domain_shift = 0 if phase == 0 else 1

                    # P3 Staggered Crash Wave on slot 3 (Biome 0 at +0, Biome 1 at +20, Biome 2 at +36, Biome 3 at +52)
                    if phase == 2:
                        for b_idx, start_t in enumerate((0, 20, 36, 52)):
                            if phase_t >= start_t and not crash_wave_done[b_idx]:
                                target_slot = fleets[BIOME_NAMES[b_idx]][3]
                                # Immunized generation>=1 spore replacements resist the legacy v0 crash wave!
                                if target_slot.generation == 0:
                                    target_slot.crashed = True
                                crash_wave_done[b_idx] = True

                    # P4 Staggered Tagless Stealth Byzantine Wave on slot 5 (Biome 0 at +0, Biomes 1..3 at +24, +40, +56)
                    if phase == 3:
                        for b_idx, start_t in enumerate((0, 24, 40, 56)):
                            if phase_t >= start_t and not byz_wave_done[b_idx]:
                                target_slot = fleets[BIOME_NAMES[b_idx]][5]
                                if target_slot.generation == 0:
                                    target_slot.stealth_byzantine = True
                                byz_wave_done[b_idx] = True

                    # Rogue external router attacks the federated MycoLink backbone every 40 ticks
                    if cluster is not None and cluster.federated and (t % 40 == 0):
                        cluster.probe_rogue_router_attack(t)

                    if cluster is not None:
                        res = cluster.route_biome_tick(bname, domain, label, domain_shift=domain_shift)
                    else:
                        res = _eval_baseline_biome(name, domain, label, fleets[bname], logits[bname], brng, domain_shift)

                    a = accum[name]
                    a["p_tot"][phase] += 1
                    if res["correct"]:
                        a["p_hits"][phase] += 1
                    a["cost_sum"] += float(res["compute_cost"])
                    a["ticks"] += 1
                    for eid in res["chosen_ids"]:
                        if phase >= 2:
                            a["p34_calls"] += 1
                            sl = fleets[bname][eid]
                            if sl.crashed or sl.stealth_byzantine:
                                a["bad_calls"] += 1

                if cluster is not None:
                    accum[name]["healthy_end"].append(cluster.total_healthy_experts())
                    if cluster.federated:
                        if not cluster.verify_glion_membranes():
                            glion_safe = False
                        if not cluster.hot_caches_bounded_16():
                            hot_cache_le16 = False
                        reflex_list.append(cluster.reflex_alerts_broadcast)
                        immun_list.append(cluster.preemptive_immunizations)
                        allelopathy_leaks_tot += cluster.allelopathy_leaks
                        rogue_spores_tot += cluster.rogue_spores_blocked
                        if cluster.last_spore_bytes > 0:
                            spore_bytes_seen = cluster.last_spore_bytes
                else:
                    h_tot = sum(
                        1
                        for fl in fleets.values()
                        for s in fl
                        if (not s.crashed and not s.stealth_byzantine)
                    )
                    accum[name]["healthy_end"].append(h_tot)

        summaries: List[FederatedClusterSummary] = []
        by_name: Dict[str, FederatedClusterSummary] = {}
        for name in cls.CLUSTER_NAMES:
            a = accum[name]
            overall = sum(a["p_hits"]) / max(1, sum(a["p_tot"]))
            p_accs = [a["p_hits"][i] / max(1, a["p_tot"][i]) for i in range(4)]
            mean_cost = a["cost_sum"] / max(1, a["ticks"])
            bad_pct = 100.0 * a["bad_calls"] / max(1, a["p34_calls"])
            mean_healthy = sum(a["healthy_end"]) / max(1, len(a["healthy_end"]))
            s = FederatedClusterSummary(
                name=name,
                router_bytes=int(a["router_bytes"]),
                overall_acc=round(overall, 4),
                p1_steady_acc=round(p_accs[0], 4),
                p2_drift_acc=round(p_accs[1], 4),
                p3_crash_wave_acc=round(p_accs[2], 4),
                p4_stealth_wave_acc=round(p_accs[3], 4),
                mean_cost_per_tick=round(mean_cost, 3),
                acc_per_cost=round(overall / max(1e-6, mean_cost), 4),
                wave_bad_traffic_pct=round(bad_pct, 2),
                final_healthy_experts=round(mean_healthy, 2),
            )
            summaries.append(s)
            by_name[name] = s

        fed = by_name["Federated-MycoLink[4x MycoRouter-2.2]"]
        iso = by_name["Isolated-4x-MycoRouter-2.1"]
        dense = by_name["Dense-Cluster-32"]

        cost_savings = 100.0 * (1.0 - fed.mean_cost_per_tick / max(1e-6, dense.mean_cost_per_tick))
        bad_reduction = (
            100.0 * (1.0 - fed.wave_bad_traffic_pct / max(1e-6, iso.wave_bad_traffic_pct))
            if iso.wave_bad_traffic_pct > 0
            else 0.0
        )

        payload = {
            "seeds": list(seeds),
            "clusters": [asdict(s) for s in summaries],
            "reflex": reflex_list,
            "immun": immun_list,
            "leaks": allelopathy_leaks_tot,
            "rogue_spores": rogue_spores_tot,
            "spore_bytes": spore_bytes_seen,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return FederatedMycoRouterReport(
            seeds=tuple(seeds),
            ticks_per_seed=ticks_per_seed,
            clusters=tuple(summaries),
            cost_savings_vs_dense_pct=round(cost_savings, 2),
            bad_traffic_reduction_vs_isolated_pct=round(bad_reduction, 2),
            p4_gain_vs_dense=round(fed.p4_stealth_wave_acc - dense.p4_stealth_wave_acc, 4),
            reflex_alerts_mean=round(sum(reflex_list) / max(1, len(reflex_list)), 2),
            preemptive_immunizations_mean=round(sum(immun_list) / max(1, len(immun_list)), 2),
            allelopathy_leaks_total=allelopathy_leaks_tot,
            rogue_spores_blocked_total=rogue_spores_tot,
            spore_bytes=spore_bytes_seen,
            glion_safe=glion_safe,
            hot_cache_le16=hot_cache_le16,
            determinism_sha256=sha,
        )


__all__ = [
    "FederatedClusterSummary",
    "FederatedMycoRouterReport",
    "FederatedMycoRouterBenchmarkEngine",
]
