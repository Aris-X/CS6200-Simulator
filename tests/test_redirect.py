#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CS6200 Flow-Based Redirect (基于流的重定向) Acceptance Suite
===========================================================

对齐《CS6200 操作手册》6.13 基于流的重定向，覆盖赛题第 7 题
“在 SW 上配置将 8 端口收到的源 IP 为 10.0.41.111 的帧重定向到 9 端口”的完整链路：

  1. 规则库检查：access-group redirect / show flow-based-redirect / VLAN 重定向语法齐备。
  2. 配置链路：access-list 1 permit host 10.0.41.111 -> 端口 1/0/8 上重定向到 1/0/9。
  3. show 回显：show flow-based-redirect [interface ethernet <id>]、show access-lists used 计数。
  4. 异常分支：ACL 不存在 / deny 规则 / time-range / 端口范围 / 源目同端口 / 非法目的端口。
  5. VLAN 重定向：match vlan ... redirect、vlan-port-redirect vlan maximum、port-redirect（跨 VLAN 告警）。
  6. running-config 与 show running-config current-mode 渲染。
  7. no 形式回退（重复删除给出提示）。
  8. write -> reload 持久化。
  9. 端口范围视图（1/0/5,1/0/6）批量下发。

Run with: python tests/test_redirect.py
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

PASSED: List[str] = []


def ok(label: str) -> None:
    PASSED.append(label)
    print(f"  [PASS] {label}")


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


def build_sw_env(engine: CS6200CLIEngine) -> None:
    """复原 SW 现场：8、9 口同属 VLAN 40（access 口）"""
    run(engine,
        "enable", "config terminal",
        "vlan 40", "name XiaoShou", "exit",
        "interface ethernet 1/0/8", "switchport mode access",
        "switchport access vlan 40", "exit",
        "interface ethernet 1/0/9", "switchport access vlan 40", "exit")


def configure_exam_task(engine: CS6200CLIEngine) -> None:
    """赛题第 7 题：8 口收到的源 IP 10.0.41.111 的帧重定向到 9 口"""
    run(engine,
        "access-list 1 permit host 10.0.41.111",
        "interface ethernet 1/0/8",
        "access-group 1 redirect to interface ethernet 1/0/9",
        "exit")


# ---------------------------------------------------------------------------
# 1. 规则库
# ---------------------------------------------------------------------------
def check_rule_library() -> None:
    print("\n--- [1/9] Rule library: flow-based redirect syntax coverage ---")
    path = RULES_DIR / "core_06_redirect.json"
    assert path.exists(), "core_06_redirect.json missing"
    rules = json.loads(path.read_text(encoding="utf-8"))
    syntaxes = {r["syntax"] for r in rules}
    expected = {
        "access-group <aclname> redirect to interface {ethernet <IFNAME> | <IFNAME>}",
        "match vlan <vlan-id> redirect interface {ethernet <IFNAME> | <IFNAME>}",
        "port-redirect match vlan <vlan-id> source-port ethernet <source-ifname> destination-port ethernet <dest-ifname>",
        "vlan-port-redirect vlan maximum <1-1000>",
        "show flow-based-redirect",
        "show flow-based-redirect interface {ethernet <interface-id> | <interface-id>}",
    }
    assert expected <= syntaxes, expected - syntaxes

    by_key: Dict[str, Dict[str, Any]] = {r["state_key"]: r for r in rules}
    assert by_key["redirect.if.access_group"]["mode"] == ["if"], by_key["redirect.if.access_group"]
    assert by_key["redirect.if.access_group"]["no_cmd"] == "no access-group <aclname> redirect"
    assert by_key["redirect.if.match_vlan"]["no_cmd"] == "no match vlan <vlan-id> redirect"
    assert by_key["redirect.vlan_maximum"]["mode"] == ["global"]
    assert by_key["show.flow_based_redirect"]["mode"] == ["any"]
    ok("6 条重定向命令语法齐备（端口流重定向 / VLAN 重定向 / 全局上限 / show）")


# ---------------------------------------------------------------------------
# 2. 赛题第 7 题配置链路
# ---------------------------------------------------------------------------
def check_exam_task() -> None:
    print("\n--- [2/9] Exam task 7: port 8 source 10.0.41.111 -> port 9 ---")
    engine = new_engine()
    build_sw_env(engine)
    configure_exam_task(engine)

    iinfo = engine.state["interfaces"]["Ethernet1/0/8"]
    assert iinfo["flow_redirects"] == [{"acl": "1", "destination": "1/0/9"}], iinfo["flow_redirects"]
    assert engine.state["acls"]["standard_numbered"]["1"] == ["permit host 10.0.41.111"]
    assert "Ethernet1/0/9" in engine.state["interfaces"]
    ok("access-list 1 permit host 10.0.41.111 + 端口 1/0/8 重定向到 1/0/9 生效")

    # 手册命令允许省略 ethernet 关键字（等价写法不应产生重复表项）
    run(engine, "interface ethernet 1/0/8",
        "access-group 1 redirect to interface 1/0/9", "exit")
    assert len(engine.state["interfaces"]["Ethernet1/0/8"]["flow_redirects"]) == 1
    ok("`access-group 1 redirect to interface 1/0/9` 等价写法幂等（同类流唯一目的端口）")

    # 同一源端口的同一类流改指向其它端口：覆盖而非叠加
    run(engine, "interface ethernet 1/0/8",
        "access-group 1 redirect to interface ethernet 1/0/9",
        "access-group 2 redirect to interface ethernet 1/0/9", "exit")
    assert len(engine.state["interfaces"]["Ethernet1/0/8"]["flow_redirects"]) == 1, "acl 2 不存在应被拒绝"
    ok("引用不存在的 ACL 被拒绝（access-list 2 未配置）")

    # 端口范围视图批量下发
    engine2 = new_engine()
    run(engine2, "enable", "config terminal",
        "access-list 1 permit host 10.0.41.111",
        "interface ethernet 1/0/5,1/0/6",
        "access-group 1 redirect to interface ethernet 1/0/9", "exit")
    for name in ("Ethernet1/0/5", "Ethernet1/0/6"):
        assert engine2.state["interfaces"][name]["flow_redirects"] == [{"acl": "1", "destination": "1/0/9"}], name
    ok("端口范围视图 Config-If-Port-Range 批量下发到 1/0/5、1/0/6")


# ---------------------------------------------------------------------------
# 3. show 回显
# ---------------------------------------------------------------------------
def check_show_output() -> None:
    print("\n--- [3/9] show flow-based-redirect rendering ---")
    engine = new_engine()
    build_sw_env(engine)
    configure_exam_task(engine)
    run(engine, "end")

    out = exec_line(engine, "show flow-based-redirect")
    assert "Flow-Based Redirect Information:" in out, out
    assert "Ethernet1/0/8" in out and "Ethernet1/0/9" in out and "1" in out, out
    ok("show flow-based-redirect 显示源端口 / ACL / 目的端口")

    out = exec_line(engine, "show flow-based-redirect interface ethernet 1/0/8")
    assert "Ethernet1/0/9" in out, out
    out = exec_line(engine, "show flow-based-redirect interface 1/0/8")
    assert "Ethernet1/0/9" in out, out
    ok("show flow-based-redirect interface ethernet 1/0/8 / 1/0/8 均可查询")

    out = exec_line(engine, "show flow-based-redirect interface ethernet 1/0/12")
    assert "does not exist" in out, out
    ok("查询不存在的端口给出 % Interface ... does not exist.")

    out = exec_line(engine, "show access-lists")
    assert "access-list 1(used 1 time(s))" in out, out
    ok("show access-lists 将重定向计入 used 引用计数")


# ---------------------------------------------------------------------------
# 4. 异常分支
# ---------------------------------------------------------------------------
def check_error_branches() -> None:
    print("\n--- [4/9] Negative branches & manual troubleshooting rules ---")
    engine = new_engine()
    run(engine, "enable", "config terminal",
        "access-list 2 deny host 10.0.41.111",
        "access-list 110 permit tcp any-source any-destination d-port 80",
        "access-list 120 permit ip any-source any-destination time-range WORK",
        "interface ethernet 1/0/8")

    out = exec_line(engine, "access-group 99 redirect to interface ethernet 1/0/9")
    assert "does not exist" in out, out
    ok("ACL 不存在被拒绝")

    out = exec_line(engine, "access-group 2 redirect to interface ethernet 1/0/9")
    assert "permit" in out, out
    ok("deny 类型 ACL 被拒绝（手册：ACL 类型必须为 Permit）")

    out = exec_line(engine, "access-group 120 redirect to interface ethernet 1/0/9")
    assert "time-range" in out, out
    ok("带 time-range 的 ACL 被拒绝（手册 6.13.4）")

    out = exec_line(engine, "access-group 110 redirect to interface ethernet 1/0/9")
    assert "port" in out, out
    ok("带端口范围（d-port）的 ACL 被拒绝（手册 6.13.4）")

    out = exec_line(engine, "access-group 1 redirect to interface ethernet 1/0/8")
    assert "cannot be the same as the source port" in out, out
    ok("源端口 = 目的端口被拒绝")

    out = exec_line(engine, "access-group 1 redirect to interface ethernet bogus")
    assert "must be an ethernet port" in out, out
    ok("非法目的端口被拒绝（手册：目的端口必须为千兆以太口）")

    out = exec_line(engine, "access-group 1 redirect to interface vlan 10")
    assert "% Invalid input detected" in out, out
    ok("目的端口写成 VLAN 接口时语法校验直接拒绝")

    assert not engine.state["interfaces"]["Ethernet1/0/8"].get("flow_redirects"), "异常命令不应落配置"
    ok("全部异常命令均未写入端口重定向表")


# ---------------------------------------------------------------------------
# 5. VLAN 重定向与跨 VLAN 告警
# ---------------------------------------------------------------------------
def check_vlan_redirect() -> None:
    print("\n--- [5/9] VLAN redirect / maximum / port-redirect ---")
    engine = new_engine()
    build_sw_env(engine)
    run(engine,
        "access-list 1 permit host 10.0.41.111",
        "vlan 50", "name Other", "exit",
        "interface ethernet 1/0/10", "switchport access vlan 50", "exit",
        "interface ethernet 1/0/8",
        "match vlan 40 redirect interface ethernet 1/0/9")
    assert engine.state["interfaces"]["Ethernet1/0/8"]["vlan_redirects"] == [
        {"vlan": "40", "destination": "1/0/9"}
    ]
    out = exec_line(engine, "match vlan 99 redirect interface ethernet 1/0/9")
    assert "does not exist" in out, out
    ok("match vlan <vid> redirect interface 生效；不存在的 VLAN 被拒绝")

    run(engine, "exit", "vlan-port-redirect vlan maximum 1")
    assert engine.state["redirect"]["port_vlan_maximum"] == 1
    ok("vlan-port-redirect vlan maximum 1 生效")

    run(engine, "vlan 41", "exit")
    out = exec_line(engine, "interface ethernet 1/0/8")
    out = exec_line(engine, "match vlan 41 redirect interface ethernet 1/0/9")
    assert "reaches the maximum" in out, out
    ok("每个端口 redirect 的 VLAN 数达到最大值时被拒绝")
    run(engine, "exit", "no vlan-port-redirect vlan maximum")

    # 跨 VLAN 重定向：手册明确不支持，仿真器给出告警但保留配置
    run(engine, "interface ethernet 1/0/10", "exit")
    out = run(engine, "interface ethernet 1/0/8",
              "access-group 1 redirect to interface ethernet 1/0/10")[-1]
    assert "cannot forward across vlans" in out, out
    ok("跨 VLAN 重定向给出告警（手册 6.13.4：不能实现跨 VLAN 转发）")
    run(engine, "access-group 1 redirect to interface ethernet 1/0/9", "exit")

    out = exec_line(engine, "port-redirect match vlan 40 source-port ethernet 1/0/8 destination-port ethernet 1/0/9")
    assert out == "", out
    assert {"vlan": "40", "source": "1/0/8", "destination": "1/0/9"} in engine.state["redirect"]["port_redirects"]
    out = exec_line(engine, "port-redirect match vlan 40 source-port ethernet 1/0/8 destination-port ethernet 1/0/8")
    assert "cannot be the same" in out, out
    ok("port-redirect match vlan ... source-port ... destination-port ... 生效且拦截同端口")


# ---------------------------------------------------------------------------
# 6. running-config / current-mode
# ---------------------------------------------------------------------------
def check_running_config() -> None:
    print("\n--- [6/9] running-config & current-mode rendering ---")
    engine = new_engine()
    build_sw_env(engine)
    configure_exam_task(engine)
    run(engine, "vlan-port-redirect vlan maximum 100",
        "port-redirect match vlan 40 source-port ethernet 1/0/8 destination-port ethernet 1/0/9")

    current = exec_line(engine, "show running-config current-mode")
    assert "access-group 1 redirect to interface ethernet 1/0/9" in current, current
    ok("show running-config current-mode 在接口视图回显重定向")

    run(engine, "end")
    conf = exec_line(engine, "show running-config")
    assert "access-list 1 permit host 10.0.41.111" in conf, conf
    assert "access-group 1 redirect to interface ethernet 1/0/9" in conf, conf
    assert "vlan-port-redirect vlan maximum 100" in conf, conf
    assert ("port-redirect match vlan 40 source-port ethernet 1/0/8 "
            "destination-port ethernet 1/0/9") in conf, conf
    ok("running-config 完整回显 ACL / 端口重定向 / 全局 VLAN 重定向上限")


# ---------------------------------------------------------------------------
# 7. no 形式
# ---------------------------------------------------------------------------
def check_no_forms() -> None:
    print("\n--- [7/9] no forms ---")
    engine = new_engine()
    build_sw_env(engine)
    configure_exam_task(engine)
    run(engine, "interface ethernet 1/0/8",
        "no access-group 1 redirect", "exit")
    assert engine.state["interfaces"]["Ethernet1/0/8"]["flow_redirects"] == []
    out = run(engine, "interface ethernet 1/0/8", "no access-group 1 redirect")[-1]
    assert "not configured" in out, out
    ok("no access-group <acl> redirect 删除条目；重复删除给出提示")

    run(engine, "exit", "no access-list 1")
    out = exec_line(engine, "show flow-based-redirect")
    assert out == "", out
    ok("删除 ACL 后 show flow-based-redirect 无残留输出")


# ---------------------------------------------------------------------------
# 8. 持久化
# ---------------------------------------------------------------------------
def check_persistence() -> None:
    print("\n--- [8/9] write -> reload persistence ---")
    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp) / "startup-config.json"
        engine = new_engine(cfg)
        build_sw_env(engine)
        configure_exam_task(engine)
        run(engine, "end", "write")
        assert cfg.exists(), "startup-config.json not written"

        reloaded = new_engine(cfg)
        assert reloaded.load_startup_config(), "load_startup_config failed"
        iinfo = reloaded.state["interfaces"]["Ethernet1/0/8"]
        assert iinfo["flow_redirects"] == [{"acl": "1", "destination": "1/0/9"}], iinfo["flow_redirects"]
        run(reloaded, "enable")
        out = exec_line(reloaded, "show flow-based-redirect")
        assert "Ethernet1/0/9" in out, out
        out = exec_line(reloaded, "show running-config")
        assert "access-group 1 redirect to interface ethernet 1/0/9" in out, out
    ok("write 保存后重启恢复：重定向表与 running-config 均保持")


# ---------------------------------------------------------------------------
# 9. 视图隔离与帮助
# ---------------------------------------------------------------------------
def check_view_isolation() -> None:
    print("\n--- [9/9] view isolation / help ---")
    engine = new_engine()
    run(engine, "enable")
    out = exec_line(engine, "access-group 1 redirect to interface ethernet 1/0/9")
    assert "% Invalid input detected" in out, out
    ok("特权视图下不能配置重定向命令（仅在接口视图）")

    out = exec_line(engine, "show flow-based-redirect")
    assert "Flow-Based Redirect Information" not in out or out.strip() == "", out
    ok("未配置时 show flow-based-redirect 无输出")

    out = engine.get_context_help("show flow-based")
    assert "flow-based-redirect" in out, out
    run(engine, "config terminal", "interface ethernet 1/0/8")
    out = engine.get_context_help("access-group 1 redirect to ")
    assert "interface" in out, out
    out = engine.get_context_help("access-group 1 redirect to interface ")
    assert "ethernet" in out and "IFNAME" in out, out
    ok("`?` 帮助可补全 show flow-based-redirect 与 redirect 关键字")


def main() -> int:
    print("=" * 78)
    print("  CS6200 Flow-Based Redirect Acceptance Suite (手册 6.13 / 赛题第 7 题)")
    print("=" * 78)
    check_rule_library()
    check_exam_task()
    check_show_output()
    check_error_branches()
    check_vlan_redirect()
    check_running_config()
    check_no_forms()
    check_persistence()
    check_view_isolation()
    print("\n" + "=" * 78)
    print(f"  ALL REDIRECT ASSERTIONS PASSED! ({len(PASSED)} checks)")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as err:
        sys.stderr.write(f"\n[REDIRECT ASSERTION FAILED] {err}\n")
        raise SystemExit(1) from err
