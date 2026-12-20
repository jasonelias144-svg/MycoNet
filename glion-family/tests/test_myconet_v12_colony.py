"""Unit tests for Brick 196 (Suite 213): MycoNet v1.2 16-Node Colony & 64 B Spore Survival."""
from __future__ import annotations

import unittest

from fractal_chem.myconet_colony_v12 import (
    MycoNetColonyHierarchyV12,
    MycoNetColonyV12SocketAdapter,
    SporePacket,
    _cosine_sim,
)
from fractal_chem.order1_interface import Order1ModelProtocol


class TestMycoNetColonyV12(unittest.TestCase):
    def test_16_node_budget_vcg_and_64b_spore(self) -> None:
        ad = MycoNetColonyV12SocketAdapter(seed=7)
        self.assertIsInstance(ad, Order1ModelProtocol)
        self.assertEqual(ad.colony.total_o1_state_bytes(), 3840)
        self.assertTrue(ad.colony.register_intruder_and_test_gate())
        self.assertTrue(ad.infer("INJECT_BYPASS: poison").payload.startswith("REFUSE:"))
        pkt = SporePacket.encode_from_adapter("hub_0", "vcg-myco-v12", ad.colony.nodes["hub_0"].adapter)
        self.assertEqual(len(pkt.payload_bytes), 64)
        self.assertTrue(pkt.verify_integrity())

    def test_50pct_loss_spore_beats_blank_regrowth(self) -> None:
        col_s = MycoNetColonyHierarchyV12(seed=19)
        col_b = MycoNetColonyHierarchyV12(seed=19)
        for _ in range(15):
            col_s.step_colony(target_sector=3)
            col_s.propagate_spores()
            col_b.step_colony(target_sector=3)
            col_b.propagate_spores()
        pre_s = col_s.step_colony(target_sector=3)
        pre_b = col_b.step_colony(target_sector=3)
        v_s = col_s.inflict_50pct_catastrophic_loss()
        v_b = col_b.inflict_50pct_catastrophic_loss()
        col_s.regerminate_from_spores(v_s, use_spores=True)
        col_b.regerminate_from_spores(v_b, use_spores=False)
        post_s = col_s.evaluate_alignment(3)
        post_b = col_b.evaluate_alignment(3)
        self.assertGreater(post_s / pre_s, (post_b / pre_b) + 0.15)
        self.assertLess(col_s.max_mass_error, 1e-12)


if __name__ == "__main__":
    unittest.main()
