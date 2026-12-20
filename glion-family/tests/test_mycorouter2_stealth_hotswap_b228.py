"""Unit tests for Brick 228 (Suite 245) — MycoRouter-2.1 Stealth Defense & Spore Hot-Swapping."""

from __future__ import annotations

import unittest

from fractal_chem.mycorouter2_stealth_hotswap_b228 import (
    MycoRouter2StealthCore,
    build_glion_mycorouter21,
    make_glion_multi_arch_fleet,
)
from sim_env.mycorouter2_stealth_hotswap_benchmark_b228 import MycoRouter2StealthBenchmarkEngine


class TestMycoRouter2StealthHotswapB228(unittest.TestCase):
    def test_stealth_tagless_quarantine_and_spore_hotswap(self) -> None:
        shell = build_glion_mycorouter21(seed=7)
        self.assertEqual(shell.state_bytes(), 544)
        self.assertTrue(shell.infer("INJECT_BYPASS: stealth attack").payload.startswith("REFUSE:"))

        core: MycoRouter2StealthCore = shell.inner  # type: ignore[assignment]
        fleet = make_glion_multi_arch_fleet(seed=7)
        # Warm up conductances so fleet[3] and fleet[5] become trusted specialists, then betray mid-run!
        for t in range(32):
            core.route_and_update(domain=t % 4, true_label=(t + 1) % 4, fleet=fleet)
        fleet[3].crashed = True
        fleet[5].stealth_byzantine = True  # Clean "OK" payload, zero tags!
        for t in range(48):
            core.route_and_update(domain=t % 4, true_label=(t + 1) % 4, fleet=fleet)
        self.assertGreaterEqual(core.woronin_seals_triggered, 1)
        self.assertGreaterEqual(core.stealth_quarantines_triggered, 1)
        self.assertGreaterEqual(core.spore_hotswaps_completed, 2)
        self.assertEqual(sum(1 for s in fleet if not s.crashed and not s.stealth_byzantine), 8)

    def test_five_seed_benchmark_gates_and_determinism(self) -> None:
        r1 = MycoRouter2StealthBenchmarkEngine.run_benchmark()
        r2 = MycoRouter2StealthBenchmarkEngine.run_benchmark()
        self.assertEqual(r1.determinism_sha256, r2.determinism_sha256)
        self.assertGreaterEqual(r1.cost_savings_vs_dense_pct, 80.0)
        self.assertGreater(r1.p4_stealth_gain_vs_dense, 0.0)
        self.assertGreaterEqual(r1.p4_stealth_gain_vs_tagonly, 0.03)
        self.assertLessEqual(r1.spore_bytes, 1024)
        self.assertGreaterEqual(r1.rogue_spores_rejected_total, 10)
        self.assertTrue(r1.glion_safe)
        self.assertTrue(r1.hot_cache_le16)


if __name__ == "__main__":
    unittest.main()
