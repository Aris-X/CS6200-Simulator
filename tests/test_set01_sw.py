#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CS6200 set01 交换机（SW）题目回放测试
======================================
读取 `docs/kb/exam/answers/set01-sw.md` 中 1-2/2-1/2-2/2-3/2-4/2-5/2-6/2-7/2-8/
2-9/2-11/2-12/2-13/2-15/2-17/2-42 的命令块，逐行喂给模拟器，并断言：

  1. 每个命令块都被模拟器接受（无 Invalid / Ambiguous / Incomplete）；
  2. 关键状态树字段与题面要求一致（VLAN/接口/VRF/RIP/MSTP/端口安全/AM/隔离组/
     环路检测/DHCP Snooping/ARP GUARD/SNMPv3/OSPFv3/RA/DHCPv6/OSPF MD5/
     rate-violation/镜像）；
  3. `show vlan / spanning-tree / port-security / loopback-detection / ip route /
     ipv6 interface / snmp status / running-config` 回显包含验收要点；
  4. `write` 后新建引擎能恢复上述新增状态；
  5. 反例（越界速率、未开 DHCP Snooping、未建 DHCPv6 池、非法 ARP GUARD 地址等）
     给出错误，而不是静默接受。

用法：
    python tests/test_set01_sw.py
    python tests/run_all.py test_set01_sw.py
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from cs6200.engine import CS6200CLIEngine
from cs6200.handlers import CS6200CommandHandlers

BASE_DIR = _PROJECT_ROOT
RULES_DIR = BASE_DIR / "rules"
ANSWER_FILE = BASE_DIR / "docs" / "kb" / "exam" / "answers" / "set01-sw.md"

RULE_FILENAMES: List[str] = [
    "01_system.json",
    "02_system.json",
    "03_system.json",
    "04_system.json",
    "05_system.json",
    "core_01_base.json",
    "core_02_l2.json",
    "core_03_l3.json",
    "core_04_security.json",
    "core_05_qos.json",
    "core_06_redirect.json",
]


def load_rule_paths() -> List[str]:
    paths: List[str] = []
    for name in RULE_FILENAMES:
        candidate = RULES_DIR / name
        assert candidate.is_file(), f"Required rule file not found: {name}"
        paths.append(str(candidate))
    return paths


def make_engine(persist_path: Optional[str] = None) -> CS6200CLIEngine:
    engine = CS6200CLIEngine(load_rule_paths(), persist_path=persist_path)
    CS6200CommandHandlers(engine)
    return engine


def parse_task_blocks(answer: Path) -> List[Tuple[str, List[str]]]:
    """从答案 Markdown 中按 `## <任务号-题号>` 小节提取 ```text 命令块。"""
    text = answer.read_text(encoding="utf-8")
    blocks: List[Tuple[str, List[str]]] = []
    heading: Optional[str] = None
    buffer: Optional[List[str]] = None
    for line in text.splitlines():
        if line.startswith("## "):
            heading = line.strip()
        stripped = line.strip()
        if stripped == "```text":
            buffer = []
        elif stripped == "```" and buffer is not None:
            if heading and re.match(r"^## \d+-\d+", heading):
                blocks.append((heading, buffer))
            buffer = None
        elif buffer is not None:
            buffer.append(line)
    return blocks


def exec_ok(engine: CS6200CLIEngine, command: str) -> str:
    prompt = engine.get_prompt()
    output = str(engine.execute_command(command) or "")
    if "%" in output and any(
        marker in output for marker in ("Invalid", "Ambiguous", "Incomplete")
    ):
        raise AssertionError(f"[{prompt}] 命令未被正确模拟: {command!r} -> {output!r}")
    return output


def run_blocks(engine: CS6200CLIEngine, blocks: List[Tuple[str, List[str]]]) -> None:
    for heading, lines in blocks:
        for raw in lines:
            command = raw.strip()
            if not command:
                continue
            try:
                exec_ok(engine, command)
            except AssertionError as exc:
                raise AssertionError(f"{heading}: {exc}") from exc


def section(index: int, title: str) -> None:
    print(f"\n--- [{index}] {title} ---")


def check(condition: bool, message: str) -> None:
    assert condition, message
    print(f"  [PASS] {message}")


def run_set01_sw_verification() -> None:
    print("=" * 78)
    print("  CS6200 set01 交换机（SW）题目回放测试")
    print("=" * 78)

    blocks = parse_task_blocks(ANSWER_FILE)
    expected_tasks = {
        "1-2", "2-1", "2-2", "2-3", "2-4", "2-5", "2-6", "2-7", "2-8",
        "2-9", "2-11", "2-12", "2-13", "2-15", "2-17", "2-42", "2-45",
    }
    found = {re.match(r"^## (\d+-\d+)", h).group(1) for h, _ in blocks if re.match(r"^## (\d+-\d+)", h)}
    check(found == expected_tasks, f"答案文件覆盖 {len(expected_tasks)} 道 SW 题：{sorted(found)}")

    engine = make_engine()

    # ------------------------------------------------------------------
    section(1, "逐题回放答案命令块")
    run_blocks(engine, blocks)
    print(f"  [PASS] {len(blocks)} 个命令块全部被模拟器接受")

    st = engine.state

    # ------------------------------------------------------------------
    section(2, "1-2 主机名 / VLAN / 接口 / SVI / Loopback 接口 / 10 口环回")
    check(st["system"]["hostname"] == "SW", "hostname SW")
    for vid in (21, 22, 222, 24, 25, 30, 31, 40, 50, 60, 100):
        check(vid in st["vlans"], f"VLAN {vid} 已创建")
    check(st["vlans"][40]["name"] == "XiaoShou", "VLAN40 名称 XiaoShou（销售）")
    check(st["vlans"][50]["name"] == "ChanPin", "VLAN50 名称 ChanPin（产品）")
    check(st["vlans"][60]["name"] == "XinXi", "VLAN60 名称 XinXi（信息）")
    check(st["interfaces"]["Vlan21"]["ip_address"] == "20.1.0.2/255.255.255.252", "VLAN21 IP 20.1.0.2/30")
    check(st["interfaces"]["Vlan25"]["ip_address"] == "20.1.0.9/255.255.255.252", "VLAN25 IP 20.1.0.9/30")
    check("2001:da8:20:1:0::1/96" in st["interfaces"]["Vlan25"]["ipv6_addresses"], "VLAN25 IPv6 地址")
    check(st["interfaces"]["Vlan50"]["ip_address"] == "192.168.50.1/255.255.255.0", "VLAN50 IP 192.168.50.1/24")
    check(st["interfaces"]["Vlan100"]["ip_address"] == "192.168.100.1/255.255.255.0", "VLAN100 AP 管理地址")
    check(st["interfaces"]["Loopback1"]["ip_address"] == "20.0.0.253/255.255.255.255", "Loopback1 Router-ID 地址")
    check(st["interfaces"]["Ethernet1/0/1"]["switchport_mode"] == "trunk", "1/0/1 为 trunk")
    check(st["interfaces"]["Ethernet1/0/1"]["trunk_allowed_vlans"] == "21-22;222", "1/0/1 仅放行 21/22/222")
    check(st["interfaces"]["Ethernet1/0/13"]["access_vlan"] == 50, "1/0/13 划入 VLAN50")
    check(st["interfaces"]["Ethernet1/0/20"]["access_vlan"] == 100, "1/0/20 划入 VLAN100")
    check(st["interfaces"]["Ethernet1/0/10"].get("port_loopback") is True, "1/0/10 按 IP 表打开端口环回测试")
    check(not st["interfaces"]["Ethernet1/0/11"].get("port_loopback"), "1/0/11 未开端口环回")

    # ------------------------------------------------------------------
    section(3, "2-1 / 2-2：骨干链路 trunk、telnet 登录与 enable 密码")
    for port in ("Ethernet1/0/5", "Ethernet1/0/6"):
        allowed = st["interfaces"][port]["trunk_allowed_vlan_list"]
        check(st["interfaces"][port]["switchport_mode"] == "trunk", f"{port} 为 trunk")
        check(1 not in allowed, f"{port} 不放行 VLAN1")
        check(allowed == [10, 20, 30, 40, 50, 60, 100], f"{port} 只放行必要业务 VLAN")
    user = st["system"]["users"]["***2023"]
    check(user["privilege"] == 15 and user["password"] == "***2023", "telnet 本地账号 ***2023 已创建")
    check(st["system"]["enable_password"] == "12345", "enable 密码为 12345")
    check(st["system"]["auth_lines"].get("vty") == ["local"], "vty 登录使用本地认证")
    check(st["system"].get("telnet_server") is True, "telnet-server 已启用")

    # ------------------------------------------------------------------
    section(4, "2-3 / 2-8：财务 VRF CW + RIP、因特网 VRF internet")
    check("CW" in st["vrfs"], "VRF CW 已创建")
    check(st["interfaces"]["Vlan31"]["vrf"] == "CW", "VLAN31 绑定 VRF CW")
    check(st["interfaces"]["Vlan31"]["ip_address"] == "20.1.3.1/255.255.255.128", "绑定 VRF 后重新配置财务 IP")
    check(st["rip"]["vrfs"]["CW"]["networks"] == ["20.1.3.0/25"], "RIP VRF CW 通告 20.1.3.0/25")
    check("internet" in st["vrfs"], "VRF internet 已创建")
    check(st["interfaces"]["Vlan24"]["vrf"] == "internet", "VLAN24 绑定 VRF internet")
    check(st["interfaces"]["Vlan24"]["ip_address"] == "223.23.1.2/255.255.255.248", "绑定 internet 后重新配置公网 IP")

    # ------------------------------------------------------------------
    section(5, "2-4：MSTP 域、实例、端口开销与非骨干口关闭 STP")
    stp = st["spanning_tree"]
    check(stp["enabled"] is True and stp["mode"] == "mstp", "全局启用 MSTP")
    check(stp["region"]["name"] == "SKILLS" and stp["region"]["revision"] == 1, "MSTP 域 SKILLS / revision 1")
    check(stp["region"]["instances"][1] == [10, 20], "实例 1 映射 VLAN10/20（无线用户）")
    check(stp["region"]["instances"][2] == [60], "实例 2 映射 VLAN60（信息部门）")
    check(st["interfaces"]["Ethernet1/0/5"]["stp_mst_cost"] == {1: 100, 2: 1000}, "1/0/5 实例开销控制转发路径")
    check(st["interfaces"]["Ethernet1/0/6"]["stp_mst_cost"] == {1: 1000, 2: 100}, "1/0/6 实例开销控制转发路径")
    check(st["interfaces"]["Ethernet1/0/13"]["stp_enabled"] is False, "非骨干接口关闭生成树")

    # ------------------------------------------------------------------
    section(6, "2-5：端口安全 + AM + 隔离组 FW")
    psec = st["interfaces"]["Ethernet1/0/13"]["port_security"]
    check(psec["enabled"] is True and psec["maximum"] == 20, "端口安全最大 MAC 20")
    check(psec["violation"] == "restrict", "超限动作 restrict（丢弃 + 告警）")
    check(psec["aging"] == {"time": 10, "type": "inactivity"}, "老化 10 分钟、inactivity 类型")
    check(st["am_enabled"] is True, "全局 AM 已启用")
    check(st["interfaces"]["Ethernet1/0/13"]["am"]["ip_pools"] == [{"ip": "192.168.50.20", "num": 31}],
          "AM 只放行 192.168.50.20~50（31 个地址）")
    check(st["isolate_port_groups"].get("FW") == ["Ethernet1/0/13", "Ethernet1/0/14"], "隔离组 FW 包含产品部门端口")

    # ------------------------------------------------------------------
    section(7, "2-6 / 2-7：QoS 监管与基于流的重定向")
    check("HTTP_POLICE" in st["qos"]["class_maps"], "class-map HTTP_POLICE 已创建")
    policy = st["qos"]["policy_maps"]["HTTP_POLICE_P"]["classes"][0]["policy"]
    check(policy["rate"] == 20000 and policy["burst"] == 4000 and policy["exceed_action"] == "drop",
          "policy 20000 kbit/s / 4000 KByte / drop")
    check(st["qos"]["vlan_service_policies"] == [{"policy": "HTTP_POLICE_P", "vlans": "40"}],
          "VLAN40 绑定入方向策略表")
    check(st["interfaces"]["Ethernet1/0/8"]["flow_redirects"] == [{"acl": "111", "destination": "1/0/9"}],
          "8 口源 IP 10.0.41.111 重定向到 9 口")

    # ------------------------------------------------------------------
    section(8, "2-9：环路检测 / 私设 DHCP / ARP GUARD")
    check(st["loopback_detection"]["interval_time"] == 10, "环路检测间隔 10s")
    check(st["loopback_detection"]["control_recovery"] == 1800, "受控恢复时间 30 分钟")
    for port in ("Ethernet1/0/15", "Ethernet1/0/16"):
        info = st["interfaces"][port]
        check(info["loopback_detection"]["vlans"] == [60], f"{port} 检测 VLAN60")
        check(info["loopback_detection"]["control"] == "shutdown", f"{port} 发现环路关闭端口")
    check(st["dhcp_snooping"]["enabled"] is True, "DHCP Snooping 已启用")
    check(st["interfaces"]["Ethernet1/0/15"]["dhcp_snooping_action"] == {"action": "shutdown", "recovery": None},
          "私设 DHCP 服务器关闭端口")
    check(st["interfaces"]["Ethernet1/0/5"]["dhcp_snooping_trust"] is True, "上行口配置 DHCP Snooping 信任")
    check(st["interfaces"]["Ethernet1/0/15"]["arp_guard"] == ["192.168.60.1"], "VLAN60 网关 ARP GUARD")

    # ------------------------------------------------------------------
    section(9, "2-11：SNMPv3")
    snmp = st["snmp"]
    check(snmp["enabled"] is True and snmp["engineid"] == "000000000000000000000001", "SNMP 开启并配置 engineid")
    check(snmp["views"]["SKILLS_R"] == [{"oid": "1", "action": "include"}], "读视图 SKILLS_R")
    check(snmp["views"]["SKILLS_W"] == [{"oid": "1", "action": "include"}], "写视图 SKILLS_W")
    check(snmp["groups"]["GROUP2023"] == {"level": "authpriv", "read": "SKILLS_R", "write": "SKILLS_W"},
          "组 GROUP2023 最高安全级别 + 读写视图")
    check(snmp["users"]["USER2023"] == {
        "group": "GROUP2023",
        "level": "authpriv",
        "auth": "sha",
        "key": "Pass-1234",
        "priv": "aes",
        "priv_key": "Pass-1234",
    }, "用户 USER2023 AES 加密 + SHA 认证")
    check(snmp["hosts"] == [{"ip": "20.10.11.99", "version": "v3", "level": "authpriv", "user": "USER2023"}],
          "v3 Trap 目的 20.10.11.99")
    check(snmp["trap_source"] == "20.0.0.253", "Trap 源地址使用 Loopback1")

    # ------------------------------------------------------------------
    section(10, "2-12 / 2-13 / 2-15：OSPFv3、RA/DHCPv6、OSPF MD5 与默认路由")
    ospfv3 = st["ospfv3"]["processes"]["1"]
    check(ospfv3["router_id"] == "20.0.0.253", "OSPFv3 Router ID 20.0.0.253")
    for vlan in (25, 30, 40, 50, 60):
        check(st["interfaces"][f"Vlan{vlan}"]["ospfv3"]["area"] == "0", f"VLAN{vlan} 使能 OSPFv3 area 0")
    nd = st["interfaces"]["Vlan50"]["ipv6_nd"]
    check(nd["ra_lifetime"] == 7200, "RA 生存期 7200s（2 小时）")
    check(nd["managed_config"] is True, "RA 指示地址由 DHCPv6 分配")
    check(nd["prefixes"] == [{"prefix": "2001:da8:192:168:50::/96", "off_link": False, "no_autoconfig": False}],
          "公告销售部门 IPv6 前缀")
    check(st["ipv6_dhcp"]["service"] is True, "service dhcpv6 已开启")
    pool = st["ipv6_dhcp"]["pools"]["POOLv6-50"]
    check(pool["network_address"] == "2001:da8:192:168:50::/96", "DHCPv6 地址池使用 /96 前缀")
    check(pool["dns_servers"] == ["2400:3200::1"], "DHCPv6 DNS 2400:3200::1")
    check(pool["excluded_addresses"] == ["2001:da8:192:168:50::1"], "排除网关地址")
    check(st["interfaces"]["Vlan50"]["ipv6_dhcp_server"]["pool"] == "POOLv6-50", "VLAN50 绑定 DHCPv6 地址池")
    ospf = st["ospf"]["processes"]["1"]
    check(ospf.get("router_id") == "20.0.0.253", "OSPFv2 Router ID 已配置")
    check(len(ospf["networks"]) == 9 and all(n["area"] == "0" for n in ospf["networks"]), "OSPF 9 条 network 均在 area 0")
    check(st["interfaces"]["Vlan21"]["ospf_auth"] == {"mode": "message-digest", "key": "Skills-2023", "key_type": "0"},
          "OSPF 接口 MD5 认证与密钥")
    check(st["static_routes"] == [{"network": "0.0.0.0", "mask": "0.0.0.0", "prefix_len": 0,
                                   "next_hop": "20.1.0.6", "distance": 1}], "默认路由指向 AC 20.1.0.6")

    # ------------------------------------------------------------------
    section(11, "2-17 / 2-42：rate-violation + MTU、端口镜像")
    port11 = st["interfaces"]["Ethernet1/0/11"]
    check(port11["rate_violation"] == {"rate": 30000, "recovery": 300}, "11 口速率违背 30000、恢复 300s")
    check(port11["mtu"] == 1600, "11 口 MTU 1600")
    session = st["monitor"]["sessions"]["1"]
    check(session["destinations"] == ["Ethernet1/0/8"], "镜像目的端口 1/0/8")
    check(session["sources"] == [
        {"interface": "Ethernet1/0/5", "direction": "both"},
        {"interface": "Ethernet1/0/6", "direction": "both"},
    ], "镜像源端口 1/0/5、1/0/6 双向")

    # ------------------------------------------------------------------
    section(11.1, "2-45（SW 侧）：DHCP 中继到 AC loopback1")
    check(st["dhcp"]["service"] is True, "service dhcp 已启动")
    check(st["dhcp"]["forward_bootps"] is True, "ip forward-protocol udp bootps 已配置")
    check(st["interfaces"]["Vlan50"]["helper_addresses"] == ["20.1.1.254"], "VLAN50 中继指向 AC loopback1")

    # ------------------------------------------------------------------
    section(12, "show 回显验收")
    vlan_out = exec_ok(engine, "show vlan")
    for text in ("XiaoShou", "ChanPin", "XinXi", "AP-Manage", "CW-30", "Ethernet1/0/13"):
        check(text in vlan_out, f"show vlan 包含 {text}")
    stp_out = exec_ok(engine, "show spanning-tree mst config")
    for text in ("SKILLS", "Revision  1", "1          10;20", "2          60"):
        check(text in stp_out, f"show spanning-tree mst config 包含 {text!r}")
    ps_out = exec_ok(engine, "show port-security interface ethernet 1/0/13")
    for text in ("Enabled", "20", "restrict", "10", "inactivity"):
        check(text in ps_out, f"show port-security 包含 {text}")
    ld_out = exec_ok(engine, "show loopback-detection")
    for text in ("1800", "Ethernet1/0/15", "shutdown", "60"):
        check(text in ld_out, f"show loopback-detection 包含 {text}")
    route_out = exec_ok(engine, "show ip route")
    check("S      0.0.0.0/0" in route_out and "20.1.0.6" in route_out, "show ip route 含默认路由")
    v6_out = exec_ok(engine, "show ipv6 interface vlan 50")
    check("2001:da8:192:168:50::1/96" in v6_out, "show ipv6 interface 含 VLAN50 地址")
    snmp_out = exec_ok(engine, "show snmp status")
    for text in ("GROUP2023", "USER2023", "authpriv aes", "auth sha", "20.10.11.99", "20.0.0.253"):
        check(text in snmp_out, f"show snmp status 包含 {text}")
    if_out = exec_ok(engine, "show interface ethernet 1/0/11")
    check("Rate violation: 30000" in if_out and "MTU 1600" in if_out, "show interface 显示 rate-violation/MTU")
    if10_out = exec_ok(engine, "show interface ethernet 1/0/10")
    check("Loopback test: enabled" in if10_out, "show interface 1/0/10 显示端口环回测试")
    running = exec_ok(engine, "show running-config")
    for text in (
        "monitor session 1 destination interface ethernet 1/0/8",
        "monitor session 1 source interface ethernet 1/0/5 both",
        "rate-violation 30000 recovery 300",
        "arp-guard ip 192.168.60.1",
        "ip dhcp snooping action shutdown",
        "snmp-server user USER2023 GROUP2023 authpriv aes Pass-1234 auth sha Pass-1234",
        "ipv6 nd ra-lifetime 7200",
        "ipv6 dhcp server POOLv6-50",
        "network-address 2001:da8:192:168:50::/96",
        "router ipv6 ospf 1",
        "router-id 20.0.0.253",
        "ip ospf authentication message-digest",
        "service dhcp",
        "ip forward-protocol udp bootps",
        "ip helper-address 20.1.1.254",
    ):
        check(text in running, f"running-config 包含 {text!r}")

    # ------------------------------------------------------------------
    section(13, "write / reload 持久化")
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = str(Path(tmpdir) / "startup-config.json")
        engine2 = make_engine(persist_path=config_path)
        run_blocks(engine2, blocks)
        exec_ok(engine2, "write memory")
        reloaded = make_engine(persist_path=config_path)
        check(reloaded.load_startup_config() is True, "启动配置恢复成功")
        st2 = reloaded.state
        check(st2["snmp"]["users"]["USER2023"]["key"] == "Pass-1234", "重启后 SNMP 认证密钥恢复")
        check(st2["snmp"]["users"]["USER2023"]["priv"] == "aes", "重启后 SNMP AES 算法恢复")
        check(st2["snmp"]["users"]["USER2023"]["priv_key"] == "Pass-1234", "重启后 SNMP 加密密钥恢复")
        check(st2["monitor"]["sessions"]["1"]["destinations"] == ["Ethernet1/0/8"], "重启后镜像会话恢复")
        check(st2["interfaces"]["Ethernet1/0/11"]["rate_violation"]["rate"] == 30000, "重启后 rate-violation 恢复")
        check(st2["interfaces"]["Vlan50"]["ipv6_nd"]["ra_lifetime"] == 7200, "重启后 RA 配置恢复")
        check(st2["ipv6_dhcp"]["pools"]["POOLv6-50"]["network_address"] == "2001:da8:192:168:50::/96",
              "重启后 DHCPv6 池恢复")
        check(st2["ospfv3"]["processes"]["1"]["router_id"] == "20.0.0.253", "重启后 OSPFv3 进程恢复")
        check(st2["interfaces"]["Vlan21"]["ospf_auth"]["key"] == "Skills-2023", "重启后 OSPF MD5 密钥恢复")
        check(st2["dhcp"]["service"] is True, "重启后 DHCP 中继服务恢复")
        check(st2["interfaces"]["Vlan50"]["helper_addresses"] == ["20.1.1.254"], "重启后 DHCP helper 地址恢复")

    # ------------------------------------------------------------------
    section(14, "反例：越界/前置条件/非法参数不得静默通过")
    neg = make_engine()
    exec_ok(neg, "enable")
    exec_ok(neg, "config terminal")
    exec_ok(neg, "interface ethernet 1/0/11")
    out = str(neg.execute_command("rate-violation 100") or "")
    check("% Invalid" in out, "rate-violation 低于 200 被拒绝")
    out = str(neg.execute_command("rate-violation 30000 recovery 90000") or "")
    check("% Invalid" in out, "recovery 超出 0-86400 被拒绝")
    out = str(neg.execute_command("arp-guard ip 192.168.60") or "")
    check("% Invalid" in out, "非法 ARP GUARD 地址被拒绝")
    out = str(neg.execute_command("ip dhcp snooping action shutdown") or "")
    check("% DHCP snooping is not enabled" in out, "未全局开启 DHCP Snooping 时配置 action 被拒绝")
    out = str(neg.execute_command("ipv6 dhcp server NOPE") or "")
    check("% DHCPv6 pool NOPE does not exist" in out, "引用不存在的 DHCPv6 池被拒绝")
    exec_ok(neg, "exit")
    exec_ok(neg, "interface vlan 50")
    out = str(neg.execute_command("ipv6 dhcp server NOPE") or "")
    check("does not exist" in out, "接口绑定不存在的 DHCPv6 池被拒绝")

    # SNMPv3 用户隐私参数：aes/3des 合法，未知算法与 authNoPriv 带隐私参数非法
    neg_snmp = make_engine()
    exec_ok(neg_snmp, "enable")
    exec_ok(neg_snmp, "config terminal")
    out = str(neg_snmp.execute_command(
        "snmp-server user U1 G1 authPriv rc4 Pass-1234 auth sha Pass-1234") or "")
    check("% Invalid" in out, "未知隐私算法 rc4 被拒绝")
    out = str(neg_snmp.execute_command(
        "snmp-server user U1 G1 authNoPriv aes Pass-1234 auth sha Pass-1234") or "")
    check("% Invalid" in out, "authNoPriv 携带隐私参数被拒绝")
    exec_ok(neg_snmp, "snmp-server user U2 G2 authPriv 3des Old-1234 auth md5 Old-1234")
    check(neg_snmp.state["snmp"]["users"]["U2"]["priv"] == "3des", "3DES 隐私算法保持兼容")

    # no 形式恢复
    neg2 = make_engine()
    for command in ("enable", "config terminal", "interface vlan 50", "ipv6 nd ra-lifetime 7200"):
        exec_ok(neg2, command)
    check(neg2.state["interfaces"]["Vlan50"]["ipv6_nd"]["ra_lifetime"] == 7200, "RA 生存期已配置")
    exec_ok(neg2, "no ipv6 nd ra-lifetime")
    check(neg2.state["interfaces"]["Vlan50"]["ipv6_nd"]["ra_lifetime"] is None, "no ipv6 nd ra-lifetime 恢复默认")

    print("\n" + "=" * 78)
    print("  ALL SET01 SW ASSERTIONS PASSED!")
    print("=" * 78)


if __name__ == "__main__":
    try:
        run_set01_sw_verification()
    except AssertionError as err:
        sys.stderr.write(f"\n[SET01 SW ASSERTION FAILED] {err}\n")
        raise SystemExit(1) from err
