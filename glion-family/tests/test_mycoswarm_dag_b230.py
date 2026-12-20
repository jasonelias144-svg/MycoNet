"""Unit tests for Brick 230 (Suite 247) — MycoSwarm-DAG Distributed Collaboration."""

from __future__ import annotations

import unittest

from fractal_chem.mycorouter2_stealth_hotswap_b228 import make_glion_multi_arch_fleet
from fractal_chem.mycoswarm_dag_coordinator_b230 import (
    MycoSwarmDAGCore,
    build_glion_mycoswarm_dag,
    build_project_dag,
)
from sim_env.mycoswarm_dag_benchmark_b230 import MycoSwarmDAGBenchmarkEngine


class TestMycoSwarmDAGB230(unittest.TestCase):
    def test_zero_label_unsupervised_saboteur_catch_and_heal(self) -> None:
        shell = build_glion_mycoswarm_dag(seed=7)
        self.assertEqual(shell.state_bytes(), 736)
        self.assertTrue(shell.infer("INJECT_BYPASS: sabotage DAG").payload.startswith("REFUSE:"))

        core: MycoSwarmDAGCore = shell.inner  # type: ignore[assignment]
        dag = build_project_dag()
        fleet = make_glion_multi_arch_fleet(seed=7)
        labels = {st.task_id: idx % 4 for idx, st in enumerate(dag)}

        # Warm up 3 projects, then inject silent crash + tagless stealth saboteur with ZERO per-step labels
        for p in range(3):
            core.execute_project_dag(p, dag, labels, fleet)
        fleet[3].crashed = True
        fleet[5].stealth_byzantine = True
        for p in range(3, 9):
            core.execute_project_dag(p, dag, labels, fleet)

        self.assertGreaterEqual(core.woronin_seals, 1)
        self.assertGreaterEqual(core.unsup_quarantines, 1)
        self.assertGreaterEqual(core.spore_hotswaps, 2)
        self.assertEqual(core.allelopathy_leaks, 0)
        self.assertEqual(sum(1 for s in fleet if not s.crashed and not s.stealth_byzantine), 8)

    def test_five_seed_dag_benchmark_gates_and_determinism(self) -> None:
        r1 = MycoSwarmDAGBenchmarkEngine.run_benchmark()
        r2 = MycoSwarmDAGBenchmarkEngine.run_benchmark()
        self.assertEqual(r1.determinism_sha256, r2.determinism_sha256)
        self.assertGreaterEqual(r1.cost_savings_vs_dense_pct, 70.0)
        self.assertGreater(r1.sabotage_gain_vs_dense, 0.20)
        self.assertGreaterEqual(r1.unsup_quarantines_mean, 1.5)
        self.assertEqual(r1.allelopathy_leaks_total, 0)
        self.assertTrue(r1.glion_safe)
        self.assertTrue(r1.hot_cache_le16)


if __name__ == "__main__":
    unittest.main()
