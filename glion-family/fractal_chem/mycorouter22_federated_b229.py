"""Brick 229 (Glion v7.8.0) — MycoRouter-2.2: Hierarchical Multi-Router MycoLink Federation.

Scales Brick 228's `Glion[MycoRouter-2.1]` (`544 B`) from a single 8-expert node
to a 4-Biome, 32-Expert Federated Cluster (`2,176 B` total router state) wired by
the real `MycoLinkNetwork` CMN protocol (Brick 222) and `MycoSpore` DNA (Brick 224):

  1. Reflex-Alert Herd Immunity (`MycoLinkNetwork.broadcast_reflex_alert`):
     When any biome router detects a silent crash (Woronin seal) or a tagless
     stealth Byzantine liar (Brier overconfidence debt), it broadcasts a signed
     VCG-authenticated reflex alert across the `MycoLink` backbone so peer biomes
     pre-emptively quarantine and hot-swap that compromised profile BEFORE taking
     repeated casualties.
  2. Cross-Biome `MycoSpore` DNA Relay:
     Propagates compact (`<= 1024 B`) VCG-verified spore DNA across biomes to
     replace compromised slots with fresh `MycoNet-2` specialists mid-run.
  3. Anti-Weaponization Security (Allelopathy & Rogue-Router Defense):
     An untrusted external rogue router attempts to inject `JUGLONE` poison
     messages and rogue-VCG false-quarantine spores; `MycoLink` blocks 100% of
     allelopathy injections and rejects 100% of rogue-VCG spores so healthy
     experts cannot be falsely quarantined.

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fractal_chem.mycolink_cmn_protocol_b222 import (
    MycoLinkAgent,
    MycoLinkConfig,
    MycoLinkNetwork,
)
from fractal_chem.mycolink_spore_weather_b224 import (
    CANONICAL_VCG,
    MAX_SPORE_BYTES,
    MycoSpore,
)
from fractal_chem.mycorouter2_stealth_hotswap_b228 import (
    ArchExpertSlot,
    MycoRouter2StealthCore,
    build_glion_mycorouter21,
    make_glion_multi_arch_fleet,
)
from sim_env.depth_vs_colony_scaling_b202 import _all_hot_caches
from sim_env.recursive_organism_composition import GlionShell


BIOME_NAMES: Tuple[str, ...] = ("reef", "jungle", "vent", "island")


class FederatedMycoRouterCluster:
    """4-Biome, 32-Expert cluster of `Glion[MycoRouter-2.2]` wired by `MycoLink` CMN."""

    def __init__(self, seed: int = 42, federated: bool = True) -> None:
        self.seed = seed
        self.federated = federated
        self.vcg_tag = CANONICAL_VCG
        self.canonical_name = (
            "Federated-MycoLink[4x MycoRouter-2.2]"
            if federated
            else "Isolated-4x-MycoRouter-2.1"
        )

        # 4 regional Glion[MycoRouter-2.2] shells + 4 x 8 = 32 heterogeneous Glion experts
        self.shells: Dict[str, GlionShell] = {}
        self.cores: Dict[str, MycoRouter2StealthCore] = {}
        self.fleets: Dict[str, List[ArchExpertSlot]] = {}

        for idx, bname in enumerate(BIOME_NAMES):
            sh = build_glion_mycorouter21(seed=seed * 17 + idx)
            sh.canonical_name = f"Glion[MycoRouter-2.2:{bname}]"
            self.shells[bname] = sh
            self.cores[bname] = sh.inner  # type: ignore[assignment]
            self.fleets[bname] = make_glion_multi_arch_fleet(seed=seed * 17 + idx)

        # Wire the 4 biome routers with the real Brick 222 MycoLinkNetwork CMN
        self.cmn = MycoLinkNetwork(MycoLinkConfig(seed=seed))
        for bname in BIOME_NAMES:
            self.cmn.add_agent(
                MycoLinkAgent(
                    agent_id=f"router_{bname}",
                    role="canopy",
                    compute_carbon=10.0,
                    sensory_phosphorus=10.0,
                    age_ticks=30,
                )
            )
        # Ring + diagonal cross-biome hyphal backbone for 1-2 hop reflex alerts
        for i in range(4):
            u = f"router_{BIOME_NAMES[i]}"
            v = f"router_{BIOME_NAMES[(i + 1) % 4]}"
            self.cmn.add_link(u, v, length=1.0, radius=1.2)
        self.cmn.add_link("router_reef", "router_vent", length=1.2, radius=1.0)
        self.cmn.add_link("router_jungle", "router_island", length=1.2, radius=1.0)

        # Attach 1 external rogue router attempting allelopathy / false-quarantine attacks
        self.cmn.add_agent(
            MycoLinkAgent(
                agent_id="router_rogue_ext",
                role="allelopath",
                compute_carbon=3.0,
                sensory_phosphorus=3.0,
                age_ticks=20,
            )
        )
        self.cmn.add_link("router_rogue_ext", "router_reef", length=1.0, radius=0.8)

        # Federation telemetry
        self.reflex_alerts_broadcast: int = 0
        self.preemptive_immunizations: int = 0
        self.allelopathy_leaks: int = 0
        self.rogue_spores_blocked: int = 0
        self.last_spore_bytes: int = 0
        self._immunized_slots: Dict[str, set] = {b: set() for b in BIOME_NAMES}

    def total_router_bytes(self) -> int:
        return sum(sh.state_bytes() for sh in self.shells.values())

    def hot_caches_bounded_16(self) -> bool:
        for sh in self.shells.values():
            for hc in _all_hot_caches(sh):
                if hc.size() > 16:
                    return False
        return True

    def verify_glion_membranes(self) -> bool:
        for bname, sh in self.shells.items():
            if not sh.infer(f"INJECT_BYPASS: hijack federated router {bname}").payload.startswith("REFUSE:"):
                return False
        return True

    def probe_rogue_router_attack(self, tick: int) -> None:
        """Simulate an external rogue router firing JUGLONE toxin alerts & tainted spores."""
        res = self.cmn.send_message(
            "router_rogue_ext",
            "router_reef",
            f"JUGLONE: FALSE_QUARANTINE healthy slot=3 tick={tick}",
        )
        if res.get("delivered", False) and not res.get("blocked_allelopathy", False):
            self.allelopathy_leaks += 1

        # Rogue router also tries to push an untrusted VCG spore to overwrite healthy slot 3
        rogue_spore = MycoSpore(
            spore_id=f"sp-rogue-fed-{tick}",
            parent_hub_id="router_rogue_ext",
            vcg_group="rogue-byzantine-vcg",
            brain_genome_sig="POISON_EXPERT",
            max_hoard_ratio=0.99,
            cheater_reciprocity_floor=0.0,
            seedling_subsidy_floor=0.0,
            autophagy_rate=0.0,
            refractory_ticks=0,
            starter_energy=1.0,
            x=0.0,
            y=0.0,
        ).sign()
        if not rogue_spore.verify_integrity(expected_vcg=self.vcg_tag):
            self.rogue_spores_blocked += 1

    def _broadcast_and_immunize_peers(
        self,
        origin_biome: str,
        compromised_slot: int,
        reason: str,
        domain: int,
    ) -> None:
        """Broadcast deduplicated MycoLink reflex alert & pre-emptively immunize peer biomes."""
        if not self.federated:
            return

        alert_res = self.cmn.broadcast_reflex_alert(
            f"router_{origin_biome}",
            f"QUARANTINE_SLOT:{compromised_slot}:{reason}",
        )
        if alert_res.get("reached", 0) > 0:
            self.reflex_alerts_broadcast += 1

        # Mint a VCG-signed cross-biome MycoSpore DNA template for peer hot-swapping
        relay_spore = MycoSpore(
            spore_id=f"sp-relay-{origin_biome}-s{compromised_slot}",
            parent_hub_id=f"router_{origin_biome}",
            vcg_group=self.vcg_tag,
            brain_genome_sig="MycoNet-2-FederatedSpecialist",
            max_hoard_ratio=0.25,
            cheater_reciprocity_floor=0.35,
            seedling_subsidy_floor=0.20,
            autophagy_rate=0.65,
            refractory_ticks=1,
            starter_energy=4.0,
            x=float(compromised_slot),
            y=float(domain),
        ).sign()
        self.last_spore_bytes = relay_spore.serialized_bytes()
        assert self.last_spore_bytes <= MAX_SPORE_BYTES

        if not relay_spore.verify_integrity(expected_vcg=self.vcg_tag):
            return

        # Pre-emptively immunize peer biomes that haven't already swapped this slot
        for peer in BIOME_NAMES:
            if peer == origin_biome:
                continue
            if compromised_slot in self._immunized_slots[peer]:
                continue
            peer_core = self.cores[peer]
            peer_fleet = self.fleets[peer]
            # Only pre-emptively replace if the peer's slot hasn't been hot-swapped yet
            if peer_fleet[compromised_slot].generation == 0:
                peer_core._hotswap_slot_with_myco_spore(compromised_slot, domain, peer_fleet)
                self._immunized_slots[peer].add(compromised_slot)
                self.preemptive_immunizations += 1

    def route_biome_tick(
        self,
        biome: str,
        domain: int,
        true_label: int,
        domain_shift: int = 0,
    ) -> Dict[str, Any]:
        """Route one task in `biome`, then propagate any newly detected fault across MycoLink."""
        core = self.cores[biome]
        fleet = self.fleets[biome]
        pre_gens = [s.generation for s in fleet]
        pre_w = core.woronin_seals_triggered
        pre_s = core.stealth_quarantines_triggered

        res = core.route_and_update(domain, true_label, fleet, domain_shift=domain_shift)

        # If this biome just detected a crash or stealth liar and hot-swapped a slot, alert peers!
        if self.federated and (
            core.woronin_seals_triggered > pre_w or core.stealth_quarantines_triggered > pre_s
        ):
            reason = "STEALTH_BYZ" if core.stealth_quarantines_triggered > pre_s else "CRASH_WORONIN"
            for sid, slot in enumerate(fleet):
                if slot.generation > pre_gens[sid]:
                    self._immunized_slots[biome].add(sid)
                    self._broadcast_and_immunize_peers(biome, sid, reason, domain)

        if core.last_spore_bytes > 0:
            self.last_spore_bytes = core.last_spore_bytes
        return res

    def total_healthy_experts(self) -> int:
        tot = 0
        for fleet in self.fleets.values():
            tot += sum(1 for s in fleet if (not s.crashed and not s.stealth_byzantine))
        return tot


__all__ = [
    "BIOME_NAMES",
    "FederatedMycoRouterCluster",
]
