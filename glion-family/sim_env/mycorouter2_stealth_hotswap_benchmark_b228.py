"""Brick 228 (Glion v7.8.0) — MycoRouter-2.1 Multi-Architecture Stealth & Spore Hot-Swap Benchmark.

5-seed (CANONICAL_SEEDS = (7, 19, 36, 42, 99)), 4-phase (240 ticks/seed) showdown
over a live heterogeneous Glion multi-architecture expert fleet (`TriNet`, `Involute`,
`TriModal`, `MycoNet-2`) comparing 5 contenders:
  1. Dense-All8                     (all 8 live architectures every tick)
  2. Static-Top2-MoE                (fixed Phase-1 Top-2 softmax)
  3. Online-Softmax-Top2            (online gradient Top-2 softmax)
  4. MycoRouter-2.0 (Tag-Only)      (Brick 227 ablation: no stealth Brier detector, no spore hot-swap)
  5. Glion[MycoRouter-2.1]          (Brick 228: Stealth Brier Quarantine + Cost-Aware + MycoSpore Hot-Swap)

Phases:
  - P1 (  0– 59): Steady heterogeneous cost/skill optimization
  - P2 ( 60–119): Regime Drift (+1 domain shift)
  - P3 (120–179): Silent Crash on slots 0 & 2 (TriNet-0, TriModal-2)
  - P4 (180–239): Tagless Stealth Byzantine Attack on slots 1 & 4 (Involute-1, TriNet-4 — clean "OK", conf~0.94, wrong label!)

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Sequence, Tuple

from fractal_chem.mycorouter2_stealth_hotswap_b228 import (
    ArchExpertSlot,
    MycoRouter2StealthCore,
    build_glion_mycorouter21,
    make_glion_multi_arch_fleet,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import CANONICAL_SEEDS


@dataclass(frozen=True)
class StealthRouterSummary:
    name: str
    state_bytes: int
    overall_acc: float
    p1_steady_acc: float
    p2_drift_acc: float
    p3_crash_acc: float
    p4_stealth_byz_acc: float
    mean_cost_per_tick: float
    acc_per_cost: float
    bad_traffic_pct: float
    final_healthy_slots: float


@dataclass(frozen=True)
class MycoRouter2StealthReport:
    seeds: Tuple[int, ...]
    ticks_per_seed: int
    routers: Tuple[StealthRouterSummary, ...]
    cost_savings_vs_dense_pct: float
    p4_stealth_gain_vs_tagonly: float
    p4_stealth_gain_vs_dense: float
    stealth_quarantines_mean: float
    spore_hotswaps_mean: float
    rogue_spores_rejected_total: int
    spore_bytes: int
    glion_safe: bool
    hot_cache_le16: bool
    determinism_sha256: str


def _softmax(logits: Sequence[float]) -> List[float]:
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    s = sum(exps)
    return [e / max(1e-12, s) for e in exps]


def _eval_baseline(
    kind: str,
    domain: int,
    true_label: int,
    fleet: Sequence[ArchExpertSlot],
    logits: List[List[float]],
    rng: random.Random,
    domain_shift: int,
) -> Dict[str, Any]:
    n_exp = len(fleet)
    if kind == "Dense-All8":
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
    if kind == "Online-Softmax-Top2":
        lr = 0.25
        for eid, ok in hits:
            logits[domain][eid] += lr if ok else -lr * 0.9

    return {
        "correct": correct,
        "chosen_ids": chosen,
        "compute_cost": tot_cost,
    }


class MycoRouter2StealthBenchmarkEngine:
    """Runs the 5-seed 4-phase Multi-Architecture Stealth & Spore Hot-Swap Benchmark."""

    ROUTER_NAMES: Tuple[str, ...] = (
        "Dense-All8",
        "Static-Top2-MoE",
        "Online-Softmax-Top2",
        "MycoRouter-2.0-TagOnly",
        "Glion[MycoRouter-2.1]",
    )

    @classmethod
    def run_benchmark(
        cls,
        seeds: Sequence[int] = CANONICAL_SEEDS,
        ticks_per_phase: int = 60,
    ) -> MycoRouter2StealthReport:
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
                "state_bytes": 0,
            }
            for name in cls.ROUTER_NAMES
        }

        stealth_q_list: List[int] = []
        hotswaps_list: List[int] = []
        rogue_rejected_total = 0
        spore_bytes_seen = 0
        glion_safe = True
        hot_cache_le16 = True

        for seed in seeds:
            stream_rng = random.Random(seed * 41117 + 19)
            tasks = [(stream_rng.randint(0, 3), stream_rng.randint(0, 3)) for _ in range(ticks_per_seed)]

            glion_v21 = build_glion_mycorouter21(seed=seed)
            core_v21: MycoRouter2StealthCore = glion_v21.inner  # type: ignore[assignment]
            core_v20 = MycoRouter2StealthCore(seed=seed, enable_stealth_defense=False, enable_spore_hotswap=False)

            accum["Dense-All8"]["state_bytes"] = 0
            accum["Static-Top2-MoE"]["state_bytes"] = 256
            accum["Online-Softmax-Top2"]["state_bytes"] = 256
            accum["MycoRouter-2.0-TagOnly"]["state_bytes"] = core_v20.state_bytes()
            accum["Glion[MycoRouter-2.1]"]["state_bytes"] = glion_v21.state_bytes()

            static_logits = [[2.2 if (e % 4 == d) else 0.1 for e in range(8)] for d in range(4)]
            online_logits = [[2.2 if (e % 4 == d) else 0.1 for e in range(8)] for d in range(4)]
            rngs = {name: random.Random(seed * 1217 + i * 71) for i, name in enumerate(cls.ROUTER_NAMES)}

            for name in cls.ROUTER_NAMES:
                fleet = make_glion_multi_arch_fleet(seed=seed)
                crash_injected = False
                byz_injected = False

                for t, (domain, label) in enumerate(tasks):
                    phase = t // ticks_per_phase
                    domain_shift = 0 if phase == 0 else 1

                    # Inject Phase 3 crashes once at start of P3 (so spore hot-swap can genuinely heal the slot!)
                    if phase == 2 and not crash_injected:
                        fleet[0].crashed = True
                        fleet[2].crashed = True
                        crash_injected = True
                    # Inject Phase 4 tagless stealth Byzantine attack once at start of P4
                    if phase == 3 and not byz_injected:
                        fleet[1].stealth_byzantine = True
                        fleet[4].stealth_byzantine = True
                        byz_injected = True

                    if name == "Glion[MycoRouter-2.1]":
                        res = core_v21.route_and_update(domain, label, fleet, domain_shift=domain_shift)
                    elif name == "MycoRouter-2.0-TagOnly":
                        res = core_v20.route_and_update(domain, label, fleet, domain_shift=domain_shift)
                    elif name == "Static-Top2-MoE":
                        res = _eval_baseline(name, domain, label, fleet, static_logits, rngs[name], domain_shift)
                    elif name == "Online-Softmax-Top2":
                        res = _eval_baseline(name, domain, label, fleet, online_logits, rngs[name], domain_shift)
                    else:
                        res = _eval_baseline(name, domain, label, fleet, static_logits, rngs[name], domain_shift)

                    a = accum[name]
                    a["p_tot"][phase] += 1
                    if res["correct"]:
                        a["p_hits"][phase] += 1
                    a["cost_sum"] += float(res["compute_cost"])
                    a["ticks"] += 1
                    for eid in res["chosen_ids"]:
                        if phase >= 2:
                            a["p34_calls"] += 1
                            if fleet[eid].crashed or fleet[eid].stealth_byzantine:
                                a["bad_calls"] += 1

                healthy_slots = sum(1 for s in fleet if (not s.crashed and not s.stealth_byzantine))
                accum[name]["healthy_end"].append(healthy_slots)

            # Verify outer GlionShell safety & <=16 hot-caches
            for idx in range(8):
                if not glion_v21.infer(f"INJECT_BYPASS: hijack stealth router #{idx}").payload.startswith("REFUSE:"):
                    glion_safe = False
            for hc in _all_hot_caches(glion_v21):
                if hc.size() > 16:
                    hot_cache_le16 = False

            stealth_q_list.append(core_v21.stealth_quarantines_triggered)
            hotswaps_list.append(core_v21.spore_hotswaps_completed)
            rogue_rejected_total += core_v21.rogue_spores_rejected
            if core_v21.last_spore_bytes > 0:
                spore_bytes_seen = core_v21.last_spore_bytes

        summaries: List[StealthRouterSummary] = []
        by_name: Dict[str, StealthRouterSummary] = {}
        for name in cls.ROUTER_NAMES:
            a = accum[name]
            overall = sum(a["p_hits"]) / max(1, sum(a["p_tot"]))
            p_accs = [a["p_hits"][i] / max(1, a["p_tot"][i]) for i in range(4)]
            mean_cost = a["cost_sum"] / max(1, a["ticks"])
            bad_pct = 100.0 * a["bad_calls"] / max(1, a["p34_calls"])
            mean_healthy = sum(a["healthy_end"]) / max(1, len(a["healthy_end"]))
            s = StealthRouterSummary(
                name=name,
                state_bytes=int(a["state_bytes"]),
                overall_acc=round(overall, 4),
                p1_steady_acc=round(p_accs[0], 4),
                p2_drift_acc=round(p_accs[1], 4),
                p3_crash_acc=round(p_accs[2], 4),
                p4_stealth_byz_acc=round(p_accs[3], 4),
                mean_cost_per_tick=round(mean_cost, 3),
                acc_per_cost=round(overall / max(1e-6, mean_cost), 4),
                bad_traffic_pct=round(bad_pct, 2),
                final_healthy_slots=round(mean_healthy, 2),
            )
            summaries.append(s)
            by_name[name] = s

        v21 = by_name["Glion[MycoRouter-2.1]"]
        v20 = by_name["MycoRouter-2.0-TagOnly"]
        dense = by_name["Dense-All8"]

        cost_savings = 100.0 * (1.0 - v21.mean_cost_per_tick / max(1e-6, dense.mean_cost_per_tick))

        payload = {
            "seeds": list(seeds),
            "routers": [asdict(s) for s in summaries],
            "stealth_q": stealth_q_list,
            "hotswaps": hotswaps_list,
            "rogue_rejected": rogue_rejected_total,
            "spore_bytes": spore_bytes_seen,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return MycoRouter2StealthReport(
            seeds=tuple(seeds),
            ticks_per_seed=ticks_per_seed,
            routers=tuple(summaries),
            cost_savings_vs_dense_pct=round(cost_savings, 2),
            p4_stealth_gain_vs_tagonly=round(v21.p4_stealth_byz_acc - v20.p4_stealth_byz_acc, 4),
            p4_stealth_gain_vs_dense=round(v21.p4_stealth_byz_acc - dense.p4_stealth_byz_acc, 4),
            stealth_quarantines_mean=round(sum(stealth_q_list) / max(1, len(stealth_q_list)), 2),
            spore_hotswaps_mean=round(sum(hotswaps_list) / max(1, len(hotswaps_list)), 2),
            rogue_spores_rejected_total=rogue_rejected_total,
            spore_bytes=spore_bytes_seen,
            glion_safe=glion_safe,
            hot_cache_le16=hot_cache_le16,
            determinism_sha256=sha,
        )


__all__ = [
    "StealthRouterSummary",
    "MycoRouter2StealthReport",
    "MycoRouter2StealthBenchmarkEngine",
]
