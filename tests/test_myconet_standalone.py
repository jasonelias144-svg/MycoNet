"""Standalone unit tests for MycoNet v1.0.0 (zero external dependencies)."""
from __future__ import annotations

import unittest

from myconet import (
    AnastomosisCommonsSocketAdapter,
    MycoNetConfig,
    MycoNetSocketAdapter,
    MycoNetV11Config,
    MycoNetV11SocketAdapter,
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


if __name__ == "__main__":
    unittest.main()
