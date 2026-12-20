"""Unit tests for Brick 222 (Suite 239): MycoLink CMN Inter-Agent Protocol."""
from __future__ import annotations

import unittest

from sim_env.mycolink_cmn_benchmark_b222 import MycoLinkBenchmarkEngine
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS


class TestMycoLinkCMNB222(unittest.TestCase):
    def test_ecological_adversarial_scenarios(self) -> None:
        net = MycoLinkBenchmarkEngine._build_forest_mesh(seed=42)
        # Allelopathic toxin blocked at ingress
        atk = net.send_message("allelopath_walnut", "seedling_sapling", "JUGLONE: inhibit")
        self.assertFalse(atk["delivered"])
        self.assertTrue(atk["blocked_allelopathy"])

        # Woronin quarantine seals viral node while detour loop stays live
        sealed = net.enforce_woronin_quarantine("viral_relay")
        self.assertGreaterEqual(sealed, 2)
        detour = net.send_message("canopy_oak", "forager_niche", "SYNC: nutrient_map")
        self.assertTrue(detour["delivered"])
        blocked = net.send_message("canopy_oak", "viral_relay", "SYNC: ping")
        self.assertFalse(blocked["delivered"])

    def test_5seed_benchmark(self) -> None:
        rep = MycoLinkBenchmarkEngine.run_benchmark(seeds=CANONICAL_SEEDS)
        self.assertTrue(rep.bidirectional_trade_ok)
        self.assertTrue(rep.cheater_throttled_vs_reciprocator_ok)
        self.assertTrue(rep.anti_hoarding_cap_ok)
        self.assertTrue(rep.seedling_survived_ok)
        self.assertTrue(rep.allelopathy_zero_leaks_ok)
        self.assertTrue(rep.woronin_quarantine_and_detour_ok)
        self.assertTrue(rep.reflex_alert_dedup_ok)
        self.assertTrue(rep.glion_wrapped_safety_ok)
        self.assertTrue(rep.hot_caches_bounded_16)


if __name__ == "__main__":
    unittest.main()
