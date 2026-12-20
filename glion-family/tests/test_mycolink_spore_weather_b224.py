"""Unit tests for Brick 224 (Suite 241): MycoSpore DNA + Dynamic Island Wind/Weather + CAT-Fusion."""
from __future__ import annotations

import unittest

from fractal_chem.mycolink_spore_weather_b224 import (
    MAX_SPORE_BYTES,
    SporeDispersalBiosphereEngine,
)
from sim_env.wayfarer_basenet_benchmark_engine import CANONICAL_SEEDS
from sim_env.wayfarer_mycolink_spore_weather_benchmark_b224 import MycoSporeWeatherBenchmarkEngine


class TestMycoSporeWeatherB224(unittest.TestCase):
    def test_spore_colonization_recovery_and_vcg(self) -> None:
        wired = SporeDispersalBiosphereEngine(seed=42, enable_wind_and_spores=True).run_episode(ticks=48)
        calm = SporeDispersalBiosphereEngine(seed=42, enable_wind_and_spores=False).run_episode(ticks=48)
        self.assertLessEqual(wired["max_spore_bytes"], MAX_SPORE_BYTES)
        self.assertGreaterEqual(wired["vertical_virus_blocked"], 1)
        self.assertTrue(wired["remote_atoll_colonized"])
        self.assertFalse(calm["remote_atoll_colonized"])
        self.assertTrue(wired["disaster_recovered"])
        self.assertFalse(calm["disaster_recovered"])
        self.assertGreaterEqual(wired["cat_fusions_succeeded"], 2)
        self.assertGreaterEqual(wired["rogue_vcg_fusions_rejected"], 1)

    def test_5seed_benchmark(self) -> None:
        rep = MycoSporeWeatherBenchmarkEngine.run_benchmark(seeds=CANONICAL_SEEDS)
        self.assertTrue(rep.spore_compact_le_1kb_ok)
        self.assertTrue(rep.vertical_mycovirus_blocked_ok)
        self.assertTrue(rep.remote_atoll_colonized_all_ok)
        self.assertTrue(rep.disaster_recovered_all_ok)
        self.assertTrue(rep.cat_fusion_and_rogue_vcg_reject_ok)
        self.assertTrue(rep.glion_wrapped_safety_ok)
        self.assertTrue(rep.hot_caches_bounded_16)


if __name__ == "__main__":
    unittest.main()
