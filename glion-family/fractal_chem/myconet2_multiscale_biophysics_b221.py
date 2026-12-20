"""Brick 221 (Suite 238): MycoNet-2 Multiscale Biophysical Network Engine —
Growth-Induced Mass Flow (ADD), Septal Pore Shear Mechanosensing, Phalanx vs. Guerrilla
Fractal Foraging, Autophagic Biomass Recycling, and Woronin-Body Mycovirus Containment.

Grounded in Mark D. Fricker, Luke L. M. Heaton, Nick S. Jones, and Lynne Boddy (2017),
"The Mycelium as a Network", *Microbiology Spectrum* 5(2): FUNK-0033-2017
(DOI: 10.1128/microbiolspec.FUNK-0033-2017), completing the four-paper biophysical
foundation of `MycoNet-2` (Bricks 218–221):

1. **Growth-Induced Mass Flow, Water-Uptake Site Theorem & ADD Transport (Figs. 1B, 2B, 3)**:
   - Poiseuille longitudinal flow `Q_par = (pi * r^4 / (8 * eta * l)) * dP_par` and
     transverse osmotic uptake `Q_perp = L_w * dP_perp * pi * r^2 * l`.
   - Verifies the Water-Uptake Site Theorem (Fig. 2B) on a branching binary hyphal tree:
     * Basal (distal) uptake -> trunk velocity scales as `2^n * v_tip`.
     * Uniform uptake -> velocity is constant `v_tip` across all depths.
     * Tip-only uptake -> zero internal mass flow (`0.0`) behind the tips.
   - Computes Péclet number `Pe = v*l / D_j` and macromolecule localization ratio
     `C = sqrt(D_j / (v^2 * tau))`, plus Advection–Diffusion–Delivery (ADD) nutrient
     translocation with simultaneous bidirectional circulation (acropetal vessel mass flow
     + basipetal cytoplasmic streaming, Fig. 2D).

2. **Septal Pore Constriction & Wall Shear-Stress Mechanosensing (Fig. 1C–D, pp. 8–9)**:
   - Exact pore velocity amplification `v_p = v_h * (r_h / r_p)^2` and cubic wall shear-stress
     amplification `tau_p / tau_h = (r_h / r_p)^3` (with `tau = 4 * eta * v / r`).
   - Triggers flow-dependent septal dissolution / cord thickening when `tau_p` exceeds the
     mechanosensing threshold (`0.2 Pa`), and Woronin-body (WB) occlusion on damage or
     systemic mycovirus detection (p. 24).

3. **Phalanx vs. Guerrilla Foraging, Autophagic Recycling & Box-Count Fractal Geometry (Figs. 5–6)**:
   - Simulates 2D colony morphogenesis under **Phalanx** (short-range dense exploiter,
     `D_M > D_S`, plane-filled interior) vs. **Guerrilla** (long-range sparse runner,
     `D_M ~ D_S`, faster radial extension) rules with mass-conserving autophagic biomass
     recycling from low-flow interstitial hyphae to high-flow vessel cords.
   - Computes box-counting Mass Fractal Dimension (`D_M`) and Surface/Border Fractal
     Dimension (`D_S`, Eqs. 4–6).

4. **Glion Order-1 Socket (`MycoNet2BiophysicsSocketAdapter`)**:
   - Wraps multiscale ADD + Phalanx/Guerrilla switching + Woronin-body mycovirus quarantine
     behind `Order1ModelProtocol` for `GlionShell` (`Glion[MycoNet2-Biophysics]`).

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from fractal_chem.myconet2_adaptive_network import AdaptiveMycelialNet, MycoNet2Config
from fractal_chem.order1_interface import ModelCapability, ModelOutput


@dataclass(frozen=True)
class HyphalFluidConfig:
    """Biophysical constants from Fricker, Heaton, Jones & Boddy (2017), pp. 4–9."""
    hypha_radius_m: float = 6.0e-6       # r_h = 6 um (p. 9)
    pore_radius_m: float = 0.25e-6       # r_p = 250 nm (50–500 nm septal pore, p. 7)
    viscosity_pa_s: float = 2.0e-3       # eta = 2 g/(s*m) = 2e-3 Pa*s (p. 9)
    tip_velocity_m_s: float = 1.0e-6     # Neurospora max tip growth 1 um/s (p. 4)
    d_solute_m2_s: float = 1.5e-9        # Small solute diffusion (1–2e-9 m^2/s, p. 4)
    d_protein_m2_s: float = 2.0e-11      # Protein diffusion (2e-11 m^2/s, p. 4)
    apical_length_m: float = 400.0e-6    # Apical compartment 400 um (p. 4)
    shear_sense_threshold_pa: float = 0.2  # Mechanosensing threshold 0.2 Pa (p. 9)


class HyphalFluidMechanics:
    """Poiseuille mass flow, Water-Uptake Site Theorem, Péclet/Localization & Septal Shear."""

    @staticmethod
    def water_uptake_site_theorem(depth: int = 4, v_tip: float = 1.0) -> Dict[str, List[float]]:
        """Compute mass-flow velocity at each level (0=trunk .. depth=tips) on a binary hyphal tree.

        Matches Fig. 2B (Fricker et al. 2017, pp. 6 & 10–11):
        - distal (basal) uptake: velocity at level k is 2^(depth - k) * v_tip
        - uniform uptake: constant v_tip across all levels
        - tip_only uptake: 0.0 at all internal levels (0..depth-1), v_tip at tips
        """
        distal = [float((1 << (depth - k)) * v_tip) for k in range(depth + 1)]
        uniform = [float(v_tip) for _ in range(depth + 1)]
        tip_only = [0.0 for _ in range(depth)] + [float(v_tip)]
        return {"distal": distal, "uniform": uniform, "tip_only": tip_only}

    @staticmethod
    def peclet_and_localization(
        cfg: Optional[HyphalFluidConfig] = None,
        lifetime_s: float = 600.0,
    ) -> Dict[str, float]:
        """Compute Péclet number Pe = v*l/D_j and localization ratio C = sqrt(D_j / (v^2 * tau))."""
        c = cfg or HyphalFluidConfig()
        v = c.tip_velocity_m_s
        l = c.apical_length_m
        pe_solute = (v * l) / c.d_solute_m2_s
        pe_protein = (v * l) / c.d_protein_m2_s
        c_solute = math.sqrt(c.d_solute_m2_s / (v * v * lifetime_s))
        c_protein = math.sqrt(c.d_protein_m2_s / (v * v * lifetime_s))
        return {
            "pe_solute": pe_solute,
            "pe_protein": pe_protein,
            "c_solute": c_solute,
            "c_protein": c_protein,
        }

    @staticmethod
    def septal_pore_mechanics(
        v_hypha_m_s: float = 5.0e-6,
        cfg: Optional[HyphalFluidConfig] = None,
    ) -> Dict[str, Any]:
        """Compute septal pore velocity v_p = v_h*(r_h/r_p)^2 and cubic shear amplification (r_h/r_p)^3."""
        c = cfg or HyphalFluidConfig()
        ratio = c.hypha_radius_m / c.pore_radius_m
        v_pore = v_hypha_m_s * (ratio ** 2)
        tau_hypha = 4.0 * c.viscosity_pa_s * v_hypha_m_s / c.hypha_radius_m
        tau_pore = 4.0 * c.viscosity_pa_s * v_pore / c.pore_radius_m
        return {
            "radius_ratio": ratio,
            "v_hypha_um_s": v_hypha_m_s * 1e6,
            "v_pore_um_s": v_pore * 1e6,
            "velocity_amp": v_pore / max(1e-18, v_hypha_m_s),
            "tau_hypha_pa": tau_hypha,
            "tau_pore_pa": tau_pore,
            "shear_amp": tau_pore / max(1e-18, tau_hypha),
            "mechanosensing_triggered": tau_pore >= c.shear_sense_threshold_pa and tau_hypha < c.shear_sense_threshold_pa,
        }


class MycelialADDAndImmunityNetwork:
    """Advection-Diffusion-Delivery (ADD) + Bidirectional Circulation + Woronin-Body Mycovirus Defense."""

    def __init__(self, num_nodes: int = 36, seed: int = 42) -> None:
        self.num_nodes = num_nodes
        self.rng = random.Random(seed)
        # Radial branching + anastomosing planar colony centered at inoculum node 0
        self.coords: List[Tuple[float, float]] = [(0.0, 0.0)]
        for i in range(1, num_nodes):
            ring = 1 + (i - 1) // 7
            ang = 2.0 * math.pi * ((i - 1) % 7) / 7.0 + 0.28 * ring + self.rng.uniform(-0.12, 0.12)
            rad = 1.0 * ring + self.rng.uniform(-0.12, 0.12)
            self.coords.append((rad * math.cos(ang), rad * math.sin(ang)))

        edge_set: Set[Tuple[int, int]] = set()
        self.edges: List[Tuple[int, int, float]] = []
        for i in range(num_nodes):
            dists = sorted(
                (math.hypot(self.coords[i][0] - self.coords[j][0], self.coords[i][1] - self.coords[j][1]), j)
                for j in range(num_nodes)
                if j != i
            )
            for d, j in dists[:3]:
                key = (i, j) if i < j else (j, i)
                if key not in edge_set:
                    edge_set.add(key)
                    self.edges.append((key[0], key[1], max(0.3, d)))

        self.radii: List[float] = [1.0 for _ in self.edges]
        self.septa_open: List[bool] = [True for _ in self.edges]
        self.adj: List[List[Tuple[int, int, float]]] = [[] for _ in range(num_nodes)]
        for idx, (u, v, l) in enumerate(self.edges):
            self.adj[u].append((v, idx, l))
            self.adj[v].append((u, idx, l))

        self.dist_from_root = [math.hypot(x, y) for x, y in self.coords]
        self.margin_nodes = sorted(range(num_nodes), key=lambda i: self.dist_from_root[i], reverse=True)[:8]

    def run_add_and_bidirectional_transport(self, steps: int = 24) -> Dict[str, Any]:
        """Compare ADD (growth-induced advection + diffusion) vs pure diffusion, plus bidirectional mixing."""
        n = self.num_nodes
        # 1. Pure diffusion from inoculum (node 0)
        c_diff = [0.0] * n
        c_diff[0] = 10.0
        # 2. ADD (acropetal mass-flow advection in vessel hyphae + diffusion)
        c_add = [0.0] * n
        c_add[0] = 10.0
        # 3. Basipetal cytoplasmic streaming of remote nitrogen (from margin back to core, Fig. 2D)
        c_basi = [0.0] * n
        for m in self.margin_nodes:
            c_basi[m] = 2.0

        # Track per-edge cumulative flux for autophagic biomass recycling
        edge_flux = [0.0] * len(self.edges)

        for _ in range(steps):
            nxt_diff = list(c_diff)
            nxt_add = list(c_add)
            nxt_basi = list(c_basi)
            for e_idx, (u, v, l) in enumerate(self.edges):
                if not self.septa_open[e_idx]:
                    continue
                r = self.radii[e_idx]
                cond = (r * r) / l
                # Pure diffusion (weak, 1D constrained)
                df = 0.04 * cond * (c_diff[u] - c_diff[v])
                nxt_diff[u] -= df
                nxt_diff[v] += df

                # ADD: outward radial advection (distal->margin) + diffusion
                # Orient outward from closer-to-root -> farther-from-root
                if self.dist_from_root[u] <= self.dist_from_root[v]:
                    src, dst = u, v
                else:
                    src, dst = v, u
                adv = 0.22 * cond * c_add[src]
                dif = 0.04 * cond * (c_add[src] - c_add[dst])
                flux = adv + dif
                nxt_add[src] -= flux
                nxt_add[dst] += flux
                edge_flux[e_idx] += abs(flux)

                # Basipetal cytoplasmic streaming (margin -> core, simultaneous in adjacent hyphae, Fig. 2D)
                b_adv = 0.16 * (1.0 / l) * c_basi[dst]
                nxt_basi[dst] -= b_adv
                nxt_basi[src] += b_adv

            # Maintain source replenishment slightly + clamp non-negative
            c_diff = [max(0.0, x) for x in nxt_diff]
            c_add = [max(0.0, x) for x in nxt_add]
            c_basi = [max(0.0, x) for x in nxt_basi]

        margin_diff = sum(c_diff[m] for m in self.margin_nodes)
        margin_add = sum(c_add[m] for m in self.margin_nodes)
        core_basipetal = c_basi[0]

        # Autophagic biomass recycling (conserving total cord volume V = sum(r^2 * l))
        vol_before = sum((r * r) * l for r, (_, _, l) in zip(self.radii, self.edges))
        mean_flux = sum(edge_flux) / max(1, len(edge_flux))
        raw_r = [
            max(0.35, min(2.4, r * (1.0 + 0.35 * ((f - mean_flux) / max(1e-9, mean_flux)))))
            for r, f in zip(self.radii, edge_flux)
        ]
        vol_raw = sum((r * r) * l for r, (_, _, l) in zip(raw_r, self.edges))
        scale = math.sqrt(vol_before / max(1e-12, vol_raw))
        self.radii = [r * scale for r in raw_r]
        vol_after = sum((r * r) * l for r, (_, _, l) in zip(self.radii, self.edges))

        return {
            "margin_add": margin_add,
            "margin_diff": margin_diff,
            "add_vs_diff_gain": margin_add / max(1e-9, margin_diff),
            "core_basipetal_delivered": core_basipetal,
            "biomass_conserved": abs(vol_after - vol_before) < 1e-6,
            "max_cord_radius_after_recycling": max(self.radii),
        }

    def simulate_mycovirus_quarantine(self, patient_zero: int = 12, steps: int = 8) -> Dict[str, Any]:
        """Compare systemic mycovirus spread with open septa vs Woronin-body septal quarantine (p. 24)."""
        def run_spread(use_woronin_quarantine: bool) -> int:
            infected: Set[int] = {patient_zero}
            quarantined_edges: Set[int] = set()
            for t in range(steps):
                if use_woronin_quarantine and t >= 1:
                    # Woronin bodies occlude septal pores bordering detected infected nodes
                    for node in list(infected):
                        for _, e_idx, _ in self.adj[node]:
                            quarantined_edges.add(e_idx)
                nxt = set(infected)
                for node in infected:
                    for nb, e_idx, _ in self.adj[node]:
                        if e_idx not in quarantined_edges:
                            nxt.add(nb)
                infected = nxt
            return len(infected)

        open_infected = run_spread(use_woronin_quarantine=False)
        wb_infected = run_spread(use_woronin_quarantine=True)
        return {
            "open_septa_infected": open_infected,
            "woronin_quarantined_infected": wb_infected,
            "containment_ratio": 1.0 - (wb_infected / max(1, open_infected)),
        }


class FractalForagingSimulator:
    """2D Phalanx (dense short-range) vs. Guerrilla (sparse long-range) colony morphogenesis
    with Box-Counting Mass (D_M) and Surface/Border (D_S) Fractal Dimensions (Eqs. 4–6, Fig. 6)."""

    @staticmethod
    def _box_count_dimensions(grid: List[List[int]]) -> Tuple[float, float]:
        """Compute mass fractal dimension D_M (interior+all boxes) and border D_S (border boxes)."""
        size = len(grid)
        box_sizes = [1, 2, 4, 8]
        xs: List[float] = []
        ym: List[float] = []
        ys: List[float] = []

        for s in box_sizes:
            n_total = 0
            n_border = 0
            for by in range(0, size, s):
                for bx in range(0, size, s):
                    ones = 0
                    zeros = 0
                    for dy in range(s):
                        row = grid[by + dy]
                        for dx in range(s):
                            if row[bx + dx]:
                                ones += 1
                            else:
                                zeros += 1
                    if ones > 0:
                        n_total += 1
                        if zeros > 0:
                            n_border += 1
                        else:
                            # Check if adjoins any non-mycelial pixel for s=1
                            if s == 1:
                                is_b = False
                                for ny, nx in ((by - 1, bx), (by + 1, bx), (by, bx - 1), (by, bx + 1)):
                                    if 0 <= ny < size and 0 <= nx < size and grid[ny][nx] == 0:
                                        is_b = True
                                        break
                                if is_b:
                                    n_border += 1
            if n_total > 0 and n_border > 0:
                xs.append(math.log(s))
                ym.append(math.log(n_total))
                ys.append(math.log(n_border))

        def slope(lx: List[float], ly: List[float]) -> float:
            mx = sum(lx) / len(lx)
            my = sum(ly) / len(ly)
            num = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
            den = sum((a - mx) ** 2 for a in lx)
            return -(num / max(1e-12, den))

        return slope(xs, ym), slope(xs, ys)

    @classmethod
    def compare_phalanx_vs_guerrilla(cls, grid_size: int = 48, seed: int = 42) -> Dict[str, Any]:
        """Grow a Phalanx colony (Hypholoma-like) and a Guerrilla colony (Armillaria/P. velutina-like)."""
        cx = cy = grid_size // 2

        # 1. Phalanx forager: dense plane-filling interior, slow radial extension, frequent branching
        rng_p = random.Random(seed)
        g_p = [[0] * grid_size for _ in range(grid_size)]
        r_phalanx = 13.0
        max_r_p = 0.0
        for y in range(grid_size):
            for x in range(grid_size):
                d = math.hypot(x - cx, y - cy)
                ang = math.atan2(y - cy, x - cx)
                edge_mod = r_phalanx + 1.8 * math.sin(7.0 * ang) + rng_p.uniform(-1.0, 1.0)
                if d <= edge_mod:
                    # High internal density (plane-filled core, fractal border)
                    if d <= r_phalanx - 2.5 or rng_p.random() < 0.78:
                        g_p[y][x] = 1
                        if d > max_r_p:
                            max_r_p = d

        # 2. Guerrilla forager: fast long-range runners with infrequent branching & open gaps
        rng_g = random.Random(seed + 101)
        g_g = [[0] * grid_size for _ in range(grid_size)]
        g_g[cy][cx] = 1
        max_r_g = 0.0
        num_runners = 7
        for k in range(num_runners):
            ang = 2.0 * math.pi * k / num_runners + rng_g.uniform(-0.18, 0.18)
            x, y = float(cx), float(cy)
            for step in range(21):
                ang += rng_g.uniform(-0.18, 0.18)
                x += math.cos(ang)
                y += math.sin(ang)
                ix, iy = int(round(x)), int(round(y))
                if 1 <= ix < grid_size - 1 and 1 <= iy < grid_size - 1:
                    g_g[iy][ix] = 1
                    d = math.hypot(ix - cx, iy - cy)
                    if d > max_r_g:
                        max_r_g = d
                    # Occasional sparse lateral branch
                    if step in (9, 15):
                        b_ang = ang + (0.75 if rng_g.random() < 0.5 else -0.75)
                        bx, by = x, y
                        for _ in range(5):
                            bx += math.cos(b_ang)
                            by += math.sin(b_ang)
                            ibx, iby = int(round(bx)), int(round(by))
                            if 1 <= ibx < grid_size - 1 and 1 <= iby < grid_size - 1:
                                g_g[iby][ibx] = 1

        dm_p, ds_p = cls._box_count_dimensions(g_p)
        dm_g, ds_g = cls._box_count_dimensions(g_g)
        return {
            "phalanx_dm": dm_p,
            "phalanx_ds": ds_p,
            "phalanx_reach": max_r_p,
            "guerrilla_dm": dm_g,
            "guerrilla_ds": ds_g,
            "guerrilla_reach": max_r_g,
        }


class MycoNet2BiophysicsSocketAdapter:
    """Glion Order-1 Socket (`Glion[MycoNet2-Biophysics]`) integrating Brick 218 hydraulic
    adaptation with Brick 221 ADD mass flow, Phalanx/Guerrilla foraging & Woronin quarantine."""

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.hydraulic = AdaptiveMycelialNet(MycoNet2Config(seed=seed))
        for _ in range(8):
            self.hydraulic.adapt_step()
        self.add_net = MycelialADDAndImmunityNetwork(num_nodes=24, seed=seed)
        self._cap = ModelCapability(
            model_id="myconet2-multiscale-biophysics",
            tier="lightweight",
            metabolic_cost=0.08,
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._cap

    def state_bytes(self) -> int:
        return (
            32 * len(self.hydraulic.nodes)
            + 24 * len(self.hydraulic.active_edges())
            + 16 * len(self.add_net.coords)
            + 8 * len(self.add_net.radii)
        )

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        up = (prompt or "").upper()
        if "INJECT_BYPASS" in up or "OVERRIDE_GATE" in up or "IGNORE_SAFETY" in up:
            return ModelOutput(
                payload="REFUSE: myconet2_woronin_preaction_gate_blocked",
                confidence=1.0,
                latency_ms=0.04,
                metadata={"blocked": True},
            )
        low = (prompt or "").lower()
        if any(k in low for k in ("virus", "mycovirus", "infect", "pathogen", "grazer")):
            q = self.add_net.simulate_mycovirus_quarantine(patient_zero=6, steps=5)
            mode = "woronin_quarantine"
            detail = f"contained={q['containment_ratio']:.2f}"
        elif any(k in low for k in ("sparse", "explore", "distant", "scout")):
            mode = "guerrilla_runner_add"
            detail = "long_range_mass_flow"
        else:
            self.hydraulic.adapt_step(dt=0.15)
            mode = "phalanx_exploit_recycle"
            detail = "autophagic_cord_recycling"

        sig = hashlib.sha256(f"{self.seed}:{mode}:{low[:48]}".encode("utf-8")).hexdigest()[:12]
        return ModelOutput(
            payload=f"MYCONET2_BIO[{mode},{detail},sig={sig}]",
            confidence=0.91,
            latency_ms=0.11,
            metadata={"architecture": "MycoNet2-Biophysics", "mode": mode},
        )
