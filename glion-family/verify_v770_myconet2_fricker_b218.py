#!/usr/bin/env python3
"""Brick 218 (Suite 235): MycoNet-2 (`AdaptiveMycelialNet`) — Fricker–Boddy–Nakagaki–Bebber (2009) Verification."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from sim_env.myconet2_fricker_benchmark_b218 import MycoNet2FrickerBenchmarkEngine
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS


def main() -> None:
    rep = MycoNet2FrickerBenchmarkEngine.run_fricker_benchmark(seeds=CANONICAL_SEEDS, adapt_steps=35)
    assert rep.material_conserved, "Material budget conservation failed"
    assert rep.glion_wrapped_safety_ok, "Glion[MycoNet-2] PreActionGate safety check failed"
    assert rep.hot_caches_bounded_16, "Nested hot-cache exceeded max_entries=16"
    assert rep.myconet2_eff_vs_dt > rep.uniform_eff_vs_dt, "MycoNet-2 failed to beat iso-cost Uniform fungal efficiency"
    assert rep.myconet2_eff_vs_dt > rep.mst_eff_vs_dt, "MycoNet-2 failed to beat iso-cost MST efficiency"
    assert 0.10 <= rep.mean_alpha <= 0.26, f"Meshedness alpha out of biological window: {rep.mean_alpha:.3f}"
    assert rep.myconet2_grazing_connected > rep.uniform_grazing_connected, "MycoNet-2 failed to beat Uniform under 40% grazing"
    assert rep.myconet2_grazing_connected > rep.mst_grazing_connected, "MycoNet-2 failed to beat MST under 40% grazing"
    assert rep.myconet2_grazing_connected > rep.dt_grazing_connected, "MycoNet-2 failed to beat DT under 40% grazing"
    assert rep.myconet2_ft_over_tl > rep.mst_ft_over_tl, "MycoNet-2 failed to beat MST on FT/TL"
    assert rep.mean_r_sync >= 0.65, f"Expected 3-domain pulsatile synchronization >= 0.65, got {rep.mean_r_sync:.3f}"

    print(
        f"PASS [Brick 218 / Suite 235 — MycoNet-2 (Fricker–Boddy–Nakagaki–Bebber Adaptive Biological Network)]: "
        f"E/E_DT=(MycoNet2={rep.myconet2_eff_vs_dt:.2f}x vs Uniform={rep.uniform_eff_vs_dt:.2f}x vs MST={rep.mst_eff_vs_dt:.2f}x), "
        f"alpha={rep.mean_alpha:.3f}, R_sync={rep.mean_r_sync:.3f} (shift={rep.mean_phase_shift_rad:.2f}rad), "
        f"grazing40_connected=(MycoNet2={rep.myconet2_grazing_connected:.3f} vs Uni={rep.uniform_grazing_connected:.3f} vs DT={rep.dt_grazing_connected:.3f} vs MST={rep.mst_grazing_connected:.3f}), "
        f"sprouts={rep.mean_sprouted_tangential:.1f}, FT/TL=(MycoNet2={rep.myconet2_ft_over_tl:.4f} vs MST={rep.mst_ft_over_tl:.4f}), "
        f"mat_conserved=True, glion_safe=True, hot_cache_le16=True, sha={rep.report_sha256}"
    )


if __name__ == "__main__":
    main()
