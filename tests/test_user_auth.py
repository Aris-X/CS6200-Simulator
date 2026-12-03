#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CS6200 Local User / AAA Line / Online Session Acceptance Suite
==============================================================

Covers the native CS6200 behavior documented in the operation manual:

  1. Local user management (username / no username) and running-config output.
  2. View permission checks for username / show users / clear line vty / enable.
  3. Online session rendering (show users / show telnet login) and forced
     logout with clear line vty <0-31>.
  4. Persistence: write -> modify -> reload restores startup-config.

Run with: python tests/test_user_auth.py
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import List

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


def assert_invalid(engine: CS6200CLIEngine, cmd: str) -> None:
    prompt = engine.get_prompt()
    out = str(engine.execute_command(cmd) or "")
    print(f"{prompt} {cmd}")
    print(out.rstrip())
    assert "% Invalid input detected" in out, (cmd, out)


def enter_global(engine: CS6200CLIEngine) -> None:
    if engine.current_mode == "user":
        exec_line(engine, "enable")
    if engine.current_mode == "priv":
        exec_line(engine, "config terminal")


def test_local_users_and_running_config() -> None:
    print("\n--- [1/4] Local users & running-config ---")
    engine = new_engine()

    # View isolation: username is only valid in global config mode.
    assert_invalid(engine, "username test privilege 15 password 0 test")
    exec_line(engine, "enable")
    assert_invalid(engine, "username test privilege 15 password 0 test")

    enter_global(engine)
    exec_line(engine, "username test privilege 15 password 0 test")
    exec_line(engine, "username admin privilege 15 password 7 admin7")

    users = engine.state["system"]["users"]
    assert users["test"] == {
        "privilege": 15,
        "password_type": "0",
        "password": "test",
    }, users
    assert users["admin"]["password_type"] == "7", users

    exec_line(engine, "end")
    running = exec_line(engine, "show running-config")
    assert "username test privilege 15 password 0 test" in running, running
    assert "username admin privilege 15 password 7 admin7" in running, running

    # no username removes the user and the running-config line.
    enter_global(engine)
    exec_line(engine, "no username test")
    assert "test" not in engine.state["system"]["users"]
    out = exec_line(engine, "no username missing-user")
    assert "does not exist" in out, out
    exec_line(engine, "end")

    running = exec_line(engine, "show running-config")
    assert "username test " not in running, running
    assert "username admin privilege 15 password 7 admin7" in running, running
    print("  [PASS] username add/update/delete and running-config verified")


def test_stateful_aaa_commands() -> None:
    print("\n--- [2/4] AAA line / enable password / privilege ---")
    engine = new_engine()

    # show privilege is available even in user mode.
    out = exec_line(engine, "show privilege")
    assert "Current privilege level" in out, out

    assert_invalid(engine, "show users")
    assert_invalid(engine, "clear line vty 0")

    exec_line(engine, "enable")
    enter_global(engine)

    exec_line(engine, "enable password 0 cisco")
    exec_line(engine, "authentication line vty login local radius")
    exec_line(engine, "authentication line web login local")
    exec_line(engine, "authentication enable local enable")
    exec_line(engine, "authentication securityip 192.168.1.100")
    exec_line(engine, "web-auth privilege 15")

    system = engine.state["system"]
    assert system["enable_password"] == "cisco"
    assert system["enable_password_type"] == "0"
    assert system["auth_lines"]["vty"] == ["local", "radius"], system["auth_lines"]
    assert system["auth_lines"]["web"] == ["local"], system["auth_lines"]
    assert system["authentication_enable"] == ["local", "enable"]
    assert system["authentication_security_ips"] == ["192.168.1.100"]
    assert system["web_auth_privilege"] == 15

    # enable must not be accepted in global configuration mode.
    assert_invalid(engine, "enable")

    exec_line(engine, "no authentication securityip 192.168.1.100")
    out = exec_line(engine, "no authentication securityip 10.0.0.1")
    assert "not configured" in out, out
    exec_line(engine, "no authentication line vty login")
    exec_line(engine, "no web-auth privilege")
    assert "vty" not in system["auth_lines"], system["auth_lines"]
    assert system["web_auth_privilege"] is None

    exec_line(engine, "end")
    running = exec_line(engine, "show running-config")
    assert "enable password 0 cisco" in running, running
    assert "authentication enable local enable" in running, running
    assert "authentication line web login local" in running, running
    assert "authentication line vty login" not in running, running
    assert "web-auth privilege" not in running, running

    # Tab / ? completion must cover `no <command>` forms as well.
    enter_global(engine)
    assert "no" in engine.get_completions("n"), engine.get_completions("n")
    assert "no" in engine.get_completions(""), engine.get_completions("")
    assert "username" in engine.get_completions("no "), engine.get_completions("no ")
    assert engine.get_completions("no us") == ["username"], engine.get_completions("no us")
    assert "line" in engine.get_completions("no authentication "), engine.get_completions("no authentication ")
    help_no = engine.get_context_help("no")
    assert "no username <username>" in help_no, help_no
    assert "<username>" in engine.get_context_help("no username "), engine.get_context_help("no username ")
    print("  [PASS] no-form Tab / ? completion verified")


def test_online_sessions_and_clear_line() -> None:
    print("\n--- [3/4] Online sessions, show telnet login & clear line vty ---")
    engine = new_engine()
    exec_line(engine, "enable")

    sessions = engine.state["system"]["sessions"]
    assert any(s["line"] == "console 0" for s in sessions), sessions
    sessions.extend([
        {
            "line": "vty 0",
            "username": "telnet-user",
            "ip": "192.168.1.10",
            "protocol": "telnet",
            "privilege": 15,
        },
        {
            "line": "vty 1",
            "username": "ssh-user",
            "ip": "192.168.1.11",
            "protocol": "ssh",
            "privilege": 15,
        },
    ])

    users_out = exec_line(engine, "show users")
    for expected in ("console 0", "vty 0", "telnet-user", "192.168.1.10",
                     "vty 1", "ssh-user", "192.168.1.11"):
        assert expected in users_out, (expected, users_out)

    telnet_out = exec_line(engine, "show telnet login")
    assert "vty 0" in telnet_out and "telnet-user" in telnet_out, telnet_out
    assert "192.168.1.10" in telnet_out, telnet_out
    assert "ssh-user" not in telnet_out, telnet_out

    exec_line(engine, "clear line vty 0")
    assert not any(s["line"] == "vty 0" for s in engine.state["system"]["sessions"])
    users_out = exec_line(engine, "show users")
    assert "vty 0" not in users_out, users_out
    assert "vty 1" in users_out and "ssh-user" in users_out, users_out

    out = exec_line(engine, "clear line vty 9")
    assert "no online user" in out, out

    out = exec_line(engine, "show history all-users")
    assert "No command history" in out, out
    print("  [PASS] show users / show telnet login / clear line vty verified")


def test_write_reload_persistence() -> None:
    print("\n--- [4/4] write -> modify -> reload persistence ---")
    with tempfile.TemporaryDirectory(prefix="cs6200-user-auth-") as tmp_dir:
        config_path = Path(tmp_dir) / "startup-config.json"
        engine = new_engine(config_path)

        enter_global(engine)
        exec_line(engine, "username persist-user privilege 15 password 0 pwd")
        exec_line(engine, "authentication line vty login local radius")
        exec_line(engine, "end")
        out = exec_line(engine, "write memory")
        assert "[OK]" in out, out

        saved = json.loads(config_path.read_text(encoding="utf-8"))
        assert "persist-user" in saved["system"]["users"], saved["system"]
        assert saved["system"]["auth_lines"]["vty"] == ["local", "radius"]
        assert "sessions" not in saved["system"], saved["system"]

        # Delete the user and change AAA after write: running-config diverges.
        enter_global(engine)
        exec_line(engine, "no username persist-user")
        exec_line(engine, "no authentication line vty login")
        exec_line(engine, "username transient privilege 15 password 0 temp")
        exec_line(engine, "end")
        assert "persist-user" not in engine.state["system"]["users"]
        running = exec_line(engine, "show running-config")
        assert "username persist-user" not in running, running

        out = exec_line(engine, "reload")
        assert "[OK]" in out, out

        system = engine.state["system"]
        assert "persist-user" in system["users"], system["users"]
        assert system["auth_lines"]["vty"] == ["local", "radius"], system["auth_lines"]
        assert "transient" not in system["users"], system["users"]

        running = exec_line(engine, "show running-config")
        assert "username persist-user privilege 15 password 0 pwd" in running, running
        assert "authentication line vty login local radius" in running, running
        print("  [PASS] reload restored startup-config; unwritten changes dropped")


def run_user_auth_suite() -> None:
    print("=" * 78)
    print("  CS6200 Local User / AAA / Online Session — Acceptance Suite")
    print("=" * 78)
    test_local_users_and_running_config()
    test_stateful_aaa_commands()
    test_online_sessions_and_clear_line()
    test_write_reload_persistence()
    print("\n" + "=" * 78)
    print("  ALL USER/AUTH ASSERTIONS PASSED!")
    print("=" * 78)


if __name__ == "__main__":
    try:
        run_user_auth_suite()
    except AssertionError as err:
        sys.stderr.write(f"\n[USER/AUTH ASSERTION FAILED] {err}\n")
        raise SystemExit(1) from err
