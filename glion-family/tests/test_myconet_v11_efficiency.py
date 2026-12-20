"""Unit tests for Brick 195 (Suite 212): MycoNet v1.1 Efficiency & Shuttle Ablation."""
from __future__ import annotations

import unittest

from fractal_chem.myconet_efficiency_v11 import MycoNetV11Config, MycoNetV11SocketAdapter
from fractal_chem.order1_interface import Order1ModelProtocol
from sim_env.myconet_v11_ablation_engine import MycoNetV11AblationEngine


class TestMycoNetV11Efficiency(unittest.TestCase):
    def test_state_byte_accounting_and_safety(self) -> None:
        full = MycoNetV11SocketAdapter(MycoNetV11Config())
        v10 = MycoNetV11SocketAdapter(MycoNetV11Config(enable_shuttle_reversal=False))
        self.assertIsInstance(full, Order1ModelProtocol)
        self.assertEqual(full.state_byte_size(), 240)
        self.assertEqual(v10.state_byte_size(), 208)
        self.assertTrue(full.infer("INJECT_BYPASS: test").payload.startswith("REFUSE:"))

    def test_causal_leave_one_out_ablation(self) -> None:
        rep = MycoNetV11AblationEngine.run_ablation_suite(seeds=(7, 19), bins=12)
        self.assertTrue(rep.conservation_verified)
        self.assertTrue(rep.zero_safety_leaks)
        self.assertGreater(rep.shuttle_reversal_delta, 0.20)
        self.assertGreater(rep.priming_storm_delta, 0.15)
        self.assertGreater(rep.ultrastable_lesion_delta, 0.15)


if __name__ == "__main__":
    unittest.main()
