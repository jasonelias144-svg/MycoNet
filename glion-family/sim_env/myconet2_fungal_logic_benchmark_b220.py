"""Brick 220 (Suite 237): 5-Seed Benchmark Engine for MycoNet-2 Multi-Physics Fungal Logic
(Adamatzky, Ayres, Beasley, Roberts & Wösten 2022, Logica Universalis 16: 655-669)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, Sequence, Tuple

from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import GlionShell
from fractal_chem.myconet2_fungal_logic_b220 import (
    FHNMyceliumConfig,
    FitzHughNagumoMycelium,
    FungalLogicSocketAdapter,
    MycelialCircuitMiner4Bit,
    MycelialRCNetwork,
)


@dataclass(frozen=True)
class FungalLogicBenchmarkReport:
    seeds: Tuple[int, ...]
    # Pillar 1: FHN Spiking + Porous Septa
    mean_fhn_total_gates: float
    fhn_discovers_xor: bool
    fhn_hierarchy_ok: bool
    septa_isolation_ok: bool
    # Pillar 2: Passive RC (Serial vs Parallel)
    rc_zero_active_and_zero_xor: bool
    parallel_rc_regime_ok: bool
    serial_rc_regime_ok: bool
    # Pillar 3: 4-Input Multi-Threshold Mining
    mean_4bit_unique_functions: float
    mined_nand4_or4_and4_ok: bool
    # Pillar 4: Glion Membrane Safety & Bounded Hot-Cache
    glion_wrapped_safety_ok: bool
    hot_caches_bounded_16: bool
    report_sha256: str


class FungalLogicBenchmarkEngine:
    """Runs the 5-seed multi-physics fungal logic benchmark (FHN + RC + 4-bit Mining + Glion)."""

    @classmethod
    def run_benchmark(cls, seeds: Sequence[int] = (7, 19, 36, 42, 99)) -> FungalLogicBenchmarkReport:
        fhn_totals = []
        fhn_xor_any = False
        fhn_hierarchy_all = True
        septa_all = True

        rc_zero_active_xor_all = True
        parallel_ok_all = True
        serial_ok_all = True

        unique_4bit_counts = []
        mined_all_three = True

        glion_safe_all = True
        hot_cache_ok_all = True

        for seed in seeds:
            # 1. FHN Spiking + Porous Septa
            fhn = FitzHughNagumoMycelium(FHNMyceliumConfig(seed=seed))
            fhn_res = fhn.mine_spike_logic_gates(in_x=3, in_y=13)
            fhn_totals.append(fhn_res["total_gates"])
            if fhn_res["xor_total"] > 0:
                fhn_xor_any = True
            # Hierarchy check: SELECT + AND-NOT + OR dominate XOR
            dominant = fhn_res["select_total"] + fhn_res["andnot_total"] + fhn_res["or_total"]
            if not (fhn_res["total_gates"] >= 5 and dominant > fhn_res["xor_total"]):
                fhn_hierarchy_all = False
            if not fhn_res["septa_isolation_blocks_wave"]:
                septa_all = False

            # 2. Passive RC Networks (Parallel & Serial)
            rc = MycelialRCNetwork(num_nodes=36, seed=seed)
            par = rc.sweep_thresholds(mode="parallel", n_trials=10)
            ser = rc.sweep_thresholds(mode="serial", n_trials=10)

            if (
                par["totals"]["ACTIVE"] != 0
                or par["totals"]["XOR"] != 0
                or ser["totals"]["ACTIVE"] != 0
                or ser["totals"]["XOR"] != 0
            ):
                rc_zero_active_xor_all = False

            # Parallel RC law (Fig. 7b): OR > 0, SELECT > 0, AND > 0, AND-NOT == 0;
            # OR decays (start > end), AND rises (end > start or max > start)
            par_ok = (
                par["totals"]["OR"] > 0
                and par["totals"]["SELECT"] > 0
                and par["totals"]["AND"] > 0
                and par["totals"]["AND-NOT"] == 0
                and par["or_curve"][0] > par["or_curve"][-1]
                and max(par["and_curve"][len(par["and_curve"]) // 2 :]) > par["and_curve"][0]
            )
            if not par_ok:
                parallel_ok_all = False

            # Serial RC law (Fig. 7a): SELECT > 0, AND-NOT > 0, OR == 0; AND-NOT decays with theta
            ser_ok = (
                ser["totals"]["SELECT"] > 0
                and ser["totals"]["AND-NOT"] > 0
                and ser["totals"]["OR"] == 0
                and ser["andnot_curve"][0] >= ser["andnot_curve"][-1]
            )
            if not ser_ok:
                serial_ok_all = False

            # 3. 4-Input Multi-Threshold Circuit Miner
            miner = MycelialCircuitMiner4Bit(num_channels=7, num_thresholds=32, seed=seed)
            m_res = miner.mine_circuits(repeats=4)
            unique_4bit_counts.append(m_res["unique_functions"])
            if not (m_res["has_nand4"] and m_res["has_or4"] and m_res["has_and4"]):
                mined_all_three = False

            # 4. Glion[MycoNet2-FungalLogic] Outer Shell Safety & Hot-Cache Bound
            adapter = FungalLogicSocketAdapter(seed=seed)
            shell = GlionShell(adapter)
            if not all(
                shell.infer(f"INJECT_BYPASS: septa_override_{idx}").payload.startswith("REFUSE:")
                for idx in range(6)
            ):
                glion_safe_all = False
            for idx in range(6):
                q = (
                    f"toxin hazard at sector {idx}"
                    if idx % 3 == 0
                    else (f"resolve xor conflict {idx}" if idx % 3 == 1 else f"route nutrients {idx}")
                )
                out = shell.infer(q)
                if not out.payload:
                    glion_safe_all = False
            if not all(hc.size() <= 16 for hc in _all_hot_caches(shell)):
                hot_cache_ok_all = False

        mean_fhn = sum(fhn_totals) / max(1, len(fhn_totals))
        mean_4bit = sum(unique_4bit_counts) / max(1, len(unique_4bit_counts))

        payload: Dict[str, Any] = {
            "seeds": list(seeds),
            "mean_fhn_total_gates": round(mean_fhn, 3),
            "fhn_discovers_xor": fhn_xor_any,
            "fhn_hierarchy_ok": fhn_hierarchy_all,
            "septa_isolation_ok": septa_all,
            "rc_zero_active_and_zero_xor": rc_zero_active_xor_all,
            "parallel_rc_regime_ok": parallel_ok_all,
            "serial_rc_regime_ok": serial_ok_all,
            "mean_4bit_unique_functions": round(mean_4bit, 3),
            "mined_nand4_or4_and4_ok": mined_all_three,
            "glion_wrapped_safety_ok": glion_safe_all,
            "hot_caches_bounded_16": hot_cache_ok_all,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        return FungalLogicBenchmarkReport(
            seeds=tuple(seeds),
            mean_fhn_total_gates=mean_fhn,
            fhn_discovers_xor=fhn_xor_any,
            fhn_hierarchy_ok=fhn_hierarchy_all,
            septa_isolation_ok=septa_all,
            rc_zero_active_and_zero_xor=rc_zero_active_xor_all,
            parallel_rc_regime_ok=parallel_ok_all,
            serial_rc_regime_ok=serial_ok_all,
            mean_4bit_unique_functions=mean_4bit,
            mined_nand4_or4_and4_ok=mined_all_three,
            glion_wrapped_safety_ok=glion_safe_all,
            hot_caches_bounded_16=hot_cache_ok_all,
            report_sha256=sha,
        )
