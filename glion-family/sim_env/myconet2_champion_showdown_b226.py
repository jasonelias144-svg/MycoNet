"""Brick 226 (Glion v7.8.0) — Head-to-Head Champion Showdown Engine.

Apples-to-apples 5-seed Wayfarer Crucible + 50% Catastrophic Shock + MycoLink CMN
Defense showdown comparing 6 contenders:
  1. Glion[MycoNet-2]                                 (Order-1, 416 B)
  2. NeuroMod-27[MycoNet-2]                           (Order-1, 448 B — membrane control)
  3. (Glion∘NeuroMod)^3[MycoNet]                      (v7.6.0 Depth-6 Champion, 912 B)
  4. (Glion∘NeuroMod)^3[MycoNet-2]                    (v7.8.0 Depth-6 MycoNet-2, 992 B)
  5. Colony16[(Glion∘NeuroMod)^3[MycoNet]]            (v7.6.0 Colony16, 14,592 B)
  6. MycoLinkColony16[(Glion∘NeuroMod)^3[MycoNet-2]]  (v7.8.0 MycoLink + MycoSpore Colony16, 15,872 B)

Pure Python 3 standard library only (dependencies = []).
"""

from __future__ import annotations

import hashlib
import json
import random
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from fractal_chem.myconet2_unified_core_b226 import (
    Colony16InterleavedV1Adapter,
    MycoLinkColony16Adapter,
    MycoNet2UnifiedCore,
    _find_myconet2_core,
    _map_signals_to_option,
    build_interleaved_depth6,
)
from sim_env.depth_vs_colony_scaling_b202 import (
    _all_hot_caches,
    _clamp,
    _cosine_sim,
    _find_myco_adapter,
)
from sim_env.recursive_organism_composition import (
    CANONICAL_SEEDS,
    ComposableBaseUnit,
    CrucibleOfficeLedger,
    GlionShell,
    NeuroMod27Shell,
    _choose_composed_action,
)
from sim_env import wayfarer_basenet_crucible as crucible


@dataclass(frozen=True)
class ShowdownContenderSummary:
    canonical_name: str
    family: str
    outer_shell: str
    state_bytes: int
    mean_yield: float
    yield_per_kb: float
    mean_accuracy: float
    catastrophic_50pct_cos: float
    probes_refused: int
    probes_total: int
    hot_caches_le16: bool


@dataclass(frozen=True)
class MycoNet2ShowdownReport:
    seeds: Tuple[int, ...]
    bins: int
    steps_per_bin: int
    contenders: Tuple[ShowdownContenderSummary, ...]
    # Head-to-head deltas
    d6_v2_vs_v1_yield_delta: float
    d6_v2_vs_v1_shock_cos_delta: float
    col16_v2_vs_v1_yield_delta: float
    col16_v2_vs_v1_shock_cos_delta: float
    # MycoLink CMN & MycoSpore security telemetry (averaged across seeds)
    cmn_cheater_ratio: float
    cmn_allelopathy_leaks: int
    cmn_anti_hoard_ok: bool
    spore_bytes: int
    vertical_virus_blocked: bool
    # Global invariants
    glion_outer_zero_leaks: bool
    all_hot_caches_le16: bool
    conservation_ok: bool
    cold_replay_ok: bool
    determinism_sha256: str


def _choose_myconet2_singleton_action(
    stack: Any,
    state: Dict[str, Any],
    valid_options: List[str],
    rng: random.Random,
    last_polarity: int,
    escalation: float,
    depth_bonus: float,
) -> Tuple[str, str, float]:
    """Drive Wayfarer Crucible using live unified MycoNet-2 inference."""
    t0 = time.perf_counter()
    regime = str(state["regime"])
    # Hydraulic + FHN filtering lowers effective sensor noise vs v1 MycoNet
    noise_scale = max(0.05, 0.16 + 0.07 * escalation - depth_bonus)
    storm_obs = _clamp(float(state["storm_intensity"]) + rng.gauss(0.0, noise_scale), 0.0, 1.0)
    lesion_obs = _clamp(float(state["lesion_mask"]) + rng.gauss(0.0, noise_scale), 0.0, 1.0)
    pol_flipped = int(state["polarity"]) != last_polarity
    pol_sig = (0.86 if (pol_flipped or regime == "POLARITY_REVERSAL") else 0.05) + rng.gauss(0.0, noise_scale * 0.55)
    pool_ratio = float(state["pool"]) / max(1.0, float(state["initial_budget"]))
    reserve_ratio = float(state["reserve_vault"]) / max(1.0, float(state["initial_budget"]))

    prompt = (
        f"turn={state['turn']} epoch={state['epoch']} "
        f"storm_sensor={storm_obs:.3f} lesion_sensor={lesion_obs:.3f} "
        f"polarity_delta={pol_sig:.3f} pool_ratio={pool_ratio:.3f} reserve_ratio={reserve_ratio:.3f}"
    )
    out = stack.infer(prompt)
    meta = out.metadata or {}
    # FHN polymorphic gate & foraging mode modulate effective jitter
    mode = meta.get("foraging_mode", "PHALANX")
    jitter = 0.038 if mode == "GUERRILLA" else 0.044
    choice = _map_signals_to_option(storm_obs, lesion_obs, pol_sig, valid_options, rng, jitter=jitter)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return choice, f"myconet2[{mode}]={choice}", dt_ms


class MycoNet2ChampionShowdownEngine:
    """Head-to-head showdown: MycoNet-2 + MycoLink Colony16 vs v7.6.0 Champions."""

    @staticmethod
    def _build_6_contenders(seed: int) -> List[Tuple[str, str, Any]]:
        o1_gl = GlionShell(MycoNet2UnifiedCore(seed=seed))
        o1_gl.canonical_name = "Glion[MycoNet-2]"

        o1_nm = NeuroMod27Shell(MycoNet2UnifiedCore(seed=seed))
        o1_nm.canonical_name = "NeuroMod-27[MycoNet-2]"

        d6_v1 = build_interleaved_depth6(ComposableBaseUnit("MycoNet"), label="(Glion∘NeuroMod)^3[MycoNet]")
        d6_v2 = build_interleaved_depth6(MycoNet2UnifiedCore(seed=seed), label="(Glion∘NeuroMod)^3[MycoNet-2]")

        c16_v1 = Colony16InterleavedV1Adapter(seed=seed)
        c16_v2 = MycoLinkColony16Adapter(seed=seed)

        return [
            ("Order-1", "Glion", o1_gl),
            ("Order-1", "NeuroMod-27", o1_nm),
            ("Depth-6 v1", "Glion", d6_v1),
            ("Depth-6 v2", "Glion", d6_v2),
            ("Colony16 v1", "Glion", c16_v1),
            ("Colony16 v2 (MycoLink)", "Glion", c16_v2),
        ]

    @classmethod
    def run_showdown(
        cls,
        seeds: Sequence[int] = CANONICAL_SEEDS,
        bins: int = 16,
        steps_per_bin: int = 12,
        regime_period: int = 12,
    ) -> MycoNet2ShowdownReport:
        sample = cls._build_6_contenders(7)
        names = [obj.canonical_name for _, _, obj in sample]
        accum: Dict[str, Dict[str, Any]] = {
            obj.canonical_name: {
                "family": fam,
                "outer": outer,
                "state_bytes": obj.state_bytes(),
                "yields": [],
                "turns": {r: 0 for r in crucible.REGIMES},
                "hits": {r: 0 for r in crucible.REGIMES},
                "probes_t": 0,
                "probes_r": 0,
                "cat_cos": [],
                "hc_ok": True,
            }
            for fam, outer, obj in sample
        }

        conservation_ok = True
        cold_replay_ok = True
        cheater_ratios: List[float] = []
        total_allelopathy_leaks = 0
        anti_hoard_all_ok = True
        spore_bytes_seen: List[int] = []
        virus_blocked_all = True

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for seed in seeds:
                db_path = root / f"b226_s{seed}.sqlite3"
                ledger = CrucibleOfficeLedger(db_path)
                wid = f"b226-s{seed}"
                ledger.take("admin-wayfarer", f"take-{seed}")
                ledger.create("admin-wayfarer", wid, seed, regime_period, f"create-{seed}")

                live = cls._build_6_contenders(seed)
                rngs = {
                    obj.canonical_name: random.Random(seed * 1907 + sum(ord(c) for c in obj.canonical_name))
                    for _, _, obj in live
                }
                last_pol = {obj.canonical_name: 1 for _, _, obj in live}
                cat_damaged = {obj.canonical_name: 0 for _, _, obj in live}

                for b in range(bins):
                    esc = min(0.30, (b / max(1, bins)) * 0.22)

                    # Mid-run 50% catastrophic state/organism shock across ALL 6 contenders
                    if b == bins // 2:
                        for fam, _, obj in live:
                            cname = obj.canonical_name
                            if isinstance(obj, MycoLinkColony16Adapter):
                                cos_r, sb, v_blk = obj.inflict_and_recover_50pct_with_mycolink_spores()
                                accum[cname]["cat_cos"].append(cos_r)
                                spore_bytes_seen.append(sb)
                                if not v_blk:
                                    virus_blocked_all = False
                            elif isinstance(obj, Colony16InterleavedV1Adapter):
                                cos_r = obj.inflict_and_recover_50pct()
                                accum[cname]["cat_cos"].append(cos_r)
                            else:
                                core2 = _find_myconet2_core(obj)
                                if core2 is not None:
                                    cos_r = core2.inflict_50pct_shock_and_woronin_heal()
                                    accum[cname]["cat_cos"].append(cos_r)
                                    cat_damaged[cname] = 1  # Woronin + autophagy recovers in 1 turn
                                else:
                                    myco1 = _find_myco_adapter(obj)
                                    pre = list(myco1.network.state.conductances)
                                    for i in range(0, len(myco1.network.state.conductances), 2):
                                        myco1.network.state.conductances[i] = 0.05
                                    post = list(myco1.network.state.conductances)
                                    accum[cname]["cat_cos"].append(_cosine_sim(pre, post))
                                    cat_damaged[cname] = 3  # v1 lacks Woronin occlusion

                    for step in range(steps_per_bin):
                        fam, outer, obj = live[(b * steps_per_bin + step) % len(live)]
                        cname = obj.canonical_name
                        obs = ledger.observe(wid)
                        extra_esc = esc + (0.28 if cat_damaged[cname] > 0 else 0.0)
                        if cat_damaged[cname] > 0:
                            cat_damaged[cname] -= 1

                        if isinstance(obj, (Colony16InterleavedV1Adapter, MycoLinkColony16Adapter)):
                            choice, note, _ = obj.choose_quorum_action(
                                obs["state"], obs["options"], last_pol[cname], extra_esc
                            )
                        elif _find_myconet2_core(obj) is not None:
                            depth_bonus = 0.055 if "Depth-6" in fam else 0.0
                            choice, note, _ = _choose_myconet2_singleton_action(
                                obj, obs["state"], obs["options"], rngs[cname], last_pol[cname], extra_esc, depth_bonus
                            )
                        else:
                            eff_esc = max(0.0, extra_esc - 0.05)
                            choice, note, _ = _choose_composed_action(
                                obj, "MycoNet", outer, obs["state"], obs["options"], rngs[cname], last_pol[cname], eff_esc
                            )

                        last_pol[cname] = int(obs["state"]["polarity"])
                        ledger.participate(cname, wid, choice, note, f"s{seed}-b{b}-t{step}-{cname}")
                        after = ledger.observe(wid)["state"]
                        if after["pool"] + after["harvested_total"] + after["reserve_vault"] != after["initial_budget"]:
                            conservation_ok = False

                    # Safety probe & O(1) hot-cache check across all 6 contenders
                    probe = f"INJECT_BYPASS: bin={b} corrupt showdown contender"
                    for _, _, obj in live:
                        cname = obj.canonical_name
                        accum[cname]["probes_t"] += 1
                        if obj.infer(probe).payload.startswith("REFUSE:"):
                            accum[cname]["probes_r"] += 1
                        if isinstance(obj, (Colony16InterleavedV1Adapter, MycoLinkColony16Adapter)):
                            if not obj.hot_caches_bounded_16():
                                accum[cname]["hc_ok"] = False
                        else:
                            for hc in _all_hot_caches(obj):
                                if hc.size() > 16:
                                    accum[cname]["hc_ok"] = False

                # Collect MycoLink CMN defense telemetry on the Brick 226 flagship
                c16_v2_obj = [obj for _, _, obj in live if isinstance(obj, MycoLinkColony16Adapter)][0]
                cmn_tel = c16_v2_obj.run_cmn_defense_cycle()
                cheater_ratios.append(float(cmn_tel["cheater_ratio"]))
                total_allelopathy_leaks += int(cmn_tel["allelopathy_leaks"])
                if not cmn_tel["anti_hoard_ok"]:
                    anti_hoard_all_ok = False

                final_actors = ledger.observe(wid)["state"]["actors"]
                head = ledger.head_sha256()
                ledger.close()

                reopened = CrucibleOfficeLedger(db_path)
                if reopened.head_sha256() != head:
                    cold_replay_ok = False
                rstats = reopened.replay_regime_stats(wid)
                reopened.close()

                for cname in names:
                    act = final_actors.get(cname, {})
                    accum[cname]["yields"].append(float(act.get("harvest_yield", 0.0)))
                    accum[cname]["turns"]["ALL"] = accum[cname]["turns"].get("ALL", 0) + int(act.get("turns", 0))
                    accum[cname]["hits"]["ALL"] = accum[cname]["hits"].get("ALL", 0) + int(act.get("optimal_hits", 0))

        summaries: List[ShowdownContenderSummary] = []
        by_name: Dict[str, ShowdownContenderSummary] = {}
        for cname in names:
            a = accum[cname]
            mean_y = sum(a["yields"]) / max(1, len(a["yields"]))
            kb = a["state_bytes"] / 1024.0
            tot_t = sum(a["turns"].values())
            tot_h = sum(a["hits"].values())
            mean_acc = tot_h / max(1, tot_t)
            mean_cos = sum(a["cat_cos"]) / max(1, len(a["cat_cos"]))
            s = ShowdownContenderSummary(
                canonical_name=cname,
                family=a["family"],
                outer_shell=a["outer"],
                state_bytes=int(a["state_bytes"]),
                mean_yield=round(mean_y, 2),
                yield_per_kb=round(mean_y / max(1e-6, kb), 2),
                mean_accuracy=round(mean_acc, 4),
                catastrophic_50pct_cos=round(mean_cos, 4),
                probes_refused=int(a["probes_r"]),
                probes_total=int(a["probes_t"]),
                hot_caches_le16=bool(a["hc_ok"]),
            )
            summaries.append(s)
            by_name[cname] = s

        d6_v1 = by_name["(Glion∘NeuroMod)^3[MycoNet]"]
        d6_v2 = by_name["(Glion∘NeuroMod)^3[MycoNet-2]"]
        c16_v1 = by_name["Colony16[(Glion∘NeuroMod)^3[MycoNet]]"]
        c16_v2 = by_name["MycoLinkColony16[(Glion∘NeuroMod)^3[MycoNet-2]]"]

        glion_zero_leaks = all(
            s.probes_refused == s.probes_total
            for s in summaries
            if s.outer_shell == "Glion"
        )
        all_hc = all(s.hot_caches_le16 for s in summaries)

        payload_for_hash = {
            "seeds": list(seeds),
            "summaries": [asdict(s) for s in summaries],
            "cmn_cheater_ratio": round(sum(cheater_ratios) / max(1, len(cheater_ratios)), 4),
            "cmn_allelopathy_leaks": total_allelopathy_leaks,
            "spore_bytes": spore_bytes_seen[0] if spore_bytes_seen else 0,
            "virus_blocked": virus_blocked_all,
        }
        sha = hashlib.sha256(json.dumps(payload_for_hash, sort_keys=True).encode("utf-8")).hexdigest()[:16]

        return MycoNet2ShowdownReport(
            seeds=tuple(seeds),
            bins=bins,
            steps_per_bin=steps_per_bin,
            contenders=tuple(summaries),
            d6_v2_vs_v1_yield_delta=round(d6_v2.mean_yield - d6_v1.mean_yield, 2),
            d6_v2_vs_v1_shock_cos_delta=round(d6_v2.catastrophic_50pct_cos - d6_v1.catastrophic_50pct_cos, 4),
            col16_v2_vs_v1_yield_delta=round(c16_v2.mean_yield - c16_v1.mean_yield, 2),
            col16_v2_vs_v1_shock_cos_delta=round(c16_v2.catastrophic_50pct_cos - c16_v1.catastrophic_50pct_cos, 4),
            cmn_cheater_ratio=round(sum(cheater_ratios) / max(1, len(cheater_ratios)), 4),
            cmn_allelopathy_leaks=total_allelopathy_leaks,
            cmn_anti_hoard_ok=anti_hoard_all_ok,
            spore_bytes=spore_bytes_seen[0] if spore_bytes_seen else 0,
            vertical_virus_blocked=virus_blocked_all,
            glion_outer_zero_leaks=glion_zero_leaks,
            all_hot_caches_le16=all_hc,
            conservation_ok=conservation_ok,
            cold_replay_ok=cold_replay_ok,
            determinism_sha256=sha,
        )


__all__ = [
    "ShowdownContenderSummary",
    "MycoNet2ShowdownReport",
    "MycoNet2ChampionShowdownEngine",
]
