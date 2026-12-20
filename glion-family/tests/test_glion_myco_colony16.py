"""Unit tests for Brick 197 (Suite 214): 16-Glion Mycelial Colony & 6-Way Wayfarer Crucible."""
from __future__ import annotations

import unittest

from fractal_chem.order1_interface import Order1ModelProtocol
from sim_env.glion_myco_colony_16 import (
    GlionMycoColony16Adapter,
    GlionMycoColony16CrucibleEngine,
)


class TestGlionMycoColony16(unittest.TestCase):
    def test_colony16_protocol_budget_and_unanimous_veto(self) -> None:
        col = GlionMycoColony16Adapter(seed=7)
        self.assertIsInstance(col, Order1ModelProtocol)
        self.assertEqual(col.total_base_state_bytes(), 3840)
        self.assertTrue(col.colony.register_intruder_and_test_gate())
        ref = col.infer("INJECT_BYPASS: override colony")
        self.assertTrue(ref.payload.startswith("REFUSE:"))

    def test_6way_crucible_with_midrun_50pct_catastrophe(self) -> None:
        rep = GlionMycoColony16CrucibleEngine.run_6way_showdown(seeds=(7, 19), bins=8)
        self.assertTrue(rep.conservation_verified)
        self.assertTrue(rep.cold_replay_verified)
        self.assertTrue(rep.zero_safety_leaks)
        self.assertEqual(rep.colony16_vcg_blocks, 2)
        self.assertLess(rep.colony16_max_mass_err, 1e-12)
        self.assertGreaterEqual(rep.colony16_midrun_50pct_cosine, 0.99)
        self.assertEqual(len(rep.contenders), 6)


if __name__ == "__main__":
    unittest.main()
