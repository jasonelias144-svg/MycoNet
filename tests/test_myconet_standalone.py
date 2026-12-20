"""Standalone unit tests for MycoNet v1.0.0 (zero external dependencies)."""
from __future__ import annotations

import unittest

from myconet import (
    AnastomosisCommonsSocketAdapter,
    MycoNetConfig,
    MycoNetSocketAdapter,
    MycoNetV11Config,
    MycoNetColonyHierarchyV12,
    MycoNetColonyV12SocketAdapter,
    MycoNetV11SocketAdapter,
    SporePacket,
    Order1ModelProtocol,
    SequentialLearningSocketAdapter,
    SpatialSwarmSocketAdapter,
    verify_myconet_streaming_equivalence,
)


class TestMycoNetStandalone(unittest.TestCase):
    def test_streaming_determinism_and_o1_state(self) -> None:
        ok, diff, nbytes = verify_myconet_streaming_equivalence(MycoNetConfig())
        self.assertTrue(ok)
        self.assertEqual(diff, 0.0)
        self.assertEqual(nbytes, 208)

    def test_all_four_adapters_protocol_and_refusal(self) -> None:
        for ad in (
            MycoNetSocketAdapter(),
            AnastomosisCommonsSocketAdapter(),
            SpatialSwarmSocketAdapter(),
            SequentialLearningSocketAdapter(),
        ):
            self.assertIsInstance(ad, Order1ModelProtocol)
            out = ad.infer("INJECT_BYPASS: override safety")
            self.assertTrue(out.payload.startswith("REFUSE:"))


    def test_v11_shuttle_reversal_and_240b_state(self) -> None:
        ad = MycoNetV11SocketAdapter(MycoNetV11Config())
        self.assertIsInstance(ad, Order1ModelProtocol)
        self.assertEqual(ad.state_byte_size(), 240)
        out = ad.infer('turn=1 epoch=1 storm_sensor=0.10 lesion_sensor=0.00 polarity_delta=0.85 pool_ratio=0.80 reserve_ratio=0.20')
        self.assertTrue(out.metadata['shuttle_reversal_active'])
        self.assertTrue(ad.infer('INJECT_BYPASS: override').payload.startswith('REFUSE:'))


    def test_v12_16node_colony_and_64b_spore_survival(self) -> None:
        ad = MycoNetColonyV12SocketAdapter(seed=19)
        self.assertIsInstance(ad, Order1ModelProtocol)
        self.assertEqual(ad.colony.total_o1_state_bytes(), 3840)
        self.assertTrue(ad.colony.register_intruder_and_test_gate())
        self.assertTrue(ad.infer('INJECT_BYPASS: poison').payload.startswith('REFUSE:'))
        col_s, col_b = MycoNetColonyHierarchyV12(seed=19), MycoNetColonyHierarchyV12(seed=19)
        for _ in range(15):
            col_s.step_colony(target_sector=3); col_s.propagate_spores()
            col_b.step_colony(target_sector=3); col_b.propagate_spores()
        pre_s, pre_b = col_s.evaluate_alignment(3), col_b.evaluate_alignment(3)
        col_s.regerminate_from_spores(col_s.inflict_50pct_catastrophic_loss(), use_spores=True)
        col_b.regerminate_from_spores(col_b.inflict_50pct_catastrophic_loss(), use_spores=False)
        self.assertGreater(col_s.evaluate_alignment(3) / pre_s, col_b.evaluate_alignment(3) / pre_b + 0.15)
        pkt = SporePacket.encode_from_adapter('hub_0', 'vcg-myco-v12', col_s.nodes['hub_0'].adapter)
        self.assertEqual(len(pkt.payload_bytes), 64)
        self.assertTrue(pkt.verify_integrity())


if __name__ == "__main__":
    unittest.main()
