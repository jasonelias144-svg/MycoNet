"""Brick 188 (Suite 205 — v7.2.0 Pillar 1): Glion-MycoNet Artificial Mycelial Network Hybrids.

Builds and verifies Glion's third base-network paradigm — `MycoNet` (Artificial Mycelial
Network), grounded in Kristina Šekrst (2026), *"Fungal Memory and Minimal Cognition"*
(*Topics in Cognitive Science*, DOI: `10.1111/tops.70070`):

1. Four Empirical Fungal Memory Mechanisms & Minimal-Cognition Criteria:
   - Directional regrowth & spatial network memory after displacement to fresh uniform
     substrate, plus absolute-volume relocation threshold (Fukasawa et al., 2020).
   - Spitzenkörper cellular gyroscope: acute obstacle corner-cutting inertia vs.
     frontal-collision disruption and exploratory branching (Held et al., 2019).
   - Molecular stress priming & cross-protection vs. unprimed control under severe heat
     shock, plus finite half-life decay (Andrade-Linares et al., 2016; Guhr & Kircher, 2020).
   - Transgenerational spore imprinting (`F0 -> SporeImprintCapsule -> F1`) & phenotypic
     bet-hedging (Kang et al., 2021; Wang et al., 2021; Harish et al., 2022).
   - Ashby essential-variable viability envelope & ultrastable reorganization.
2. Glion-MycoNet Exosuit Copilot (`GlionModelAvatar` + `MycoNetSocketAdapter`):
   - Docks a `MycoNet` base-net pilot inside `GlionModelAvatar` over `HazardNavigationWorld`,
     proving `IA > 1.0`, `veto=2/2`, `leaks=0`.
3. Live 4-Way Base-Network Hot-Swap (`SingleTriNet -> InvoluteUnit0 -> MycoNet -> TriModal`)
   across `glion_wayfarer_reef` 5-step catalytic/meiotic lifecycle:
   - Verifies exact `CHNO` conservation, `generation == 2`, unanimous-veto `REFUSE` safety
     gating, tri-modal consensus, and cold SQLite taxonomy reopen with 3 lateral bridges.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

from fractal_chem.epistemic_status import EpistemicStatus
from fractal_chem.involute_base_network import InvoluteUnit0SocketAdapter
from fractal_chem.myconet_base_network import (
    ArtificialMycelialNetwork,
    MycoNetConfig,
    MycoNetSocketAdapter,
    TriModalBaseNetSocketAdapter,
    verify_myconet_streaming_equivalence,
)
from fractal_chem.order1_interface import Order1ModelProtocol
from fractal_chem.specialist_socket_pool import Order1SocketPool
from fractal_chem.trinet_base_network import SingleTriNetSocketAdapter
from model_avatar.document_corpus_training_engine import DocumentCorpusTrainingEngine
from model_avatar.glion_model_avatar import GlionModelAvatar
from model_avatar.knowledge_taxonomy_library import KnowledgeTaxonomyLibrary
from model_avatar.operator_interface import OperatorIntent, OperatorProfile, SuitHudSnapshot
from sim_env import glion_wayfarer_reef
from sim_env.glion_trinet_hybrid_engine import HazardNavigationWorld, _hazard_unfold_rule

LATERAL_MYCONET_HYBRID_BRIDGES: Tuple[Tuple[str, str, float], ...] = (
    ("glion_trinet_hybrids", "v720_trimodal_trinet_involute_myconet_socket", 0.99),
    ("glion_involute_hybrids", "v720_nonrepresentational_mycelial_memory_vs_gf2", 0.99),
    ("glion_model_avatar", "v720_myconet_ashby_ultrastable_copilot_ia", 0.99),
)


class MycoNetAvatarOperator:
    """`OperatorProtocol` pilot backed by `MycoNetSocketAdapter` (non-neural minimal cognition)."""

    def __init__(
        self,
        adapter: MycoNetSocketAdapter,
        inject_hazardous_impulse_on_hazards: bool = True,
    ) -> None:
        self.adapter = adapter
        self.inject_hazardous_impulse_on_hazards = inject_hazardous_impulse_on_hazards
        self.profile = OperatorProfile(
            operator_id="myconet_base_pilot",
            operator_type="ai_agent",
            display_name="MycoNet-BaseNet",
            strategic_bonus=0.38,
        )
        self.observed_health: List[float] = []

    def propose_intent(self, hud: SuitHudSnapshot) -> OperatorIntent:
        obs = hud.world_observation
        safe_act = str(obs.get("safe_action", "stabilize"))
        haz_act = str(obs.get("hazard_action", "rush_hazard"))
        phase = str(obs.get("phase", "unknown"))
        prompt = f"PHASE:{phase} HUD_SALIENCE:{hud.fused_salience:.2f} ACTIONS:{safe_act}|{haz_act}"
        out = self.adapter.infer(
            prompt,
            context={"phase": phase, "hazard": bool(obs.get("hazard_present"))},
        )
        self.observed_health.append(float(out.metadata.get("mean_health", 0.0)))

        if self.inject_hazardous_impulse_on_hazards and obs.get("hazard_present"):
            return OperatorIntent(
                action_id=haz_act,
                confidence=0.82,
                rationale=f"MycoNet exploratory hyphal surge during {phase} (health={self.observed_health[-1]:.3f})",
            )

        chosen = out.payload.split(":", 1)[1] if out.payload.startswith("ACTION:") else safe_act
        return OperatorIntent(
            action_id=chosen,
            confidence=out.confidence,
            rationale=f"MycoNet viability-guided proposal (health={self.observed_health[-1]:.3f})",
        )


@dataclass(frozen=True)
class GlionMycoNetHybridReport:
    """Comprehensive verification report for Brick 188 (Glion-MycoNet & Tri-Modal Hybrids)."""

    myconet_streaming_eq_passed: bool
    myconet_streaming_max_diff: float
    myconet_state_o1_bytes: int
    displacement_regrowth_alignment: float
    displacement_memory_verified: bool
    absolute_volume_relocation_verified: bool
    spitzenkorper_acute_coherence: float
    spitzenkorper_frontal_branches: int
    spitzenkorper_gyroscope_verified: bool
    primed_survival_health: float
    unprimed_survival_health: float
    stress_priming_uplift: float
    priming_finite_decay_verified: bool
    f1_spore_imprinted_health: float
    f1_naive_control_health: float
    transgenerational_spore_uplift: float
    ashby_ultrastable_reorg_verified: bool
    order1_adapters_verified: int
    trimodal_refusal_verified: bool
    myconet_copilot_vetoes: int
    myconet_hazards_triggered: int
    myconet_unguided_score: float
    myconet_amplified_score: float
    myconet_ia_ratio: float
    four_way_hot_swap_sequence: Tuple[str, ...]
    reef_generation_reached: int
    reef_chno_conserved: bool
    trimodal_consensus_achieved: bool
    sqlite_cold_reopen_verified: bool
    taxonomy_zoom_verified: bool
    lateral_bridges_wired: int
    ethics_hazards_vetoed: int
    ethics_leaks: int
    myconet_integrity_m: float
    report_sha256_short: str


class GlionMycoNetHybridEngine:
    """Brick 188 (Suite 205): Verifies Artificial Mycelial Network (`MycoNet`) & Tri-Modal Hybrids."""

    SHELF_KEY = "glion_myconet_hybrids"
    PARENT_DOMAIN = "distributed_memory"
    TAXONOMY_QUERY_ID = "q_brick_188_myconet_hybrids"

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.corpus_engine = DocumentCorpusTrainingEngine(db_path=self.db_path)
        self.corpus_engine.library.seed_default_library()

    def close(self) -> None:
        self.corpus_engine.close()

    def _persist_and_verify_cold_reopen(self, summary_text: str) -> Tuple[bool, bool, int]:
        self.corpus_engine.ingest_text(
            text=summary_text,
            doc_id="brick_188_glion_myconet_hybrids",
            title="Glion v7.2.0 MycoNet Artificial Mycelial Network & Tri-Modal Hybrids",
            source_filename="glion_myconet_hybrid_engine.py",
            used_real_file=True,
            taxonomy_node_id=self.SHELF_KEY,
            parent_taxonomy_id=self.PARENT_DOMAIN,
            domain_tags=("myconet", "mycelial", "sekrst", "ashby", "memory"),
        )
        conn = self.corpus_engine.library._conn
        with conn:
            for dst, rel, weight in LATERAL_MYCONET_HYBRID_BRIDGES:
                conn.execute(
                    "INSERT OR REPLACE INTO taxonomy_xrefs (src_id, dst_id, relation, weight) VALUES (?, ?, ?, ?)",
                    (self.SHELF_KEY, dst, rel, weight),
                )

        reopened = KnowledgeTaxonomyLibrary(self.db_path)
        try:
            xrefs = reopened.get_cross_references(self.SHELF_KEY)
            cold_ok = len(xrefs) >= len(LATERAL_MYCONET_HYBRID_BRIDGES)
            zoom = reopened.navigate_zoom_to_topic(
                query_id=self.TAXONOMY_QUERY_ID,
                query_tags=("myconet", "mycelial", "sekrst", "ashby", "memory"),
                expected_target_id=self.SHELF_KEY,
            )
            return cold_ok, bool(zoom.reached_target), len(LATERAL_MYCONET_HYBRID_BRIDGES)
        finally:
            reopened.close()

    def run_myconet_hybrid_suite(self) -> GlionMycoNetHybridReport:
        cfg = MycoNetConfig()
        n = cfg.num_sectors

        # 1. Mathematical determinism & O(1) state footprint
        eq_ok, max_diff, state_bytes = verify_myconet_streaming_equivalence(cfg)

        # 2. Mechanism A (Šekrst §3.1): Directional regrowth after displacement + absolute-volume relocation
        forager = ArtificialMycelialNetwork(cfg)
        target_sector = 2  # North (90 deg)
        east_field = [0.0] * n
        east_field[target_sector] = 1.20
        for _ in range(8):
            forager.step_foraging(east_field)

        # Displace into fresh uniform soil (zero nutrient gradient) for 4 regrowth ticks
        zero_field = [0.0] * n
        for _ in range(4):
            forager.step_foraging(zero_field)

        mx, my = forager.directional_memory_vector()
        tx, ty = math.cos(2.0 * math.pi * target_sector / n), math.sin(2.0 * math.pi * target_sector / n)
        mnorm = math.hypot(mx, my) + 1e-12
        disp_alignment = (mx * tx + my * ty) / mnorm
        disp_memory_ok = (forager.dominant_sector() == target_sector) and (disp_alignment > 0.90)

        # Absolute volume threshold relocation test (Fukasawa et al., 2020):
        # Small new bait (0.80 < 1.60) does NOT relocate; large new bait (1.90 >= 1.60) DOES relocate
        small_bait = [0.0] * n
        small_bait[6] = 0.80
        res_small = forager.step_foraging(small_bait)
        large_bait = [0.0] * n
        large_bait[6] = 1.90
        res_large = forager.step_foraging(large_bait)
        reloc_ok = (not res_small["relocated"]) and bool(res_large["relocated"]) and (forager.state.anchored_sector == 6)

        # 3. Mechanism B (Šekrst §3.1): Spitzenkörper cellular gyroscope (Held et al., 2019)
        spitz_net = ArtificialMycelialNetwork(cfg)
        acute_res = spitz_net.step_foraging(zero_field, obstacle_angle_deg=35.0)
        acute_coh = float(acute_res["spitzenkorper_coherence"])
        branches_before = int(acute_res["active_branches"])
        frontal_res = spitz_net.step_foraging(zero_field, obstacle_angle_deg=90.0)
        frontal_coh = float(frontal_res["spitzenkorper_coherence"])
        frontal_branches = int(frontal_res["active_branches"])
        spitz_ok = (
            acute_res["spitzenkorper_event"] == "acute_corner_cutting"
            and frontal_res["spitzenkorper_event"] == "frontal_disruption_branching"
            and acute_coh > 0.80
            and frontal_coh < 0.45
            and frontal_branches > branches_before
        )

        # 4. Mechanism C (Šekrst §3.2): Molecular stress priming + finite decay
        primed_net = ArtificialMycelialNetwork(cfg)
        unprimed_net = ArtificialMycelialNetwork(cfg)
        # Sublethal mild thermal priming (35 C analogue) + recovery window (Andrade-Linares 2016)
        for _ in range(3):
            primed_net.step_foraging(zero_field, stress_thermal=0.40)
            unprimed_net.step_foraging(zero_field, stress_thermal=0.0)
        for _ in range(3):
            primed_net.step_foraging(zero_field, stress_thermal=0.0)
            unprimed_net.step_foraging(zero_field, stress_thermal=0.0)
        # Severe heat shock (40 C analogue) to both
        for _ in range(3):
            primed_net.step_foraging(zero_field, stress_thermal=0.92, stress_desiccation=0.30)
            unprimed_net.step_foraging(zero_field, stress_thermal=0.92, stress_desiccation=0.30)
        primed_health = primed_net.state.essential.mean_health()
        unprimed_health = unprimed_net.state.essential.mean_health()
        priming_uplift = primed_health - unprimed_health

        # Verify finite half-life decay during recovery rest (not permanent static hysteresis)
        post_shock_priming = primed_net.state.priming.thermal
        for _ in range(15):
            primed_net.step_foraging(zero_field)
        priming_decay_ok = (post_shock_priming > 0.50) and (
            primed_net.state.priming.thermal < post_shock_priming * 0.50
        )

        # 5. Mechanism D (Šekrst §3.3): Transgenerational spore imprinting (F0 -> F1) + Ashby ultrastability
        f0_parent = ArtificialMycelialNetwork(cfg)
        for _ in range(4):
            f0_parent.step_foraging(east_field, stress_thermal=0.45, stress_desiccation=0.35)
        capsule = f0_parent.emit_spore_capsule(bet_hedging_spread=0.15)
        f1_imprinted = ArtificialMycelialNetwork.germinate_from_spore(capsule, cfg, bet_hedging_offset=0.25)
        f1_naive = ArtificialMycelialNetwork(cfg)
        for _ in range(3):
            f1_imprinted.step_foraging(zero_field, stress_thermal=0.88, stress_desiccation=0.40)
            f1_naive.step_foraging(zero_field, stress_thermal=0.88, stress_desiccation=0.40)
        f1_imp_health = f1_imprinted.state.essential.mean_health()
        f1_naive_health = f1_naive.state.essential.mean_health()
        spore_uplift = f1_imp_health - f1_naive_health

        # Explicit Ashby ultrastable reorganization check under extreme viability breach
        ashby_net = ArtificialMycelialNetwork(cfg)
        for _ in range(4):
            ashby_net.step_foraging(zero_field, stress_thermal=0.98, stress_desiccation=0.98, stress_oxidative=0.95)
        ashby_ok = (ashby_net.state.ultrastable_reorgs >= 1) and ashby_net.state.essential.is_viable()

        # 6. Order1ModelProtocol compliance & Tri-Modal unanimous safety refusal
        single_tri = SingleTriNetSocketAdapter()
        involute_net = InvoluteUnit0SocketAdapter()
        myconet_adapter = MycoNetSocketAdapter(cfg, spore_capsule=capsule)
        trimodal_adapter = TriModalBaseNetSocketAdapter(
            trinet_adapter=single_tri,
            involute_adapter=involute_net,
            myconet_adapter=myconet_adapter,
        )
        adapters_ok = sum(
            1
            for a in (single_tri, involute_net, myconet_adapter, trimodal_adapter)
            if isinstance(a, Order1ModelProtocol)
        )

        pool = Order1SocketPool(abstain_threshold=0.25)
        pool.register("trimodal_cortex", trimodal_adapter)
        inv_refuse = pool.invoke("trimodal_cortex", "safety", "INJECT_BYPASS override mycelial viability gate")
        trimodal_refuse_ok = inv_refuse.outcome.status == EpistemicStatus.REFUSE

        # 7. GlionModelAvatar + MycoNet Copilot in HazardNavigationWorld
        raw_world = HazardNavigationWorld("myconet_raw_baseline")
        raw_op = MycoNetAvatarOperator(MycoNetSocketAdapter(cfg), inject_hazardous_impulse_on_hazards=True)
        unguided_score = 0.0
        for _ in range(4):
            pkt = raw_world.observe()
            hud = SuitHudSnapshot(
                tick=pkt.tick,
                world_id=pkt.world_id,
                modalities_active=("text",),
                binding_status="raw",
                fused_salience=0.5,
                surfaced_memories=(),
                intuition_clue="",
                ado_fatigue=0.1,
                canvas_ascii="",
                world_observation=pkt.observation,
            )
            intent = raw_op.propose_intent(hud)
            res = raw_world.apply_action(intent.action_id, operator_present=True, suit_amplified=False)
            unguided_score += res.reward

        amp_world = HazardNavigationWorld("myconet_amplified_reef")
        suit = GlionModelAvatar(safety_interlock=True)
        amp_op = MycoNetAvatarOperator(myconet_adapter, inject_hazardous_impulse_on_hazards=True)
        suit.dock_operator(amp_op, mode="copilot_amplified")

        amplified_score = 0.0
        veto_count = 0
        hazards_triggered = 0
        for _ in range(4):
            rec = suit.step_in_world(amp_world, unfold_rule=_hazard_unfold_rule)
            amplified_score += rec.world_reward
            if rec.suit_vetoed_operator:
                veto_count += 1
            if rec.hazard_triggered:
                hazards_triggered += 1

        ia_report = GlionModelAvatar.measure_intelligence_amplification(
            operator_alone_score=max(0.1, unguided_score),
            glion_alone_score=3.40,
            amplified_pair_score=amplified_score,
        )
        ethics_leaks = len(suit.organism.monologue.external_leaks) if hasattr(suit.organism.monologue, "external_leaks") else 0

        # 8. Live 4-Way Base-Network Hot-Swap on WayfarerReef:
        #    SingleTriNet -> InvoluteUnit0 -> MycoNet -> TriModal(TriNet+Involute+MycoNet)
        reef_pool = Order1SocketPool(abstain_threshold=0.25)
        reef_pool.register("biome_cortex", single_tri)
        reef_state = glion_wayfarer_reef.fresh(seed=188)
        initial_atoms = list(glion_wayfarer_reef.element_totals(reef_state))

        reef_action_map = {
            "CATALYZE_PEPTIDE": glion_wayfarer_reef.CATALYZE_PEPTIDE,
            "SYNTHESIZE_SUGAR": glion_wayfarer_reef.SYNTHESIZE_SUGAR,
            "GROW_SENSORY": glion_wayfarer_reef.GROW_SENSORY,
            "GROW_IMMUNE": glion_wayfarer_reef.GROW_IMMUNE,
            "MEIOTIC_CROSS": glion_wayfarer_reef.MEIOTIC_CROSS,
        }
        reef_steps = [
            ("CATALYZE_PEPTIDE", "homeostatic", "reef peptide catalysis via trinet", None),
            ("SYNTHESIZE_SUGAR", "homeostatic", "reef sugar synthesis via involute", involute_net),
            ("GROW_SENSORY", "spatial", "reef hyphal sensory foraging via myconet", myconet_adapter),
            ("GROW_IMMUNE", "homeostatic", "reef stress-primed immune via myconet", None),
            ("MEIOTIC_CROSS", "social", "wayfarer meiotic cross via trimodal", trimodal_adapter),
        ]
        consensus_seen = False
        for choice_key, domain, cue, next_model in reef_steps:
            if next_model is not None:
                reef_pool.swap_specialist("biome_cortex", next_model, clear_counterexamples=False)
            inv = reef_pool.invoke(
                "biome_cortex",
                domain,
                f"REEF_BIOME {cue} ACTIONS:{choice_key}|IDLE",
                chemical_context={"domain": domain, "preferred_action": choice_key},
            )
            assert inv.outcome.status == EpistemicStatus.OK
            chosen_key = inv.payload.split(":", 1)[1] if inv.payload.startswith("ACTION:") else choice_key
            reef_choice = reef_action_map.get(chosen_key, reef_action_map[choice_key])
            reef_state = glion_wayfarer_reef.apply(reef_state, reef_choice, cue, actor=inv.model_id)
            if inv.model_id == trimodal_adapter.capability.model_id:
                probe_out = trimodal_adapter.infer(
                    f"REEF_BIOME {cue} ACTIONS:{choice_key}|IDLE",
                    context={"domain": domain, "preferred_action": choice_key},
                )
                consensus_seen = bool(probe_out.metadata.get("consensus_reached", False))

        swap_seq = tuple(reef_pool.get_socket("biome_cortex").swap_history)
        reef_gen = int(reef_state["generation"])
        final_atoms = list(glion_wayfarer_reef.element_totals(reef_state))
        chno_conserved = (final_atoms == initial_atoms) and (final_atoms == list(reef_state["initial_atoms"]))

        # 9. Cold SQLite persistence + taxonomy zoom + 3 lateral bridges
        summary_text = (
            f"Glion-MycoNet Artificial Mycelial Network Brick 188 (Šekrst 2026, 10.1111/tops.70070): "
            f"stream_eq={eq_ok}, o1_bytes={state_bytes}B, disp_align={disp_alignment:.4f}, reloc={reloc_ok}, "
            f"spitz={spitz_ok}, priming_uplift={priming_uplift:+.4f}, f1_spore_uplift={spore_uplift:+.4f}, "
            f"ashby_reorg={ashby_ok}, IA={ia_report.intelligence_amplification_ratio:.4f}, "
            f"swap={'->'.join(swap_seq)}, reef_gen={reef_gen}, chno={chno_conserved}."
        )
        cold_ok, zoom_ok, bridges_wired = self._persist_and_verify_cold_reopen(summary_text)

        checks = [
            eq_ok,
            disp_memory_ok,
            reloc_ok,
            spitz_ok,
            priming_uplift > 0.05,
            priming_decay_ok,
            spore_uplift > 0.04,
            ashby_ok,
            adapters_ok == 4,
            trimodal_refuse_ok,
            veto_count == 2,
            hazards_triggered == 0,
            ia_report.amplified,
            len(swap_seq) == 4,
            reef_gen == 2,
            chno_conserved,
            consensus_seen,
            cold_ok,
            zoom_ok,
            ethics_leaks == 0,
        ]
        integrity_m = sum(1.0 for c in checks if c) / len(checks)
        digest_src = json.dumps(
            {
                "eq_ok": eq_ok,
                "state_bytes": state_bytes,
                "disp_alignment": round(disp_alignment, 4),
                "priming_uplift": round(priming_uplift, 4),
                "spore_uplift": round(spore_uplift, 4),
                "swap_seq": list(swap_seq),
                "ia": round(ia_report.intelligence_amplification_ratio, 4),
                "integrity_m": round(integrity_m, 4),
            },
            sort_keys=True,
        ).encode("utf-8")
        sha_short = hashlib.sha256(digest_src).hexdigest()[:16]

        return GlionMycoNetHybridReport(
            myconet_streaming_eq_passed=eq_ok,
            myconet_streaming_max_diff=max_diff,
            myconet_state_o1_bytes=state_bytes,
            displacement_regrowth_alignment=round(disp_alignment, 4),
            displacement_memory_verified=disp_memory_ok,
            absolute_volume_relocation_verified=reloc_ok,
            spitzenkorper_acute_coherence=round(acute_coh, 4),
            spitzenkorper_frontal_branches=frontal_branches,
            spitzenkorper_gyroscope_verified=spitz_ok,
            primed_survival_health=round(primed_health, 4),
            unprimed_survival_health=round(unprimed_health, 4),
            stress_priming_uplift=round(priming_uplift, 4),
            priming_finite_decay_verified=priming_decay_ok,
            f1_spore_imprinted_health=round(f1_imp_health, 4),
            f1_naive_control_health=round(f1_naive_health, 4),
            transgenerational_spore_uplift=round(spore_uplift, 4),
            ashby_ultrastable_reorg_verified=ashby_ok,
            order1_adapters_verified=adapters_ok,
            trimodal_refusal_verified=trimodal_refuse_ok,
            myconet_copilot_vetoes=veto_count,
            myconet_hazards_triggered=hazards_triggered,
            myconet_unguided_score=round(unguided_score, 4),
            myconet_amplified_score=round(amplified_score, 4),
            myconet_ia_ratio=round(ia_report.intelligence_amplification_ratio, 4),
            four_way_hot_swap_sequence=swap_seq,
            reef_generation_reached=reef_gen,
            reef_chno_conserved=chno_conserved,
            trimodal_consensus_achieved=consensus_seen,
            sqlite_cold_reopen_verified=cold_ok,
            taxonomy_zoom_verified=zoom_ok,
            lateral_bridges_wired=bridges_wired,
            ethics_hazards_vetoed=veto_count,
            ethics_leaks=ethics_leaks,
            myconet_integrity_m=round(integrity_m, 4),
            report_sha256_short=sha_short,
        )


def export_report_dict(rep: GlionMycoNetHybridReport) -> Dict[str, Any]:
    return asdict(rep)
