#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CS6200 SSH Server Acceptance Suite
==================================

Covers the SSH server commands documented in the operation manual
section 1.2.2.2 (PDF 1-17 -- 1-18):

  1. ssh-server enable / no ssh-server enable
  2. ssh-server timeout <timeout> / no ssh-server timeout
  3. ssh-server authentication-retries <n> / no ssh-server authentication-retries
  4. ssh-server host-key create rsa modulus <modulus>
  5. show crypto key / crypto key clear rsa
  6. terminal monitor / terminal no monitor
  7. write -> reload persistence of the SSH server state

manual gap note:
  The manual gives neither the default values nor the valid ranges for
  <timeout>, <authentication-retries> and <modulus>, nor a sample output
  for `show crypto key`. The values used below (timeout 120/1-120,
  retries 3/1-10, modulus 1024/512-2048, and the key-information text)
  are simulator conventions and are marked [待核对] in the rule params.
  Network searches for an authoritative DCN command reference were
  unavailable from this environment.

Run with: python tests/test_ssh.py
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

BASE_DIR = _PROJECT_ROOT
RULES_DIR = BASE_DIR / "rules"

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


def assert_invalid(engine: CS6200CLIEngine, cmd: str) -> str:
    prompt = engine.get_prompt()
    out = str(engine.execute_command(cmd) or "")
    print(f"{prompt} {cmd}")
    print(out.rstrip())
    # 视图/语法错误由引擎报 "% Invalid input detected"，参数范围错误由
    # handlers 报 "% Invalid SSH ..."；两类都视为拒绝执行。
    assert "% Invalid" in out, (cmd, out)
    return out


def enter_global(engine: CS6200CLIEngine) -> None:
    if engine.current_mode == "user":
        exec_line(engine, "enable")
    if engine.current_mode == "priv":
        exec_line(engine, "config terminal")


def test_ssh_server_and_running_config() -> None:
    print("\n--- [1/4] ssh-server enable/timeout/retries/host-key ---")
    engine = new_engine()

    # View isolation: ssh-server is a global-config command.
    assert_invalid(engine, "ssh-server enable")
    exec_line(engine, "enable")
    assert_invalid(engine, "ssh-server enable")
    enter_global(engine)

    exec_line(engine, "ssh-server enable")
    system = engine.state["system"]
    assert system["ssh_server"] is True, system
    # 手册示例仅执行 ssh-server enable 即可登录，模拟器自动生成缺省 1024 位主机密钥
    assert system["ssh_server_host_key"]["modulus"] == 1024, system

    exec_line(engine, "ssh-server timeout 60")
    exec_line(engine, "ssh-server authentication-retries 5")
    exec_line(engine, "ssh-server host-key create rsa modulus 2048")
    assert system["ssh_server_timeout"] == 60, system
    assert system["ssh_server_auth_retries"] == 5, system
    assert system["ssh_server_host_key"]["modulus"] == 2048, system

    exec_line(engine, "end")
    running = exec_line(engine, "show running-config")
    assert "ssh-server enable" in running, running
    assert "ssh-server timeout 60" in running, running
    assert "ssh-server authentication-retries 5" in running, running
    # 主机密钥是生成结果，不属于配置行
    assert "ssh-server host-key" not in running, running

    crypto = exec_line(engine, "show crypto key")
    assert "RSA" in crypto, crypto
    assert "2048 bits" in crypto, crypto
    assert "Key fingerprint" in crypto, crypto
    fingerprint = system["ssh_server_host_key"]["fingerprint"]
    assert fingerprint in crypto, (fingerprint, crypto)

    # no forms restore defaults / disable the server, and remove config lines.
    enter_global(engine)
    exec_line(engine, "no ssh-server timeout")
    exec_line(engine, "no ssh-server authentication-retries")
    assert system["ssh_server_timeout"] is None, system
    assert system["ssh_server_auth_retries"] is None, system
    exec_line(engine, "no ssh-server enable")
    assert system["ssh_server"] is False, system
    # 关闭 SSH 服务不清除已生成的主机密钥
    assert system["ssh_server_host_key"] is not None, system

    exec_line(engine, "end")
    running = exec_line(engine, "show running-config")
    assert "ssh-server enable" not in running, running
    assert "ssh-server timeout" not in running, running
    assert "ssh-server authentication-retries" not in running, running
    print("  [PASS] SSH server commands + running-config verified")


def test_ranges_and_errors() -> None:
    print("\n--- [2/4] Invalid ranges and missing parameters ---")
    engine = new_engine()
    exec_line(engine, "enable")
    enter_global(engine)

    assert "% Invalid" in assert_invalid(engine, "ssh-server timeout 0")
    assert "% Invalid" in assert_invalid(engine, "ssh-server timeout 121")
    assert "% Invalid" in assert_invalid(engine, "ssh-server timeout 1.5")
    assert "% Invalid" in assert_invalid(engine, "ssh-server authentication-retries 0")
    assert "% Invalid" in assert_invalid(engine, "ssh-server authentication-retries 11")
    assert "% Invalid" in assert_invalid(engine, "ssh-server host-key create rsa modulus 1000")
    assert "% Invalid" in assert_invalid(engine, "ssh-server host-key create rsa modulus 4096")

    # 边界值必须接受
    exec_line(engine, "ssh-server timeout 1")
    exec_line(engine, "ssh-server timeout 120")
    exec_line(engine, "ssh-server authentication-retries 1")
    exec_line(engine, "ssh-server authentication-retries 10")
    exec_line(engine, "ssh-server host-key create rsa modulus 512")
    exec_line(engine, "ssh-server host-key create rsa modulus 2048")
    assert engine.state["system"]["ssh_server_timeout"] == 120
    assert engine.state["system"]["ssh_server_auth_retries"] == 10
    assert engine.state["system"]["ssh_server_host_key"]["modulus"] == 2048

    # 参数缺失必须被引擎拒绝，而不是被当作合法配置。
    out = str(engine.execute_command("ssh-server timeout") or "")
    print(f"{engine.get_prompt()} ssh-server timeout\n{out.rstrip()}")
    assert "% Invalid" in out, out
    print("  [PASS] range checks and incomplete-command handling verified")


def test_show_crypto_key_clear_and_terminal_monitor() -> None:
    print("\n--- [3/4] show crypto key / clear / terminal monitor ---")
    engine = new_engine()
    exec_line(engine, "enable")

    # No host key generated yet.
    out = exec_line(engine, "show crypto key")
    assert "not generated" in out, out

    enter_global(engine)
    exec_line(engine, "ssh-server enable")
    exec_line(engine, "end")
    crypto = exec_line(engine, "show crypto key")
    assert "1024 bits" in crypto, crypto

    # crypto key clear rsa removes the key; show reflects it.
    exec_line(engine, "crypto key clear rsa")
    assert engine.state["system"]["ssh_server_host_key"] is None
    out = exec_line(engine, "show crypto key")
    assert "not generated" in out, out

    # Re-enabling regenerates the default key.
    enter_global(engine)
    exec_line(engine, "ssh-server enable")
    assert engine.state["system"]["ssh_server_host_key"]["modulus"] == 1024
    exec_line(engine, "end")

    # terminal monitor / terminal no monitor are privilege-mode commands.
    exec_line(engine, "terminal monitor")
    assert engine.state["system"]["terminal_monitor"] is True
    exec_line(engine, "terminal no monitor")
    assert engine.state["system"]["terminal_monitor"] is False
    enter_global(engine)
    assert_invalid(engine, "terminal monitor")
    exec_line(engine, "end")

    # show crypto key / crypto key clear rsa are privilege-mode commands.
    enter_global(engine)
    assert_invalid(engine, "show crypto key")
    assert_invalid(engine, "crypto key clear rsa")
    exec_line(engine, "end")
    print("  [PASS] crypto key lifecycle and terminal monitor verified")


def test_write_reload_persistence() -> None:
    print("\n--- [4/4] write -> reload persistence ---")
    with tempfile.TemporaryDirectory(prefix="cs6200-ssh-") as tmp_dir:
        config_path = Path(tmp_dir) / "startup-config.json"
        engine = new_engine(config_path)

        enter_global(engine)
        exec_line(engine, "ssh-server enable")
        exec_line(engine, "ssh-server timeout 90")
        exec_line(engine, "ssh-server authentication-retries 7")
        exec_line(engine, "ssh-server host-key create rsa modulus 1536")
        exec_line(engine, "end")
        exec_line(engine, "terminal monitor")
        out = exec_line(engine, "write memory")
        assert "[OK]" in out, out

        saved = json.loads(config_path.read_text(encoding="utf-8"))
        system = saved["system"]
        assert system["ssh_server"] is True, system
        assert system["ssh_server_timeout"] == 90, system
        assert system["ssh_server_auth_retries"] == 7, system
        assert system["ssh_server_host_key"]["modulus"] == 1536, system
        # terminal monitor 是会话运行时状态，不写 startup-config
        assert "terminal_monitor" not in system, system
        fingerprint = system["ssh_server_host_key"]["fingerprint"]

        # 修改运行配置后 reload，应恢复到 write 保存的 startup-config。
        enter_global(engine)
        exec_line(engine, "no ssh-server enable")
        exec_line(engine, "ssh-server timeout 30")
        exec_line(engine, "end")
        exec_line(engine, "reload")
        system = engine.state["system"]
        assert system["ssh_server"] is True, system
        assert system["ssh_server_timeout"] == 90, system
        assert system["ssh_server_host_key"]["modulus"] == 1536, system

        # 模拟重启：新引擎从同一 startup-config 恢复。
        restarted = new_engine(config_path)
        assert restarted.load_startup_config() is True
        rsystem = restarted.state["system"]
        assert rsystem["ssh_server"] is True, rsystem
        assert rsystem["ssh_server_timeout"] == 90, rsystem
        assert rsystem["ssh_server_auth_retries"] == 7, rsystem
        assert rsystem["ssh_server_host_key"]["modulus"] == 1536, rsystem
        assert rsystem["ssh_server_host_key"]["fingerprint"] == fingerprint, rsystem

        exec_line(restarted, "enable")
        running = exec_line(restarted, "show running-config")
        assert "ssh-server enable" in running, running
        assert "ssh-server timeout 90" in running, running
        assert "ssh-server authentication-retries 7" in running, running
        crypto = exec_line(restarted, "show crypto key")
        assert "1536 bits" in crypto, crypto
        assert fingerprint in crypto, crypto
    print("  [PASS] write/reload restored SSH server state and host key")


def main() -> int:
    test_ssh_server_and_running_config()
    test_ranges_and_errors()
    test_show_crypto_key_clear_and_terminal_monitor()
    test_write_reload_persistence()
    print("\n" + "=" * 78)
    print("  ALL SSH ASSERTIONS PASSED!")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as err:
        sys.stderr.write(f"\n[SSH ASSERTION FAILED] {err}\n")
        raise SystemExit(1) from err
