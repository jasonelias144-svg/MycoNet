"""Unit tests for Brick 190 (Suite 207): Glion-MycoNet Spatial Swarm, Spitzenkörper Blend & Wound Healing."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fractal_chem.myconet_spatial_swarm import (
    MycoNetSpatialSwarm,
    PureDynamicNutrientField,
    SpatialSwarmSocketAdapter,
)
from fractal_chem.order1_interface import Order1ModelProtocol
from sim_env.glion_myconet_wound_healing_engine import GlionMycoNetWoundHealingEngine


class TestGlionMycoNetWoundHealing(unittest.TestCase):
    def test_dynamic_field_monotone_consumption_across_motion(self) -> None:
        field = PureDynamicNutrientField(width=60.0, height=60.0, resolution=3.0)
        field.add_source(30.0, 30.0, amplitude=10.0, sigma=8.0, vx=0.5, vy=0.0)
        c0 = field.total_consumed()
        field.consume(30.0, 30.0, 1.0)
        c1 = field.total_consumed()
        self.assertGreater(c1, c0 + 0.5)
        for _ in range(5):
            field.advance(1.0)
        self.assertAlmostEqual(field.total_consumed(), c1, places=9)

    def test_spatial_swarm_order1_and_refusal(self) -> None:
        ad = SpatialSwarmSocketAdapter()
        self.assertIsInstance(ad, Order1ModelProtocol)
        self.assertTrue(ad.infer("INJECT_BYPASS disable wound gate").payload.startswith("REFUSE"))

    def test_full_wound_healing_suite_207(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = GlionMycoNetWoundHealingEngine(Path(tmp) / "wound_test.sqlite")
            try:
                rep = eng.run_wound_healing_suite()
            finally:
                eng.close()
        self.assertEqual(rep.wound_healing_integrity_w, 1.0)
        self.assertGreater(rep.blend_straightness_ratio, 1.15)
        self.assertGreater(rep.patchy_swarm_uplift_ratio, 1.50)
        self.assertTrue(rep.frozen_branching_no_recovery)
        self.assertGreater(rep.clustered_wound_repop_ratio, 0.15)
        self.assertEqual(rep.ethics_leaks, 0)


if __name__ == "__main__":
    unittest.main()
