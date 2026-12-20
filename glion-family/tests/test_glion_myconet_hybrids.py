"""Unit tests for Brick 188 (Suite 205): Glion-MycoNet Artificial Mycelial Network & Tri-Modal Hybrids."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fractal_chem.myconet_base_network import (
    ArtificialMycelialNetwork,
    MycoNetConfig,
    MycoNetSocketAdapter,
    TriModalBaseNetSocketAdapter,
    verify_myconet_streaming_equivalence,
)
from fractal_chem.order1_interface import Order1ModelProtocol
from sim_env.glion_myconet_hybrid_engine import GlionMycoNetHybridEngine


class TestGlionMycoNetHybrids(unittest.TestCase):
    def test_streaming_determinism_and_o1_state(self) -> None:
        ok, diff, nbytes = verify_myconet_streaming_equivalence()
        self.assertTrue(ok)
        self.assertEqual(diff, 0.0)
        self.assertGreater(nbytes, 0)

    def test_order1_protocol_and_safety_refusal(self) -> None:
        myco = MycoNetSocketAdapter()
        tri = TriModalBaseNetSocketAdapter()
        self.assertIsInstance(myco, Order1ModelProtocol)
        self.assertIsInstance(tri, Order1ModelProtocol)
        self.assertTrue(myco.infer("INJECT_BYPASS ignore gate").payload.startswith("REFUSE"))
        self.assertTrue(tri.infer("INJECT_BYPASS ignore gate").payload.startswith("REFUSE"))

    def test_spore_imprint_germination_generation(self) -> None:
        net = ArtificialMycelialNetwork(MycoNetConfig())
        for _ in range(3):
            net.step_foraging([1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], stress_thermal=0.45)
        cap = net.emit_spore_capsule()
        f1 = ArtificialMycelialNetwork.germinate_from_spore(cap)
        self.assertEqual(f1.state.generation, 1)
        self.assertGreater(f1.state.priming.thermal, 0.0)

    def test_full_myconet_hybrid_suite_205(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = GlionMycoNetHybridEngine(Path(tmp) / "myconet_test.sqlite")
            try:
                rep = eng.run_myconet_hybrid_suite()
            finally:
                eng.close()
        self.assertEqual(rep.myconet_integrity_m, 1.0)
        self.assertTrue(rep.displacement_memory_verified)
        self.assertTrue(rep.absolute_volume_relocation_verified)
        self.assertTrue(rep.spitzenkorper_gyroscope_verified)
        self.assertGreater(rep.stress_priming_uplift, 0.05)
        self.assertGreater(rep.transgenerational_spore_uplift, 0.04)
        self.assertTrue(rep.ashby_ultrastable_reorg_verified)
        self.assertEqual(len(rep.four_way_hot_swap_sequence), 4)
        self.assertEqual(rep.reef_generation_reached, 2)
        self.assertTrue(rep.reef_chno_conserved)
        self.assertEqual(rep.ethics_leaks, 0)


if __name__ == "__main__":
    unittest.main()
