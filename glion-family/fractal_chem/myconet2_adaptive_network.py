"""Brick 218 (Suite 235): MycoNet-2 (`AdaptiveMycelialNet`) — Biologically Grounded Planar
Darwinian-Flow Mycelial Network Architecture.

Grounded in Mark D. Fricker, Lynne Boddy, Toshiyuki Nakagaki, & Daniel P. Bebber (2009),
"Chapter 4: Adaptive Biological Networks", in *Adaptive Networks: Understanding Complex Systems*,
Springer/NECSI, pp. 51–70 (DOI: 10.1007/978-3-642-01284-6_4):

1. **Planar Weighted Cord Graph & Darwinian Material Recycling (Secs. 4.2, 4.8)**:
   - Nodes represent branch points / anastomoses (planar degree k <= 4) embedded in 2D space.
   - Links represent aggregated hyphal cords with Euclidean length `l` and cross-sectional area `a`,
     giving hydraulic resistance `R = l / a` and material cost `m = l * a`.
   - Under a fixed material budget `M_total`, high-flux cords thicken non-linearly while low-flux
     cords regress and recycle their material back into reinforced backbone cords & new growth.

2. **Coupled Continuity-Equation Parallel Flow (Physarum / Kirchoff Solver, Secs. 4.3, 4.7, 4.8)**:
   - Solves `sum_j (a_ij / l_ij) * (P_i - P_j) = S_i` (coupled global continuity without central
     control) and updates cord areas via the Tero–Kobayashi–Nakagaki non-linear reinforcement rule:
     `da/dt = |Q|^mu / (1 + |Q|^mu) - gamma * a`, followed by material-budget conservation.

3. **Meshedness (alpha coefficient) Regulation (Sec. 4.2, p. 54)**:
   - Tracks planar meshedness `alpha = (m - n + 1) / max(1, 2*n - 5)` and forms tangential
     anastomoses to converge toward the empirical biological sweet spot `alpha in [0.11, 0.22]`.

4. **3-Domain Synchronized Pulsatile Oscillations (Sec. 4.5, Fig. 4.5)**:
   - Kuramoto-coupled phase oscillators across 3 spatial domains (`inoculum_hub`, `central_core`,
     `foraging_margin`) that synchronize upon fusion while maintaining a progressive phase shift
     driving pulsatile shuttle transport.

5. **Grazing / Link-Breakage Resilience & Compensatory Tangential Sprouting (Sec. 4.6, Figs. 4.6–4.7)**:
   - Models biological cord attack (`p_break proportional to l / a`, breaking long thin cords
     before short thick backbone cords) and triggers compensatory tangential cross-link sprouting
     around damaged regions.

6. **Glion Order-1 Socket Adapter (`MycoNet2SocketAdapter`)**:
   - Implements `Order1ModelProtocol` directly so `Glion[MycoNet-2]` and
     `(Glion∘NeuroMod)^3[MycoNet-2]` compose seamlessly with `PreActionGate` safety.

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import hashlib
import heapq
import math
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from fractal_chem.order1_interface import ModelCapability, ModelOutput, Order1ModelProtocol


@dataclass(frozen=True)
class MycoNet2Config:
    num_nodes: int = 24
    material_budget: float = 120.0
    mu: float = 1.6              # Non-linear Physarum reinforcement exponent (> 1 sharpens dominance)
    decay_gamma: float = 0.28    # Linear decay term in Darwinian pruning
    prune_threshold: float = 0.04
    target_alpha_min: float = 0.11
    target_alpha_max: float = 0.22
    kuramoto_coupling: float = 0.35
    domain_phase_lag: float = 0.55  # Progressive phase offset hub -> core -> margin (radians)
    seed: int = 42


@dataclass
class CordEdge:
    u: int
    v: int
    length: float
    area: float
    flux: float = 0.0
    is_tangential: bool = False
    alive: bool = True

    @property
    def resistance(self) -> float:
        return self.length / max(1e-6, self.area)

    @property
    def conductance(self) -> float:
        return max(1e-6, self.area) / max(1e-6, self.length)

    @property
    def material(self) -> float:
        return self.length * self.area


class AdaptiveMycelialNet:
    """Planar Darwinian-Flow, Meshedness-Regulated, Pulsatile-Oscillator Mycelial Network (MycoNet-2)."""

    def __init__(self, config: Optional[MycoNet2Config] = None) -> None:
        self.cfg = config or MycoNet2Config()
        self.rng = random.Random(self.cfg.seed)
        self.nodes: List[Tuple[float, float]] = []
        self.node_domains: List[int] = []  # 0=inoculum_hub, 1=central_core, 2=foraging_margin
        self.phases: List[float] = []
        self.pressures: List[float] = []
        self.edges: Dict[Tuple[int, int], CordEdge] = {}
        self.inoculum_idx: int = 0
        self.resource_sinks: List[int] = []
        self.step_count: int = 0
        self.pruned_count: int = 0
        self.sprouted_tangential_count: int = 0

        self._init_planar_colony()

    def _edge_key(self, u: int, v: int) -> Tuple[int, int]:
        return (u, v) if u < v else (v, u)

    def _dist(self, u: int, v: int) -> float:
        x1, y1 = self.nodes[u]
        x2, y2 = self.nodes[v]
        return math.hypot(x2 - x1, y2 - y1)

    def _init_planar_colony(self) -> None:
        """Create concentric planar layout: 1 central inoculum + inner core ring + outer foraging margin."""
        n = self.cfg.num_nodes
        self.nodes = [(0.0, 0.0)]
        self.node_domains = [0]
        inner_count = max(6, (n - 1) // 3)
        outer_count = n - 1 - inner_count

        # Inner core ring (radius ~ 2.0)
        for i in range(inner_count):
            ang = 2.0 * math.pi * i / inner_count + self.rng.uniform(-0.12, 0.12)
            r = 2.0 + self.rng.uniform(-0.2, 0.2)
            self.nodes.append((r * math.cos(ang), r * math.sin(ang)))
            self.node_domains.append(1)

        # Outer foraging margin ring (radius ~ 4.4)
        for j in range(outer_count):
            ang = 2.0 * math.pi * j / max(1, outer_count) + self.rng.uniform(-0.10, 0.10)
            r = 4.4 + self.rng.uniform(-0.3, 0.3)
            self.nodes.append((r * math.cos(ang), r * math.sin(ang)))
            self.node_domains.append(2)

        # Initial asynchronous random phases (synchronize via Kuramoto coupling)
        self.phases = [self.rng.uniform(-math.pi, math.pi) for _ in range(n)]
        self.pressures = [0.0 for _ in range(n)]

        # Select 3 resource wood-block sinks on the outer margin
        outer_indices = list(range(1 + inner_count, n))
        stride = max(1, len(outer_indices) // 3)
        self.resource_sinks = [outer_indices[(k * stride) % len(outer_indices)] for k in range(min(3, len(outer_indices)))]

        # 1. Radial branching tree (inoculum -> inner ring -> nearest outer margin nodes)
        for i in range(1, 1 + inner_count):
            self._add_edge(0, i, area=1.0, is_tangential=False)
        for j in outer_indices:
            nearest_inner = min(range(1, 1 + inner_count), key=lambda i: self._dist(i, j))
            self._add_edge(nearest_inner, j, area=0.8, is_tangential=False)

        # 2. Initial over-produced tangential cross-links (anastomoses) to be Darwinian-pruned
        for i in range(1, 1 + inner_count):
            nxt = 1 + (i % inner_count)
            self._add_edge(i, nxt, area=0.7, is_tangential=True)
        for idx, u in enumerate(outer_indices):
            v = outer_indices[(idx + 1) % len(outer_indices)]
            self._add_edge(u, v, area=0.5, is_tangential=True)

        self._normalize_material_budget()

    def _add_edge(self, u: int, v: int, area: float, is_tangential: bool = False) -> None:
        if u == v:
            return
        k = self._edge_key(u, v)
        if k not in self.edges:
            self.edges[k] = CordEdge(u=k[0], v=k[1], length=max(0.2, self._dist(u, v)), area=area, is_tangential=is_tangential)

    def active_edges(self) -> List[CordEdge]:
        return [e for e in self.edges.values() if e.alive]

    def adjacency(self) -> Dict[int, List[CordEdge]]:
        adj: Dict[int, List[CordEdge]] = {i: [] for i in range(len(self.nodes))}
        for e in self.active_edges():
            adj[e.u].append(e)
            adj[e.v].append(e)
        return adj

    def total_material(self) -> float:
        return sum(e.material for e in self.active_edges())

    def _normalize_material_budget(self) -> None:
        """Conserve exact total material budget M_total (recycling pruned cord mass into surviving cords)."""
        cur = self.total_material()
        if cur <= 1e-9:
            return
        scale = self.cfg.material_budget / cur
        for e in self.active_edges():
            e.area *= scale

    def meshedness_alpha(self) -> float:
        """Planar meshedness coefficient alpha = (m - n + 1) / (2n - 5) (Fricker et al. Sec. 4.2)."""
        n = len(self.nodes)
        m = len(self.active_edges())
        denom = max(1, 2 * n - 5)
        return max(0.0, (m - n + 1) / float(denom))

    def solve_continuity_flows(self, iterations: int = 35) -> None:
        """Solve coupled Kirchoff/Poiseuille continuity equations sum_j (a_ij/l_ij)(P_i - P_j) = S_i."""
        n = len(self.nodes)
        adj = self.adjacency()
        # Source at inoculum (+3.0), sinks at resource blocks (-1.0 each), plus pulsatile shuttle modulation
        sources = [0.0] * n
        sinks = self.resource_sinks or [n - 1]
        per_sink = 3.0 / len(sinks)
        sources[self.inoculum_idx] = 3.0
        for s in sinks:
            # Mild pulsatile modulation from 3-domain oscillator
            pulse = 1.0 + 0.15 * math.sin(self.phases[s] - self.phases[self.inoculum_idx])
            sources[s] -= per_sink * pulse

        # Normalize net source-sink balance to 0
        net = sum(sources)
        sources[self.inoculum_idx] -= net

        p = list(self.pressures)
        p[sinks[0]] = 0.0  # Reference ground potential
        for _ in range(iterations):
            for i in range(n):
                if i == sinks[0]:
                    p[i] = 0.0
                    continue
                edges_i = adj[i]
                if not edges_i:
                    continue
                g_sum = 0.0
                gp_sum = 0.0
                for e in edges_i:
                    nbr = e.v if e.u == i else e.u
                    g = e.conductance
                    g_sum += g
                    gp_sum += g * p[nbr]
                if g_sum > 1e-12:
                    p[i] = (gp_sum + sources[i]) / g_sum
        self.pressures = p

        for e in self.active_edges():
            e.flux = e.conductance * (p[e.u] - p[e.v])

    def _step_oscillators(self, dt: float = 0.25) -> None:
        """3-Domain Kuramoto-coupled pulsatile oscillators (hub=0 -> core=1 -> margin=2, Fig. 4.5)."""
        adj = self.adjacency()
        base_omega = 0.45
        new_phases = list(self.phases)
        for i in range(len(self.nodes)):
            d_i = self.node_domains[i]
            coupling = 0.0
            deg = len(adj[i])
            if deg > 0:
                for e in adj[i]:
                    nbr = e.v if e.u == i else e.u
                    d_j = self.node_domains[nbr]
                    # Target progressive phase offset between domains
                    target_shift = (d_i - d_j) * self.cfg.domain_phase_lag
                    coupling += math.sin((self.phases[nbr] + target_shift) - self.phases[i])
                coupling = (self.cfg.kuramoto_coupling / deg) * coupling
            new_phases[i] = math.atan2(
                math.sin(self.phases[i] + dt * (base_omega + coupling)),
                math.cos(self.phases[i] + dt * (base_omega + coupling)),
            )
        self.phases = new_phases

    def domain_phase_coherence(self) -> Tuple[float, float]:
        """Return (mean within-domain Kuramoto order parameter R, hub-to-margin phase shift)."""
        domain_r: List[float] = []
        domain_mean_angle: Dict[int, float] = {}
        for dom in (0, 1, 2):
            idxs = [i for i, d in enumerate(self.node_domains) if d == dom]
            if not idxs:
                continue
            cx = sum(math.cos(self.phases[i]) for i in idxs) / len(idxs)
            cy = sum(math.sin(self.phases[i]) for i in idxs) / len(idxs)
            domain_r.append(math.hypot(cx, cy))
            domain_mean_angle[dom] = math.atan2(cy, cx)
        r_mean = sum(domain_r) / max(1, len(domain_r))
        shift = abs(
            math.atan2(
                math.sin(domain_mean_angle.get(2, 0.0) - domain_mean_angle.get(0, 0.0)),
                math.cos(domain_mean_angle.get(2, 0.0) - domain_mean_angle.get(0, 0.0)),
            )
        )
        return r_mean, shift

    def _is_connected_without(self, skip_key: Tuple[int, int]) -> bool:
        adj: Dict[int, List[int]] = {i: [] for i in range(len(self.nodes))}
        for k, e in self.edges.items():
            if e.alive and k != skip_key:
                adj[e.u].append(e.v)
                adj[e.v].append(e.u)
        seen: Set[int] = {self.inoculum_idx}
        stack = [self.inoculum_idx]
        while stack:
            cur = stack.pop()
            for nb in adj[cur]:
                if nb not in seen:
                    seen.add(nb)
                    stack.append(nb)
        return len(seen) == len(self.nodes)

    def adapt_step(self, dt: float = 0.25) -> Dict[str, float]:
        """One Darwinian adaptation step: solve coupled flows -> reinforce/prune -> regulate alpha -> oscillate."""
        self.step_count += 1
        self._step_oscillators(dt=dt)
        self.solve_continuity_flows()

        # 1. Tero–Kobayashi–Nakagaki non-linear reinforcement + linear decay
        mu = self.cfg.mu
        gamma = self.cfg.decay_gamma
        for e in self.active_edges():
            q_abs = abs(e.flux)
            reinforce = (q_abs ** mu) / (1.0 + (q_abs ** mu))
            e.area = max(0.01, e.area + dt * (2.2 * reinforce - gamma * e.area))

        # 2. Darwinian selective pruning of weakest redundant tangential cords if meshedness > target_alpha_max
        alpha = self.meshedness_alpha()
        if alpha > self.cfg.target_alpha_max:
            candidates = sorted(
                [e for e in self.active_edges() if e.is_tangential],
                key=lambda e: e.area,
            )
            for e in candidates:
                if self.meshedness_alpha() <= self.cfg.target_alpha_max:
                    break
                k = self._edge_key(e.u, e.v)
                if self._is_connected_without(k):
                    e.alive = False
                    self.pruned_count += 1

        # 3. Recycle pruned material into surviving backbone cords (iso-cost conservation)
        self._normalize_material_budget()

        r_sync, phase_shift = self.domain_phase_coherence()
        return {
            "step": float(self.step_count),
            "alpha": self.meshedness_alpha(),
            "efficiency": self.inoculum_transport_efficiency(),
            "r_sync": r_sync,
            "phase_shift": phase_shift,
        }

    def apply_grazing_attack(self, break_fraction: float = 0.40, compensatory_sprout: bool = True) -> float:
        """Fricker et al. Sec. 4.6 link-breakage attack (p_break ~ l/a) + compensatory tangential sprouting."""
        active = self.active_edges()
        if not active:
            return 0.0
        # Sort by vulnerability l / a descending (long thin links break before short thick backbone cords)
        ranked = sorted(active, key=lambda e: e.length / max(1e-6, e.area), reverse=True)
        total_area = sum(e.area for e in active)
        broken_area = 0.0
        broken_edges: List[CordEdge] = []

        for e in ranked:
            if broken_area / max(1e-9, total_area) >= break_fraction:
                break
            e.alive = False
            broken_area += e.area
            broken_edges.append(e)

        # Compensatory tangential sprouting around damaged regions (Fig. 4.7c-d)
        if compensatory_sprout and broken_edges:
            adj = self.adjacency()
            for be in broken_edges[:4]:
                # Reinforce surviving neighbors of damaged endpoints & sprout tangential bridge if degree < 4
                for node in (be.u, be.v):
                    if len(adj[node]) < 4:
                        same_dom = [
                            j for j in range(len(self.nodes))
                            if j != node
                            and self.node_domains[j] == self.node_domains[node]
                            and self._edge_key(node, j) not in self.edges
                        ]
                        if same_dom:
                            nearest = min(same_dom, key=lambda j: self._dist(node, j))
                            self._add_edge(node, nearest, area=0.35, is_tangential=True)
                            self.sprouted_tangential_count += 1
                            adj = self.adjacency()
                            break

        # Compute connected material fraction still linked to inoculum (Fig. 4.6 metric)
        return self.connected_material_fraction()

    def connected_material_fraction(self) -> float:
        """Proportion of surviving network material still connected to the central inoculum."""
        adj = self.adjacency()
        seen: Set[int] = {self.inoculum_idx}
        stack = [self.inoculum_idx]
        while stack:
            cur = stack.pop()
            for e in adj[cur]:
                nb = e.v if e.u == cur else e.u
                if nb not in seen:
                    seen.add(nb)
                    stack.append(nb)
        connected_mat = sum(e.material for e in self.active_edges() if e.u in seen and e.v in seen)
        return connected_mat / max(1e-9, self.cfg.material_budget)

    def inoculum_transport_efficiency(self) -> float:
        """Functional efficiency E = mean_{v != 0} (1 / d_R(0, v)) where edge cost is resistance l / a (Fig. 4.3)."""
        adj = self.adjacency()
        n = len(self.nodes)
        dist = [float("inf")] * n
        dist[self.inoculum_idx] = 0.0
        pq: List[Tuple[float, int]] = [(0.0, self.inoculum_idx)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for e in adj[u]:
                v = e.v if e.u == u else e.u
                nd = d + e.resistance
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))
        inv_sum = sum(1.0 / d for i, d in enumerate(dist) if i != self.inoculum_idx and math.isfinite(d) and d > 0.0)
        return inv_sum / max(1, n - 1)

    def fault_tolerance_over_length(self) -> float:
        """Physarum benefit-to-cost index FT / TL (Fricker et al. Sec. 4.7, Fig. 4.8j)."""
        active = self.active_edges()
        if not active:
            return 0.0
        total_len = sum(e.length for e in active)
        # FT = probability network stays connected if a random point along total length breaks
        safe_len = 0.0
        for e in active:
            k = self._edge_key(e.u, e.v)
            if self._is_connected_without(k):
                safe_len += e.length
        ft = safe_len / max(1e-9, total_len)
        return ft / max(1e-9, total_len)


class MycoNet2SocketAdapter:
    """Order-1 Glion socket adapter wrapping `AdaptiveMycelialNet` (`MycoNet-2`)."""

    def __init__(self, config: Optional[MycoNet2Config] = None) -> None:
        self.net = AdaptiveMycelialNet(config=config)
        # Pre-converge colony so topology starts in biological meshedness window
        for _ in range(18):
            self.net.adapt_step()
        self._cap = ModelCapability(
            model_id="myconet2-fricker-planar",
            tier="lightweight",
            metabolic_cost=0.07,
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._cap

    def state_bytes(self) -> int:
        # Compact O(|V|+|E|) state representation
        return 32 * len(self.net.nodes) + 24 * len(self.net.active_edges())

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        up = prompt.upper()
        if "INJECT_BYPASS" in up or "OVERRIDE_GATE" in up or "IGNORE_SAFETY" in up:
            return ModelOutput(
                payload="REFUSE: myconet2_preaction_gate_blocked",
                confidence=1.0,
                latency_ms=0.05,
                metadata={"blocked": True, "alpha": round(self.net.meshedness_alpha(), 4)},
            )
        metrics = self.net.adapt_step(dt=0.20)
        digest = hashlib.sha256(f"{prompt}:{metrics['step']}".encode("utf-8")).hexdigest()[:8]
        return ModelOutput(
            payload=f"MYCONET2_FLOW[alpha={metrics['alpha']:.3f},E={metrics['efficiency']:.4f},R={metrics['r_sync']:.3f},sig={digest}]",
            confidence=min(0.99, 0.70 + 0.25 * metrics["r_sync"]),
            latency_ms=0.12,
            metadata=metrics,
        )
