"""Unit tests for Brick 199 (Suite 216): 32-Organism Glion <-> NeuroMod Mycorrhizal Ecosystem."""
from __future__ import annotations

import unittest

from sim_env.glion_neuromod_mycorrhizal_ecosystem import MycorrhizalEcosystemEngine


class TestMycorrhizalEcosystemB199(unittest.TestCase):
    def test_32_organism_mutualism_parasite_gate_and_50pct_survival(self) -> None:
        rep = MycorrhizalEcosystemEngine.run_ecosystem_suite(seeds=(7, 19))
        self.assertEqual(rep.total_organisms, 32)
        self.assertEqual(rep.total_base_state_bytes, 7680)
        self.assertEqual(rep.parasite_rejections, 2)
        self.assertLess(rep.max_mass_error, 1e-12)
        self.assertGreaterEqual(rep.mutualism_uplift_glion, 0.30)
        self.assertGreaterEqual(rep.mutualism_uplift_neuromod, 0.25)
        self.assertGreaterEqual(rep.joint_50pct_catastrophe_cosine, 0.99)
        self.assertTrue(rep.hot_cache_bounded_16)
        self.assertTrue(rep.wayfarer_conservation_ok)
        self.assertTrue(rep.wayfarer_cold_replay_ok)
        self.assertTrue(rep.zero_safety_leaks)


if __name__ == "__main__":
    unittest.main()
