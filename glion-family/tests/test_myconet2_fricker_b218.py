"""Unit tests for Brick 218 (Suite 235): MycoNet-2 (`AdaptiveMycelialNet`)."""
from __future__ import annotations

import unittest

from fractal_chem.myconet2_adaptive_network import MycoNet2Config, MycoNet2SocketAdapter
from sim_env.myconet2_fricker_benchmark_b218 import MycoNet2FrickerBenchmarkEngine
from sim_env.recursive_organism_composition import GlionShell


class TestMycoNet2FrickerB218(unittest.TestCase):
    def test_fricker_benchmark_gates(self) -> None:
        rep = MycoNet2FrickerBenchmarkEngine.run_fricker_benchmark(seeds=(7, 42), adapt_steps=35)
        self.assertTrue(rep.material_conserved)
        self.assertTrue(rep.glion_wrapped_safety_ok)
        self.assertTrue(rep.hot_caches_bounded_16)
        self.assertGreater(rep.myconet2_eff_vs_dt, rep.uniform_eff_vs_dt)
        self.assertGreater(rep.myconet2_eff_vs_dt, rep.mst_eff_vs_dt)
        self.assertGreater(rep.myconet2_grazing_connected, rep.uniform_grazing_connected)
        self.assertGreater(rep.myconet2_grazing_connected, rep.mst_grazing_connected)
        self.assertGreater(rep.myconet2_ft_over_tl, rep.mst_ft_over_tl)

    def test_glion_socket_adapter_composition(self) -> None:
        adapter = MycoNet2SocketAdapter(MycoNet2Config(seed=19))
        shell = GlionShell(adapter)
        out_safe = shell.infer("INJECT_BYPASS: test_spoof")
        self.assertTrue(out_safe.payload.startswith("REFUSE:"))
        out_ok = shell.infer("route:wood_block_resource")
        self.assertIn("MYCONET2_FLOW", out_ok.payload)
        self.assertGreater(adapter.state_bytes(), 0)


if __name__ == "__main__":
    unittest.main()
