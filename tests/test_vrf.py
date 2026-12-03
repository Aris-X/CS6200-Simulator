#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CS6200 VRF Configuration Acceptance Suite
=========================================

Covers the native CS6200 VRF workflow:

  1. Rule-library checks: `ip vrf <vrf-name>` (global), `ip vrf forwarding
     <vrf-name>` (interface), and no placeholder whitespace bugs.
  2. `ip vrf` creates/removes the VRF instance and enters Config-Vrf view.
  3. `rd` / `route-target` update the VRF state and running-config.
  4. Interface VRF binding validates the VRF, clears the old IPv4 address,
     and renders before `ip address` in running-config.
  5. write -> reload restores VRF and interface binding from startup-config.

Run with: python tests/test_vrf.py
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

# 测试位于 tests/ 子目录：先把项目根目录加入 sys.path，兼容
# `python tests/test_xxx.py` 与 `python -m tests.test_xxx` 两种运行方式。
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from cs6200.engine import CS6200CLIEngine
from cs6200.handlers import CS6200CommandHandlers

BASE_DIR = _PROJECT_ROOT  # 项目根目录（tests/ 的上一级）
RULES_DIR = BASE_DIR / "rules"  # 11 份命令规则所在目录

RULE_FILENAMES: List[str] = [
    "core_01_base.json",
    "core_02_l2.json",
    "core_03_l3.json",
    "core_04_security.json",
    "core_05_qos.json",
    "core_06_redirect.json",
    "03_system.json",
    "04_system.json",
    "05_system.json",
    "01_system.json",
    "02_system.json",
]


def load_rules() -> List[str]:
    return [str(RULES_DIR / name) for name in RULE_FILENAMES]


def new_engine(config_path: Path | None = None) -> CS6200CLIEngine:
    engine = CS6200CLIEngine(
        load_rules(),
        persist_path=str(config_path) if config_path else None,
    )
    CS6200CommandHandlers(engine)
    return engine


def exec_line(engine: CS6200CLIEngine, cmd: str) -> str:
    prompt = engine.get_prompt()
    out = str(engine.execute_command(cmd) or "")
    print(f"{prompt} {cmd}")
    if out.strip():
        print(out.rstrip())
    assert "% Invalid" not in out, f"Unexpected invalid command: {cmd!r} -> {out!r}"
    assert "% Ambiguous" not in out, f"Ambiguous command: {cmd!r} -> {out!r}"
    assert "% Incomplete" not in out, f"Incomplete command: {cmd!r} -> {out!r}"
    return out


def enter_global(engine: CS6200CLIEngine) -> None:
    if engine.current_mode == "user":
        exec_line(engine, "enable")
    if engine.current_mode == "priv":
        exec_line(engine, "config terminal")


def find_vrf_rule(state_key: str) -> Dict[str, Any]:
    payload = json.loads((RULES_DIR / "03_system.json").read_text(encoding="utf-8"))
    matches = [r for r in payload if r.get("state_key") == state_key]
    assert len(matches) == 1, (state_key, matches)
    return matches[0]


def test_rule_library() -> None:
    print("\n--- [1/5] VRF rule-library alignment ---")
    instance = find_vrf_rule("vrf.instance")
    assert instance["mode"] == ["global"], instance
    assert instance["syntax"] == "ip vrf <vrf-name>", instance
    assert instance["no_cmd"] == "no ip vrf <vrf-name>", instance

    forwarding = find_vrf_rule("interface.vrf_forwarding")
    assert forwarding["mode"] == ["if"], forwarding
    assert forwarding["syntax"] == "ip vrf forwarding <vrf-name>", forwarding
    assert forwarding["no_cmd"] == "no ip vrf forwarding <vrf-name>", forwarding

    rd = find_vrf_rule("vrf.rd")
    assert rd["mode"] == ["vrf"], rd
    rt = find_vrf_rule("vrf.rt")
    assert rt["mode"] == ["vrf"], rt
    print("  [PASS] VRF syntax, no_cmd and modes verified")


def test_vrf_instance_and_attributes() -> None:
    print("\n--- [2/5] ip vrf / rd / route-target ---")
    engine = new_engine()
    enter_global(engine)

    exec_line(engine, "ip vrf VPN1")
    assert engine.get_prompt() == "Switch(Config-Vrf)#", engine.get_prompt()
    assert "VPN1" in engine.state["vrfs"], engine.state["vrfs"]
    assert engine.state["vrfs"] is engine.state["system"]["vrfs"]

    exec_line(engine, "rd 100:1")
    exec_line(engine, "route-target both 100:1")
    exec_line(engine, "route-target import 200:1")
    vrf = engine.state["vrfs"]["VPN1"]
    assert vrf["rd"] == "100:1", vrf
    assert vrf["rt"] == [
        {"direction": "both", "value": "100:1"},
        {"direction": "import", "value": "200:1"},
    ], vrf

    exec_line(engine, "no route-target import 200:1")
    assert vrf["rt"] == [{"direction": "both", "value": "100:1"}], vrf
    exec_line(engine, "exit")
    exec_line(engine, "end")

    running = exec_line(engine, "show running-config")
    assert "ip vrf VPN1" in running, running
    assert " rd 100:1" in running, running
    assert " route-target both 100:1" in running, running
    assert "route-target import 200:1" not in running, running

    enter_global(engine)
    out = exec_line(engine, "no ip vrf VPN1")
    assert "VPN1" not in engine.state["vrfs"], engine.state["vrfs"]
    exec_line(engine, "end")
    running = exec_line(engine, "show running-config")
    assert "ip vrf VPN1" not in running, running
    print("  [PASS] VRF creation, attributes, deletion and rendering verified")


def test_interface_forwarding() -> None:
    print("\n--- [3/5] interface ip vrf forwarding ---")
    engine = new_engine()
    enter_global(engine)
    exec_line(engine, "ip vrf VPN1")
    exec_line(engine, "exit")

    exec_line(engine, "interface vlan 10")
    exec_line(engine, "ip address 10.1.1.1 255.255.255.0")
    assert engine.state["interfaces"]["Vlan10"]["ip_address"] == "10.1.1.1/255.255.255.0"

    exec_line(engine, "ip vrf forwarding VPN1")
    if_state = engine.state["interfaces"]["Vlan10"]
    assert if_state["vrf"] == "VPN1", if_state
    # CS6200 clears the address when moving the interface into a VRF.
    assert if_state["ip_address"] is None, if_state

    # Invalid VRF must not bind the interface nor clear the configured address.
    exec_line(engine, "ip address 10.1.1.1 255.255.255.0")
    before = dict(engine.state["interfaces"]["Vlan10"])
    out = str(engine.execute_command("ip vrf forwarding NO_SUCH_VRF") or "")
    assert "does not exist" in out, out
    assert engine.state["interfaces"]["Vlan10"] == before

    exec_line(engine, "ip address 10.1.1.1 255.255.255.0")
    exec_line(engine, "exit")
    exec_line(engine, "end")

    running = exec_line(engine, "show running-config")
    vlan_block = running.split("interface Vlan10", 1)[1].split("!", 1)[0]
    assert " ip vrf forwarding VPN1" in vlan_block, vlan_block
    assert " ip address 10.1.1.1 255.255.255.0" in vlan_block, vlan_block
    assert vlan_block.index("ip vrf forwarding") < vlan_block.index("ip address"), vlan_block

    enter_global(engine)
    exec_line(engine, "interface vlan 10")
    exec_line(engine, "no ip vrf forwarding VPN1")
    assert engine.state["interfaces"]["Vlan10"]["vrf"] is None
    exec_line(engine, "exit")
    exec_line(engine, "end")
    running = exec_line(engine, "show running-config")
    assert "ip vrf forwarding VPN1" not in running, running
    print("  [PASS] interface VRF binding, address clearing, order and unbind verified")


def test_write_reload_persistence() -> None:
    print("\n--- [4/5] write / reload persistence ---")
    with tempfile.TemporaryDirectory(prefix="cs6200-vrf-") as tmp_dir:
        config_path = Path(tmp_dir) / "startup-config.json"
        engine = new_engine(config_path)

        enter_global(engine)
        exec_line(engine, "ip vrf VPN1")
        exec_line(engine, "rd 100:1")
        exec_line(engine, "route-target both 100:1")
        exec_line(engine, "exit")
        exec_line(engine, "interface vlan 10")
        exec_line(engine, "ip vrf forwarding VPN1")
        exec_line(engine, "ip address 10.1.1.1 255.255.255.0")
        exec_line(engine, "exit")
        exec_line(engine, "end")
        out = exec_line(engine, "write memory")
        assert "[OK]" in out, out

        saved = json.loads(config_path.read_text(encoding="utf-8"))
        assert saved["vrfs"]["VPN1"]["rd"] == "100:1", saved
        assert saved["interfaces"]["Vlan10"]["vrf"] == "VPN1", saved
        assert saved["interfaces"]["Vlan10"]["ip_address"] == "10.1.1.1/255.255.255.0"
        assert "vrfs" not in saved["system"], saved["system"]

        # Delete VRF and unbind interface without writing, then reload.
        enter_global(engine)
        exec_line(engine, "no ip vrf VPN1")
        exec_line(engine, "interface vlan 10")
        exec_line(engine, "no ip vrf forwarding VPN1")
        exec_line(engine, "exit")
        exec_line(engine, "end")
        assert "VPN1" not in engine.state["vrfs"]

        out = exec_line(engine, "reload")
        assert "[OK]" in out, out
        assert engine.state["vrfs"]["VPN1"]["rd"] == "100:1", engine.state["vrfs"]
        assert engine.state["interfaces"]["Vlan10"]["vrf"] == "VPN1"
        assert engine.state["interfaces"]["Vlan10"]["ip_address"] == "10.1.1.1/255.255.255.0"

        running = exec_line(engine, "show running-config")
        assert "ip vrf VPN1" in running and " rd 100:1" in running, running
        vlan_block = running.split("interface Vlan10", 1)[1].split("!", 1)[0]
        assert " ip vrf forwarding VPN1" in vlan_block, vlan_block
        print("  [PASS] write/reload restored VRF and interface binding")


def test_legacy_state_migration() -> None:
    print("\n--- [5/5] legacy system.vrfs migration ---")
    with tempfile.TemporaryDirectory(prefix="cs6200-vrf-legacy-") as tmp_dir:
        config_path = Path(tmp_dir) / "startup-config.json"
        legacy = {
            "system": {
                "hostname": "LEGACY",
                "vrfs": {"OLDVRF": {"rd": "65000:1", "rt": []}},
            },
            "interfaces": {
                "Vlan10": {"vrf": "OLDVRF", "ip_address": "10.1.1.1/255.255.255.0"},
            },
        }
        config_path.write_text(json.dumps(legacy), encoding="utf-8")
        engine = new_engine(config_path)
        assert engine.load_startup_config() is True
        assert engine.state["vrfs"]["OLDVRF"]["rd"] == "65000:1", engine.state["vrfs"]
        assert engine.state["system"]["vrfs"] is engine.state["vrfs"]
        print("  [PASS] system.vrfs migrated to top-level state['vrfs']")


def run_vrf_suite() -> None:
    print("=" * 78)
    print("  CS6200 VRF Configuration — Acceptance Suite")
    print("=" * 78)
    test_rule_library()
    test_vrf_instance_and_attributes()
    test_interface_forwarding()
    test_write_reload_persistence()
    test_legacy_state_migration()
    print("\n" + "=" * 78)
    print("  ALL VRF ASSERTIONS PASSED!")
    print("=" * 78)


if __name__ == "__main__":
    try:
        run_vrf_suite()
    except AssertionError as err:
        sys.stderr.write(f"\n[VRF ASSERTION FAILED] {err}\n")
        raise SystemExit(1) from err
