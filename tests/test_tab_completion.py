#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CS6200 Tab Completion (真机风格补全) Acceptance Suite
=====================================================

针对“模拟器无法像真机一样用 Tab 一路敲完第 7 题”的缺陷回归，
锁定 engine.get_completions() + cli.py 渲染层的以下真机行为：

  1. 视图隔离：补全只给当前视图（含可跳转的 global 视图）的合法关键字。
  2. 关键字补全：唯一前缀由命令行层补全并追加空格（此处的候选必须唯一）。
  3. 参数槽位补全：<IFNAME>/<interface-id> -> 真实物理口 1/0/1~1/0/24；
     <aclname> -> 已配置的 ACL 编号/名称；<vlan-id> -> 已创建的 VLAN。
  4. 复合候选拆分：`ethernet <IFNAME>` 只能补出 `ethernet`，绝不能整段插入。
  5. 数值序展示：1/0/2 排在 1/0/10 之前（cli.natural_key）。
  6. 候选列渲染：按终端宽度自适应列数，不产生空格/尖括号垃圾词。
  7. 第 7 题整链：access-group 1 redirect to interface ethernet 1/0/9 可用，
     show flow-based-redirect 正确回显源口 8 / 目的口 9。

Run with: python tests/test_tab_completion.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List

# 测试位于 tests/ 子目录：先把项目根目录加入 sys.path，兼容
# `python tests/test_xxx.py` 与 `python -m tests.test_xxx` 两种运行方式。
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from cs6200 import cli
from cs6200.engine import CS6200CLIEngine
from cs6200.handlers import CS6200CommandHandlers

BASE_DIR = _PROJECT_ROOT  # 项目根目录（tests/ 的上一级）
RULES_DIR = BASE_DIR / "rules"  # 11 份命令规则所在目录

PASSED: List[str] = []


def ok(label: str) -> None:
    PASSED.append(label)
    print(f"  [PASS] {label}")


def new_engine() -> CS6200CLIEngine:
    engine = CS6200CLIEngine(cli.resolve_rule_paths(RULES_DIR), persist_path=None)
    CS6200CommandHandlers(engine)
    return engine


def run(engine: CS6200CLIEngine, *cmds: str) -> str:
    out = ""
    for cmd in cmds:
        out = engine.execute_command(cmd) or ""
    return out


def comp(engine: CS6200CLIEngine, line: str) -> List[str]:
    return list(engine.get_completions(line))


def main() -> int:
    # ------------------------------------------------------------------
    # [1] 视图隔离与关键字补全
    # ------------------------------------------------------------------
    print("\n--- [1] 视图隔离与关键字补全 ---")
    e = new_engine()
    assert e.get_prompt() == "Switch>", e.get_prompt()
    user_words = comp(e, "")
    assert "enable" in user_words, user_words
    assert "switchport" not in user_words, f"user 视图不应出现 switchport: {user_words}"
    assert "access-group" not in user_words, f"user 视图不应出现 access-group: {user_words}"
    ok("Switch> 空行 Tab 仅列出用户模式命令（无 switchport / access-group）")

    run(e, "enable")
    assert comp(e, "con") == ["config"], comp(e, "con")
    ok("Switch# 下 `con` + Tab 唯一补全为 config")

    run(e, "config")
    cfg_words = comp(e, "")
    for kw in ("interface", "access-list", "vlan"):
        assert kw in cfg_words, f"global 视图缺 {kw}: {cfg_words[:10]}"
    assert comp(e, "int") == ["interface"], comp(e, "int")
    ok("Switch(config)# 空行 Tab 与 `int` 唯一补全均正确")

    # ------------------------------------------------------------------
    # [2] 参数槽位：接口名补全
    # ------------------------------------------------------------------
    print("\n--- [2] 参数槽位：<IFNAME> 补全为真实物理口 ---")
    ports = comp(e, "interface ethernet ")
    assert len(ports) == 24, f"应补全 24 个千兆口，实际 {len(ports)}: {ports}"
    assert ports[0] == "1/0/1", ports[:3]
    for must in ("1/0/8", "1/0/9", "1/0/24"):
        assert must in ports, f"{must} 不在接口补全候选里: {ports}"
    ok("`interface ethernet ` + Tab 列出 1/0/1 ~ 1/0/24（含第 7 题用到的 8、9 口）")

    ordered = [t for t, _ in cli.normalize_completions(ports)]
    assert ordered.index("1/0/2") < ordered.index("1/0/10"), ordered
    assert ordered[:3] == ["1/0/1", "1/0/2", "1/0/3"], ordered[:3]
    ok("cli 层按数值序重排端口候选（1/0/2 在 1/0/10 之前）")

    # ------------------------------------------------------------------
    # [3] 参数槽位：ACL 编号补全
    # ------------------------------------------------------------------
    print("\n--- [3] 参数槽位：<aclname> 补全为已配置 ACL ---")
    run(e, "interface ethernet 1/0/8")
    assert e.get_prompt().startswith("Switch(Config-If-Ethernet1/0/8)"), e.get_prompt()
    assert comp(e, "access-group ") == [], f"未配置 ACL 时不应有候选: {comp(e, 'access-group ')}"
    ok("未配置 ACL 时 `access-group ` + Tab 无候选（与真机一致，不乱造选项）")

    run(e, "exit", "access-list 1 permit host 10.0.41.111", "interface ethernet 1/0/8")
    assert comp(e, "access-group ") == ["1"], comp(e, "access-group ")
    assert comp(e, "no access-group ") == ["1"], comp(e, "no access-group ")
    ok("配置 access-list 1 后 `access-group ` / `no access-group ` 均补出 1")

    # ------------------------------------------------------------------
    # [4] 复合候选拆分（关键 bug：曾补出 "ethernet <IFNAME>"）
    # ------------------------------------------------------------------
    print("\n--- [4] 复合候选拆分 ---")
    stage = comp(e, "access-group 1 redirect to interface ")
    assert "ethernet" in stage, f"应补出关键字 ethernet: {stage}"
    assert all(" " not in c and "<" not in c for c in stage), f"候选不得含空格/尖括号: {stage[:5]}"
    ok("`... redirect to interface ` + Tab 补出 `ethernet`，不再插入 `ethernet <IFNAME>`")

    dst = comp(e, "access-group 1 redirect to interface ethernet ")
    assert len(dst) == 24 and "1/0/9" in dst, dst
    assert comp(e, "access-group 1 redirect to interface ethernet 1/0/9") == ["1/0/9"]
    ok("目的端口补全：列出 24 口，`1/0/9` 前缀可唯一补全")

    # ------------------------------------------------------------------
    # [5] 参数槽位：VLAN 补全
    # ------------------------------------------------------------------
    print("\n--- [5] 参数槽位：<vlan-id> 补全为已创建 VLAN ---")
    run(e, "exit", "vlan 40", "exit", "interface ethernet 1/0/8")
    vlans = comp(e, "match vlan ")
    assert "40" in vlans and "1" in vlans, vlans
    ok("`match vlan ` + Tab 补出已创建 VLAN（1 / 40）")

    # ------------------------------------------------------------------
    # [6] 全量候选卫生检查
    # ------------------------------------------------------------------
    print("\n--- [6] 候选卫生与收尾行为 ---")
    prefixes = [
        "", "a", "access-group ", "access-group 1 redirect to interface ",
        "interface ", "interface ethernet ", "match ", "switchport ", "show ", "no ",
    ]
    bad = [(p, c) for p in prefixes for c in comp(e, p) if " " in c or "<" in c or "*" in c]
    assert not bad, f"候选里出现非法词: {bad[:5]}"
    ok("所有前缀的 Tab 候选均不含空格 / 尖括号 / 通配符")

    assert comp(e, "access-group 1 redirect to interface ethernet 1/0/9 ") == []
    ok("命令已完整（行尾空格）时 Tab 不再给候选")

    # ------------------------------------------------------------------
    # [7] 第 7 题整链 + 列渲染
    # ------------------------------------------------------------------
    print("\n--- [7] 第 7 题整链与列渲染 ---")
    run(e, "access-group 1 redirect to interface ethernet 1/0/9")
    out = run(e, "exit")
    assert "% Invalid" not in out, out
    show = run(e, "show flow-based-redirect")
    for must in ("Ethernet1/0/8", "Ethernet1/0/9", "1"):
        assert must in show, show
    ok("补全出的整条命令生效：show flow-based-redirect 回显 1/0/8 -> 1/0/9 (ACL 1)")

    detail = run(e, "show flow-based-redirect interface ethernet 1/0/8")
    assert "Ethernet1/0/8" in detail and "1/0/9" in detail, detail
    ok("show flow-based-redirect interface ethernet 1/0/8 回显 access-group 1 redirect 明细")

    cols = cli.format_candidate_columns(cli.normalize_completions(
        comp(e, "show flow-based-redirect interface ethernet ")
    ))
    lines = cols.splitlines()
    assert len(lines) >= 2, cols
    assert all("  " in line for line in lines), cols
    assert all("1/0/9" not in line or "1/0/90" not in line for line in lines), cols
    ok(f"候选分栏渲染：24 口按终端宽度排成 {len(lines)} 行")

    print("\n" + "=" * 78)
    print(f"  ALL TAB-COMPLETION ASSERTIONS PASSED! ({len(PASSED)} checks)")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as err:
        sys.stderr.write(f"\n[TAB-COMPLETION ASSERTION FAILED] {err}\n")
        raise SystemExit(1) from err
