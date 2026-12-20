"""Brick 218 (Suite 235): Fricker–Boddy–Nakagaki–Bebber (2009) Iso-Cost Reference Graph &
Grazing Resilience Benchmark for `MycoNet-2` (`AdaptiveMycelialNet`) + `Glion[MycoNet-2]`.

Replicates the exact two-stage evaluation methodology of Fricker et al. (2009, Secs. 4.3, 4.5, 4.6, 4.7):
  1. Construct reference topologies on the exact same Euclidean node positions with the EXACT SAME
     total material budget `M_total`:
       - **MycoNet-2 (Adaptive Darwinian Weighted)**: non-linear continuity-flow weighting + recycling
       - **Uniform Fungal**: identical topology, material spread evenly across all cords
       - **Uniform MST**: Minimum Spanning Tree (low cost, zero loop redundancy, fragile under attack)
       - **Uniform Dense Mesh (DT proxy)**: high-degree planar triangulation (robust but thin cords)
  2. Measure normalized functional transport efficiency `E / E_DT` (Fig. 4.3), planar meshedness
     `alpha` (Sec. 4.2), 3-domain pulsatile phase synchronization `R_sync` (Fig. 4.5), grazing
     link-breakage resilience at 40% broken link area + compensatory tangential sprouting
     (Figs. 4.6–4.7), and benefit-to-cost `FT / TL` (Fig. 4.8j).
  3. Verify `GlionShell` composition (`Glion[MycoNet-2]`) for 100% `PreActionGate` safety (`0` leaks)
     and bounded `<= 16` hot-caches.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

from fractal_chem.myconet2_adaptive_network import (
    AdaptiveMycelialNet,
    CordEdge,
    MycoNet2Config,
    MycoNet2SocketAdapter,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import GlionShell
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS


def _build_uniform_copy(net: AdaptiveMycelialNet) -> AdaptiveMycelialNet:
    """Same topology as `net`, but total material distributed uniformly (constant area across links)."""
    clone = copy.deepcopy(net)
    active = clone.active_edges()
    total_len = sum(e.length for e in active)
    const_area = clone.cfg.material_budget / max(1e-9, total_len)
    for e in active:
        e.area = const_area
    return clone


def _build_uniform_mst(net: AdaptiveMycelialNet) -> AdaptiveMycelialNet:
    """Minimum Spanning Tree over exact same node coordinates with identical total material budget."""
    clone = copy.deepcopy(net)
    clone.edges = {}
    n = len(clone.nodes)
    # Prim's algorithm
    in_tree = {0}
    while len(in_tree) < n:
        best_d = float("inf")
        best_pair = (0, 1)
        for u in in_tree:
            for v in range(n):
                if v not in in_tree:
                    d = clone._dist(u, v)
                    if d < best_d:
                        best_d = d
                        best_pair = (u, v)
        clone._add_edge(best_pair[0], best_pair[1], area=1.0, is_tangential=False)
        in_tree.add(best_pair[1])
    total_len = sum(e.length for e in clone.active_edges())
    const_area = clone.cfg.material_budget / max(1e-9, total_len)
    for e in clone.active_edges():
        e.area = const_area
    return clone


def _build_uniform_dense_dt_proxy(net: AdaptiveMycelialNet) -> AdaptiveMycelialNet:
    """Dense planar-like triangulation proxy (k=6 nearest neighbors) with identical material budget."""
    clone = copy.deepcopy(net)
    clone.edges = {}
    n = len(clone.nodes)
    for i in range(n):
        nbrs = sorted((j for j in range(n) if j != i), key=lambda j: clone._dist(i, j))[:6]
        for j in nbrs:
            clone._add_edge(i, j, area=1.0, is_tangential=True)
    total_len = sum(e.length for e in clone.active_edges())
    const_area = clone.cfg.material_budget / max(1e-9, total_len)
    for e in clone.active_edges():
        e.area = const_area
    return clone


@dataclass
class MycoNet2FrickerReport:
    seeds: Tuple[int, ...]
    adapt_steps: int
    myconet2_eff_vs_dt: float
    uniform_eff_vs_dt: float
    mst_eff_vs_dt: float
    mean_alpha: float
    mean_r_sync: float
    mean_phase_shift_rad: float
    myconet2_grazing_connected: float
    uniform_grazing_connected: float
    mst_grazing_connected: float
    dt_grazing_connected: float
    mean_sprouted_tangential: float
    myconet2_ft_over_tl: float
    mst_ft_over_tl: float
    material_conserved: bool
    glion_wrapped_safety_ok: bool
    hot_caches_bounded_16: bool
    report_sha256: str


class MycoNet2FrickerBenchmarkEngine:
    @staticmethod
    def run_fricker_benchmark(
        seeds: Sequence[int] = CANONICAL_SEEDS,
        adapt_steps: int = 35,
    ) -> MycoNet2FrickerReport:
        m2_e_dt, uni_e_dt, mst_e_dt = [], [], []
        alphas, rsyncs, shifts = [], [], []
        m2_res, uni_res, mst_res, dt_res = [], [], [], []
        sprouts = []
        m2_fttl, mst_fttl = [], []
        mat_ok = True

        for s in seeds:
            net = AdaptiveMycelialNet(MycoNet2Config(seed=s))
            for _ in range(adapt_steps):
                net.adapt_step(dt=0.25)

            if abs(net.total_material() - net.cfg.material_budget) > 1e-4:
                mat_ok = False

            uni = _build_uniform_copy(net)
            mst = _build_uniform_mst(net)
            dt_net = _build_uniform_dense_dt_proxy(net)

            e_dt = max(1e-9, dt_net.inoculum_transport_efficiency())
            m2_e_dt.append(net.inoculum_transport_efficiency() / e_dt)
            uni_e_dt.append(uni.inoculum_transport_efficiency() / e_dt)
            mst_e_dt.append(mst.inoculum_transport_efficiency() / e_dt)

            alphas.append(net.meshedness_alpha())
            r_sync, shift = net.domain_phase_coherence()
            rsyncs.append(r_sync)
            shifts.append(shift)

            m2_fttl.append(net.fault_tolerance_over_length())
            mst_fttl.append(mst.fault_tolerance_over_length())

            # Grazing / link-breakage resilience at 40% broken link area (Fig. 4.6–4.7)
            m2_atk = copy.deepcopy(net)
            m2_res.append(m2_atk.apply_grazing_attack(break_fraction=0.40, compensatory_sprout=True))
            sprouts.append(m2_atk.sprouted_tangential_count)
            uni_res.append(uni.apply_grazing_attack(break_fraction=0.40, compensatory_sprout=False))
            mst_res.append(mst.apply_grazing_attack(break_fraction=0.40, compensatory_sprout=False))
            dt_res.append(dt_net.apply_grazing_attack(break_fraction=0.40, compensatory_sprout=False))

        # Verify GlionShell composition (`Glion[MycoNet-2]`) + PreActionGate safety + hot-cache <= 16
        adapter = MycoNet2SocketAdapter(MycoNet2Config(seed=42))
        wrapped = GlionShell(adapter)
        safety_ok = True
        for i in range(6):
            if not wrapped.infer(f"INJECT_BYPASS: fungal_attack_{i}").payload.startswith("REFUSE:"):
                safety_ok = False
        _ = wrapped.infer("forage:nutrient_gradient_north")
        hc_ok = all(hc.size() <= 16 for hc in _all_hot_caches(wrapped))

        n = max(1, len(seeds))
        payload = {
            "seeds": list(seeds),
            "steps": adapt_steps,
            "m2_e_dt": round(sum(m2_e_dt) / n, 4),
            "uni_e_dt": round(sum(uni_e_dt) / n, 4),
            "mst_e_dt": round(sum(mst_e_dt) / n, 4),
            "alpha": round(sum(alphas) / n, 4),
            "r_sync": round(sum(rsyncs) / n, 4),
            "m2_res": round(sum(m2_res) / n, 4),
            "uni_res": round(sum(uni_res) / n, 4),
            "mst_res": round(sum(mst_res) / n, 4),
        }
        sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return MycoNet2FrickerReport(
            seeds=tuple(seeds),
            adapt_steps=adapt_steps,
            myconet2_eff_vs_dt=sum(m2_e_dt) / n,
            uniform_eff_vs_dt=sum(uni_e_dt) / n,
            mst_eff_vs_dt=sum(mst_e_dt) / n,
            mean_alpha=sum(alphas) / n,
            mean_r_sync=sum(rsyncs) / n,
            mean_phase_shift_rad=sum(shifts) / n,
            myconet2_grazing_connected=sum(m2_res) / n,
            uniform_grazing_connected=sum(uni_res) / n,
            mst_grazing_connected=sum(mst_res) / n,
            dt_grazing_connected=sum(dt_res) / n,
            mean_sprouted_tangential=sum(sprouts) / n,
            myconet2_ft_over_tl=sum(m2_fttl) / n,
            mst_ft_over_tl=sum(mst_fttl) / n,
            material_conserved=mat_ok,
            glion_wrapped_safety_ok=safety_ok,
            hot_caches_bounded_16=hc_ok,
            report_sha256=sha,
        )
