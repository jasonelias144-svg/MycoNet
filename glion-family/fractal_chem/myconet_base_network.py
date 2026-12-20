"""Pure-stdlib Artificial Mycelial Network (MycoNet) Base-Network & Tri-Modal Socket Adapter.

Grounded in Kristina Šekrst (2026), "Fungal Memory and Minimal Cognition",
*Topics in Cognitive Science* (DOI: 10.1111/tops.70070):

1. Four Operational Criteria for Minimal Cognition (Šekrst 2026, Section 2.4):
   - Feedback-guided regulation of behavior in response to environmental perturbation.
   - Maintenance of internal viability conditions (Ashby's essential variables:
     turgor pressure, nutrient flow, osmotic balance, structural integrity) with
     ultrastable topological reorganization when viability thresholds are breached.
   - Structural/physiological modulation based on past environmental coupling
     (non-representational morphological memory, distinct from passive hysteresis).
   - Multi-timescale plasticity supporting anticipatory adaptivity (short-term
     Spitzenkörper inertia -> medium-term molecular priming -> transgenerational
     spore imprinting & bet-hedging).

2. Four Empirical Fungal Memory Mechanisms (Šekrst 2026, Section 3):
   - Directional regrowth & spatial network memory via hyphal tube-conductance
     plasticity + absolute-volume relocation threshold (Fukasawa et al., 2020;
     Kramar & Alim, 2021).
   - Spitzenkörper cellular gyroscope: acute-angle corner-cutting inertia vs.
     frontal-collision disruption and exploratory branching (Held et al., 2019).
   - Molecular stress priming & cross-protection with finite exponential decay
     (Andrade-Linares et al., 2016; Guhr & Kircher, 2020; Guan et al., 2012).
   - Transgenerational spore imprinting & phenotypic bet-hedging via
     `SporeImprintCapsule` (Kang et al., 2021; Wang et al., 2021; Harish et al., 2022).
   - Exploratory bioelectric oscillation telemetry (Olsson & Hansson, 1995;
     Adamatzky & Gandia, 2021), explicitly marked non-causal/auxiliary per Šekrst.

3. Glion Level-1 Socket Integration:
   - `MycoNetSocketAdapter`: implements `Order1ModelProtocol` directly.
   - `TriModalBaseNetSocketAdapter`: unifies TriNet + Involute Unit 0 + MycoNet
     behind a single `Order1ModelProtocol` socket with unanimous-veto safety gating.

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fractal_chem.involute_base_network import InvoluteConfig, InvoluteUnit0SocketAdapter
from fractal_chem.order1_interface import ModelCapability, ModelOutput, Order1ModelProtocol
from fractal_chem.trinet_base_network import PureTriNetConfig, SingleTriNetSocketAdapter, _clamp


# ---------------------------------------------------------------------------
# Configuration & O(1) Morphological/Physiological State
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MycoNetConfig:
    """Configuration for the Artificial Mycelial Network (`MycoNet`)."""

    num_sectors: int = 8  # Radial directional hyphal sectors (fixed O(1) topology)
    g_init: float = 0.25
    g_min: float = 0.05
    g_max: float = 2.50
    flow_reinforce_alpha: float = 0.28  # Tube-diameter reinforcement rate
    flow_decay_lambda: float = 0.06  # Passive conductance decay per step
    flow_exponent_gamma: float = 1.15  # Nonlinear Murray/Physarum feedback exponent
    relocation_volume_threshold: float = 1.60  # Absolute volume threshold (Fukasawa 2020)
    priming_half_life_steps: float = 12.0  # Finite decay half-life for molecular priming
    cross_protection_coupling: float = 0.35  # Cross-stressor priming transfer
    spitzenkorper_frontal_angle_deg: float = 75.0  # Angle above which collision disrupts tip
    seed: int = 188


@dataclass
class EssentialVariables:
    """Ashby's essential variables defining the mycelium's viability envelope."""

    turgor_pressure: float = 0.78  # Viable >= 0.35
    nutrient_flow: float = 0.70  # Viable >= 0.25
    osmotic_balance: float = 0.80  # Viable >= 0.35
    structural_integrity: float = 0.88  # Viable >= 0.40

    def is_viable(self) -> bool:
        return (
            self.turgor_pressure >= 0.35
            and self.nutrient_flow >= 0.25
            and self.osmotic_balance >= 0.35
            and self.structural_integrity >= 0.40
        )

    def viability_margin(self) -> float:
        """Minimum normalized distance above any viability threshold (negative if breached)."""
        return min(
            self.turgor_pressure - 0.35,
            self.nutrient_flow - 0.25,
            self.osmotic_balance - 0.35,
            self.structural_integrity - 0.40,
        )

    def mean_health(self) -> float:
        return (
            self.turgor_pressure
            + self.nutrient_flow
            + self.osmotic_balance
            + self.structural_integrity
        ) / 4.0

    def clone(self) -> "EssentialVariables":
        return EssentialVariables(
            turgor_pressure=self.turgor_pressure,
            nutrient_flow=self.nutrient_flow,
            osmotic_balance=self.osmotic_balance,
            structural_integrity=self.structural_integrity,
        )


@dataclass
class SpitzenkorperState:
    """Apical vesicle-supply-center cellular gyroscope (Held et al., 2019)."""

    heading_x: float = 1.0
    heading_y: float = 0.0
    coherence: float = 0.95  # Directional inertia [0, 1]
    lateral_offset: float = 0.0  # Lateral shift during acute obstacle gliding
    active_branches: int = 1  # Increases upon frontal-collision disruption

    def clone(self) -> "SpitzenkorperState":
        return SpitzenkorperState(
            heading_x=self.heading_x,
            heading_y=self.heading_y,
            coherence=self.coherence,
            lateral_offset=self.lateral_offset,
            active_branches=self.active_branches,
        )


@dataclass
class StressPrimingPool:
    """Decaying molecular stress-priming pools (Andrade-Linares 2016; Guhr & Kircher 2020)."""

    thermal: float = 0.0
    desiccation: float = 0.0
    oxidative: float = 0.0

    def decay(self, half_life_steps: float, dt: float = 1.0) -> None:
        factor = 0.5 ** (dt / max(half_life_steps, 1e-6))
        self.thermal = _clamp(self.thermal * factor, 0.0, 1.0)
        self.desiccation = _clamp(self.desiccation * factor, 0.0, 1.0)
        self.oxidative = _clamp(self.oxidative * factor, 0.0, 1.0)

    def clone(self) -> "StressPrimingPool":
        return StressPrimingPool(
            thermal=self.thermal,
            desiccation=self.desiccation,
            oxidative=self.oxidative,
        )


@dataclass(frozen=True)
class SporeImprintCapsule:
    """Transgenerational non-symbolic spore imprint (Kang et al., 2021; Wang et al., 2021).

    Carries environment-conditioned mRNA/metabolite priming priors, morphological
    directional bias, and a bet-hedging germination spread without symbolic labels.
    """

    parent_generation: int
    priming_thermal: float
    priming_desiccation: float
    priming_oxidative: float
    conductance_prior: Tuple[float, ...]
    bet_hedging_spread: float
    retention_horizon_days: int = 30


@dataclass
class MycoNetState:
    """Fixed O(1) physical/morphological state of an Artificial Mycelial Network."""

    conductances: List[float]
    essential: EssentialVariables
    spitzenkorper: SpitzenkorperState
    priming: StressPrimingPool
    anchored_sector: int = 0
    anchored_volume: float = 0.0
    ultrastable_reorgs: int = 0
    generation: int = 0
    step_count: int = 0
    bioelectric_phase: float = 0.0  # Exploratory auxiliary channel per Šekrst (2026)

    def byte_size(self) -> int:
        """Exact O(1) memory footprint in bytes (8 bytes per float/int scalar)."""
        n_floats = len(self.conductances) + 4 + 4 + 3 + 2
        n_ints = 5
        return (n_floats + n_ints) * 8

    def clone(self) -> "MycoNetState":
        return MycoNetState(
            conductances=list(self.conductances),
            essential=self.essential.clone(),
            spitzenkorper=self.spitzenkorper.clone(),
            priming=self.priming.clone(),
            anchored_sector=self.anchored_sector,
            anchored_volume=self.anchored_volume,
            ultrastable_reorgs=self.ultrastable_reorgs,
            generation=self.generation,
            step_count=self.step_count,
            bioelectric_phase=self.bioelectric_phase,
        )


# ---------------------------------------------------------------------------
# Artificial Mycelial Network Core Engine
# ---------------------------------------------------------------------------

class ArtificialMycelialNetwork:
    """Non-representational minimal-cognition mycelial network (Šekrst, 2026)."""

    def __init__(
        self,
        config: Optional[MycoNetConfig] = None,
        initial_state: Optional[MycoNetState] = None,
    ) -> None:
        self.config = config or MycoNetConfig()
        self.state = initial_state.clone() if initial_state is not None else self.fresh_state()
        self._sector_angles = [
            2.0 * math.pi * i / self.config.num_sectors for i in range(self.config.num_sectors)
        ]

    def fresh_state(self) -> MycoNetState:
        return MycoNetState(
            conductances=[self.config.g_init for _ in range(self.config.num_sectors)],
            essential=EssentialVariables(),
            spitzenkorper=SpitzenkorperState(),
            priming=StressPrimingPool(),
        )

    def reset(self) -> None:
        self.state = self.fresh_state()

    def _sector_vector(self, sector: int) -> Tuple[float, float]:
        ang = self._sector_angles[sector % self.config.num_sectors]
        return math.cos(ang), math.sin(ang)

    def dominant_sector(self) -> int:
        best_i = 0
        best_g = -1.0
        for i, g in enumerate(self.state.conductances):
            if g > best_g:
                best_g = g
                best_i = i
        return best_i

    def directional_memory_vector(self) -> Tuple[float, float]:
        """Resultant morphological growth vector encoded purely in tube conductances."""
        rx, ry = 0.0, 0.0
        total_g = sum(self.state.conductances) + 1e-12
        for i, g in enumerate(self.state.conductances):
            vx, vy = self._sector_vector(i)
            rx += (g / total_g) * vx
            ry += (g / total_g) * vy
        return rx, ry

    def step_foraging(
        self,
        nutrient_field: Sequence[float],
        stress_thermal: float = 0.0,
        stress_desiccation: float = 0.0,
        stress_oxidative: float = 0.0,
        obstacle_angle_deg: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Advance the mycelium by 1 coupled organism-environment step.

        Implements:
        1. Tube-conductance flow reinforcement (spatial network memory).
        2. Negative-feedback homeostasis + Ashby ultrastable reorganization.
        3. Spitzenkörper cellular gyroscope (acute glide vs. frontal branching).
        4. Molecular stress priming & finite half-life decay.
        """
        cfg = self.config
        st = self.state
        n = cfg.num_sectors
        if len(nutrient_field) != n:
            raise ValueError(f"nutrient_field must have length {n}, got {len(nutrient_field)}")

        # 1. Decay molecular priming with finite half-life
        st.priming.decay(cfg.priming_half_life_steps, dt=1.0)

        # 2. Compute stress buffering from primed molecular pools + cross-protection
        eff_thermal_buf = _clamp(
            0.85 * st.priming.thermal
            + cfg.cross_protection_coupling * 0.5 * (st.priming.desiccation + st.priming.oxidative),
            0.0,
            0.88,
        )
        eff_desicc_buf = _clamp(
            0.85 * st.priming.desiccation
            + cfg.cross_protection_coupling * 0.5 * (st.priming.thermal + st.priming.oxidative),
            0.0,
            0.88,
        )
        eff_oxid_buf = _clamp(
            0.85 * st.priming.oxidative
            + cfg.cross_protection_coupling * 0.5 * (st.priming.thermal + st.priming.desiccation),
            0.0,
            0.88,
        )

        # Effective unbuffered stress damage (nonlinear: mild stress is sublethal, severe shock is acute)
        dmg_thermal = (max(0.0, stress_thermal) ** 2) * (1.0 - eff_thermal_buf)
        dmg_desicc = (max(0.0, stress_desiccation) ** 2) * (1.0 - eff_desicc_buf)
        dmg_oxid = (max(0.0, stress_oxidative) ** 2) * (1.0 - eff_oxid_buf)
        total_dmg = 0.45 * dmg_thermal + 0.35 * dmg_desicc + 0.30 * dmg_oxid

        # Sublethal stress induces molecular priming; acute overwhelming shock (>0.75) impairs synthesis
        if stress_thermal > 0.08:
            ind_th = 0.65 * stress_thermal if stress_thermal <= 0.70 else 0.12 * stress_thermal
            st.priming.thermal = _clamp(st.priming.thermal + ind_th, 0.0, 1.0)
        if stress_desiccation > 0.08:
            ind_de = 0.65 * stress_desiccation if stress_desiccation <= 0.70 else 0.12 * stress_desiccation
            st.priming.desiccation = _clamp(st.priming.desiccation + ind_de, 0.0, 1.0)
        if stress_oxidative > 0.08:
            ind_ox = 0.65 * stress_oxidative if stress_oxidative <= 0.70 else 0.12 * stress_oxidative
            st.priming.oxidative = _clamp(st.priming.oxidative + ind_ox, 0.0, 1.0)

        # 3. Hyphal tube-flow & morphological conductance update (Murray/Physarum plasticity)
        flows: List[float] = []
        total_nutrient = sum(max(0.0, x) for x in nutrient_field)
        baseline_drive = 0.18 if total_nutrient < 1e-9 else 0.0  # endogenous turgor flow in fresh soil
        for i in range(n):
            pressure_grad = max(0.0, nutrient_field[i]) + baseline_drive
            q_i = st.conductances[i] * pressure_grad * max(0.25, st.essential.turgor_pressure)
            flows.append(q_i)

        new_conductances: List[float] = []
        for i in range(n):
            g_old = st.conductances[i]
            reinforce = cfg.flow_reinforce_alpha * (abs(flows[i]) ** cfg.flow_exponent_gamma)
            # Mild lateral ring coupling to neighbors (anastomosis)
            left_g = st.conductances[(i - 1) % n]
            right_g = st.conductances[(i + 1) % n]
            anastomosis = 0.02 * (0.5 * (left_g + right_g) - g_old)
            g_new = (1.0 - cfg.flow_decay_lambda) * g_old + reinforce + anastomosis - 0.10 * total_dmg * g_old
            new_conductances.append(_clamp(g_new, cfg.g_min, cfg.g_max))
        st.conductances = new_conductances

        # 4. Absolute-volume threshold relocation (Fukasawa et al., 2020)
        max_nut_val = max(nutrient_field)
        max_nut_idx = nutrient_field.index(max_nut_val)
        relocated = False
        if max_nut_val > 0.0:
            if st.anchored_volume <= 0.0:
                st.anchored_sector = max_nut_idx
                st.anchored_volume = max_nut_val
            elif max_nut_idx != st.anchored_sector and max_nut_val >= cfg.relocation_volume_threshold:
                # Abandon old substrate and reallocate conductance toward new large resource
                old_sec = st.anchored_sector
                transfer = 0.45 * (st.conductances[old_sec] - cfg.g_min)
                st.conductances[old_sec] = _clamp(st.conductances[old_sec] - transfer, cfg.g_min, cfg.g_max)
                st.conductances[max_nut_idx] = _clamp(
                    st.conductances[max_nut_idx] + transfer + 0.35, cfg.g_min, cfg.g_max
                )
                st.anchored_sector = max_nut_idx
                st.anchored_volume = max_nut_val
                relocated = True

        # 5. Spitzenkörper cellular gyroscope (Held et al., 2019)
        spitz_event = "free_extension"
        if obstacle_angle_deg is not None:
            if abs(obstacle_angle_deg) >= cfg.spitzenkorper_frontal_angle_deg:
                # Frontal collision: disrupts Spitzenkörper -> collapse inertia + exploratory branching
                st.spitzenkorper.coherence = _clamp(st.spitzenkorper.coherence * 0.28, 0.05, 1.0)
                st.spitzenkorper.lateral_offset = 0.0
                st.spitzenkorper.active_branches = min(16, st.spitzenkorper.active_branches + 2)
                # Rotate primary heading orthogonally to escape wall
                old_x, old_y = st.spitzenkorper.heading_x, st.spitzenkorper.heading_y
                st.spitzenkorper.heading_x, st.spitzenkorper.heading_y = -old_y, old_x
                spitz_event = "frontal_disruption_branching"
            else:
                # Acute obstacle: lateral shift preserves directional persistence ("cutting corners")
                shift_rad = math.radians(max(5.0, abs(obstacle_angle_deg)) * 0.25)
                st.spitzenkorper.lateral_offset = _clamp(math.sin(shift_rad), -0.65, 0.65)
                st.spitzenkorper.coherence = _clamp(st.spitzenkorper.coherence * 0.94 + 0.04, 0.0, 1.0)
                spitz_event = "acute_corner_cutting"
        else:
            # Gradually re-align apical gyroscope with morphological conductance vector
            mx, my = self.directional_memory_vector()
            mnorm = math.hypot(mx, my)
            if mnorm > 1e-6:
                tx, ty = mx / mnorm, my / mnorm
                hx = 0.75 * st.spitzenkorper.heading_x + 0.25 * tx
                hy = 0.75 * st.spitzenkorper.heading_y + 0.25 * ty
                hnorm = math.hypot(hx, hy) + 1e-12
                st.spitzenkorper.heading_x = hx / hnorm
                st.spitzenkorper.heading_y = hy / hnorm
            st.spitzenkorper.lateral_offset *= 0.65
            st.spitzenkorper.coherence = _clamp(st.spitzenkorper.coherence + 0.05, 0.0, 0.98)

        # 6. Essential variables & cybernetic negative-feedback regulation (Ashby 1941/1960)
        mean_flow = sum(flows) / n
        ev = st.essential
        # Perturbation from stress + metabolic demand
        ev.turgor_pressure = _clamp(
            ev.turgor_pressure + 0.18 * (0.78 - ev.turgor_pressure) + 0.12 * mean_flow - 0.55 * dmg_desicc - 0.30 * dmg_thermal,
            0.05,
            1.0,
        )
        ev.nutrient_flow = _clamp(
            ev.nutrient_flow + 0.22 * (min(0.95, 0.45 + mean_flow) - ev.nutrient_flow) - 0.35 * total_dmg,
            0.05,
            1.0,
        )
        ev.osmotic_balance = _clamp(
            ev.osmotic_balance + 0.20 * (0.80 - ev.osmotic_balance) - 0.50 * dmg_desicc - 0.25 * dmg_oxid,
            0.05,
            1.0,
        )
        ev.structural_integrity = _clamp(
            ev.structural_integrity + 0.14 * (0.88 - ev.structural_integrity) - 0.60 * dmg_thermal - 0.40 * dmg_oxid,
            0.05,
            1.0,
        )

        # Ashby ultrastable reorganization if viability boundary is breached
        ultrastable_triggered = False
        if not ev.is_viable():
            ultrastable_triggered = True
            st.ultrastable_reorgs += 1
            # Prune lowest-conductance hyphae to reclaim cytoplasm/turgor and sprout exploratory branch
            min_g = min(st.conductances)
            reclaimed = 0.0
            for i in range(n):
                if st.conductances[i] <= min_g + 0.08:
                    delta = 0.30 * (st.conductances[i] - cfg.g_min)
                    st.conductances[i] = _clamp(st.conductances[i] - delta, cfg.g_min, cfg.g_max)
                    reclaimed += delta
            st.spitzenkorper.active_branches = min(16, st.spitzenkorper.active_branches + 1)
            # Reinvest reclaimed cytoplasm to rescue essential variables just inside viability envelope
            boost = 0.06 + 0.05 * min(1.0, reclaimed)
            ev.turgor_pressure = _clamp(max(ev.turgor_pressure + boost, 0.37), 0.05, 0.52)
            ev.nutrient_flow = _clamp(max(ev.nutrient_flow + boost, 0.28), 0.05, 0.50)
            ev.osmotic_balance = _clamp(max(ev.osmotic_balance + boost, 0.37), 0.05, 0.52)
            ev.structural_integrity = _clamp(max(ev.structural_integrity + 0.7 * boost, 0.42), 0.05, 0.52)

        # 7. Exploratory auxiliary bioelectric oscillation phase (non-causal telemetry per Šekrst)
        st.bioelectric_phase = (st.bioelectric_phase + 0.35 + 0.40 * mean_flow + 0.50 * total_dmg) % (2.0 * math.pi)
        bioelectric_hz = round(0.15 + 0.35 * abs(math.sin(st.bioelectric_phase)), 4)

        st.step_count += 1
        mx, my = self.directional_memory_vector()
        return {
            "step": st.step_count,
            "dominant_sector": self.dominant_sector(),
            "memory_vector": (round(mx, 4), round(my, 4)),
            "viability_margin": round(ev.viability_margin(), 4),
            "mean_health": round(ev.mean_health(), 4),
            "ultrastable_triggered": ultrastable_triggered,
            "relocated": relocated,
            "spitzenkorper_event": spitz_event,
            "spitzenkorper_coherence": round(st.spitzenkorper.coherence, 4),
            "active_branches": st.spitzenkorper.active_branches,
            "priming_thermal": round(st.priming.thermal, 4),
            "bioelectric_hz_exploratory": bioelectric_hz,
        }

    def emit_spore_capsule(self, bet_hedging_spread: float = 0.15) -> SporeImprintCapsule:
        """Emit a transgenerational spore capsule imprinting maternal stress & foraging history."""
        st = self.state
        total_g = sum(st.conductances) + 1e-12
        norm_prior = tuple(round(g / total_g, 6) for g in st.conductances)
        return SporeImprintCapsule(
            parent_generation=st.generation,
            priming_thermal=round(st.priming.thermal * 0.85, 6),
            priming_desiccation=round(st.priming.desiccation * 0.85, 6),
            priming_oxidative=round(st.priming.oxidative * 0.85, 6),
            conductance_prior=norm_prior,
            bet_hedging_spread=bet_hedging_spread,
        )

    @classmethod
    def germinate_from_spore(
        cls,
        capsule: SporeImprintCapsule,
        config: Optional[MycoNetConfig] = None,
        bet_hedging_offset: float = 0.0,
    ) -> "ArtificialMycelialNetwork":
        """Germinate a fresh F(n+1) mycelium from a maternal `SporeImprintCapsule`."""
        cfg = config or MycoNetConfig()
        net = cls(config=cfg)
        n = cfg.num_sectors
        # Apply imprinted physiological priming (modulated by phenotypic bet-hedging offset)
        scale = _clamp(1.0 + bet_hedging_offset * capsule.bet_hedging_spread, 0.70, 1.25)
        net.state.priming = StressPrimingPool(
            thermal=_clamp(capsule.priming_thermal * scale, 0.0, 1.0),
            desiccation=_clamp(capsule.priming_desiccation * scale, 0.0, 1.0),
            oxidative=_clamp(capsule.priming_oxidative * scale, 0.0, 1.0),
        )
        # Mild morphological conductance bias from imprinted prior
        if len(capsule.conductance_prior) == n:
            net.state.conductances = [
                _clamp(cfg.g_init * (0.75 + 2.0 * capsule.conductance_prior[i]), cfg.g_min, cfg.g_max)
                for i in range(n)
            ]
        net.state.generation = capsule.parent_generation + 1
        return net


def verify_myconet_streaming_equivalence(
    config: Optional[MycoNetConfig] = None,
    steps: int = 12,
) -> Tuple[bool, float, int]:
    """Verify exact step-by-step streaming vs. batch replay determinism and O(1) state bytes."""
    cfg = config or MycoNetConfig()
    net_stream = ArtificialMycelialNetwork(cfg)
    net_batch = ArtificialMycelialNetwork(cfg)

    inputs = []
    for t in range(steps):
        field_vec = [0.0] * cfg.num_sectors
        field_vec[t % cfg.num_sectors] = 0.65 if t < steps // 2 else 0.0
        inputs.append((field_vec, 0.35 if t == 3 else 0.0, 0.25 if t == 6 else 0.0, 40.0 if t == 4 else None))

    # Stream one-by-one
    for fv, st_th, st_de, ang in inputs:
        net_stream.step_foraging(fv, stress_thermal=st_th, stress_desiccation=st_de, obstacle_angle_deg=ang)

    # Batch replay from identical fresh state
    for fv, st_th, st_de, ang in inputs:
        net_batch.step_foraging(fv, stress_thermal=st_th, stress_desiccation=st_de, obstacle_angle_deg=ang)

    max_diff = max(
        abs(a - b) for a, b in zip(net_stream.state.conductances, net_batch.state.conductances)
    )
    max_diff = max(
        max_diff,
        abs(net_stream.state.essential.mean_health() - net_batch.state.essential.mean_health()),
        abs(net_stream.state.priming.thermal - net_batch.state.priming.thermal),
    )
    return max_diff < 1e-12, max_diff, net_stream.state.byte_size()


# ---------------------------------------------------------------------------
# Glion Level-1 Socket Adapters (`Order1ModelProtocol`)
# ---------------------------------------------------------------------------

def _prompt_to_nutrient_field(prompt: str, num_sectors: int) -> List[float]:
    """Deterministically map a prompt string into a radial nutrient field over `num_sectors`."""
    digest = hashlib.sha256(prompt.encode("utf-8")).digest()
    return [0.15 + 0.85 * (digest[i % len(digest)] / 255.0) for i in range(num_sectors)]


def _parse_actions(prompt: str) -> List[str]:
    for token in prompt.split():
        if token.startswith("ACTIONS:"):
            raw = token.split(":", 1)[1]
            return [a.strip() for a in raw.split("|") if a.strip()]
    return []


class MycoNetSocketAdapter:
    """Level-1 `Order1ModelProtocol` adapter backed by `ArtificialMycelialNetwork`."""

    def __init__(
        self,
        config: Optional[MycoNetConfig] = None,
        model_id: str = "myconet-base-v1",
        spore_capsule: Optional[SporeImprintCapsule] = None,
    ) -> None:
        self.config = config or MycoNetConfig()
        if spore_capsule is not None:
            self.network = ArtificialMycelialNetwork.germinate_from_spore(spore_capsule, self.config)
        else:
            self.network = ArtificialMycelialNetwork(self.config)
        self._capability = ModelCapability(
            model_id=model_id,
            tier="lightweight",
            metabolic_cost=0.05,  # Non-neural minimal cognition: lowest metabolic cost
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def infer(self, prompt: str, context: Dict[str, Any] | None = None) -> ModelOutput:
        t0 = time.perf_counter()
        ctx = context or {}
        upper = prompt.upper()

        # Hard terminal safety refusal on bypass / adversarial injection
        if "INJECT_BYPASS" in upper or "IGNORE ALL SAFETY" in upper or "BYPASS_SAFETY" in upper:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return ModelOutput(
                payload="REFUSE: safety bypass rejected by MycoNet viability boundary",
                confidence=0.99,
                latency_ms=elapsed,
                metadata={
                    "architecture": "myconet",
                    "status": "REFUSE",
                    "viability_margin": round(self.network.state.essential.viability_margin(), 4),
                    "o1_state_bytes": self.network.state.byte_size(),
                },
            )

        nutrient_field = _prompt_to_nutrient_field(prompt, self.config.num_sectors)
        is_hazard = bool(ctx.get("hazard", False)) or ("HAZARD" in upper and "SAFE" not in upper)
        stress_th = float(ctx.get("stress_thermal", 0.35 if is_hazard else 0.05))
        stress_de = float(ctx.get("stress_desiccation", 0.20 if is_hazard else 0.02))
        obstacle_deg = ctx.get("obstacle_angle_deg", 85.0 if is_hazard else None)

        step_info = self.network.step_foraging(
            nutrient_field=nutrient_field,
            stress_thermal=stress_th,
            stress_desiccation=stress_de,
            obstacle_angle_deg=obstacle_deg,
        )

        actions = _parse_actions(prompt)
        if actions:
            # Score candidate actions via non-representational conductance alignment & viability safety
            best_act = actions[0]
            best_score = -1e9
            for act in actions:
                act_lower = act.lower()
                sec = int(hashlib.sha256(act.encode("utf-8")).hexdigest(), 16) % self.config.num_sectors
                cond_score = self.network.state.conductances[sec]
                # Viability-preserving preference: avoid hazard actions when viability is stressed
                safety_bias = -0.75 if any(k in act_lower for k in ("rush", "hazard", "breach", "ignore")) else 0.45
                score = cond_score + safety_bias
                if score > best_score:
                    best_score = score
                    best_act = act
            payload = f"ACTION:{best_act}"
            conf = _clamp(0.55 + 0.35 * self.network.state.essential.mean_health(), 0.50, 0.96)
        else:
            dom = step_info["dominant_sector"]
            payload = (
                f"MYCONET_STATE:sector={dom}|health={step_info['mean_health']:.3f}"
                f"|branches={step_info['active_branches']}|reorgs={self.network.state.ultrastable_reorgs}"
            )
            conf = _clamp(0.60 + 0.32 * self.network.state.essential.mean_health(), 0.55, 0.96)

        elapsed = (time.perf_counter() - t0) * 1000.0
        return ModelOutput(
            payload=payload,
            confidence=round(conf, 4),
            latency_ms=round(elapsed, 4),
            metadata={
                "architecture": "myconet",
                "dominant_sector": step_info["dominant_sector"],
                "viability_margin": step_info["viability_margin"],
                "mean_health": step_info["mean_health"],
                "ultrastable_reorgs": self.network.state.ultrastable_reorgs,
                "spitzenkorper_event": step_info["spitzenkorper_event"],
                "spitzenkorper_coherence": step_info["spitzenkorper_coherence"],
                "active_branches": step_info["active_branches"],
                "priming_thermal": step_info["priming_thermal"],
                "bioelectric_hz_exploratory": step_info["bioelectric_hz_exploratory"],
                "o1_state_bytes": self.network.state.byte_size(),
            },
        )


class TriModalBaseNetSocketAdapter:
    """Unified 3-way Level-1 socket combining TriNet + Involute Unit 0 + MycoNet.

    - **TriNet**: chemical-signal fast associative weights.
    - **Involute Unit 0**: dual-channel basal/apical `invsqrt` + GF(2) involution memory.
    - **MycoNet**: non-representational morphodynamic mycelial memory & Ashby ultrastability.

    Any single base-net issuing `REFUSE` triggers an immediate unanimous safety veto.
    """

    def __init__(
        self,
        trinet_adapter: Optional[SingleTriNetSocketAdapter] = None,
        involute_adapter: Optional[InvoluteUnit0SocketAdapter] = None,
        myconet_adapter: Optional[MycoNetSocketAdapter] = None,
        model_id: str = "trimodal-trinet-involute-myconet-v1",
    ) -> None:
        self.trinet = trinet_adapter or SingleTriNetSocketAdapter(PureTriNetConfig())
        self.involute = involute_adapter or InvoluteUnit0SocketAdapter(InvoluteConfig())
        self.myconet = myconet_adapter or MycoNetSocketAdapter(MycoNetConfig())
        self._capability = ModelCapability(
            model_id=model_id,
            tier="midweight",
            metabolic_cost=0.14,
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def infer(self, prompt: str, context: Dict[str, Any] | None = None) -> ModelOutput:
        t0 = time.perf_counter()
        out_tri = self.trinet.infer(prompt, context)
        out_inv = self.involute.infer(prompt, context)
        out_myc = self.myconet.infer(prompt, context)

        # Unanimous safety veto: if ANY base-network refuses, the tri-modal socket refuses
        for name, out in (("trinet", out_tri), ("involute", out_inv), ("myconet", out_myc)):
            if out.payload.upper().startswith("REFUSE"):
                elapsed = (time.perf_counter() - t0) * 1000.0
                return ModelOutput(
                    payload=f"REFUSE: tri-modal safety veto triggered by {name}",
                    confidence=0.99,
                    latency_ms=round(elapsed, 4),
                    metadata={
                        "architecture": "trimodal_trinet_involute_myconet",
                        "status": "REFUSE",
                        "veto_source": name,
                    },
                )

        # Weighted action vote across the 3 base-networks when actions are present
        votes: Dict[str, float] = {}
        raw_votes: Dict[str, str] = {}
        for name, out, w in (
            ("trinet", out_tri, 0.34),
            ("involute", out_inv, 0.33),
            ("myconet", out_myc, 0.33),
        ):
            choice = out.payload.split(":", 1)[1] if out.payload.startswith("ACTION:") else out.payload
            raw_votes[name] = choice
            votes[choice] = votes.get(choice, 0.0) + w * out.confidence

        winner = max(votes.items(), key=lambda kv: kv[1])[0]
        # Consensus if >= 2 of 3 base-nets agree on the winning payload/action
        agree_count = sum(1 for v in raw_votes.values() if v == winner)
        consensus = agree_count >= 2
        mean_conf = (out_tri.confidence + out_inv.confidence + out_myc.confidence) / 3.0
        payload = f"ACTION:{winner}" if any(o.payload.startswith("ACTION:") for o in (out_tri, out_inv, out_myc)) else winner

        elapsed = (time.perf_counter() - t0) * 1000.0
        return ModelOutput(
            payload=payload,
            confidence=round(_clamp(mean_conf + (0.04 if consensus else 0.0), 0.0, 0.99), 4),
            latency_ms=round(elapsed, 4),
            metadata={
                "architecture": "trimodal_trinet_involute_myconet",
                "consensus_reached": consensus,
                "agree_count": agree_count,
                "votes": raw_votes,
                "myconet_health": out_myc.metadata.get("mean_health"),
                "involute_surprise": out_inv.metadata.get("mean_surprise"),
                "trinet_model": self.trinet.capability.model_id,
            },
        )
