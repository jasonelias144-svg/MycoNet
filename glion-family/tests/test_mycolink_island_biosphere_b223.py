"""Unit tests for Brick 223 (Suite 240): Wayfarer Island Biosphere x MycoLink CMN."""
from __future__ import annotations

import unittest

from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS
from sim_env.wayfarer_mycolink_island_biosphere_b223 import (
    MycoLinkBiosphereBenchmarkEngine,
    MycoLinkIslandBiosphereWorld,
)


class TestMycoLinkIslandBiosphereB223(unittest.TestCase):
    def test_wired_outperforms_isolated_on_seed42(self) -> None:
        wired = MycoLinkIslandBiosphereWorld(seed=42, enable_mycolink=True).run_episode(ticks=48)
        iso = MycoLinkIslandBiosphereWorld(seed=42, enable_mycolink=False).run_episode(ticks=48)
        self.assertGreater(wired["productivity"], iso["productivity"] * 1.5)
        self.assertGreater(wired["bee_hives"], iso["bee_hives"] * 2.0)
        self.assertEqual(wired["allelopathy_leaks"], 0)
        self.assertTrue(wired["blight_quarantined_and_detoured"])

    def test_5seed_benchmark(self) -> None:
        rep = MycoLinkBiosphereBenchmarkEngine.run_benchmark(seeds=CANONICAL_SEEDS)
        self.assertGreaterEqual(rep.wired_vs_isolated_productivity_ratio, 1.5)
        self.assertGreaterEqual(rep.wired_vs_isolated_seedling_ratio, 5.0)
        self.assertTrue(rep.cheater_throttled_ok)
        self.assertTrue(rep.anti_hoarding_ok)
        self.assertTrue(rep.allelopathy_zero_leaks_ok)
        self.assertTrue(rep.blight_quarantined_and_detoured_ok)
        self.assertTrue(rep.day_night_cross_phase_sync_ok)
        self.assertTrue(rep.glion_wrapped_safety_ok)
        self.assertTrue(rep.hot_caches_bounded_16)


if __name__ == "__main__":
    unittest.main()
