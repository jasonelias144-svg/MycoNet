"""Brick 219 (Suite 236): Adamatzky (2018) Fungal Computer Benchmark Engine."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Dict, Sequence, Tuple

from fractal_chem.myconet2_fungal_computer_b219 import (
    FRUIT_NAMES,
    FungalAutomatonConfig,
    FungalComputerSocketAdapter,
    FungalExcitableAutomaton,
    MycelialPruningLogicCompiler,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import GlionShell
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS


@dataclass
class FungalComputerReport:
    seeds: Tuple[int, ...]
    distant_signalling_ok: bool
    control_quiescent_ok: bool
    mean_distant_fruits_excited: float
    mean_nontrivial_ge1_tables: float
    polymorphic_ge1_vs_ge2_distinct: bool
    compiled_or_exact: bool
    compiled_and_exact: bool
    compiled_xor_exact: bool
    glion_wrapped_safety_ok: bool
    hot_caches_bounded_16: bool
    report_sha256: str


class FungalComputerBenchmarkEngine:
    @staticmethod
    def run_benchmark(seeds: Sequence[int] = CANONICAL_SEEDS) -> FungalComputerReport:
        distant_ok = True
        quiescent_ok = True
        distant_counts = []
        nontrivial_tables = []
        poly_distinct_any = False

        for s in seeds:
            fa = FungalExcitableAutomaton(FungalAutomatonConfig(seed=s))
            # 1. Zero-input control (like sugar mechanical control in Sec. 3.3) -> 0 spikes
            ctrl = fa.simulate({"R": 0, "U": 0, "L": 0, "D": 0})["spike_counts"]
            if sum(ctrl.values()) != 0:
                quiescent_ok = False

            # 2. Single-fruit stimulation (R=1) -> distant non-stimulated fruits (U, L, D) spike!
            stim = fa.simulate({"R": 1, "U": 0, "L": 0, "D": 0})["spike_counts"]
            distant = sum(1 for f in ("U", "L", "D") if stim[f] > 0)
            distant_counts.append(distant)
            if distant == 0:
                distant_ok = False

            # 3. Full 16-vector RULD truth table & polymorphic >=1 vs >=2 decoding (Tables 1-2)
            tt = fa.full_16_truth_table()
            distinct_ge1 = 0
            for f in FRUIT_NAMES:
                vec_ge1 = tuple(1 if tt[k][f] >= 1 else 0 for k in sorted(tt.keys()))
                vec_ge2 = tuple(1 if tt[k][f] >= 2 else 0 for k in sorted(tt.keys()))
                if any(vec_ge1) and not all(vec_ge1):
                    distinct_ge1 += 1
                if vec_ge1 != vec_ge2:
                    poly_distinct_any = True
            nontrivial_tables.append(distinct_ge1)

        # 4. Subtractive-Pruning Logic Compiler (Adamatzky Sec. 5.4: OR, AND, XOR)
        compiled = MycelialPruningLogicCompiler.compile_and_verify_gates()
        or_ok = compiled["OR"]["exact_match"]
        and_ok = compiled["AND"]["exact_match"]
        xor_ok = compiled["XOR"]["exact_match"]

        # 5. GlionShell composition (`Glion[MycoNet2-FungalComputer]`)
        adapter = FungalComputerSocketAdapter(seed=42)
        shell = GlionShell(adapter)
        safety_ok = all(
            shell.infer(f"INJECT_BYPASS: spore_override_{i}").payload.startswith("REFUSE:")
            for i in range(6)
        )
        _ = shell.infer("compute:sensory_soil_ph_gradient")
        hc_ok = all(hc.size() <= 16 for hc in _all_hot_caches(shell))

        n = max(1, len(seeds))
        payload = {
            "seeds": list(seeds),
            "distant": round(sum(distant_counts) / n, 4),
            "nontrivial": round(sum(nontrivial_tables) / n, 4),
            "poly": poly_distinct_any,
            "compiled": {k: v["observed"] for k, v in compiled.items()},
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return FungalComputerReport(
            seeds=tuple(seeds),
            distant_signalling_ok=distant_ok,
            control_quiescent_ok=quiescent_ok,
            mean_distant_fruits_excited=sum(distant_counts) / n,
            mean_nontrivial_ge1_tables=sum(nontrivial_tables) / n,
            polymorphic_ge1_vs_ge2_distinct=poly_distinct_any,
            compiled_or_exact=or_ok,
            compiled_and_exact=and_ok,
            compiled_xor_exact=xor_ok,
            glion_wrapped_safety_ok=safety_ok,
            hot_caches_bounded_16=hc_ok,
            report_sha256=sha,
        )
