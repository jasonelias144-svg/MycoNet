"""Verification Suite 209 (Brick 192): Glion v7.2.0 MycoNet & Tri-Modal Base-Networks Freeze."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from sim_env.cli_runner import ArenaCliRunner
from sim_env.control_plane_server import ControlPlaneServer
from sim_env.glion_base_network_suite_engine import GlionBaseNetworkSuiteEngine


def _get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=20) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def _post_json(url: str, body: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    snap = GlionBaseNetworkSuiteEngine.run_demo_snapshot(force_refresh=True)
    assert snap["version"] == "7.2.0"
    assert snap["v710_base_network_integrity"] == 1.0
    assert snap["v720_myconet_integrity"] == 1.0
    assert snap["v720_unified_base_network_integrity"] == 1.0
    assert snap["myconet_trimodal_consensus"] is True
    assert snap["myconet_o1_state_bytes"] == 208
    assert snap["anastomosis_vcg_blocked"] == 1
    assert snap["wound_blend_ratio"] > 1.15
    assert snap["seq_persistent_uplift"] > 1.35
    assert snap["seq_reversal_shifted"] is True
    assert snap["v720_total_ethics_hazards_vetoed"] == 14
    assert snap["v720_total_ethics_leaks"] == 0
    assert snap["sqlite_cold_reopen_verified"] is True
    assert snap["taxonomy_zoom_verified"] is True
    assert snap["lateral_bridges_wired"] == 7

    server = ControlPlaneServer(ArenaCliRunner.build_default_bridge(), port=0, base_networks_summary=snap)
    url = server.start()
    try:
        got = _get_json(f"{url}/base-networks")["base_networks"]
        assert got["version"] == "7.2.0"
        assert got["v720_unified_base_network_integrity"] == 1.0

        posted = _post_json(f"{url}/base-networks/run", {})["base_networks"]
        assert posted["version"] == "7.2.0"
        assert posted["v720_myconet_integrity"] == 1.0

        with urllib.request.urlopen(f"{url}/", timeout=15) as resp:
            html = resp.read().decode("utf-8")
            assert "refreshBaseNetworks" in html
            assert "/base-networks" in html
            assert "MycoNet" in html
    finally:
        server.stop()

    rc1 = ArenaCliRunner.run_cli(["--mode", "base-networks"])
    rc2 = ArenaCliRunner.run_cli(["--mode", "myconet"])
    assert rc1 == 0 and rc2 == 0

    print(
        f"[PASS] Brick 192 Glion v7.2.0 Freeze (Suite 209): "
        f"GET/POST /base-networks=200 | dashboard=refreshBaseNetworks | cli=(base-networks,myconet)=0 | "
        f"MycoNet=(M={snap['myconet_core_integrity']:.4f}, A={snap['anastomosis_integrity']:.4f}, "
        f"W={snap['wound_healing_integrity']:.4f}, L={snap['sequential_learning_integrity']:.4f}, "
        f"TriModal={snap['myconet_trimodal_consensus']}) | "
        f"B_v720={snap['v720_unified_base_network_integrity']:.4f} | "
        f"IA_all={snap['v720_unified_mean_ia']:.4f} | "
        f"veto={snap['v720_total_ethics_hazards_vetoed']}/14 | leaks={snap['v720_total_ethics_leaks']}"
    )


if __name__ == "__main__":
    main()
