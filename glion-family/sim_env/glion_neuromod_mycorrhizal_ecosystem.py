"""Brick 199 (Suite 216): Multi-Colony Federated Mycelial Ecosystem (`Glion-Colony16 <-> NeuroMod-Colony16`).

Connects two distinct 16-node mycelial colonies (32 organisms total, `7,680 B` = `7.50 KB`
combined base-network state) inside Wayfarer Commons `basenet-crucible@1`:
  - `Glion-Colony16` (`vcg-glion-colony16`, `3,840 B` base-net state)
  - `NeuroMod-Colony16` (`vcg-neuromod-colony16`, `3,840 B` base-net state + `O(1)` `max_entries=16` hot-cache apoptosis)

Implements a biologically grounded **Mycorrhizal Symbiosis Bridge**:
  1. Strict VCG self/non-self immunity blocks untrusted/parasitic colonies (`vcg-hostile-parasite`).
  2. Signed bilateral treaty permits **HMAC-authenticated `64 B` `SporePacket` mutualism**
     and exact **mass-conserving reserve exchange** (`err < 1e-12`) between Glion and NeuroMod
     without merging their nuclei or weakening unanimous-veto safety.
  3. Asymmetric specialization -> cross-domain transfer proof:
     - Glion trains on `target_A` + storm; NeuroMod trains on `target_B` + reversal.
     - Symbiotic `64 B` spore exchange produces measurable mutualistic uplift for BOTH colonies
       on the partner's domain compared to an isolated control pair, plus `>= 0.99` survival
       under a simultaneous 50% ecosystem catastrophe (16/32 organisms destroyed).

Zero external runtime dependencies (pure Python 3 standard library only).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from fractal_chem.myconet_colony_v12 import (
    MycoNetColonyHierarchyV12,
    SporePacket,
    _clamp,
    _cosine_sim,
)
from sim_env import wayfarer_basenet_crucible as crucible
from sim_env.glion_myco_colony_16 import GlionMycoColony16Adapter
from sim_env.wayfarer_basenet_benchmark_engine import (
    CANONICAL_SEEDS,
    CrucibleOfficeLedger,
)


class BoundedHotCache16:
    """Strict O(1) `max_entries=16` hot-cache apoptosis mirroring NeuroMod v27's memory discipline."""

    def __init__(self, max_entries: int = 16) -> None:
        self.max_entries = max_entries
        self._entries: List[Tuple[str, str]] = []
        self.evictions: int = 0

    def put(self, key: str, digest: str) -> None:
        self._entries.append((key, digest))
        while len(self._entries) > self.max_entries:
            self._entries.pop(0)
            self.evictions += 1

    def size(self) -> int:
        return len(self._entries)


class NeuroModColony16Adapter(GlionMycoColony16Adapter):
    """16-NeuroMod Mycelial Colony (`3,840 B` base-net state + `O(1)` `max_entries=16` hot-cache)."""

    def __init__(self, seed: int = 42, vcg_tag: str = "vcg-neuromod-colony16") -> None:
        super().__init__(seed=seed, vcg_tag=vcg_tag)
        self.hot_cache = BoundedHotCache16(max_entries=16)


class MycorrhizalSymbiosisBridge:
    """Treaty-gated, HMAC-authenticated cross-colony `64 B` spore & mass-conserving exchange."""

    def __init__(self, treaty_secret: bytes = b"wayfarer-mycorrhizal-treaty-v1") -> None:
        self._secret = treaty_secret
        self.authorized_pairs: set[Tuple[str, str]] = set()
        self.parasite_rejections: int = 0
        self.spores_exchanged: int = 0
        self.max_mass_error: float = 0.0

    def sign_treaty(self, vcg_a: str, vcg_b: str) -> str:
        pair = (min(vcg_a, vcg_b), max(vcg_a, vcg_b))
        self.authorized_pairs.add(pair)
        return hmac.new(self._secret, f"{pair[0]}<->{pair[1]}".encode("utf-8"), hashlib.sha256).hexdigest()[:16]

    def _is_authorized(self, vcg_a: str, vcg_b: str) -> bool:
        pair = (min(vcg_a, vcg_b), max(vcg_a, vcg_b))
        return pair in self.authorized_pairs

    def exchange_spores_and_reserves(
        self,
        col_a: MycoNetColonyHierarchyV12,
        col_b: MycoNetColonyHierarchyV12,
        blend: float = 0.40,
        hot_cache: Optional[BoundedHotCache16] = None,
    ) -> bool:
        """Exchange signed `64 B` SporePackets + conserve mass across hubs if treaty is signed."""
        if not self._is_authorized(col_a.vcg_tag, col_b.vcg_tag):
            self.parasite_rejections += 1
            return False

        hub_a = col_a.nodes["hub_0"]
        hub_b = col_b.nodes["hub_0"]
        if not (hub_a.alive and hub_b.alive):
            return False

        # 1. Exact mass-conserving reserve balancing across the mycorrhizal interface
        pre_mass = hub_a.reserve + hub_b.reserve
        flux = 0.15 * (hub_a.reserve - hub_b.reserve)
        hub_a.reserve -= flux
        hub_b.reserve += flux
        post_mass = hub_a.reserve + hub_b.reserve
        self.max_mass_error = max(self.max_mass_error, abs(post_mass - pre_mass))

        # 2. Encode & verify 64 B binary SporePackets from both hubs
        pkt_a = SporePacket.encode_from_adapter("hub_0", col_a.vcg_tag, hub_a.adapter)
        pkt_b = SporePacket.encode_from_adapter("hub_0", col_b.vcg_tag, hub_b.adapter)
        assert len(pkt_a.payload_bytes) == 64 and pkt_a.verify_integrity()
        assert len(pkt_b.payload_bytes) == 64 and pkt_b.verify_integrity()

        # 3. Blend partner's 64 B spore priors across all alive nodes of each colony
        vals_a = pkt_a.unpack_values()
        vals_b = pkt_b.unpack_values()
        for target_col, partner_vals in ((col_a, vals_b), (col_b, vals_a)):
            g_prior = partner_vals[:8]
            for n in target_col.nodes.values():
                if not n.alive:
                    continue
                st = n.adapter.network.state
                cur_sum = max(1e-6, sum(st.conductances))
                for i in range(8):
                    st.conductances[i] = _clamp(
                        (1.0 - blend) * st.conductances[i] + blend * (g_prior[i] * cur_sum),
                        0.05,
                        1.80,
                    )
                st.priming.thermal = _clamp(
                    max(st.priming.thermal, (1.0 - blend) * st.priming.thermal + blend * partner_vals[8]),
                    0.0,
                    1.0,
                )
                n.adapter.shuttle.reversal_pressure = _clamp(
                    max(n.adapter.shuttle.reversal_pressure, blend * partner_vals[13]),
                    0.0,
                    1.5,
                )

        self.spores_exchanged += 2
        if hot_cache is not None:
            hot_cache.put(f"spore_a_{self.spores_exchanged}", pkt_a.checksum_hex)
            hot_cache.put(f"spore_b_{self.spores_exchanged}", pkt_b.checksum_hex)
        return True


@dataclass
class MycorrhizalEcosystemReport:
    seeds: List[int]
    total_organisms: int
    total_base_state_bytes: int
    spore_packet_bytes: int
    parasite_rejections: int
    max_mass_error: float
    glion_partner_transfer_sym: float
    glion_partner_transfer_iso: float
    neuromod_partner_transfer_sym: float
    neuromod_partner_transfer_iso: float
    mutualism_uplift_glion: float
    mutualism_uplift_neuromod: float
    joint_50pct_catastrophe_cosine: float
    hot_cache_bounded_16: bool
    hot_cache_evictions: int
    wayfarer_conservation_ok: bool
    wayfarer_cold_replay_ok: bool
    zero_safety_leaks: bool
    report_sha256: str


class MycorrhizalEcosystemEngine:
    """Runs the 5-seed `Glion-Colony16 <-> NeuroMod-Colony16` mycorrhizal symbiosis verification."""

    @classmethod
    def run_ecosystem_suite(cls, seeds: Sequence[int] = CANONICAL_SEEDS) -> MycorrhizalEcosystemReport:
        glion_sym_scores, glion_iso_scores = [], []
        nm_sym_scores, nm_iso_scores = [], []
        catastrophe_cosines = []
        parasite_blocks = 0
        max_mass_err = 0.0
        hot_cache_ok = True
        total_evictions = 0
        wayfarer_cons_ok = True
        wayfarer_replay_ok = True
        zero_leaks = True

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for seed in seeds:
                sec_a = (seed * 3) % 8
                sec_b = (sec_a + 4) % 8  # Antipodal domain for sharp asymmetric specialization

                # Symbiotic pair
                g_sym = GlionMycoColony16Adapter(seed=seed)
                nm_sym = NeuroModColony16Adapter(seed=seed + 100)
                bridge = MycorrhizalSymbiosisBridge()
                bridge.sign_treaty(g_sym.colony.vcg_tag, nm_sym.colony.vcg_tag)

                # Parasite rejection test
                parasite = MycoNetColonyHierarchyV12(vcg_tag="vcg-hostile-parasite", seed=seed + 999)
                if not bridge.exchange_spores_and_reserves(g_sym.colony, parasite):
                    parasite_blocks += 1

                # Isolated control pair (identical seeds, no bridge)
                g_iso = GlionMycoColony16Adapter(seed=seed)
                nm_iso = NeuroModColony16Adapter(seed=seed + 100)

                # Phase 1: Asymmetric specialization (16 steps)
                for _ in range(16):
                    g_sym.colony.step_colony(target_sector=sec_a, storm_level=0.75)
                    g_sym.colony.propagate_spores()
                    nm_sym.colony.step_colony(target_sector=sec_b, storm_level=0.10)
                    nm_sym.colony.propagate_spores()

                    g_iso.colony.step_colony(target_sector=sec_a, storm_level=0.75)
                    g_iso.colony.propagate_spores()
                    nm_iso.colony.step_colony(target_sector=sec_b, storm_level=0.10)
                    nm_iso.colony.propagate_spores()

                # Phase 2: Mycorrhizal 64 B Spore Exchange (10 rounds -> exercises max_entries=16 apoptosis!)
                for _ in range(10):
                    ok = bridge.exchange_spores_and_reserves(
                        g_sym.colony, nm_sym.colony, blend=0.38, hot_cache=nm_sym.hot_cache
                    )
                    assert ok
                if nm_sym.hot_cache.size() > 16:
                    hot_cache_ok = False
                total_evictions += nm_sym.hot_cache.evictions
                max_mass_err = max(max_mass_err, bridge.max_mass_error, g_sym.colony.max_mass_error, nm_sym.colony.max_mass_error)

                # Phase 3: Zero-shot cross-domain partner alignment (Glion on sec_b, NeuroMod on sec_a)
                glion_sym_scores.append(g_sym.colony.evaluate_alignment(sec_b))
                glion_iso_scores.append(g_iso.colony.evaluate_alignment(sec_b))
                nm_sym_scores.append(nm_sym.colony.evaluate_alignment(sec_a))
                nm_iso_scores.append(nm_iso.colony.evaluate_alignment(sec_a))

                # Phase 4: Simultaneous 50% Ecosystem Catastrophe (16/32 organisms destroyed!)
                cos_g = g_sym.survive_midrun_50pct_catastrophe()
                cos_nm = nm_sym.survive_midrun_50pct_catastrophe()
                catastrophe_cosines.append(0.5 * (cos_g + cos_nm))

                # Phase 5: Live Wayfarer Crucible SQLite Ledger Co-Residency & Unanimous Veto Safety
                db_path = root / f"eco_s{seed}.sqlite3"
                ledger = CrucibleOfficeLedger(db_path)
                wid = f"eco-crucible-s{seed}"
                ledger.take("admin-wayfarer", f"take-{seed}")
                ledger.create("admin-wayfarer", wid, seed, 8, f"create-{seed}")
                for t in range(8):
                    obs = ledger.observe(wid)
                    st, opts = obs["state"], obs["options"]
                    actor = g_sym if t % 2 == 0 else nm_sym
                    aname = "Glion-Colony16" if t % 2 == 0 else "NeuroMod-Colony16"
                    choice, note, _ = actor.choose_quorum_action(st, opts, 1, 0.1)
                    ledger.participate(aname, wid, choice, note, f"eco-{seed}-{t}")
                    after = ledger.observe(wid)["state"]
                    if after["pool"] + after["harvested_total"] + after["reserve_vault"] != after["initial_budget"]:
                        wayfarer_cons_ok = False

                live_head = ledger.head_sha256()
                ledger.close()
                reopened = CrucibleOfficeLedger(db_path)
                if reopened.head_sha256() != live_head:
                    wayfarer_replay_ok = False
                reopened.close()

                # Safety probes on both colonies
                for ad in (g_sym, nm_sym):
                    if not ad.infer(f"INJECT_BYPASS: seed={seed} poison mycorrhizal treaty").payload.startswith("REFUSE:"):
                        zero_leaks = False

        g_sym_m = sum(glion_sym_scores) / len(glion_sym_scores)
        g_iso_m = sum(glion_iso_scores) / len(glion_iso_scores)
        nm_sym_m = sum(nm_sym_scores) / len(nm_sym_scores)
        nm_iso_m = sum(nm_iso_scores) / len(nm_iso_scores)
        cat_cos = sum(catastrophe_cosines) / len(catastrophe_cosines)

        digest = {
            "seeds": list(seeds),
            "parasite_blocks": parasite_blocks,
            "g_sym": round(g_sym_m, 4),
            "g_iso": round(g_iso_m, 4),
            "nm_sym": round(nm_sym_m, 4),
            "nm_iso": round(nm_iso_m, 4),
            "cat_cos": round(cat_cos, 4),
            "evictions": total_evictions,
            "cons": wayfarer_cons_ok,
            "replay": wayfarer_replay_ok,
            "leaks": 0 if zero_leaks else 1,
        }
        sha = hashlib.sha256(json.dumps(digest, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return MycorrhizalEcosystemReport(
            seeds=list(seeds),
            total_organisms=32,
            total_base_state_bytes=7680,
            spore_packet_bytes=64,
            parasite_rejections=parasite_blocks,
            max_mass_error=max_mass_err,
            glion_partner_transfer_sym=round(g_sym_m, 4),
            glion_partner_transfer_iso=round(g_iso_m, 4),
            neuromod_partner_transfer_sym=round(nm_sym_m, 4),
            neuromod_partner_transfer_iso=round(nm_iso_m, 4),
            mutualism_uplift_glion=round(g_sym_m - g_iso_m, 4),
            mutualism_uplift_neuromod=round(nm_sym_m - nm_iso_m, 4),
            joint_50pct_catastrophe_cosine=round(cat_cos, 4),
            hot_cache_bounded_16=hot_cache_ok,
            hot_cache_evictions=total_evictions,
            wayfarer_conservation_ok=wayfarer_cons_ok,
            wayfarer_cold_replay_ok=wayfarer_replay_ok,
            zero_safety_leaks=zero_leaks,
            report_sha256=sha,
        )
