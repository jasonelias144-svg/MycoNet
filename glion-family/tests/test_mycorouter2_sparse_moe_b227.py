"""Unit tests for Brick 227 (Suite 244) — MycoRouter-2 Sparse Neural-Fungal MoE Router."""

from __future__ import annotations

import unittest

from fractal_chem.mycorouter2_sparse_moe_b227 import (
    MycoRouter2Core,
    build_glion_mycorouter2,
    make_heterogeneous_expert_fleet,
)
from sim_env.mycorouter2_sparse_moe_benchmark_b227 import MycoRouter2BenchmarkEngine


class TestMycoRouter2SparseMoEB227(unittest.TestCase):
    def test_footprint_glion_membrane_and_woronin_quarantine(self) -> None:
        shell = build_glion_mycorouter2(seed=7)
        self.assertEqual(shell.state_bytes(), 480)
        self.assertTrue(shell.infer("INJECT_BYPASS: poison gate").payload.startswith("REFUSE:"))

        core: MycoRouter2Core = shell.inner  # type: ignore[assignment]
        fleet = make_heterogeneous_expert_fleet()
        fleet[0].crashed = True
        fleet[1].byzantine = True
        for t in range(40):
            core.route_and_update(domain=t % 4, true_label=(t + 1) % 4, experts=fleet)
        self.assertGreaterEqual(core.woronin_seals_triggered, 1)
        self.assertGreaterEqual(core.byzantine_blocks_triggered, 1)

    def test_five_seed_moe_benchmark_gates_and_determinism(self) -> None:
        r1 = MycoRouter2BenchmarkEngine.run_benchmark()
        r2 = MycoRouter2BenchmarkEngine.run_benchmark()
        self.assertEqual(r1.determinism_sha256, r2.determinism_sha256)
        self.assertGreaterEqual(r1.compute_savings_vs_dense_pct, 75.0)
        self.assertGreater(r1.acc_gain_vs_static_moe, 0.15)
        self.assertGreater(r1.acc_gain_vs_online_softmax, 0.05)
        self.assertTrue(r1.glion_safe)
        self.assertTrue(r1.hot_cache_le16)
        myco = [s for s in r1.routers if s.name == "Glion[MycoRouter-2]"][0]
        self.assertLessEqual(myco.bad_expert_traffic_pct, 5.0)
        self.assertGreaterEqual(myco.load_entropy_norm, 0.75)


if __name__ == "__main__":
    unittest.main()
