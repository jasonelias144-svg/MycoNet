"""Unit tests for Brick 229 (Suite 246) — 4-Biome, 32-Expert Federated MycoRouter-2.2."""

from __future__ import annotations

import unittest

from fractal_chem.mycorouter22_federated_b229 import FederatedMycoRouterCluster
from sim_env.mycorouter22_federated_benchmark_b229 import FederatedMycoRouterBenchmarkEngine


class TestFederatedMycoRouterB229(unittest.TestCase):
    def test_federated_cluster_security_and_preemptive_immunization(self) -> None:
        cl = FederatedMycoRouterCluster(seed=7, federated=True)
        self.assertEqual(cl.total_router_bytes(), 2176)
        self.assertTrue(cl.verify_glion_membranes())
        self.assertTrue(cl.hot_caches_bounded_16())
        cl.probe_rogue_router_attack(tick=0)
        self.assertEqual(cl.allelopathy_leaks, 0)
        self.assertEqual(cl.rogue_spores_blocked, 1)

        # Crash slot 3 in reef -> should trigger reflex alert + pre-emptively immunize jungle, vent, island!
        cl.fleets["reef"][3].crashed = True
        for t in range(30):
            cl.route_biome_tick("reef", domain=3, true_label=t % 4)
        self.assertGreaterEqual(cl.reflex_alerts_broadcast, 1)
        self.assertGreaterEqual(cl.preemptive_immunizations, 3)
        self.assertEqual(cl.total_healthy_experts(), 32)

    def test_five_seed_federated_benchmark_gates_and_determinism(self) -> None:
        r1 = FederatedMycoRouterBenchmarkEngine.run_benchmark()
        r2 = FederatedMycoRouterBenchmarkEngine.run_benchmark()
        self.assertEqual(r1.determinism_sha256, r2.determinism_sha256)
        self.assertGreater(r1.bad_traffic_reduction_vs_isolated_pct, 0.0)
        self.assertGreaterEqual(r1.cost_savings_vs_dense_pct, 78.0)
        self.assertGreaterEqual(r1.preemptive_immunizations_mean, 4.0)
        self.assertEqual(r1.allelopathy_leaks_total, 0)
        self.assertGreaterEqual(r1.rogue_spores_blocked_total, 40)
        self.assertTrue(r1.glion_safe)
        self.assertTrue(r1.hot_cache_le16)


if __name__ == "__main__":
    unittest.main()
