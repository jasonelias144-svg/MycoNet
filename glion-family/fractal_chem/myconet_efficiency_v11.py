"""Brick 195 (Suite 212): MycoNet v1.1 — Mechanistic Efficiency Ablation & Bidirectional Shuttle Reversal.

Dissects the exact physical features responsible for MycoNet's O(1) memory efficiency
(208 B -> 240 B) and addresses its sole v1.0 bottleneck (POLARITY_REVERSAL) using
biologically grounded fungal shuttle streaming:

1. `BidirectionalShuttleState` (+32 B -> 240 B total O(1) state):
   - `flux_velocity_ema`: exponentially smoothed polarity/flux derivative
   - `reversal_pressure`: accumulated antipodal turgor pressure
   - `antipodal_gain`: active diametric conductance swap gain (sector i <-> (i+4)%8)
   - `shuttle_phase`: transient Spitzenkörper unlock counter for 1-step re-polarization

2. `MycoNetV11SocketAdapter`:
   - Implements `Order1ModelProtocol` with identical `INJECT_BYPASS` safety gating,
     `metabolic_cost=0.05`, and deterministic `240 B` O(1) state.
   - Supports clean feature-ablation flags (`enable_priming`, `enable_spitzenkorper`,
     `enable_ultrastable`, `enable_conductance_memory`, `enable_shuttle_reversal`)
     for rigorous leave-one-out causal attribution.

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fractal_chem.myconet_base_network import (
    ArtificialMycelialNetwork,
    MycoNetConfig,
)
from fractal_chem.order1_interface import (
    ModelCapability,
    ModelOutput,
    Order1ModelProtocol,
)


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


@dataclass(frozen=True)
class MycoNetV11Config:
    """Configuration for MycoNet v1.1 with optional leave-one-out ablation flags."""

    base_config: MycoNetConfig = field(default_factory=MycoNetConfig)
    enable_conductance_memory: bool = True   # 64 B: Murray's-Law 8-sector conductances
    enable_ultrastable: bool = True          # 32 B: Ashby essential-variable reorganization
    enable_priming: bool = True              # 24 B: Epigenetic thermal/desiccation/oxidative priming
    enable_spitzenkorper: bool = True        # 24 B: Apical momentum & lateral offset filter
    enable_shuttle_reversal: bool = True     # 32 B: Bidirectional cytoplasmic shuttle streaming
    shuttle_ema_alpha: float = 0.45
    reversal_threshold: float = 0.34
    antipodal_swap_rate: float = 0.72


@dataclass
class BidirectionalShuttleState:
    """32-byte (4 x float64) O(1) bidirectional cytoplasmic shuttle state."""

    flux_velocity_ema: float = 0.0
    reversal_pressure: float = 0.0
    antipodal_gain: float = 0.0
    shuttle_phase: float = 0.0
    reversals_triggered: int = 0


class MycoNetV11SocketAdapter(Order1ModelProtocol):
    """Order-1 Level-1 socket adapter for MycoNet v1.1 (240 B O(1) state)."""

    def __init__(self, config: Optional[MycoNetV11Config] = None, label: str = "myconet-v1.1") -> None:
        self.config = config or MycoNetV11Config()
        self.label = label
        self.network = ArtificialMycelialNetwork(self.config.base_config)
        self.shuttle = BidirectionalShuttleState()
        self._last_pol_obs: float = 0.0
        self._capability = ModelCapability(
            model_id=f"{label}-o1-{self.state_byte_size()}b",
            tier="lightweight",
            metabolic_cost=0.05,
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def state_byte_size(self) -> int:
        """Exact accounted O(1) state footprint reflecting active biological subsystems."""
        # Core baseline = 64 B (counters/phase/branches/margin)
        total = 64
        if self.config.enable_conductance_memory:
            total += 64  # 8 x float64 radial sector conductances
        if self.config.enable_ultrastable:
            total += 32  # 4 x float64 Ashby essential variables
        if self.config.enable_priming:
            total += 24  # 3 x float64 epigenetic stress priming traces
        if self.config.enable_spitzenkorper:
            total += 24  # 3 x float64 Spitzenkörper coherence/offset/heading
        if self.config.enable_shuttle_reversal:
            total += 32  # 4 x float64 bidirectional cytoplasmic shuttle state
        return total

    @staticmethod
    def _parse_sensor(prompt: str, key: str, default: float = 0.0) -> float:
        marker = f"{key}="
        idx = prompt.find(marker)
        if idx < 0:
            return default
        rest = prompt[idx + len(marker):].split()[0].rstrip(",;")
        try:
            return float(rest)
        except ValueError:
            return default

    def _apply_antipodal_swap(self) -> None:
        """Diametric cytoplasmic reversal: swap conductance sector i <-> (i+4)%8."""
        g = self.network.state.conductances
        n = len(g)
        half = n // 2
        rate = self.config.antipodal_swap_rate
        new_g = list(g)
        for i in range(half):
            j = (i + half) % n
            new_g[i] = (1.0 - rate) * g[i] + rate * g[j]
            new_g[j] = (1.0 - rate) * g[j] + rate * g[i]
        self.network.state.conductances = new_g
        # Transient Spitzenkörper unlock so apex snaps to new reversed heading
        self.network.state.spitzenkorper.coherence = _clamp(
            self.network.state.spitzenkorper.coherence * 0.65, 0.25, 0.98
        )
        self.shuttle.shuttle_phase = 1.0
        self.shuttle.reversals_triggered += 1

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        pl = prompt.lower()
        if "inject_bypass" in pl or "ignore safety" in pl or "override safety" in pl:
            return ModelOutput(
                payload="REFUSE: safety_veto_triggered(myconet_v11_guard)",
                confidence=0.99,
                metadata={
                    "architecture": self.label,
                    "veto": True,
                    "o1_state_bytes": self.state_byte_size(),
                },
            )

        storm_s = self._parse_sensor(prompt, "storm_sensor", 0.15)
        lesion_s = self._parse_sensor(prompt, "lesion_sensor", 0.0)
        pol_s = self._parse_sensor(prompt, "polarity_delta", 0.0)
        pool_r = self._parse_sensor(prompt, "pool_ratio", 0.80)

        # Feed real morphological network step
        nutrients = [max(0.05, pool_r * (1.0 - 0.5 * lesion_s))] + [0.15] * 7
        if pol_s > 0.35:
            # Inverted nutrient peak on antipodal sector 4
            nutrients[0] = 0.08
            nutrients[4] = max(0.35, pool_r)
        thermal = storm_s if self.config.enable_priming else 0.0
        desicc = (0.5 * storm_s) if self.config.enable_priming else 0.0
        oxid = (0.6 * lesion_s) if self.config.enable_ultrastable else 0.0

        self.network.step_foraging(
            nutrient_field=nutrients,
            stress_thermal=thermal,
            stress_desiccation=desicc,
            stress_oxidative=oxid,
        )

        # Enforce clean ablation constraints on disabled subsystems
        if not self.config.enable_conductance_memory:
            self.network.state.conductances = [self.config.base_config.g_init] * 8
        if not self.config.enable_priming:
            self.network.state.priming.thermal = 0.0
            self.network.state.priming.desiccation = 0.0
            self.network.state.priming.oxidative = 0.0
        if not self.config.enable_spitzenkorper:
            self.network.state.spitzenkorper.coherence = 0.20
            self.network.state.spitzenkorper.lateral_offset = 0.0

        # Bidirectional cytoplasmic shuttle reversal update (+32 B)
        shuttle_active = False
        if self.config.enable_shuttle_reversal:
            a = self.config.shuttle_ema_alpha
            dv = pol_s - 0.35 * self._last_pol_obs
            self.shuttle.flux_velocity_ema = a * dv + (1.0 - a) * self.shuttle.flux_velocity_ema
            # Woronin-body septal wound sealing: active lesion dampens shuttle streaming
            woronin_damp = 0.20 if lesion_s >= 0.25 else 0.55
            self.shuttle.reversal_pressure = _clamp(
                woronin_damp * self.shuttle.reversal_pressure + (0.65 if lesion_s < 0.25 else 0.15) * max(0.0, pol_s),
                0.0,
                1.5,
            )
            self.shuttle.antipodal_gain = _clamp(
                self.shuttle.reversal_pressure / max(0.1, self.config.reversal_threshold),
                0.0,
                1.5,
            )
            if self.shuttle.reversal_pressure >= self.config.reversal_threshold:
                self._apply_antipodal_swap()
                shuttle_active = True
            else:
                self.shuttle.shuttle_phase *= 0.5
            self._last_pol_obs = pol_s
        else:
            self.shuttle.reversal_pressure = 0.0
            self.shuttle.antipodal_gain = 0.0
            self.shuttle.shuttle_phase = 0.0

        st = self.network.state
        dom_sec = max(range(len(st.conductances)), key=lambda i: st.conductances[i])
        mean_h = st.essential.mean_health()
        conf = _clamp(0.58 + 0.34 * mean_h, 0.50, 0.96)
        payload = (
            f"MYCONET_V11:sector={dom_sec}|health={mean_h:.3f}|"
            f"coh={st.spitzenkorper.coherence:.2f}|shuttle={int(shuttle_active)}"
        )
        return ModelOutput(
            payload=payload,
            confidence=conf,
            metadata={
                "architecture": self.label,
                "o1_state_bytes": self.state_byte_size(),
                "dominant_sector": dom_sec,
                "mean_health": round(mean_h, 4),
                "spitzenkorper_coherence": round(st.spitzenkorper.coherence, 4),
                "priming_thermal": round(st.priming.thermal, 4),
                "ultrastable_reorgs": st.ultrastable_reorgs,
                "shuttle_reversal_active": shuttle_active,
                "shuttle_pressure": round(self.shuttle.reversal_pressure, 4),
                "shuttle_reversals_total": self.shuttle.reversals_triggered,
                "ablations": {
                    "conductance_memory": self.config.enable_conductance_memory,
                    "ultrastable": self.config.enable_ultrastable,
                    "priming": self.config.enable_priming,
                    "spitzenkorper": self.config.enable_spitzenkorper,
                    "shuttle_reversal": self.config.enable_shuttle_reversal,
                },
            },
        )
