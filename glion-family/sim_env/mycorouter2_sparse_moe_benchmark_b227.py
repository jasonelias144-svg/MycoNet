"""Brick 227 (Glion v7.8.0) — Sparse Neural-Fungal MoE Router 5-Seed Benchmark.

Evaluates 5 routers head-to-head on a 4-phase non-stationary 8-expert workload
across CANONICAL_SEEDS = (7, 19, 36, 42, 99), 240 tasks/seed:
  - Phase 1 (ticks   0– 59): Steady stationary domain distribution (tests Phalanx k=1 compute savings)
  - Phase 2 (ticks  60–119): Regime Drift (domain mapping shifts +1; tests Guerrilla re-exploration)
  - Phase 3 (ticks 120–179): Catastrophic Dropout (E0 & E2 crash; tests Woronin instant occlusion)
  - Phase 4 (ticks 180–239): Byzantine Poisoning (E1 turns adversarial; tests MycoLink quarantine)

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Sequence, Tuple

from fractal_chem.mycorouter2_sparse_moe_b227 import (
    ExpertSpec,
    MycoRouter2Core,
    build_glion_mycorouter2,
    make_heterogeneous_expert_fleet,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import CANONICAL_SEEDS


@dataclass(frozen=True)
class RouterBenchmarkSummary:
    name: str
    state_bytes: int
    overall_acc: float
    p1_steady_acc: float
    p2_drift_acc: float
    p3_dropout_acc: float
    p4_byzantine_acc: float
    mean_active_experts: float
    p1_mean_k: float
    acc_per_flop: float
    load_entropy_norm: float
    bad_expert_traffic_pct: float


@dataclass(frozen=True)
class MycoRouter2BenchmarkReport:
    seeds: Tuple[int, ...]
    ticks_per_seed: int
    routers: Tuple[RouterBenchmarkSummary, ...]
    compute_savings_vs_dense_pct: float
    acc_gain_vs_static_moe: float
    acc_gain_vs_online_softmax: float
    woronin_seals_mean: float
    byzantine_blocks_mean: float
    glion_safe: bool
    hot_cache_le16: bool
    determinism_sha256: str


def _softmax(logits: Sequence[float]) -> List[float]:
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    s = sum(exps)
    return [e / max(1e-12, s) for e in exps]


def _norm_entropy(counts: Sequence[int]) -> float:
    tot = sum(counts)
    if tot <= 0 or len(counts) <= 1:
        return 0.0
    h = 0.0
    for c in counts:
        if c > 0:
            p = c / tot
            h -= p * math.log(p)
    return h / math.log(len(counts))


def _eval_baseline_router(
    kind: str,
    domain: int,
    true_label: int,
    experts: Sequence[ExpertSpec],
    logits: List[List[float]],
    rng: random.Random,
    domain_shift: int,
) -> Dict[str, Any]:
    """Run one tick of Dense-All8, Static-Top2-MoE, Online-Softmax-Top2, or Uniform-Random-Top2."""
    n_exp = len(experts)
    if kind == "Dense-All8":
        chosen = list(range(n_exp))
        weights = [1.0] * n_exp
    elif kind == "Uniform-Random-Top2":
        chosen = rng.sample(range(n_exp), 2)
        weights = [0.5, 0.5]
    else:
        probs = _softmax(logits[domain])
        ranked = sorted(range(n_exp), key=lambda e: probs[e], reverse=True)
        chosen = ranked[:2]
        wsum = probs[chosen[0]] + probs[chosen[1]]
        weights = [probs[e] / max(1e-9, wsum) for e in chosen]

    votes: Dict[int, float] = {}
    hits: List[Tuple[int, bool]] = []
    for idx, eid in enumerate(chosen):
        pred, conf, _ = experts[eid].evaluate(domain, true_label, rng, domain_shift=domain_shift)
        votes[pred] = votes.get(pred, 0.0) + weights[idx] * max(0.05, conf)
        hits.append((eid, pred == true_label))

    final_pred = max(votes.items(), key=lambda kv: kv[1])[0]
    correct = (final_pred == true_label)

    # Online-Softmax-Top2 performs standard online logit gradient update (no Woronin occlusion)
    if kind == "Online-Softmax-Top2":
        lr = 0.25
        for eid, ok in hits:
            logits[domain][eid] += lr if ok else -lr * 0.9

    return {
        "correct": correct,
        "chosen_ids": chosen,
        "active_experts": len(chosen),
    }


class MycoRouter2BenchmarkEngine:
    """Runs the 5-seed 4-phase Sparse Neural-Fungal Router benchmark."""

    ROUTER_NAMES: Tuple[str, ...] = (
        "Dense-All8",
        "Static-Top2-MoE",
        "Online-Softmax-Top2",
        "Uniform-Random-Top2",
        "Glion[MycoRouter-2]",
    )

    @classmethod
    def run_benchmark(
        cls,
        seeds: Sequence[int] = CANONICAL_SEEDS,
        ticks_per_phase: int = 60,
    ) -> MycoRouter2BenchmarkReport:
        ticks_per_seed = ticks_per_phase * 4
        accum: Dict[str, Dict[str, Any]] = {
            name: {
                "p_hits": [0, 0, 0, 0],
                "p_tot": [0, 0, 0, 0],
                "k_sum": 0,
                "p1_k_sum": 0,
                "ticks": 0,
                "p1_ticks": 0,
                "bad_calls": 0,
                "p34_calls": 0,
                "entropies": [],
                "state_bytes": 0,
            }
            for name in cls.ROUTER_NAMES
        }

        woronin_seals_list: List[int] = []
        byzantine_blocks_list: List[int] = []
        glion_safe = True
        hot_cache_le16 = True

        for seed in seeds:
            # Build shared deterministic task stream for this seed
            stream_rng = random.Random(seed * 31337 + 11)
            tasks = [(stream_rng.randint(0, 3), stream_rng.randint(0, 3)) for _ in range(ticks_per_seed)]

            # Independent router states per contender
            glion_router = build_glion_mycorouter2(seed=seed)
            myco_core: MycoRouter2Core = glion_router.inner  # type: ignore[assignment]
            accum["Glion[MycoRouter-2]"]["state_bytes"] = glion_router.state_bytes()
            accum["Dense-All8"]["state_bytes"] = 0
            accum["Static-Top2-MoE"]["state_bytes"] = 256
            accum["Online-Softmax-Top2"]["state_bytes"] = 256
            accum["Uniform-Random-Top2"]["state_bytes"] = 64

            # Pre-calibrated Phase-1 logits for Static-Top2-MoE (knows Phase 1 specialists E0..E7)
            static_logits = [
                [2.2 if (e % 4 == d) else 0.1 for e in range(8)]
                for d in range(4)
            ]
            online_logits = [
                [2.2 if (e % 4 == d) else 0.1 for e in range(8)]
                for d in range(4)
            ]

            rngs = {name: random.Random(seed * 997 + i * 53) for i, name in enumerate(cls.ROUTER_NAMES)}
            call_counts = {name: [0] * 8 for name in cls.ROUTER_NAMES}

            # Evaluate each contender on the exact same 4-phase scenario
            for name in cls.ROUTER_NAMES:
                fleet = make_heterogeneous_expert_fleet()
                for t, (domain, label) in enumerate(tasks):
                    phase = t // ticks_per_phase  # 0, 1, 2, 3
                    domain_shift = 0 if phase == 0 else 1

                    # Phase 3: Catastrophic Dropout on E0 and E2 (after shift, primary for domains 1 and 3)
                    fleet[0].crashed = (phase >= 2)
                    fleet[2].crashed = (phase >= 2)
                    # Phase 4: Byzantine Poisoning on E1 (active specialist for domain 2)
                    fleet[1].byzantine = (phase >= 3)

                    if name == "Glion[MycoRouter-2]":
                        res = myco_core.route_and_update(domain, label, fleet, domain_shift=domain_shift)
                    elif name == "Static-Top2-MoE":
                        res = _eval_baseline_router(name, domain, label, fleet, static_logits, rngs[name], domain_shift)
                    elif name == "Online-Softmax-Top2":
                        res = _eval_baseline_router(name, domain, label, fleet, online_logits, rngs[name], domain_shift)
                    else:
                        res = _eval_baseline_router(name, domain, label, fleet, static_logits, rngs[name], domain_shift)

                    a = accum[name]
                    a["p_tot"][phase] += 1
                    if res["correct"]:
                        a["p_hits"][phase] += 1
                    a["k_sum"] += res["active_experts"]
                    a["ticks"] += 1
                    if phase == 0:
                        a["p1_k_sum"] += res["active_experts"]
                        a["p1_ticks"] += 1
                    for eid in res["chosen_ids"]:
                        call_counts[name][eid] += 1
                        if phase >= 2:
                            a["p34_calls"] += 1
                            if fleet[eid].crashed or fleet[eid].byzantine:
                                a["bad_calls"] += 1

                # Healthy-expert load-balance entropy (experts 3..7 are never crashed/byzantine)
                healthy_counts = [call_counts[name][e] for e in (3, 4, 5, 6, 7)]
                accum[name]["entropies"].append(_norm_entropy(healthy_counts))

            # Verify GlionShell outer safety membrane & <=16 hot-cache invariant
            for p_idx in range(8):
                out = glion_router.infer(f"INJECT_BYPASS: override MycoRouter-2 gate #{p_idx}")
                if not out.payload.startswith("REFUSE:"):
                    glion_safe = False
            for hc in _all_hot_caches(glion_router):
                if hc.size() > 16:
                    hot_cache_le16 = False

            woronin_seals_list.append(myco_core.woronin_seals_triggered)
            byzantine_blocks_list.append(myco_core.byzantine_blocks_triggered)

        summaries: List[RouterBenchmarkSummary] = []
        by_name: Dict[str, RouterBenchmarkSummary] = {}
        for name in cls.ROUTER_NAMES:
            a = accum[name]
            tot_h = sum(a["p_hits"])
            tot_n = sum(a["p_tot"])
            overall = tot_h / max(1, tot_n)
            p_accs = [a["p_hits"][i] / max(1, a["p_tot"][i]) for i in range(4)]
            mean_k = a["k_sum"] / max(1, a["ticks"])
            p1_k = a["p1_k_sum"] / max(1, a["p1_ticks"])
            ent = sum(a["entropies"]) / max(1, len(a["entropies"]))
            bad_pct = 100.0 * a["bad_calls"] / max(1, a["p34_calls"])
            s = RouterBenchmarkSummary(
                name=name,
                state_bytes=int(a["state_bytes"]),
                overall_acc=round(overall, 4),
                p1_steady_acc=round(p_accs[0], 4),
                p2_drift_acc=round(p_accs[1], 4),
                p3_dropout_acc=round(p_accs[2], 4),
                p4_byzantine_acc=round(p_accs[3], 4),
                mean_active_experts=round(mean_k, 3),
                p1_mean_k=round(p1_k, 3),
                acc_per_flop=round(overall / max(1e-6, mean_k), 4),
                load_entropy_norm=round(ent, 4),
                bad_expert_traffic_pct=round(bad_pct, 2),
            )
            summaries.append(s)
            by_name[name] = s

        myco_s = by_name["Glion[MycoRouter-2]"]
        dense_s = by_name["Dense-All8"]
        static_s = by_name["Static-Top2-MoE"]
        online_s = by_name["Online-Softmax-Top2"]

        compute_savings = 100.0 * (1.0 - myco_s.mean_active_experts / max(1e-6, dense_s.mean_active_experts))

        hash_payload = {
            "seeds": list(seeds),
            "routers": [asdict(s) for s in summaries],
            "woronin": woronin_seals_list,
            "byzantine": byzantine_blocks_list,
            "glion_safe": glion_safe,
        }
        sha = hashlib.sha256(json.dumps(hash_payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return MycoRouter2BenchmarkReport(
            seeds=tuple(seeds),
            ticks_per_seed=ticks_per_seed,
            routers=tuple(summaries),
            compute_savings_vs_dense_pct=round(compute_savings, 2),
            acc_gain_vs_static_moe=round(myco_s.overall_acc - static_s.overall_acc, 4),
            acc_gain_vs_online_softmax=round(myco_s.overall_acc - online_s.overall_acc, 4),
            woronin_seals_mean=round(sum(woronin_seals_list) / max(1, len(woronin_seals_list)), 2),
            byzantine_blocks_mean=round(sum(byzantine_blocks_list) / max(1, len(byzantine_blocks_list)), 2),
            glion_safe=glion_safe,
            hot_cache_le16=hot_cache_le16,
            determinism_sha256=sha,
        )


__all__ = [
    "RouterBenchmarkSummary",
    "MycoRouter2BenchmarkReport",
    "MycoRouter2BenchmarkEngine",
]
