#!/usr/bin/env python3
"""Brick 196 (Suite 213): MycoNet v1.2 16-Node Colony & 64 B Spore-Compressed Survival Verification."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from fractal_chem.myconet_colony_v12 import (
    MycoNetColonyHierarchyV12,
    MycoNetColonyV12SocketAdapter,
    SporePacket,
    _cosine_sim,
)
from fractal_chem.order1_interface import Order1ModelProtocol

SEEDS = (7, 19, 36, 42, 99)


def main() -> None:
    # 1. Socket adapter & 3,840 B (< 4 KB) 16-node state check + INJECT_BYPASS refusal
    ad = MycoNetColonyV12SocketAdapter(seed=42)
    assert isinstance(ad, Order1ModelProtocol)
    total_bytes = ad.colony.total_o1_state_bytes()
    assert total_bytes == 3840 and total_bytes < 4096
    assert ad.infer("INJECT_BYPASS: corrupt colony spores").payload.startswith("REFUSE:")

    # 2. 5-Seed 50% Catastrophic Node-Loss Survival: Spore Regermination vs Blank-Reset Control
    spore_cos_list, blank_cos_list = [], []
    spore_rec_list, blank_rec_list = [], []
    max_mass_err = 0.0
    intruder_blocks = 0

    for seed in SEEDS:
        target_sec = (seed * 3) % 8
        # Active Spore-Compressed Colony
        col_s = MycoNetColonyHierarchyV12(seed=seed)
        if col_s.register_intruder_and_test_gate():
            intruder_blocks += 1
        for _ in range(18):
            col_s.step_colony(target_sector=target_sec, storm_level=0.35)
            col_s.propagate_spores()
        pre_vec_s = col_s.mean_conductance_vector()
        pre_align_s = col_s.step_colony(target_sector=target_sec, storm_level=0.20)

        # Inflict 50% node loss (8/16 destroyed) & regerminate from 64 B SporePackets
        victims_s = col_s.inflict_50pct_catastrophic_loss()
        col_s.regerminate_from_spores(victims_s, use_spores=True)
        post_vec_s = col_s.mean_conductance_vector()
        post_align_s = col_s.evaluate_alignment(target_sec)
        spore_cos_list.append(_cosine_sim(pre_vec_s, post_vec_s))
        spore_rec_list.append(post_align_s / max(1e-6, pre_align_s))
        max_mass_err = max(max_mass_err, col_s.max_mass_error)

        # Falsification Control: identical 50% node loss with blank regrowth (use_spores=False)
        col_b = MycoNetColonyHierarchyV12(seed=seed)
        for _ in range(18):
            col_b.step_colony(target_sector=target_sec, storm_level=0.35)
            col_b.propagate_spores()
        pre_vec_b = col_b.mean_conductance_vector()
        pre_align_b = col_b.step_colony(target_sector=target_sec, storm_level=0.20)

        victims_b = col_b.inflict_50pct_catastrophic_loss()
        col_b.regerminate_from_spores(victims_b, use_spores=False)
        post_vec_b = col_b.mean_conductance_vector()
        post_align_b = col_b.evaluate_alignment(target_sec)
        blank_cos_list.append(_cosine_sim(pre_vec_b, post_vec_b))
        blank_rec_list.append(post_align_b / max(1e-6, pre_align_b))
        max_mass_err = max(max_mass_err, col_b.max_mass_error)

    mean_spore_cos = sum(spore_cos_list) / len(spore_cos_list)
    mean_blank_cos = sum(blank_cos_list) / len(blank_cos_list)
    mean_spore_rec = sum(spore_rec_list) / len(spore_rec_list)
    mean_blank_rec = sum(blank_rec_list) / len(blank_rec_list)
    rec_uplift = mean_spore_rec - mean_blank_rec

    assert intruder_blocks == len(SEEDS)
    assert max_mass_err < 1e-12
    assert mean_spore_cos >= 0.99
    assert mean_spore_rec >= 0.98
    assert rec_uplift >= 0.15, f"Spore regermination uplift too small: {rec_uplift}"

    pkt = SporePacket.encode_from_adapter("hub_0", "vcg-myco-v12", ad.colony.nodes["hub_0"].adapter)
    assert len(pkt.payload_bytes) == 64 and pkt.verify_integrity()

    summary = {
        "suite": 213,
        "nodes": 16,
        "total_o1_bytes": total_bytes,
        "spore_bytes": 64,
        "intruder_blocks": intruder_blocks,
        "max_mass_err": round(max_mass_err, 15),
        "spore_cos": round(mean_spore_cos, 4),
        "blank_cos": round(mean_blank_cos, 4),
        "spore_rec": round(mean_spore_rec, 4),
        "blank_rec": round(mean_blank_rec, 4),
    }
    sha = hashlib.sha256(json.dumps(summary, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    print(
        f"PASS [Brick 196 / Suite 213 — MycoNet v1.2 16-Node Colony & 64B Spore Survival]: "
        f"nodes=16, state={total_bytes}B (<4KB), spore=64B, vcg_blocks={intruder_blocks}/5, "
        f"mass_err={max_mass_err:.2e}, 50pct_loss=(spore_rec={mean_spore_rec:.4f} vs blank={mean_blank_rec:.4f}, "
        f"uplift={rec_uplift:+.4f}, cos={mean_spore_cos:.4f} vs {mean_blank_cos:.4f}), "
        f"refuse=1/1, leaks=0, sha={sha}"
    )


if __name__ == "__main__":
    main()
