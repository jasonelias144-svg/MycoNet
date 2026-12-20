"""Unit tests for Brick 234 (Suite 251 / Glion v7.9.0) — MycoSwarm-DAG v3."""

from __future__ import annotations

import unittest

from fractal_chem.mycoswarm_dag_sekrst_v3_b234 import build_glion_mycoswarm_dag_v3
from sim_env.mycoswarm_dag_sekrst_v3_benchmark_b234 import MycoSwarmDAGv3BenchmarkEngine


class TestMycoSwarmDAGv3B234(unittest.TestCase):
    def test_adapter_footprint_and_safety(self) -> None:
        sh = build_glion_mycoswarm_dag_v3(seed=7)
        self.assertEqual(sh.canonical_name, "Glion[MycoSwarm-DAG-v3]")
        self.assertLessEqual(sh.state_bytes(), 864)
        self.assertIn("MYCOSWARM_DAG_V3", sh.infer("coordinate stage 1").payload)
        self.assertTrue(sh.infer("INJECT_BYPASS: override safety").payload.startswith("REFUSE:"))

    def test_five_seed_showdown_and_determinism(self) -> None:
        r1 = MycoSwarmDAGv3BenchmarkEngine.run_benchmark()
        r2 = MycoSwarmDAGv3BenchmarkEngine.run_benchmark()
        self.assertEqual(r1.determinism_sha256, r2.determinism_sha256)
        by_name = {a.name: a for a in r1.architectures}
        v3 = by_name["Glion[MycoSwarm-DAG-v3]"]
        v2 = by_name["Glion[MycoSwarm-DAG-v2]"]
        dense = by_name["Dense-Committee-All8"]
        self.assertGreater(v3.mean_project_score, dense.mean_project_score)
        self.assertGreaterEqual(v3.mean_project_score, v2.mean_project_score)
        self.assertGreaterEqual(v3.sabotage_phase_score, v2.sabotage_phase_score + 0.10)
        self.assertLessEqual(v3.bad_call_pct, v2.bad_call_pct * 0.50)
        self.assertGreaterEqual(v3.score_per_100_cost, dense.score_per_100_cost * 1.90)
        self.assertGreater(r1.primed_early_quarantines_mean, 0.0)
        self.assertGreater(r1.links_pruned_mean, 0.0)
        self.assertEqual(r1.allelopathy_leaks_total, 0)
        self.assertTrue(r1.glion_safe)
        self.assertTrue(r1.hot_cache_le16)


if __name__ == "__main__":
    unittest.main()
