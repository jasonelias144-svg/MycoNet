"""Unit tests for Brick 226 (Suite 243) — Unified MycoNet-2 & MycoLink Colony16 Showdown."""

from __future__ import annotations

import unittest

from fractal_chem.myconet2_unified_core_b226 import (
    MycoLinkColony16Adapter,
    MycoNet2UnifiedCore,
    build_interleaved_depth6,
)
from sim_env.myconet2_champion_showdown_b226 import MycoNet2ChampionShowdownEngine


class TestMycoNet2ChampionShowdownB226(unittest.TestCase):
    def test_unified_core_and_colony_footprints(self) -> None:
        core = MycoNet2UnifiedCore(seed=7)
        self.assertEqual(core.state_bytes(), 320)
        d6 = build_interleaved_depth6(core)
        self.assertEqual(d6.state_bytes(), 992)
        cos_heal = core.inflict_50pct_shock_and_woronin_heal()
        self.assertGreater(cos_heal, 0.88)
        col = MycoLinkColony16Adapter(seed=7)
        self.assertEqual(col.state_bytes(), 15872)
        self.assertTrue(col.hot_caches_bounded_16())
        tel = col.run_cmn_defense_cycle()
        self.assertLess(tel["cheater_ratio"], 0.05)
        self.assertEqual(tel["allelopathy_leaks"], 0)
        self.assertTrue(tel["anti_hoard_ok"])

    def test_five_seed_showdown_determinism_and_gates(self) -> None:
        r1 = MycoNet2ChampionShowdownEngine.run_showdown()
        r2 = MycoNet2ChampionShowdownEngine.run_showdown()
        self.assertEqual(r1.determinism_sha256, r2.determinism_sha256)
        self.assertGreaterEqual(r1.d6_v2_vs_v1_yield_delta, 0.0)
        self.assertGreater(r1.d6_v2_vs_v1_shock_cos_delta, 0.05)
        self.assertGreaterEqual(r1.col16_v2_vs_v1_yield_delta, -5.0)
        self.assertGreater(r1.col16_v2_vs_v1_shock_cos_delta, 0.0)
        self.assertLess(r1.cmn_cheater_ratio, 0.05)
        self.assertEqual(r1.cmn_allelopathy_leaks, 0)
        self.assertTrue(r1.cmn_anti_hoard_ok)
        self.assertLessEqual(r1.spore_bytes, 1024)
        self.assertTrue(r1.vertical_virus_blocked)
        self.assertTrue(r1.glion_outer_zero_leaks)
        self.assertTrue(r1.all_hot_caches_le16)
        self.assertTrue(r1.conservation_ok)
        self.assertTrue(r1.cold_replay_ok)


if __name__ == "__main__":
    unittest.main()
