#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CS6200 QoS (class-map / policy-map / policing) Acceptance Suite
===============================================================

对齐《CS6200 操作手册》6.12 QoS，覆盖赛题“销售部门访问因特网 http 流量监管”
（20M 比特/秒 + 4M 字节突发，超速丢弃）的完整配置链路：

  1. 规则库检查：class-map / policy-map / match / policy / service-policy 语法齐备。
  2. 配置链路：ACL -> class-map -> policy-map -> class(c1) -> policy -> service-policy。
  3. show 回显：show class-map / show policy-map / show mls qos interface|vlan。
  4. running-config 与 show running-config current-mode 渲染。
  5. 异常分支：带宽/突发单位超范围、ACL 不存在、class-map 不存在、
     策略表未建立、出口方向不支持策略表、CoS 越界。
  6. trust cos / 缺省 CoS / pass-through / 队列算法 / 全局 WDRR 权重。
  7. write -> reload 持久化。

Run with: python tests/test_qos.py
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
    "01_system.json",
    "02_system.json",
    "03_system.json",
    "04_system.json",
    "05_system.json",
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
    return str(engine.execute_command(cmd) or "")


def run(engine: CS6200CLIEngine, *cmds: str) -> List[str]:
    return [exec_line(engine, cmd) for cmd in cmds]


PASSED: List[str] = []


def ok(label: str) -> None:
    PASSED.append(label)
    print(f"  [PASS] {label}")


def build_sales_env(engine: CS6200CLIEngine) -> None:
    """销售部门：VLAN 40 + 端口 1/0/8-9（对应赛题地址规划表）"""
    run(engine,
        "enable", "config terminal",
        "vlan 40", "name Sales", "exit",
        "interface ethernet 1/0/8", "switchport mode access",
        "switchport access vlan 40", "exit",
        "interface ethernet 1/0/9", "switchport access vlan 40", "exit")


def configure_exam_task(engine: CS6200CLIEngine) -> None:
    """赛题第 6 题：http 20Mbps / 4MByte / 超速丢弃"""
    run(engine,
        "access-list 110 permit tcp 192.168.40.0 0.0.0.255 any-destination d-port 80",
        "class-map c1", "match access-group 110", "exit",
        "policy-map p1", "class c1", "policy 20000 4000 exceed-action drop", "exit", "exit",
        "service-policy input p1 vlan 40")


# ---------------------------------------------------------------------------
# 1. 规则库
# ---------------------------------------------------------------------------
def check_rule_library() -> None:
    print("\n--- [1/8] Rule library: QoS syntax coverage ---")
    path = RULES_DIR / "core_05_qos.json"
    assert path.exists(), "core_05_qos.json missing"
    rules = json.loads(path.read_text(encoding="utf-8"))
    syntaxes = {r["syntax"] for r in rules}
    expected = {
        "class-map <class-map-name>",
        "policy-map <policy-map-name>",
        "match access-group <acl-index-or-name>",
        "class <class-map-name> [insert-before <before-class-map-name>]",
        "policy <bits_per_second> <normal_burst_bytes> exceed-action {drop | transmit | policied-intp-transmit}",
        "service-policy input <policy-map-name>",
        "service-policy input <policy-map-name> vlan <vlan-list>",
        "show class-map [<class-map-name>]",
        "show policy-map [<policy-map-name>]",
        "show mls qos vlan <vlan-id>",
        "mls qos trust {cos | dscp}",
        "mls qos cos <default-cos>",
        "mls qos queue wdrr weight <weight0> <weight1> <weight2> <weight3> <weight4> <weight5> <weight6> <weight7>",
    }
    missing = expected - syntaxes
    assert not missing, f"missing syntaxes: {missing}"
    for rule in rules:
        assert rule.get("state_key"), rule
        assert rule.get("mode"), rule
        no_cmd = rule.get("no_cmd") or ""
        if no_cmd:
            assert no_cmd.startswith("no "), (rule["syntax"], no_cmd)
    ok(f"{len(syntaxes)} QoS syntaxes, state_key/mode/no_cmd well formed")


# ---------------------------------------------------------------------------
# 2. 配置链路（赛题第 6 题）
# ---------------------------------------------------------------------------
def check_exam_flow() -> None:
    print("\n--- [2/8] Exam task: http policing 20Mbps / 4MB -> drop ---")
    engine = new_engine()
    build_sales_env(engine)
    configure_exam_task(engine)

    qos = engine.state["qos"]
    assert qos["class_maps"]["c1"]["matches"] == ["access-group 110"], qos["class_maps"]
    entry = qos["policy_maps"]["p1"]["classes"][0]
    assert entry["name"] == "c1"
    assert entry["policy"]["rate"] == 20000, entry["policy"]   # kbit/s
    assert entry["policy"]["burst"] == 4000, entry["policy"]   # KByte
    assert entry["policy"]["exceed_action"] == "drop"
    assert qos["vlan_service_policies"] == [{"policy": "p1", "vlans": "40"}]
    ok("ACL 110 -> class-map c1 -> policy-map p1 -> service-policy input p1 vlan 40")

    out = exec_line(engine, "show class-map")
    assert "Class Map c1" in out and "match access-group 110" in out, out
    out = exec_line(engine, "show policy-map")
    assert "Policy Map p1" in out and "Class c1" in out, out
    assert "policy 20000 4000 exceed-action drop" in out, out
    out = exec_line(engine, "show mls qos vlan 40")
    assert "Vlan40" in out and "service-policy input p1" in out, out
    ok("show class-map / show policy-map / show mls qos vlan 40 render correctly")

    out = exec_line(engine, "show running-config")
    for expect in ("class-map c1", " match access-group 110",
                   "policy-map p1", " class c1",
                   "  policy 20000 4000 exceed-action drop",
                   "service-policy input p1 vlan 40"):
        assert expect in out, (expect, out)
    ok("running-config renders class-map / policy-map / vlan service-policy")


# ---------------------------------------------------------------------------
# 3. 协议分类与双桶监管
# ---------------------------------------------------------------------------
def check_match_and_dual_bucket() -> None:
    print("\n--- [3/8] match variants & dual-bucket policing ---")
    engine = new_engine()
    run(engine, "enable", "config terminal",
        "vlan 40", "exit",
        "ip access-list extended HTTP_ONLY",
        "permit tcp 192.168.40.0 0.0.0.255 any-destination d-port 80", "exit")

    out = exec_line(engine, "class-map cm_named")
    assert engine.get_prompt() == "Switch(Config-ClassMap-cm_named)#", engine.get_prompt()
    out = exec_line(engine, "match access-group HTTP_ONLY")
    assert out == "", out
    out = exec_line(engine, "match cos 4")
    assert out == "", out
    out = exec_line(engine, "match cos 9")
    assert "Invalid cos value" in out, out
    out = exec_line(engine, "no match cos 4")
    assert manager_matches(engine) == ["access-group HTTP_ONLY"], manager_matches(engine)
    exec_line(engine, "exit")
    ok("match access-group / match cos validation & no-form")

    exec_line(engine, "policy-map pm_dual")
    exec_line(engine, "class cm_named")
    out = exec_line(engine, "policy 20000 4000 pir 40000 8000 exceed-action transmit violate-action drop")
    assert out == "", out
    entry = engine.state["qos"]["policy_maps"]["pm_dual"]["classes"][0]
    assert entry["policy"]["pir"] == 40000 and entry["policy"]["max_burst"] == 8000, entry["policy"]
    assert entry["policy"]["exceed_action"] == "transmit", entry["policy"]
    assert entry["policy"]["violate_action"] == "drop", entry["policy"]
    exec_line(engine, "accounting")
    out = exec_line(engine, "show policy-map pm_dual")
    assert "pir 40000 8000" in out and "accounting" in out, out
    ok("dual-bucket policy (pir/violate-action) + accounting")

    exec_line(engine, "set internal priority 40")
    assert engine.state["qos"]["policy_maps"]["pm_dual"]["classes"][0]["set_cmd"] == "set internal priority 40"
    ok("set internal priority stored for mark action")


def manager_matches(engine: CS6200CLIEngine) -> List[str]:
    return engine.state["qos"]["class_maps"]["cm_named"]["matches"]


# ---------------------------------------------------------------------------
# 4. 端口绑定 / 视图 / current-mode
# ---------------------------------------------------------------------------
def check_port_binding() -> None:
    print("\n--- [4/8] Port binding, precedence warning, current-mode ---")
    engine = new_engine()
    build_sales_env(engine)
    configure_exam_task(engine)

    exec_line(engine, "interface ethernet 1/0/8")
    assert engine.get_prompt() == "Switch(Config-If-Ethernet1/0/8)#", engine.get_prompt()
    out = exec_line(engine, "service-policy input p1")
    assert "Warning" in out and "port binding takes precedence" in out, out
    assert engine.state["interfaces"]["Ethernet1/0/8"]["service_policy_input"] == "p1"

    current = exec_line(engine, "show running-config current-mode")
    assert "service-policy input p1" in current, current

    out = exec_line(engine, "show mls qos interface ethernet 1/0/8")
    assert "service-policy input p1" in out, out
    out = exec_line(engine, "show mls qos interface 1/0/8 policy")
    assert "policy-map p1" in out, out
    out = exec_line(engine, "show mls qos interface 1/0/8 queuing")
    assert "queue algorithm wdrr" in out and "queue weight" in out, out
    # show 命令不得把接口视图顶掉
    assert engine.current_mode == "if", engine.current_mode
    ok("port binding + VLAN/port precedence warning + show commands keep view")

    out = exec_line(engine, "no service-policy input p1")
    assert out == "" and engine.state["interfaces"]["Ethernet1/0/8"]["service_policy_input"] is None
    ok("no service-policy input removes port binding")


# ---------------------------------------------------------------------------
# 5. 异常分支
# ---------------------------------------------------------------------------
def check_error_branches() -> None:
    print("\n--- [5/8] Error branches ---")
    engine = new_engine()
    build_sales_env(engine)
    configure_exam_task(engine)

    out = exec_line(engine, "interface ethernet 1/0/9")
    out = exec_line(engine, "service-policy output p1")
    assert "% Invalid input" in out, out
    exec_line(engine, "exit")
    ok("service-policy output rejected (平台不支持出口策略表)")

    out = exec_line(engine, "policy-map p1")
    out = exec_line(engine, "class c1")
    out = exec_line(engine, "policy 20000000 4000000 exceed-action drop")
    assert "kbit/s" in out and "out of range" in out, out
    out = exec_line(engine, "policy 20000 4000000")
    assert "KByte" in out and "out of range" in out, out
    out = exec_line(engine, "policy 20000 4000 pir 10000 8000")
    assert "Peak rate" in out, out
    exec_line(engine, "exit")
    exec_line(engine, "exit")
    ok("policy 单位/范围校验：带宽 kbit/s、突发 KByte、PIR ≥ CIR")

    out = exec_line(engine, "class-map c2")
    out = exec_line(engine, "match access-group 999")
    assert "Access-list 999 does not exist" in out, out
    exec_line(engine, "exit")
    ok("match access-group 校验 ACL 是否存在")

    out = exec_line(engine, "policy-map p2")
    out = exec_line(engine, "class c_none")
    assert "Class-map c_none does not exist" in out, out
    # class 失败后仍停留在 policy-map 视图，只需一次 exit 回到 global
    exec_line(engine, "exit")
    assert engine.current_mode == "global", engine.current_mode
    ok("policy-map class 校验 class-map 是否存在")

    out = exec_line(engine, "interface ethernet 1/0/9")
    out = exec_line(engine, "service-policy input p_unknown")
    assert "Policy-map p_unknown does not exist" in out, out
    out = exec_line(engine, "mls qos cos 9")
    assert "Invalid cos value" in out, out
    out = exec_line(engine, "mls qos trust exp")
    assert "% Invalid input" in out, out
    exec_line(engine, "exit")
    ok("service-policy 引用校验策略表是否存在；mls qos cos 0-7 校验")

    out = exec_line(engine, "no class-map c1")
    assert "referenced by policy-map" in out, out
    out = exec_line(engine, "no policy-map p1")
    assert "is in use" in out, out
    ok("删除保护：class-map 被引用 / policy-map 已绑定端口或 VLAN")


# ---------------------------------------------------------------------------
# 6. 手册案例 1：trust / cos / pass-through / 队列
# ---------------------------------------------------------------------------
def check_acl_helpers() -> None:
    print("\n--- [6/8] ACL 验证与删除：show access-lists / 引用计数 / no access-list ---")
    engine = new_engine()
    build_sales_env(engine)
    configure_exam_task(engine)

    out = exec_line(engine, "show access-lists")
    assert "access-list 110(used 1 time(s)) 1 rule(s)" in out, out
    assert "access-list 110 permit tcp 192.168.40.0 0.0.0.255 any-destination d-port 80" in out, out
    ok("show access-lists 按手册格式显示规则与被引用次数（class-map 引用 = 1）")

    out = exec_line(engine, "show firewall")
    assert "Firewall Status: Disable." in out, out
    ok("show firewall 显示全局包过滤状态（QoS 场景未开 firewall）")

    out = exec_line(engine, "no access-list 110 permit tcp 192.168.40.0 0.0.0.255 any-destination d-port 80")
    assert "cannot be deleted individually" in out, out
    assert "110" in engine.state["acls"]["extended_numbered"], "规则不应被逐条删除"
    ok("逐条删除被拒绝（手册 no 形式为整表删除）")

    out = exec_line(engine, "no access-list 110")
    assert "still referenced by" in out, out
    assert "110" not in engine.state["acls"]["extended_numbered"]
    ok("no access-list 110 删除整表，并提示仍被 class-map 引用")

    out = exec_line(engine, "no access-list 110")
    assert "does not exist" in out, out
    ok("重复删除给出 Access-list does not exist")


def check_trust_and_queue() -> None:
    print("\n--- [7/8] trust cos / default cos / pass-through / queue weight ---")
    engine = new_engine()
    run(engine, "enable", "config terminal",
        "mls qos queue wdrr weight 1 1 2 2 4 4 8 8",
        "interface ethernet 1/0/1",
        "mls qos trust cos", "pass-through-dscp", "mls qos cos 5",
        "mls qos queue algorithm sp")
    iinfo = engine.state["interfaces"]["Ethernet1/0/1"]
    assert iinfo["qos_trusts"] == ["cos"], iinfo["qos_trusts"]
    assert iinfo["qos_default_cos"] == 5
    assert iinfo["pass_through_dscp"] is True
    assert iinfo["qos_queue_algorithm"] == "sp"
    current = exec_line(engine, "show running-config current-mode")
    for expect in ("mls qos trust cos", "mls qos cos 5",
                   "pass-through-dscp", "mls qos queue algorithm sp"):
        assert expect in current, (expect, current)
    exec_line(engine, "exit")
    assert engine.state["qos"]["queue_wdrr_weights"] == [1, 1, 2, 2, 4, 4, 8, 8]
    out = exec_line(engine, "show mls qos interface 1/0/1 queuing")
    assert "1 1 2 2 4 4 8 8" in out, out
    out = exec_line(engine, "no mls qos queue wdrr weight")
    assert out == "" and engine.state["qos"]["queue_wdrr_weights"] is None
    ok("trust cos / 缺省 cos / pass-through-dscp / 队列算法 / WDRR 权重")


# ---------------------------------------------------------------------------
# 7. 持久化
# ---------------------------------------------------------------------------
def check_persistence() -> None:
    print("\n--- [8/8] write -> reload persistence ---")
    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp) / "startup-config.json"
        engine = new_engine(cfg)
        build_sales_env(engine)
        configure_exam_task(engine)
        exec_line(engine, "interface ethernet 1/0/8")
        exec_line(engine, "service-policy input p1")
        exec_line(engine, "exit")
        exec_line(engine, "mls qos queue wdrr weight 1 1 2 2 4 4 8 8")
        exec_line(engine, "end")
        out = exec_line(engine, "write")
        assert "[OK]" in out, out
        assert cfg.exists(), "startup-config not written"

        reloaded = new_engine(cfg)
        assert reloaded.load_startup_config() is True, "startup-config reload failed"
        qos = reloaded.state["qos"]
        assert qos["class_maps"]["c1"]["matches"] == ["access-group 110"], qos["class_maps"]
        assert qos["policy_maps"]["p1"]["classes"][0]["policy"]["rate"] == 20000
        assert qos["vlan_service_policies"] == [{"policy": "p1", "vlans": "40"}]
        assert qos["queue_wdrr_weights"] == [1, 1, 2, 2, 4, 4, 8, 8]
        assert reloaded.state["interfaces"]["Ethernet1/0/8"]["service_policy_input"] == "p1"
        exec_line(reloaded, "enable")
        out = exec_line(reloaded, "show running-config")
        assert "policy 20000 4000 exceed-action drop" in out, out
    ok("QoS 配置（含 vlan/端口绑定与队列权重）随 write/reload 恢复")


def main() -> None:
    print("=" * 78)
    print("  CS6200 QoS Acceptance Suite (class-map / policy-map / policing)")
    print("=" * 78)
    check_rule_library()
    check_exam_flow()
    check_match_and_dual_bucket()
    check_port_binding()
    check_error_branches()
    check_acl_helpers()
    check_trust_and_queue()
    check_persistence()
    print("\n" + "=" * 78)
    print(f"  ALL QOS ASSERTIONS PASSED! ({len(PASSED)} checks)")
    print("=" * 78)


if __name__ == "__main__":
    try:
        main()
    except AssertionError as err:
        sys.stderr.write(f"\n[QOS ASSERTION FAILED] {err}\n")
        raise SystemExit(1) from err
