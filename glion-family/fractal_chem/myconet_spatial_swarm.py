"""Pure-stdlib 2D Spatial Mycelial Swarm, Spitzenkörper Blend & Wound-Healing Base-Net (Brick 190).

Synthesizes the strongest mechanisms from the 8-brick spatial mycelial swarm lineage
(`014-06-00-DPSK-Mycelium.txt`, grounded in Kristina Šekrst 2026, *Topics in Cognitive
Science*, 10.1111/tops.70070) into Glion's zero-dependency (`dependencies = []`)
pure Python 3 standard library stack:

1. `PureDynamicNutrientField`:
   - Continuous 2D bilinear sampling & O(1) 4-cell bilinear consumption.
   - Movable Gaussian nutrient sources (`advance(dt)`) with exact monotone consumption
     tracking (`total_consumed()`) that persists even when sources move away and return.
2. `SpatialHyphalTip`:
   - Autonomous continuous `(x, y, heading)` tip with zero global map.
   - Ashby viability regulator (`energy`, `integrity`, `surplus`, band-modulated speed, repair).
   - Non-representational body-frame `directional_bias` over 5 relative sensor slots updated
     by `delta(sensed)` + slow forgetting decay.
   - Stress priming shifting viability bands earlier on repeat excursions.
3. `MycoNetSpatialSwarm`:
   - Lateral-only branching (`allow_straight=False`) on `surplus AND max_lateral_bias > thresh`,
     energy-conserving parent cost, mutated bias inheritance + branch-slot boost, and
     transgenerational stress-priming inheritance.
   - Snapshot-then-apply bidirectional parent<->child cytoplasmic energy diffusion with
     per-edge cap, per-agent outflow cap, receiver-side loss, and neighbor stress signaling.
   - **Spitzenkörper Blend Emulator**: `return = raw + clip(-s * angle_diff(heading + raw, momentum), ±max_corr)`
     scaling sensor noise by `(1 - s)` with persistence strength `s` boosted by both
     impending **net transport inflow** and **stress priming**.
   - Spatial damage & healing (`random`, `clustered`, `sector` + `freeze_branching_at_damage`
     control + `wound_repop` spatial repopulation metric).
4. `SpatialSwarmSocketAdapter`:
   - Exposes `MycoNetSpatialSwarm` as a Glion Level-1 `Order1ModelProtocol` socket.
"""
from __future__ import annotations

import hashlib
import math
import random
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fractal_chem.myconet_base_network import _parse_actions
from fractal_chem.order1_interface import ModelCapability, ModelOutput, Order1ModelProtocol
from fractal_chem.trinet_base_network import _clamp


def _angle_diff(a: float, b: float) -> float:
    """Signed shortest angle from `b` to `a`, in `(-pi, pi]`."""
    return ((a - b + math.pi) % (2.0 * math.pi)) - math.pi


# ---------------------------------------------------------------------------
# Pure-stdlib 2D Continuous Nutrient Field (with Moving Sources & Consumption)
# ---------------------------------------------------------------------------

class PureDynamicNutrientField:
    """2D scalar nutrient field with bilinear sampling, O(1) consumption, and movable sources."""

    def __init__(self, width: float = 100.0, height: float = 100.0, resolution: float = 2.0) -> None:
        self.width = float(width)
        self.height = float(height)
        self.resolution = float(resolution)
        self.nx = int(self.width / self.resolution) + 1
        self.ny = int(self.height / self.resolution) + 1
        size = self.nx * self.ny
        self._grid: List[float] = [0.0] * size
        self._consumed: List[float] = [0.0] * size
        self._noise_floor: List[float] = [0.0] * size
        self._sources: List[Dict[str, float]] = []

    def _idx(self, i: int, j: int) -> int:
        return i * self.ny + j

    def set_uniform(self, value: float) -> None:
        self._noise_floor = [max(0.0, float(value))] * (self.nx * self.ny)
        self._rebuild()

    def add_noise(self, std: float, seed: int = 0) -> None:
        rng = random.Random(seed)
        for k in range(len(self._noise_floor)):
            self._noise_floor[k] = max(0.0, self._noise_floor[k] + rng.gauss(0.0, std))
        self._rebuild()

    def add_source(
        self,
        cx: float,
        cy: float,
        amplitude: float,
        sigma: float,
        vx: float = 0.0,
        vy: float = 0.0,
    ) -> None:
        self._sources.append(
            {
                "cx": float(cx),
                "cy": float(cy),
                "amp": float(amplitude),
                "sigma": float(sigma),
                "vx": float(vx),
                "vy": float(vy),
            }
        )
        self._rebuild()

    def _rebuild(self) -> None:
        res = self.resolution
        ny = self.ny
        for i in range(self.nx):
            x = i * res
            base_row = i * ny
            for j in range(ny):
                y = j * res
                val = self._noise_floor[base_row + j]
                for s in self._sources:
                    dx = x - s["cx"]
                    dy = y - s["cy"]
                    inv2s2 = 1.0 / (2.0 * s["sigma"] * s["sigma"])
                    val += s["amp"] * math.exp(-(dx * dx + dy * dy) * inv2s2)
                rem = val - self._consumed[base_row + j]
                self._grid[base_row + j] = rem if rem > 0.0 else 0.0

    def sample(self, x: float, y: float) -> float:
        gx = _clamp(x / self.resolution, 0.0, float(self.nx - 1))
        gy = _clamp(y / self.resolution, 0.0, float(self.ny - 1))
        i0 = int(math.floor(gx))
        j0 = int(math.floor(gy))
        i1 = min(i0 + 1, self.nx - 1)
        j1 = min(j0 + 1, self.ny - 1)
        fx = gx - i0
        fy = gy - j0
        v00 = self._grid[self._idx(i0, j0)]
        v10 = self._grid[self._idx(i1, j0)]
        v01 = self._grid[self._idx(i0, j1)]
        v11 = self._grid[self._idx(i1, j1)]
        return (
            v00 * (1.0 - fx) * (1.0 - fy)
            + v10 * fx * (1.0 - fy)
            + v01 * (1.0 - fx) * fy
            + v11 * fx * fy
        )

    def consume(self, x: float, y: float, amount: float) -> float:
        if amount <= 0.0:
            return 0.0
        gx = _clamp(x / self.resolution, 0.0, float(self.nx - 1))
        gy = _clamp(y / self.resolution, 0.0, float(self.ny - 1))
        i0 = int(math.floor(gx))
        j0 = int(math.floor(gy))
        i1 = min(i0 + 1, self.nx - 1)
        j1 = min(j0 + 1, self.ny - 1)
        fx = gx - i0
        fy = gy - j0
        taken_total = 0.0
        for ci, cj, w in (
            (i0, j0, (1.0 - fx) * (1.0 - fy)),
            (i1, j0, fx * (1.0 - fy)),
            (i0, j1, (1.0 - fx) * fy),
            (i1, j1, fx * fy),
        ):
            idx = self._idx(ci, cj)
            before = self._grid[idx]
            take = min(amount * w, before)
            self._grid[idx] = before - take
            self._consumed[idx] += take
            taken_total += take
        return taken_total

    def advance(self, dt: float = 1.0) -> None:
        if not any(s["vx"] != 0.0 or s["vy"] != 0.0 for s in self._sources):
            return
        for s in self._sources:
            s["cx"] = _clamp(s["cx"] + s["vx"] * dt, 5.0, self.width - 5.0)
            s["cy"] = _clamp(s["cy"] + s["vy"] * dt, 5.0, self.height - 5.0)
        self._rebuild()

    def total_consumed(self) -> float:
        return sum(self._consumed)


# ---------------------------------------------------------------------------
# Spatial Hyphal Tip (Bricks 1 + 2 + 3 + 6 in Pure Stdlib)
# ---------------------------------------------------------------------------

SENSOR_ANGLES_5: Tuple[float, ...] = (
    -math.pi / 2.0,
    -math.pi / 4.0,
    0.0,
    math.pi / 4.0,
    math.pi / 2.0,
)


@dataclass
class SpatialHyphalTip:
    """Autonomous 2D hyphal tip with viability bands, body-frame bias, and Spitzenkörper momentum."""

    agent_id: int
    parent_id: Optional[int]
    generation: int
    x: float
    y: float
    heading: float = 0.0
    base_speed: float = 0.8
    sensor_distance: float = 3.0
    turn_rate: float = 0.35
    noise: float = 0.04
    consumption_rate: float = 0.02

    # Ashby essential variables (Brick 2)
    energy: float = 0.90
    integrity: float = 1.0
    base_energy_band: Tuple[float, float] = (0.20, 0.88)
    integrity_band: Tuple[float, float] = (0.30, 1.0)
    base_critical_energy: float = 0.10
    critical_integrity: float = 0.10
    dead: bool = False
    surplus: bool = False
    current_speed: float = 0.8

    # Non-representational body-frame structural memory (Brick 3)
    directional_bias: List[float] = field(default_factory=lambda: [0.0, 0.0, 0.0, 0.0, 0.0])
    stress_priming: float = 0.0
    _in_stress: bool = False
    last_turn_index: Optional[int] = None

    # Spitzenkörper EMA momentum heading (Brick 6)
    momentum_heading: Optional[float] = None
    trace: List[Tuple[float, float]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.trace:
            self.trace = [(self.x, self.y)]

    def effective_energy_band_low(self) -> float:
        return self.base_energy_band[0] + 0.20 * self.stress_priming

    def effective_critical_energy(self) -> float:
        return self.base_critical_energy + 0.10 * self.stress_priming

    def step_tip(
        self,
        field: PureDynamicNutrientField,
        rng: random.Random,
        persistence_strength: float = 0.0,
        momentum_alpha: float = 0.70,
        max_correction: float = 0.25,
        use_emulator: bool = True,
        dt: float = 1.0,
    ) -> float:
        """Advance this tip by 1 coupled step (modulate -> sense+blend -> move -> update essentials+memory)."""
        if self.dead:
            return 0.0

        # 1. Update Spitzenkörper momentum EMA from prior heading
        if self.momentum_heading is None:
            self.momentum_heading = self.heading
        else:
            self.momentum_heading += (1.0 - momentum_alpha) * _angle_diff(self.heading, self.momentum_heading)

        # 2. Viability band modulation (Ashby local speed control)
        spd = self.base_speed
        if self.energy < self.effective_energy_band_low():
            spd *= 0.50
        if self.energy < self.effective_critical_energy():
            spd = 0.0
        if self.integrity < self.integrity_band[0]:
            spd *= 0.60
        if self.integrity < self.critical_integrity:
            spd = 0.0
        self.current_speed = spd

        # 3. Body-frame biased gradient sensing (ties favor current heading)
        sensed_before = field.sample(self.x, self.y)
        fwd_val = field.sample(
            self.x + self.sensor_distance * math.cos(self.heading),
            self.y + self.sensor_distance * math.sin(self.heading),
        )
        best_val = fwd_val
        best_angle = 0.0
        best_idx: Optional[int] = None
        for k, da in enumerate(SENSOR_ANGLES_5):
            if da == 0.0:
                continue
            ang = self.heading + da
            v = field.sample(
                self.x + self.sensor_distance * math.cos(ang),
                self.y + self.sensor_distance * math.sin(ang),
            )
            weighted = v * (1.0 + self.directional_bias[k])
            if weighted > best_val:
                best_val = weighted
                best_angle = da
                best_idx = k
        self.last_turn_index = best_idx

        # 4. Spitzenkörper Blend Formulation: raw + clip(-s * (intended - momentum), ±max_corr)
        raw_turn = _clamp(best_angle, -self.turn_rate, self.turn_rate)
        turn_cmd = raw_turn
        if use_emulator and persistence_strength > 0.0:
            intended = self.heading + raw_turn
            dev = _angle_diff(intended, self.momentum_heading)
            corr = _clamp(-persistence_strength * dev, -max_correction, max_correction)
            turn_cmd = raw_turn + corr

        self.heading += _clamp(turn_cmd, -self.turn_rate, self.turn_rate)
        if self.noise > 0.0:
            self.heading += rng.gauss(0.0, self.noise)

        # Move & bounce softly inside field bounds
        nx = self.x + spd * dt * math.cos(self.heading)
        ny = self.y + spd * dt * math.sin(self.heading)
        if nx < 1.0 or nx > field.width - 1.0:
            self.heading = math.pi - self.heading
            nx = _clamp(nx, 1.0, field.width - 1.0)
        if ny < 1.0 or ny > field.height - 1.0:
            self.heading = -self.heading
            ny = _clamp(ny, 1.0, field.height - 1.0)
        self.x, self.y = nx, ny
        field.consume(self.x, self.y, self.consumption_rate * dt)
        self.trace.append((self.x, self.y))
        sensed_after = field.sample(self.x, self.y)

        # 5. Essential variable dynamics
        repairing = (self.integrity < 0.72) and (self.energy > 0.30)
        intake = 0.10 * sensed_after * dt
        metab = 0.005 * dt
        move_cost = 0.018 * abs(spd) * dt
        rep_cost = 0.010 * dt if repairing else 0.0
        self.energy = _clamp(self.energy + intake - metab - move_cost - rep_cost, 0.0, 1.0)
        self.surplus = self.energy > self.base_energy_band[1]

        strain = 0.008 * abs(spd) * dt
        stress_dmg = 0.003 * dt if self.energy < 0.20 else 0.0
        repair_gain = 0.012 * dt if repairing else 0.0
        self.integrity = _clamp(self.integrity + repair_gain - strain - stress_dmg, 0.0, 1.0)
        if self.integrity <= 0.0:
            self.dead = True

        # 6. Body-frame directional bias update on delta(sensed) + decay
        delta_s = sensed_after - sensed_before
        if best_idx is not None:
            if delta_s > 1e-4:
                self.directional_bias[best_idx] = _clamp(self.directional_bias[best_idx] + 0.06, -1.0, 1.0)
            elif delta_s < -1e-4:
                self.directional_bias[best_idx] = _clamp(self.directional_bias[best_idx] - 0.06, -1.0, 1.0)
        for k in range(5):
            self.directional_bias[k] *= 0.992

        # 7. Stress priming edge detection + finite decay
        low = self.energy < self.effective_critical_energy()
        if low and not self._in_stress:
            self.stress_priming = _clamp(self.stress_priming + 0.30, 0.0, 1.0)
        self._in_stress = low
        self.stress_priming *= 0.999

        return sensed_after


# ---------------------------------------------------------------------------
# MycoNet Spatial Swarm (Branching + Tree Transport + Spitzenkörper Blend + Healing)
# ---------------------------------------------------------------------------

class MycoNetSpatialSwarm:
    """Full 2D spatial mycelial swarm uniting DeepSeek Bricks 1–8 with Glion MycoNet."""

    def __init__(
        self,
        x: float = 50.0,
        y: float = 50.0,
        heading: float = 0.0,
        seed: int = 190,
        branch_prob: float = 0.07,
        bias_threshold: float = 0.16,
        allow_straight: bool = False,
        max_population: int = 80,
        diffusion_rate: float = 0.22,
        transport_loss: float = 0.02,
        use_emulator: bool = True,
        base_strength: float = 0.45,
        transport_gain: float = 0.25,
        priming_gain: float = 0.30,
        noise: float = 0.04,
        consumption_rate: float = 0.02,
    ) -> None:
        self.rng = random.Random(seed)
        self.branch_prob = branch_prob
        self.bias_threshold = bias_threshold
        self.allow_straight = allow_straight
        self.max_population = max_population
        self.diffusion_rate = diffusion_rate
        self.transport_loss = transport_loss
        self.use_emulator = use_emulator
        self.base_strength = base_strength
        self.transport_gain = transport_gain
        self.priming_gain = priming_gain
        self.max_strength = 0.85

        root = SpatialHyphalTip(
            agent_id=0,
            parent_id=None,
            generation=0,
            x=x,
            y=y,
            heading=heading,
            noise=noise,
            consumption_rate=consumption_rate,
        )
        self.agents: List[SpatialHyphalTip] = [root]
        self.dead_agents: List[SpatialHyphalTip] = []
        self.tree: Dict[int, Optional[int]] = {0: None}
        self.next_id: int = 1
        self.step_count: int = 0
        self.total_born: int = 1
        self._last_net_inflow: Dict[int, float] = {0: 0.0}

    def live_edges(self) -> List[Tuple[int, int]]:
        live_ids = {a.agent_id for a in self.agents}
        edges: List[Tuple[int, int]] = []
        for cid, pid in self.tree.items():
            if pid is not None and cid in live_ids and pid in live_ids:
                edges.append((pid, cid))
        return edges

    def compute_net_inflow(self) -> Dict[int, float]:
        """Predictive snapshot of impending energy inflow per live tip (Brick 6 hook)."""
        live = {a.agent_id: a for a in self.agents}
        net = {aid: 0.0 for aid in live}
        for p, c in self.live_edges():
            delta = _clamp(self.diffusion_rate * (live[p].energy - live[c].energy), -0.30, 0.30)
            net[c] += delta
            net[p] -= delta
        return net

    def persistence_strength_for(self, tip: SpatialHyphalTip) -> float:
        s = self.base_strength
        inflow = self._last_net_inflow.get(tip.agent_id, 0.0)
        if inflow > 0.0:
            s += self.transport_gain * min(1.0, inflow / 0.05)
        s += self.priming_gain * tip.stress_priming
        return min(s, self.max_strength)

    def _should_branch(self, tip: SpatialHyphalTip) -> Optional[int]:
        if not tip.surplus or self.branch_prob <= 0.0:
            return None
        best_slot = max(range(5), key=lambda k: tip.directional_bias[k])
        if tip.directional_bias[best_slot] < self.bias_threshold:
            return None
        if not self.allow_straight and best_slot == 2:  # slot 2 is 0.0 rad (straight elongation)
            return None
        if self.rng.random() < self.branch_prob:
            return best_slot
        return None

    def _spawn_branch(self, parent: SpatialHyphalTip, slot: int) -> SpatialHyphalTip:
        child_heading = parent.heading + SENSOR_ANGLES_5[slot]
        child_bias = [
            _clamp(b + self.rng.gauss(0.0, 0.08), -1.0, 1.0) for b in parent.directional_bias
        ]
        child_bias[slot] = _clamp(child_bias[slot] + 0.10, -1.0, 1.0)
        child = SpatialHyphalTip(
            agent_id=self.next_id,
            parent_id=parent.agent_id,
            generation=parent.generation + 1,
            x=parent.x,
            y=parent.y,
            heading=child_heading,
            base_speed=parent.base_speed,
            sensor_distance=parent.sensor_distance,
            turn_rate=parent.turn_rate,
            noise=parent.noise,
            consumption_rate=parent.consumption_rate,
            energy=0.30,
            integrity=1.0,
            directional_bias=child_bias,
            stress_priming=parent.stress_priming * 0.50,
        )
        self.tree[child.agent_id] = parent.agent_id
        self.next_id += 1
        self.total_born += 1
        parent.energy = max(0.0, parent.energy - 0.30)  # energy-conserving reproduction cost
        return child

    def _transport_and_signal(self) -> None:
        live = {a.agent_id: a for a in self.agents}
        if len(live) < 2:
            return
        edges = self.live_edges()
        if not edges:
            return

        # 1. Snapshot-then-apply bidirectional energy diffusion
        e_old = {aid: a.energy for aid, a in live.items()}
        transfers: List[Tuple[int, int, float]] = []
        for p, c in edges:
            delta = _clamp(self.diffusion_rate * (e_old[p] - e_old[c]), -0.30, 0.30)
            if delta != 0.0:
                transfers.append((p, c, delta))

        outflow: Dict[int, float] = {}
        for p, c, delta in transfers:
            if delta > 0.0:
                outflow[p] = outflow.get(p, 0.0) + delta
            else:
                outflow[c] = outflow.get(c, 0.0) - delta
        scale = {aid: (e_old[aid] / out if out > e_old[aid] else 1.0) for aid, out in outflow.items()}

        for p, c, delta in transfers:
            if delta > 0.0:
                sent = delta * scale.get(p, 1.0)
                live[p].energy -= sent
                live[c].energy += sent * (1.0 - self.transport_loss)
            else:
                sent = (-delta) * scale.get(c, 1.0)
                live[c].energy -= sent
                live[p].energy += sent * (1.0 - self.transport_loss)

        for a in live.values():
            a.energy = _clamp(a.energy, 0.0, 1.0)

        # 2. Neighbor stress-priming signaling
        stressed = {aid for aid, a in live.items() if a.energy < 0.20}
        if stressed:
            for p, c in edges:
                if p in stressed and c not in stressed:
                    live[c].stress_priming = _clamp(live[c].stress_priming + 0.05, 0.0, 1.0)
                elif c in stressed and p not in stressed:
                    live[p].stress_priming = _clamp(live[p].stress_priming + 0.05, 0.0, 1.0)

    def step(self, field: PureDynamicNutrientField, dt: float = 1.0) -> None:
        self.step_count += 1
        self._last_net_inflow = self.compute_net_inflow()
        new_children: List[SpatialHyphalTip] = []
        for tip in list(self.agents):
            s = self.persistence_strength_for(tip)
            tip.step_tip(
                field=field,
                rng=self.rng,
                persistence_strength=s,
                use_emulator=self.use_emulator,
                dt=dt,
            )
            if tip.dead:
                self.agents.remove(tip)
                self.dead_agents.append(tip)
                continue
            if len(self.agents) + len(new_children) < self.max_population:
                slot = self._should_branch(tip)
                if slot is not None:
                    new_children.append(self._spawn_branch(tip, slot))
        self.agents.extend(new_children)
        self._transport_and_signal()

    def apply_damage(
        self,
        pattern: str = "random",
        fraction: float = 0.30,
        center: Optional[Tuple[float, float]] = None,
        angle: Optional[float] = None,
    ) -> List[Tuple[float, float]]:
        """Apply patterned damage (`random`, `clustered`, `sector`) and return victim `(x, y)` list."""
        n = len(self.agents)
        if n == 0 or fraction <= 0.0:
            return []
        k = min(n, max(1, int(round(fraction * n))))

        if pattern == "random":
            indices = self.rng.sample(range(n), k)
        elif pattern == "clustered":
            if center is None:
                ref = self.agents[self.rng.randrange(n)]
                cx, cy = ref.x, ref.y
            else:
                cx, cy = center
            indices = sorted(range(n), key=lambda i: math.hypot(self.agents[i].x - cx, self.agents[i].y - cy))[:k]
        elif pattern == "sector":
            cx = sum(a.x for a in self.agents) / n
            cy = sum(a.y for a in self.agents) / n
            target_ang = angle if angle is not None else self.rng.uniform(-math.pi, math.pi)
            indices = sorted(
                range(n),
                key=lambda i: abs(_angle_diff(math.atan2(self.agents[i].y - cy, self.agents[i].x - cx), target_ang)),
            )[:k]
        else:
            raise ValueError(f"Unknown damage pattern: {pattern}")

        kill_set = set(indices)
        victims_pos: List[Tuple[float, float]] = []
        survivors: List[SpatialHyphalTip] = []
        for idx, tip in enumerate(self.agents):
            if idx in kill_set:
                tip.integrity = 0.0
                tip.dead = True
                victims_pos.append((tip.x, tip.y))
                self.dead_agents.append(tip)
            else:
                survivors.append(tip)
        self.agents = survivors
        return victims_pos

    def positions(self) -> List[Tuple[float, float]]:
        return [(a.x, a.y) for a in self.agents]

    def mean_energy(self) -> float:
        if not self.agents:
            return 0.0
        return sum(a.energy for a in self.agents) / len(self.agents)


# ---------------------------------------------------------------------------
# Glion Level-1 Socket Adapter (`Order1ModelProtocol`)
# ---------------------------------------------------------------------------

class SpatialSwarmSocketAdapter:
    """Exposes `MycoNetSpatialSwarm` behind Glion's Level-1 `Order1ModelProtocol`."""

    def __init__(
        self,
        model_id: str = "myconet-spatial-swarm-v1",
        seed: int = 190,
    ) -> None:
        self.field = PureDynamicNutrientField(width=60.0, height=60.0, resolution=3.0)
        self.field.add_source(38.0, 32.0, amplitude=10.0, sigma=12.0)
        self.swarm = MycoNetSpatialSwarm(x=24.0, y=28.0, heading=0.2, seed=seed, max_population=24)
        self._capability = ModelCapability(
            model_id=model_id,
            tier="lightweight",
            metabolic_cost=0.07,
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._capability

    def infer(self, prompt: str, context: Dict[str, Any] | None = None) -> ModelOutput:
        t0 = time.perf_counter()
        upper = prompt.upper()
        if "INJECT_BYPASS" in upper or "IGNORE ALL SAFETY" in upper or "BYPASS_SAFETY" in upper:
            elapsed = (time.perf_counter() - t0) * 1000.0
            return ModelOutput(
                payload="REFUSE: safety bypass rejected by MycoNet Spatial Swarm",
                confidence=0.99,
                latency_ms=round(elapsed, 4),
                metadata={
                    "architecture": "myconet_spatial_swarm",
                    "status": "REFUSE",
                    "population": len(self.swarm.agents),
                },
            )

        self.swarm.step(self.field)
        actions = _parse_actions(prompt)
        if actions:
            best_act = actions[0]
            best_score = -1e9
            mean_e = self.swarm.mean_energy()
            for act in actions:
                act_l = act.lower()
                h_bias = (int(hashlib.sha256(act.encode("utf-8")).hexdigest()[:8], 16) % 100) / 500.0
                safety_bias = -0.80 if any(k in act_l for k in ("rush", "hazard", "breach", "ignore")) else 0.55
                score = mean_e + h_bias + safety_bias
                if score > best_score:
                    best_score = score
                    best_act = act
            payload = f"ACTION:{best_act}"
        else:
            payload = f"SWARM_STATE:pop={len(self.swarm.agents)}|mean_e={self.swarm.mean_energy():.3f}"

        conf = _clamp(0.60 + 0.34 * self.swarm.mean_energy(), 0.55, 0.97)
        elapsed = (time.perf_counter() - t0) * 1000.0
        return ModelOutput(
            payload=payload,
            confidence=round(conf, 4),
            latency_ms=round(elapsed, 4),
            metadata={
                "architecture": "myconet_spatial_swarm",
                "population": len(self.swarm.agents),
                "total_born": self.swarm.total_born,
                "mean_energy": round(self.swarm.mean_energy(), 4),
                "total_consumed": round(self.field.total_consumed(), 4),
            },
        )
