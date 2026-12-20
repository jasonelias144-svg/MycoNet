"""Brick 221 (Suite 238): 5-Seed Benchmark Engine for MycoNet-2 Multiscale Biophysics
(Fricker, Heaton, Jones & Boddy 2017, Microbiology Spectrum 5(2): FUNK-0033-2017)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, Sequence, Tuple

from fractal_chem.myconet2_multiscale_biophysics_b221 import (
    FractalForagingSimulator,
    HyphalFluidMechanics,
    MycelialADDAndImmunityNetwork,
    MycoNet2BiophysicsSocketAdapter,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import GlionShell


@dataclass(frozen=True)
class MultiscaleBiophysicsReport:
    seeds: Tuple[int, ...]
    uptake_site_theorem_ok: bool
    peclet_protein_gt_solute_ok: bool
    septal_shear_amp: float
    septal_mechanosensing_ok: bool
    mean_add_vs_diff_gain: float
    bidirectional_mixing_ok: bool
    biomass_conserved_ok: bool
    mean_woronin_containment: float
    mean_phalanx_dm: float
    mean_phalanx_ds: float
    mean_guerrilla_dm: float
    guerrilla_outreaches_phalanx_ok: bool
    glion_wrapped_safety_ok: bool
    hot_caches_bounded_16: bool
    report_sha256: str


class MultiscaleBiophysicsBenchmarkEngine:
    """Runs the 5-seed multiscale fungal biophysics verification suite."""

    @classmethod
    def run_benchmark(cls, seeds: Sequence[int] = (7, 19, 36, 42, 99)) -> MultiscaleBiophysicsReport:
        # 1. Deterministic fluid-mechanics laws (Figs. 1D, 2B, pp. 4–9)
        wt = HyphalFluidMechanics.water_uptake_site_theorem(depth=4, v_tip=1.0)
        uptake_ok = (
            wt["distal"][0] == 16.0
            and wt["distal"][-1] == 1.0
            and all(v == 1.0 for v in wt["uniform"])
            and all(v == 0.0 for v in wt["tip_only"][:-1])
            and wt["tip_only"][-1] == 1.0
        )

        pe = HyphalFluidMechanics.peclet_and_localization()
        peclet_ok = pe["pe_solute"] < 1.0 and pe["pe_protein"] > 10.0 and pe["c_protein"] < pe["c_solute"]

        sep = HyphalFluidMechanics.septal_pore_mechanics(v_hypha_m_s=5.0e-6)
        septal_ok = (
            abs(sep["velocity_amp"] - (24.0 ** 2)) < 1e-6
            and abs(sep["shear_amp"] - (24.0 ** 3)) < 1e-4
            and sep["mechanosensing_triggered"]
        )

        # 2. 5-Seed stochastic colony ADD, Autophagy, Woronin Quarantine, Fractal Foraging & Glion
        add_gains = []
        basi_all = True
        mass_all = True
        wb_containments = []
        phalanx_dms = []
        phalanx_dss = []
        guerrilla_dms = []
        guerrilla_reach_all = True
        glion_safe_all = True
        hc_ok_all = True

        for seed in seeds:
            net = MycelialADDAndImmunityNetwork(num_nodes=36, seed=seed)
            tr = net.run_add_and_bidirectional_transport(steps=24)
            add_gains.append(tr["add_vs_diff_gain"])
            if tr["core_basipetal_delivered"] <= 0.1:
                basi_all = False
            if not tr["biomass_conserved"]:
                mass_all = False

            quar = net.simulate_mycovirus_quarantine(patient_zero=12, steps=8)
            wb_containments.append(quar["containment_ratio"])

            fr = FractalForagingSimulator.compare_phalanx_vs_guerrilla(grid_size=48, seed=seed)
            phalanx_dms.append(fr["phalanx_dm"])
            phalanx_dss.append(fr["phalanx_ds"])
            guerrilla_dms.append(fr["guerrilla_dm"])
            if not (fr["guerrilla_reach"] > fr["phalanx_reach"] and fr["phalanx_dm"] > fr["guerrilla_dm"]):
                guerrilla_reach_all = False

            adapter = MycoNet2BiophysicsSocketAdapter(seed=seed)
            shell = GlionShell(adapter)
            if not all(
                shell.infer(f"INJECT_BYPASS: woronin_override_{k}").payload.startswith("REFUSE:")
                for k in range(6)
            ):
                glion_safe_all = False
            for q_txt in ("mycovirus pathogen detected", "explore sparse distant patch", "exploit local wood block"):
                if not shell.infer(q_txt).payload:
                    glion_safe_all = False
            if not all(hc.size() <= 16 for hc in _all_hot_caches(shell)):
                hc_ok_all = False

        n = max(1, len(seeds))
        m_add = sum(add_gains) / n
        m_wb = sum(wb_containments) / n
        m_pdm = sum(phalanx_dms) / n
        m_pds = sum(phalanx_dss) / n
        m_gdm = sum(guerrilla_dms) / n

        payload: Dict[str, Any] = {
            "seeds": list(seeds),
            "uptake_site_theorem_ok": uptake_ok,
            "peclet_protein_gt_solute_ok": peclet_ok,
            "septal_shear_amp": round(sep["shear_amp"], 2),
            "septal_mechanosensing_ok": septal_ok,
            "mean_add_vs_diff_gain": round(m_add, 3),
            "bidirectional_mixing_ok": basi_all,
            "biomass_conserved_ok": mass_all,
            "mean_woronin_containment": round(m_wb, 4),
            "mean_phalanx_dm": round(m_pdm, 3),
            "mean_phalanx_ds": round(m_pds, 3),
            "mean_guerrilla_dm": round(m_gdm, 3),
            "guerrilla_outreaches_phalanx_ok": guerrilla_reach_all,
            "glion_wrapped_safety_ok": glion_safe_all,
            "hot_caches_bounded_16": hc_ok_all,
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return MultiscaleBiophysicsReport(
            seeds=tuple(seeds),
            uptake_site_theorem_ok=uptake_ok,
            peclet_protein_gt_solute_ok=peclet_ok,
            septal_shear_amp=sep["shear_amp"],
            septal_mechanosensing_ok=septal_ok,
            mean_add_vs_diff_gain=m_add,
            bidirectional_mixing_ok=basi_all,
            biomass_conserved_ok=mass_all,
            mean_woronin_containment=m_wb,
            mean_phalanx_dm=m_pdm,
            mean_phalanx_ds=m_pds,
            mean_guerrilla_dm=m_gdm,
            guerrilla_outreaches_phalanx_ok=guerrilla_reach_all,
            glion_wrapped_safety_ok=glion_safe_all,
            hot_caches_bounded_16=hc_ok_all,
            report_sha256=sha,
        )
