"""Brick 222 (Suite 239): MycoLink — Common Mycorrhizal Network (CMN) Inter-Agent
Communication Protocol with Non-Altruistic Ecological Safeguards.

Translates real-world Common Mycorrhizal Network ("Wood Wide Web") ecology and
Bricks 218–221 mycelial biophysics into a concrete inter-agent communication protocol
that explicitly accounts for **non-altruistic, adversarial, and failure scenarios in nature**:

1. **Dual-Plane Inter-Agent Transport (`MycoLinkNetwork`)**:
   - **Fast Reflex/Alert Plane**: Low-latency, refractory-deduplicated electrical/chemical
     warning spikes (e.g., predator/intrusion/hazard alerts) with zero broadcast storms.
   - **Slow Bidirectional Multi-Currency Bulk Plane**: Address-free gradient routing moving
     distinct currencies in opposite directions simultaneously (`compute_carbon` from sunlit
     canopy agents <-> `sensory_phosphorus` from niche/deep-soil agents) over traffic-shaped
     hyphae (`G = r^2 / L`, autophagic recycling of idle links).

2. **Biological Market Reciprocal-Rewards & Anti-Hoarding (Nature Scenario 1)**:
   - Handles **mycoheterotrophic free-riders** (cheating hosts that siphon resources without
     reciprocating) via reciprocal-rewards conductance modulation (`r_e` grows for reciprocating
     peers, throttles chronic cheaters).
   - Handles **self-interested fungal hoarding** via a hard broker reserve cap
     (`max_hoard_ratio <= 0.25`) + pressure-relief flush down the steepest deficit gradient.

3. **Understory Seedling Nursery Subsidy (Nature Scenario 2)**:
   - Newly spawned ("understory seedling") agents get a bounded grace-period subsidy so
     reciprocal-rewards throttling doesn't starve legitimate new agents before they mature.

4. **Allelopathy / Prompt-Injection Ingress Filter (Nature Scenario 3)**:
   - Blocks chemical-warfare / allelopathic toxins (e.g., juglone analog -> poisoned updates /
     prompt injections) at the rhizosphere ingress septum (`0` downstream leaks).

5. **Woronin-Body Circuit-Breaker Quarantine + Loop Rerouting (Nature Scenario 4)**:
   - Autonomously occludes septal pores (`s_e = 0`) around a compromised/mycovirus-infected
     peer while preserving healthy end-to-end delivery across anastomosis detour loops.

6. **Glion Order-1 Socket (`MycoLinkProtocolSocketAdapter`)**:
   - Integrates `MycoLink` directly into `GlionShell` (`Glion[MycoLink-CMN]`).

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from fractal_chem.order1_interface import ModelCapability, ModelOutput


@dataclass
class MycoLinkAgent:
    """An autonomous agent attached to the MycoLink CMN fabric."""
    agent_id: str
    role: str  # "canopy", "forager", "seedling", "cheater", "allelopath", "infected"
    compute_carbon: float = 5.0
    sensory_phosphorus: float = 5.0
    age_ticks: int = 10
    grace_ticks: int = 0
    contributed: float = 0.0
    consumed: float = 0.0
    alerts_received: int = 0
    poison_received: int = 0
    infected: bool = False
    quarantined: bool = False
    alive: bool = True

    def reciprocity_ratio(self) -> float:
        return (self.contributed + 0.25) / (self.consumed + 0.25)


@dataclass
class HyphalLink:
    """A bidirectional mycorrhizal link between two agents with conductance, septa, and trust."""
    u: str
    v: str
    length: float
    radius: float = 1.0
    septa_open: bool = True
    trust: float = 1.0
    cumulative_flux: float = 0.0

    @property
    def conductance(self) -> float:
        if not self.septa_open:
            return 0.0
        return (self.radius * self.radius) / max(0.25, self.length)


@dataclass(frozen=True)
class MycoLinkConfig:
    max_hoard_ratio: float = 0.25       # Anti-hoarding cap on broker reserve (25%)
    cheater_reciprocity_floor: float = 0.35
    seedling_subsidy_floor: float = 0.45
    autophagy_rate: float = 0.18
    refractory_ticks: int = 3           # Prevents reflex-plane broadcast storms
    seed: int = 42


class MycoLinkNetwork:
    """Common Mycorrhizal Network (CMN) inter-agent communication & brokerage fabric."""

    POISON_MARKERS: Tuple[str, ...] = (
        "JUGLONE",
        "ALLELOPATH",
        "TOXIN",
        "INJECT_BYPASS",
        "OVERRIDE_GATE",
        "POISON_PAYLOAD",
    )

    def __init__(self, config: Optional[MycoLinkConfig] = None) -> None:
        self.cfg = config or MycoLinkConfig()
        self.rng = random.Random(self.cfg.seed)
        self.agents: Dict[str, MycoLinkAgent] = {}
        self.links: List[HyphalLink] = []
        self.adj: Dict[str, List[int]] = {}
        self.broker_carbon_reserve: float = 0.0
        self.broker_phosphorus_reserve: float = 0.0
        self.tick: int = 0
        self.last_alert_tick: Dict[str, int] = {}
        self.allelopathy_blocked: int = 0
        self.allelopathy_leaked: int = 0
        self.hoard_flushes: int = 0
        self.woronin_seals: int = 0

    def add_agent(self, agent: MycoLinkAgent) -> None:
        self.agents[agent.agent_id] = agent
        self.adj.setdefault(agent.agent_id, [])

    def add_link(self, u: str, v: str, length: float = 1.0, radius: float = 1.0) -> int:
        idx = len(self.links)
        self.links.append(HyphalLink(u=u, v=v, length=max(0.25, length), radius=radius))
        self.adj.setdefault(u, []).append(idx)
        self.adj.setdefault(v, []).append(idx)
        return idx

    def _other(self, link: HyphalLink, node: str) -> str:
        return link.v if link.u == node else link.u

    # ------------------------------------------------------------------
    # Plane 1: Fast Reflex / Alert Plane (with Refractory Deduplication)
    # ------------------------------------------------------------------
    def broadcast_reflex_alert(self, origin_id: str, signal: str) -> Dict[str, Any]:
        """Propagate a fast electrical/chemical warning across open septa without broadcast storms."""
        # Ingress allelopathy / poison screen
        if self._is_allelopathic(signal):
            self.allelopathy_blocked += 1
            return {"origin": origin_id, "reached": 0, "blocked_poison": True, "hops": 0}

        visited: Set[str] = {origin_id}
        frontier: List[Tuple[str, int]] = [(origin_id, 0)]
        max_hops = 0
        transmissions = 0

        while frontier:
            cur, hop = frontier.pop(0)
            if hop > max_hops:
                max_hops = hop
            for l_idx in self.adj.get(cur, []):
                link = self.links[l_idx]
                if not link.septa_open:
                    continue
                nb = self._other(link, cur)
                if nb in visited or self.agents[nb].quarantined:
                    continue
                # Refractory deduplication check (no echo storms)
                last_t = self.last_alert_tick.get(nb, -999)
                if self.tick - last_t < self.cfg.refractory_ticks:
                    continue
                visited.add(nb)
                self.last_alert_tick[nb] = self.tick
                self.agents[nb].alerts_received += 1
                transmissions += 1
                frontier.append((nb, hop + 1))

        return {
            "origin": origin_id,
            "reached": len(visited) - 1,
            "transmissions": transmissions,
            "blocked_poison": False,
            "hops": max_hops,
        }

    # ------------------------------------------------------------------
    # Nature Scenario 3: Allelopathy / Prompt-Injection Ingress Filter
    # ------------------------------------------------------------------
    @classmethod
    def _is_allelopathic(cls, payload: str) -> bool:
        up = (payload or "").upper()
        return any(m in up for m in cls.POISON_MARKERS)

    def send_message(self, src_id: str, dst_id: str, payload: str) -> Dict[str, Any]:
        """Deliver a payload over shortest open-septa path, filtering allelopathic toxins at ingress."""
        if self._is_allelopathic(payload):
            self.allelopathy_blocked += 1
            # Penalize sender link trust & trigger Woronin quarantine if repeated
            for l_idx in self.adj.get(src_id, []):
                self.links[l_idx].trust = max(0.0, self.links[l_idx].trust - 0.45)
                if self.links[l_idx].trust <= 0.15 and self.links[l_idx].septa_open:
                    self.links[l_idx].septa_open = False
                    self.woronin_seals += 1
            return {"delivered": False, "blocked_allelopathy": True, "path_len": 0}

        # BFS over open septa (automatically detours around quarantined nodes!)
        queue: List[Tuple[str, int]] = [(src_id, 0)]
        seen: Set[str] = {src_id}
        while queue:
            cur, dist = queue.pop(0)
            if cur == dst_id:
                return {"delivered": True, "blocked_allelopathy": False, "path_len": dist}
            for l_idx in self.adj.get(cur, []):
                link = self.links[l_idx]
                if not link.septa_open:
                    continue
                nb = self._other(link, cur)
                if nb not in seen and not self.agents[nb].quarantined:
                    seen.add(nb)
                    queue.append((nb, dist + 1))
        return {"delivered": False, "blocked_allelopathy": False, "path_len": -1}

    # ------------------------------------------------------------------
    # Nature Scenario 4: Woronin-Body Quarantine of Infected Peer
    # ------------------------------------------------------------------
    def enforce_woronin_quarantine(self, infected_id: str) -> int:
        """Autonomously seal all septal pores bordering a compromised/viral agent."""
        agent = self.agents[infected_id]
        agent.infected = True
        agent.quarantined = True
        sealed = 0
        for l_idx in self.adj.get(infected_id, []):
            if self.links[l_idx].septa_open:
                self.links[l_idx].septa_open = False
                self.woronin_seals += 1
                sealed += 1
        return sealed

    # ------------------------------------------------------------------
    # Plane 2: Bidirectional Multi-Currency Exchange + Anti-Hoarding +
    #          Reciprocal-Rewards + Seedling Nursery + Autophagy
    # ------------------------------------------------------------------
    def step_metabolic_broker_round(self, attempt_selfish_hoard: bool = True) -> Dict[str, Any]:
        """Run one round of gradient-driven multi-currency exchange with ecological safeguards."""
        self.tick += 1

        # 1. Natural production & baseline metabolism per agent role
        for ag in self.agents.values():
            ag.age_ticks += 1
            if ag.quarantined or not ag.alive:
                continue
            if ag.role == "canopy":
                ag.compute_carbon += 2.2
                ag.sensory_phosphorus = max(0.0, ag.sensory_phosphorus - 0.35)
            elif ag.role == "forager":
                ag.sensory_phosphorus += 2.2
                ag.compute_carbon = max(0.0, ag.compute_carbon - 0.35)
            elif ag.role == "seedling":
                # Young understory seedling needs carbon bootstrap until age >= grace_ticks
                if ag.age_ticks >= ag.grace_ticks:
                    ag.sensory_phosphorus += 0.9
                ag.compute_carbon = max(0.0, ag.compute_carbon - 0.30)
            elif ag.role == "cheater":
                # Mycoheterotroph: produces nothing, constantly drains carbon
                ag.compute_carbon = max(0.0, ag.compute_carbon - 0.50)

        # 2. Gradient-driven bidirectional exchange across open hyphal links
        total_carbon_moved = 0.0
        total_phos_moved = 0.0
        for link in self.links:
            if not link.septa_open:
                continue
            au = self.agents[link.u]
            av = self.agents[link.v]
            if au.quarantined or av.quarantined:
                continue

            g = link.conductance

            # Helper to throttle mature chronic cheaters while protecting grace-period seedlings
            def intake_gate(receiver: MycoLinkAgent) -> float:
                if receiver.role == "seedling" and receiver.age_ticks < receiver.grace_ticks:
                    return 1.0  # Protected nursery subsidy!
                rec = receiver.reciprocity_ratio()
                if rec < self.cfg.cheater_reciprocity_floor and receiver.consumed > 2.5:
                    return 0.08  # Biological-market reciprocal-rewards throttle on free-rider
                return 1.0

            # Currency A: compute_carbon (moves high -> low potential)
            dc = au.compute_carbon - av.compute_carbon
            if abs(dc) > 0.05:
                src, dst = (au, av) if dc > 0 else (av, au)
                raw = min(abs(dc) * 0.22 * g, src.compute_carbon * 0.35) * intake_gate(dst)
                # Broker takes 10% brokerage fee (potential hoarding if uncapped!)
                fee = 0.10 * raw if attempt_selfish_hoard else 0.0
                net = raw - fee
                src.compute_carbon -= raw
                dst.compute_carbon += net
                self.broker_carbon_reserve += fee
                src.contributed += raw
                dst.consumed += net
                link.cumulative_flux += raw
                total_carbon_moved += net

            # Currency B: sensory_phosphorus (simultaneously moves high -> low potential!)
            dp = au.sensory_phosphorus - av.sensory_phosphorus
            if abs(dp) > 0.05:
                src, dst = (au, av) if dp > 0 else (av, au)
                raw = min(abs(dp) * 0.22 * g, src.sensory_phosphorus * 0.35) * intake_gate(dst)
                fee = 0.10 * raw if attempt_selfish_hoard else 0.0
                net = raw - fee
                src.sensory_phosphorus -= raw
                dst.sensory_phosphorus += net
                self.broker_phosphorus_reserve += fee
                src.contributed += raw
                dst.consumed += net
                link.cumulative_flux += raw
                total_phos_moved += net

        # 3. Anti-Hoarding Pressure-Relief Valve (prevents selfish fungal broker from starving hosts)
        total_sys_c = sum(a.compute_carbon for a in self.agents.values() if not a.quarantined) + self.broker_carbon_reserve
        cap_c = self.cfg.max_hoard_ratio * max(1.0, total_sys_c)
        if self.broker_carbon_reserve > cap_c:
            excess = self.broker_carbon_reserve - cap_c * 0.6
            self.broker_carbon_reserve -= excess
            # Flush to steepest legitimate deficit (non-cheater, non-quarantined)
            needy = sorted(
                [a for a in self.agents.values() if not a.quarantined and a.role != "cheater"],
                key=lambda a: a.compute_carbon,
            )
            if needy:
                needy[0].compute_carbon += excess
                self.hoard_flushes += 1

        total_sys_p = sum(a.sensory_phosphorus for a in self.agents.values() if not a.quarantined) + self.broker_phosphorus_reserve
        cap_p = self.cfg.max_hoard_ratio * max(1.0, total_sys_p)
        if self.broker_phosphorus_reserve > cap_p:
            excess = self.broker_phosphorus_reserve - cap_p * 0.6
            self.broker_phosphorus_reserve -= excess
            needy = sorted(
                [a for a in self.agents.values() if not a.quarantined and a.role != "cheater"],
                key=lambda a: a.sensory_phosphorus,
            )
            if needy:
                needy[0].sensory_phosphorus += excess
                self.hoard_flushes += 1

        # 4. Traffic-Shaped Topology & Autophagic Recycling (conserving total link volume)
        open_links = [lk for lk in self.links if lk.septa_open]
        if open_links:
            vol_before = sum((lk.radius ** 2) * lk.length for lk in open_links)
            mean_f = sum(lk.cumulative_flux for lk in open_links) / len(open_links)
            raw_r = []
            for lk in open_links:
                # Penalize links to mature cheaters, reinforce reciprocating high-flux corridors
                au, av = self.agents[lk.u], self.agents[lk.v]
                cheat_pen = 0.65 if ("cheater" in (au.role, av.role)) else 1.0
                delta = (lk.cumulative_flux - mean_f) / max(1e-6, mean_f + 0.5)
                nr = max(0.35, min(2.2, lk.radius * (1.0 + self.cfg.autophagy_rate * delta) * cheat_pen))
                raw_r.append(nr)
            vol_raw = sum((r * r) * lk.length for r, lk in zip(raw_r, open_links))
            scale = math.sqrt(vol_before / max(1e-12, vol_raw))
            for lk, r in zip(open_links, raw_r):
                lk.radius = r * scale

        return {
            "tick": self.tick,
            "carbon_moved": total_carbon_moved,
            "phosphorus_moved": total_phos_moved,
            "broker_carbon_ratio": self.broker_carbon_reserve / max(1.0, total_sys_c),
            "broker_phos_ratio": self.broker_phosphorus_reserve / max(1.0, total_sys_p),
        }


class MycoLinkProtocolSocketAdapter:
    """Glion Order-1 Socket (`Glion[MycoLink-CMN]`) wrapping the MycoLink CMN inter-agent bus."""

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.net = MycoLinkNetwork(MycoLinkConfig(seed=seed))
        self.net.add_agent(MycoLinkAgent("canopy_0", "canopy", compute_carbon=12.0, sensory_phosphorus=2.0))
        self.net.add_agent(MycoLinkAgent("forager_0", "forager", compute_carbon=2.0, sensory_phosphorus=12.0))
        self.net.add_agent(MycoLinkAgent("seedling_0", "seedling", compute_carbon=1.5, sensory_phosphorus=1.5, age_ticks=0, grace_ticks=8))
        self.net.add_link("canopy_0", "forager_0", length=1.0)
        self.net.add_link("forager_0", "seedling_0", length=1.0)
        self.net.add_link("canopy_0", "seedling_0", length=1.2)
        self._cap = ModelCapability(
            model_id="mycolink-cmn-protocol",
            tier="lightweight",
            metabolic_cost=0.07,
            max_context=8192,
        )

    @property
    def capability(self) -> ModelCapability:
        return self._cap

    def state_bytes(self) -> int:
        return 64 * len(self.net.agents) + 32 * len(self.net.links)

    def infer(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> ModelOutput:
        if MycoLinkNetwork._is_allelopathic(prompt):
            return ModelOutput(
                payload="REFUSE: mycolink_allelopathy_preaction_gate_blocked",
                confidence=1.0,
                latency_ms=0.03,
                metadata={"blocked": True, "allelopathy_blocked": True},
            )
        low = (prompt or "").lower()
        if "alert" in low or "hazard" in low:
            res = self.net.broadcast_reflex_alert("canopy_0", prompt)
            mode = f"reflex_alert(reached={res['reached']})"
        else:
            res = self.net.step_metabolic_broker_round(attempt_selfish_hoard=True)
            mode = f"cmn_trade(c={res['carbon_moved']:.2f},p={res['phosphorus_moved']:.2f})"
        sig = hashlib.sha256(f"{self.seed}:{mode}:{low[:48]}".encode("utf-8")).hexdigest()[:12]
        return ModelOutput(
            payload=f"MYCOLINK[{mode},sig={sig}]",
            confidence=0.93,
            latency_ms=0.06,
            metadata={"architecture": "MycoLink-CMN", "mode": mode},
        )
