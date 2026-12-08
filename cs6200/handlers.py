#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Digital China (神州数码) CS6200 Series Switch Command Handlers
=============================================================
核心网络协议状态树联动、前置条件校验 (requires) 与 Show 命令表格渲染 (`handlers.py`)

架构约定：
1. `CS6200CommandHandlers(engine)` 在初始化时将 `self.handle` 绑定到 `engine.handler_callback`，
   并向 `engine` 动态补充注册 5 条二层与 DHCP 查看命令规则（`show vlan`、`show spanning-tree`、
   `show port-group`、`show mac-address-table`、`show ip dhcp binding`）。
2. 视图跳转类命令（`interface.*`、单 VLAN 的 `vlan.create`、`router.ospf`、`dhcp.pool`、
   `acl.*.named`、`time_range.create`、`vrf.instance`、`builtin.*`）在完成状态节点初始化后
   返回 `None`，交由 `engine.py` 继续执行 `push_view()` / `pop_view()` 视图栈切换。
3. 其余已接管命令返回 `""` 或具体的提示/告警/表格字符串。
"""

from __future__ import annotations

import copy
import hashlib
import ipaddress
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from .engine import CS6200CLIEngine, CommandRule, SyntaxParser


class CS6200CommandHandlers:
    """神州数码 CS6200 交换机协议状态联动与 Show 输出处理器"""

    # SSH 服务器参数缺省值（手册 1.2.2.2 只给出命令表，未给出范围/缺省值；
    # 以下取值属模拟器约定，已在知识库/规则参数中标注 [待核对]）
    # timeout 缺省 120、authentication-retries 缺省 3、host-key modulus 缺省 1024
    SSH_DEFAULT_HOST_KEY_MODULUS = 1024
    SSH_TIMEOUT_RANGE = (1, 120)
    SSH_AUTH_RETRIES_RANGE = (1, 10)
    SSH_MODULUS_RANGE = (512, 2048)

    # 视图跳转类 state_key（初始化状态后必须返回 None 交由 engine.py 压栈/弹栈）
    VIEW_TRANSITION_KEYS: Set[str] = {
        "builtin.exit",
        "builtin.end",
        "builtin.write",
        "system.enable",
        "system.config",
        "interface.ethernet",
        "interface.vlan",
        "interface.port_channel",
        "interface.tunnel",
        "router.ospf",
        "router.rip",
        "router.rip.address_family",
        "router.bgp",
        "router.msdp",
        "route_map.create",
        "dhcp.pool",
        "system.line_vty",
        "acl.ipv4.standard.named",
        "acl.ipv4.extended.named",
        "time_range.create",
        "vrf.instance",
        "spanning_tree.mst_configuration",
        "ipv6_dhcp.pool",
        "ospfv3.router",
    }

    @staticmethod
    def _normalize_generic_interface_name(raw: str) -> Optional[str]:
        """把真机 `show ip interface <interface-name>` 的接口名规范化为状态树键名"""
        text = raw.strip()
        patterns = [
            (r"^(?:ethernet|eth|e)\s*(\d+/\d+/\d+)$", "Ethernet"),
            (r"^(?:vlan)\s*(\d+)$", "Vlan"),
            (r"^(?:loopback|lo)\s*(\d+)$", "Loopback"),
            (r"^(?:port-channel|po)\s*(\d+)$", "Port-Channel"),
        ]
        for pattern, prefix in patterns:
            match = re.match(pattern, text, re.IGNORECASE)
            if match:
                return f"{prefix}{match.group(1)}"
        if re.match(r"^\d+/\d+/\d+$", text):
            return f"Ethernet{text}"
        return None

    @staticmethod
    def _render_one_ip_interface(if_name: str, iinfo: Dict[str, Any]) -> str:
        status = "down" if iinfo.get("shutdown") else "up"
        ip_addr = iinfo.get("ip_address") or "unassigned"
        vrf = iinfo.get("vrf") or "default"
        lines = [f"{if_name} is {status}, line protocol is {status}"]
        if iinfo.get("description"):
            lines.append(f"  Description: {iinfo['description']}")
        lines.append(f"  Internet address is {ip_addr}")
        lines.append(f"  VPN Routing/Forwarding \"{vrf}\"")
        return "\n".join(lines)

    def _render_show_ip_interface(self, args: Dict[str, Any], is_no: bool) -> str:
        names: List[str] = []
        if "<interface-name>" in args:
            name = self._normalize_generic_interface_name(str(args["<interface-name>"]))
            if name is None:
                return "% Invalid interface name."
            names = [name]
        elif "<vlan-id>" in args:
            names = [f"Vlan{args['<vlan-id>']}"]
        elif "<interface-list>" in args:
            try:
                names = self.engine._expand_ethernet_list(str(args["<interface-list>"]))
            except Exception:
                names = [self.engine.normalize_interface_name("ethernet", str(args["<interface-list>"]))]
        elif "<port-channel-number>" in args:
            names = [f"Port-Channel{args['<port-channel-number>']}"]
        elif "<loopback-id>" in args:
            names = [f"Loopback{args['<loopback-id>']}"]
        else:
            # 未指定接口：显示所有接口的 IPv4 运行状态
            names = sorted(self.engine.state.get("interfaces", {}).keys())

        blocks: List[str] = []
        for if_name in names:
            iinfo = self.engine.state.get("interfaces", {}).get(if_name)
            if not iinfo:
                blocks.append(f"% Interface {if_name} does not exist.")
                continue
            blocks.append(self._render_one_ip_interface(if_name, iinfo))
        return "\n\n".join(blocks)

    def __init__(self, engine: CS6200CLIEngine) -> None:
        self.engine = engine
        # 绑定统一回调钩子
        self.engine.handler_callback = self.handle
        # 补充缺失的状态树根节点（兼容独立初始化的 engine.state）
        self._ensure_extended_state()
        # 动态注册 5 条二层/DHCP 查看命令
        self._register_extra_rules()

    def _ensure_extended_state(self) -> None:
        """确保 state 中包含端口聚合、DHCP 绑定表、MAC 地址表等扩展结构"""
        self.engine.state.setdefault("port_groups", {})
        self.engine.state.setdefault("dhcp_bindings", [])
        self.engine.state.setdefault("mac_address_table", [])
        self.engine.state.setdefault("qos", self._default_qos_state())
        self.engine.state.setdefault("redirect", self._default_redirect_state())
        self.engine.state.setdefault("ospf", {"processes": {}})
        self.engine.state.setdefault("spanning_tree", {
            "enabled": True,
            "mode": "mstp",
            "mst_priorities": {0: 32768},
        })
        self.engine.state["spanning_tree"].setdefault("mst_priorities", {0: 32768})

    def _register_extra_rules(self) -> None:
        """向 engine 动态注册二层及 DHCP 查看命令（支持 priv 和 global 模式）"""
        extra_specs = [
            ("show vlan", "show.vlan", "显示VLAN配置及端口成员信息"),
            ("show port-group", "show.port_group", "显示链路聚合组及成员端口信息"),
            ("show mac-address-table", "show.mac_address_table", "显示MAC地址转发表"),
            ("show ip dhcp binding", "show.ip_dhcp_binding", "显示DHCP服务器地址分配绑定表"),
            ("clear port-security {all | configured | dynamic | sticky} interface ethernet <interface-id>", "system.port_security.clear", "清除指定端口的安全MAC表项"),
            ("clear port-security {all | configured | dynamic | sticky} interface ethernet <interface-id> vlan <vlan-id>", "system.port_security.clear", "清除指定端口与VLAN的安全MAC表项"),
        ]
        for syntax, state_key, desc in extra_specs:
            rule = CommandRule(
                modes=["priv", "global"],
                syntax=syntax,
                no_cmd="",
                desc=desc,
                requires="",
                state_key=state_key,
                is_builtin=False,
                tokens=SyntaxParser.parse(syntax),
            )
            self.engine._add_rule(rule)

    # ========================================================================
    # 1. 统一命令路由入口 (`handle`)
    # ========================================================================

    def handle(self, state_key: str, args: Dict[str, Any], is_no: bool) -> Optional[str]:
        """
        核心命令分发方法，由 `CS6200CLIEngine.execute_handler()` 调用。
        返回 `None` 时交由 `engine.py` 执行默认视图栈操作；
        返回字符串（含 `""`）时表示命令已由本处理器完整接管。
        """
        # 1) 视图跳转类命令：初始化必要状态后返回 None 让 engine.py 切换视图
        if state_key in self.VIEW_TRANSITION_KEYS:
            self._prepare_view_transition_state(state_key, args, is_no)
            return None

        # 2) VLAN 创建/删除特殊处理：单个 VLAN 需进入 Config-Vlan 子视图 (返回 None)，
        #    批量 VLAN (如 10-20 或 10,20,30) 与 no vlan 留在当前视图 (返回字符串)
        if state_key == "vlan.create":
            return self._handle_vlan_create(args, is_no)

        # 2.1) route-map 节点内的 set 语句：记录到当前 route-map 的最新节点
        if state_key.startswith("route_map.set."):
            map_name = self.engine.current_frame.context_name
            rmap = self.engine.state.get("route_maps", {}).get(map_name)
            entries = rmap.get("entries", []) if isinstance(rmap, dict) else []
            if entries:
                raw = " ".join(args.get("_raw_words", []))
                positive = raw[3:] if raw.lower().startswith("no ") else raw
                if is_no:
                    entries[-1]["sets"] = [s for s in entries[-1].get("sets", []) if s != positive]
                else:
                    entries[-1].setdefault("sets", []).append(positive)
            return ""

        # 3) 路由表映射表
        dispatch_map = {
            # 系统基础
            "system.hostname": self._handle_hostname,
            "system.enable_password": self._handle_enable_password,
            "system.load_balance": self._handle_load_balance,
            "system.authentication_line": self._handle_authentication_line,
            "system.authentication_enable": self._handle_authentication_enable,
            "system.authentication_securityip": self._handle_authentication_securityip,
            "system.authorization_line": self._handle_authorization_line,
            "system.accounting_line": self._handle_accounting_line,
            "system.username": self._handle_username,
            "system.web_auth_privilege": self._handle_web_auth_privilege,
            "system.clear_line_vty": self._handle_clear_line_vty,
            "system.reload": self._handle_reload,
            "system.telnet_server": self._handle_telnet_server,
            "system.ssh_server": self._handle_ssh_server,
            "system.ssh_server_timeout": self._handle_ssh_server_timeout,
            "system.ssh_server_auth_retries": self._handle_ssh_server_auth_retries,
            "system.ssh_server_host_key": self._handle_ssh_server_host_key,
            "system.crypto_key_clear": self._handle_crypto_key_clear,
            "system.terminal_monitor": self._handle_terminal_monitor,
            "system.mtu": self._handle_system_mtu,
            "system.clock": self._handle_clock_set,
            "ipv6.enable": self._handle_ipv6_enable,
            "firewall.enable": self._handle_firewall_enable,
            "arp.anti_arpscan.enable": self._handle_anti_arpscan,
            "isolate_port.group": self._handle_isolate_port_group,
            "isolate_port.group.members_eth": self._handle_isolate_port_members_eth,
            "isolate_port.group.members_po": self._handle_isolate_port_members_po,
            "isolate_port.apply": self._handle_isolate_port_apply,
            "show.isolate_port": self._render_show_isolate_port,
            "am.enable": self._handle_am_enable,
            "am.all": self._handle_am_all,
            "interface.am.port": self._handle_if_am_port,
            "interface.am.ip_pool": self._handle_if_am_ip_pool,
            "interface.am.mac_ip_pool": self._handle_if_am_mac_ip_pool,
            "show.am": self._render_show_am,
            # VLAN 与二层接口
            "vlan.name": self._handle_vlan_name,
            "vrf.rd": self._handle_vrf_rd,
            "vrf.rt": self._handle_vrf_rt,
            "interface.vrf_forwarding": self._handle_if_vrf_forwarding,
            "interface.shutdown": self._handle_interface_shutdown,
            "interface.description": self._handle_if_description,
            "interface.bandwidth": self._handle_if_bandwidth,
            "interface.mtu": self._handle_if_mtu,
            "interface.port_loopback": self._handle_if_port_loopback,
            "interface.loopback_detection.specified_vlan": self._handle_if_loopback_detection_vlan,
            "interface.loopback_detection.control": self._handle_if_loopback_detection_control,
            "loopback_detection.interval": self._handle_loopback_detection_interval,
            "loopback_detection.control_recovery": self._handle_loopback_detection_recovery,
            "interface.switchport_mode": self._handle_switchport_mode,
            "interface.access_vlan": self._handle_switchport_access_vlan,
            "interface.trunk_allowed_vlan": self._handle_switchport_trunk_allowed,
            "interface.trunk_native_vlan": self._handle_switchport_trunk_native,
            "interface.hybrid_allowed_vlan": self._handle_switchport_hybrid_allowed,
            "interface.hybrid_native_vlan": self._handle_switchport_hybrid_native,
            # 链路聚合与生成树
            "system.port_group.create": self._handle_global_port_group,
            "interface.port_group_member": self._handle_if_port_group_member,
            "interface.lacp_timeout": self._handle_if_lacp_timeout,
            "interface.lacp_port_priority": self._handle_if_lacp_priority,
            "system.lacp_system_priority": self._handle_global_lacp_priority,
            "spanning_tree.enable": self._handle_stp_enable,
            "spanning_tree.mode": self._handle_stp_mode,
            "spanning_tree.mst.priority": self._handle_stp_mst_priority,
            "interface.spanning_tree.portfast": self._handle_if_stp_portfast,
            "spanning_tree.mst.region.name": self._handle_stp_region_name,
            "spanning_tree.mst.region.revision": self._handle_stp_region_revision,
            "spanning_tree.mst.region.instance": self._handle_stp_region_instance,
            "spanning_tree.mst.region.abort": self._handle_stp_region_abort,
            "spanning_tree.mst.region.show": self._handle_stp_region_show,
            "interface.spanning_tree.mst_cost": self._handle_if_stp_mst_cost,
            "interface.spanning_tree.mst_port_priority": self._handle_if_stp_mst_port_priority,
            "show.spanning_tree.mst_config": self._render_show_stp_mst_config,
            # 三层接口、静态路由、OSPF、DHCP
            "interface.ip_address": self._handle_if_ip_address,
            "interface.ipv6_address": self._handle_if_ipv6_address,
            "interface.ipv6_enable": self._handle_if_ipv6_enable,
            "interface.autostate": self._handle_if_autostate,
            "ip.route.static": self._handle_ip_route_static,
            "ip.route.blackhole": self._handle_ip_route_blackhole,
            "router.ospf.network": self._handle_ospf_network,
            "ospf.router_id": self._handle_ospf_router_id,
            "router.rip.network": self._handle_rip_network,
            "router.rip.version": self._handle_rip_version,
            "router.rip.redistribute.ospf": self._handle_rip_redistribute,
            "router.rip.af.network": self._handle_rip_af_network,
            "router.rip.af.redistribute": self._handle_rip_af_redistribute,
            "dhcp.pool.network_address": self._handle_dhcp_network,
            "dhcp.pool.default_router": self._handle_dhcp_default_router,
            "dhcp.pool.hardware_address": self._handle_dhcp_hardware_address,
            "dhcp.pool.host": self._handle_dhcp_host,
            "dhcp.pool.client_identifier": self._handle_dhcp_client_id,
            "dhcp.pool.option43.ascii": lambda a, n: self._handle_dhcp_option("43", "ascii", a, n),
            "dhcp.pool.option43.hex": lambda a, n: self._handle_dhcp_option("43", "hex", a, n),
            "dhcp.pool.option43.ip": lambda a, n: self._handle_dhcp_option("43", "ip", a, n),
            "dhcp.pool.option60.ascii": lambda a, n: self._handle_dhcp_option("60", "ascii", a, n),
            "dhcp.pool.option60.hex": lambda a, n: self._handle_dhcp_option("60", "hex", a, n),
            "dhcp.pool.option60.ip": lambda a, n: self._handle_dhcp_option("60", "ip", a, n),
            "dhcp.pool.option43": lambda a, n: self._handle_dhcp_option("43", "clear", a, True),
            "dhcp.pool.option60": lambda a, n: self._handle_dhcp_option("60", "clear", a, True),
            # ACL 与端口安全
            "acl.ipv4.standard.numbered": self._handle_acl_std_numbered,
            "acl.ipv4.extended.numbered": self._handle_acl_ext_numbered,
            "acl.ipv4.standard.named.rule": self._handle_acl_std_named_rule,
            "acl.ipv4.extended.named.rule": self._handle_acl_ext_named_rule,
            "interface.ip_access_group": self._handle_if_ip_access_group,
            "show.access_lists": self._render_show_access_lists,
            "show.firewall": self._render_show_firewall,
            "show.access_group_interface": self._render_show_access_group_interface,
            # QoS：分类表 / 策略表 / 监管与端口·VLAN 绑定（手册 6.12）
            "qos.class_map.create": self._handle_qos_class_map_create,
            "qos.class_map.match.access_group": lambda a, n: self._handle_qos_class_map_match("access-group", a, n),
            "qos.class_map.match.vlan": lambda a, n: self._handle_qos_class_map_match("vlan", a, n),
            "qos.class_map.match.cos": lambda a, n: self._handle_qos_class_map_match("cos", a, n),
            "qos.class_map.match.ip_dscp": lambda a, n: self._handle_qos_class_map_match("ip dscp", a, n),
            "qos.class_map.match.ip_precedence": lambda a, n: self._handle_qos_class_map_match("ip precedence", a, n),
            "qos.class_map.match.ipv6_access_group": lambda a, n: self._handle_qos_class_map_match("ipv6 access-group", a, n),
            "qos.class_map.match.ipv6_dscp": lambda a, n: self._handle_qos_class_map_match("ipv6 dscp", a, n),
            "qos.class_map.match.ipv6_flowlabel": lambda a, n: self._handle_qos_class_map_match("ipv6 flowlabel", a, n),
            "qos.policy_map.create": self._handle_qos_policy_map_create,
            "qos.policy_map.class": self._handle_qos_policy_map_class,
            "qos.policy_map.policy": self._handle_qos_policy,
            "qos.policy_map.policy_dual": self._handle_qos_policy_dual,
            "qos.policy_map.accounting": self._handle_qos_accounting,
            "qos.policy_map.set_internal_priority": lambda a, n: self._handle_qos_set_priority("set internal priority", a, n),
            "qos.policy_map.set_ip_precedence": lambda a, n: self._handle_qos_set_priority("set ip precedence", a, n),
            "qos.policy_map.action_drop": lambda a, n: self._handle_qos_class_action("drop", a, n),
            "qos.policy_map.action_transmit": lambda a, n: self._handle_qos_class_action("transmit", a, n),
            "qos.policy_map.policy_aggregate": self._handle_qos_policy_aggregate,
            "qos.service_policy.input_vlan": self._handle_qos_service_policy_vlan,
            "qos.if.service_policy": self._handle_qos_if_service_policy,
            "qos.if.trust": self._handle_qos_if_trust,
            "qos.if.default_cos": self._handle_if_qos_default_cos,
            "qos.if.default_intp": self._handle_if_qos_default_intp,
            "qos.if.pass_through_cos": lambda a, n: self._handle_if_qos_pass_through("cos", a, n),
            "qos.if.pass_through_dscp": lambda a, n: self._handle_if_qos_pass_through("dscp", a, n),
            "qos.if.queue_algorithm": self._handle_if_qos_queue_algorithm,
            "qos.global.queue_weight": self._handle_qos_global_queue_weight,
            "show.qos.class_map": self._render_show_qos_class_map,
            "show.qos.policy_map": self._render_show_qos_policy_map,
            "show.qos.mls_interface": self._render_show_qos_mls_interface,
            "show.qos.mls_interface_policy": self._render_show_qos_mls_interface_policy,
            "show.qos.mls_interface_queuing": self._render_show_qos_mls_interface_queuing,
            "show.qos.mls_vlan": self._render_show_qos_mls_vlan,
            "show.qos.aggregate_policy": self._render_show_qos_aggregate_policy,
            "system.qos.clear_statistics": self._handle_qos_clear_statistics,
            # 基于流的重定向（手册 6.13）
            "redirect.if.access_group": self._handle_redirect_access_group,
            "redirect.if.match_vlan": self._handle_redirect_match_vlan,
            "redirect.port_redirect": self._handle_port_redirect,
            "redirect.vlan_maximum": self._handle_vlan_redirect_maximum,
            "show.flow_based_redirect": self._render_show_flow_based_redirect,
            "interface.port_security.enable": self._handle_port_security_enable,
            "interface.port_security.maximum": self._handle_port_security_maximum,
            "interface.port_security.violation": self._handle_port_security_violation,
            "interface.port_security.mac_address": self._handle_port_security_mac,
            "interface.port_security.aging": self._handle_port_security_aging,
            "system.port_security.clear": self._handle_clear_port_security,
            # Show 命令全集
            "show.running_config": self._render_running_config,
            "show.startup_config": self._render_startup_config,
            "show.running_config.current_mode": self._render_show_current_mode,
            "show.version": self._render_show_version,
            "show.privilege": self._render_show_privilege,
            "show.users": self._render_show_users,
            "show.telnet_login": self._render_show_telnet_login,
            "show.crypto_key": self._render_show_crypto_key,
            "show.history_all_users": self._render_show_history_all_users,
            "show.slot": self._render_show_slot,
            "show.lldp": self._render_show_lldp,
            "show.transceiver": self._render_show_transceiver,
            "show.vlan": self._render_show_vlan,
            "show.switchport.interface": self._render_show_switchport_interface,
            "show.spanning_tree": self._render_show_spanning_tree,
            "show.port_group": self._render_show_port_group,
            "show.ip.route": self._render_show_ip_route,
            "show.interface": self._render_show_interface,
            "show.ipv6.interface": self._render_show_ipv6_interface,
            "show.loopback_detection": self._render_show_loopback_detection,
            "show.port_security": self._render_show_port_security,
            "show.ip.ospf.neighbor": self._render_show_ospf_neighbor,
            "show.mac_address_table": self._render_show_mac_table,
            "show.ip_dhcp_binding": self._render_show_dhcp_binding,
            "show.ip.interface": self._render_show_ip_interface,
            # SNMP（手册 1.2.4）
            "snmp.enable": self._handle_snmp_enable,
            "snmp.community": self._handle_snmp_community,
            "snmp.engineid": self._handle_snmp_engineid,
            "snmp.user": self._handle_snmp_user,
            "snmp.group": self._handle_snmp_group,
            "snmp.view": self._handle_snmp_view,
            "snmp.enable_traps": self._handle_snmp_enable_traps,
            "snmp.host": self._handle_snmp_host,
            "snmp.trap_source": self._handle_snmp_trap_source,
            "snmp.securityip": self._handle_snmp_securityip,
            "snmp.securityip_mode": self._handle_snmp_securityip_mode,
            "show.snmp": self._render_show_snmp,
            "show.snmp.status": self._render_show_snmp_status,
            # 端口镜像（手册 8.8.2）
            "monitor.destination": self._handle_monitor_destination,
            "monitor.source": self._handle_monitor_source,
            "monitor.source_acl": self._handle_monitor_source_acl,
            # 端口速率违背 / UP-DOWN Trap（手册 2.1.2 / 1.2.4）
            "interface.rate_violation": self._handle_if_rate_violation,
            "interface.updown_notification": self._handle_if_updown_notification,
            # ARP GUARD（手册 3.10.2）
            "interface.arp_guard": self._handle_if_arp_guard,
            # DHCP Snooping（手册 3.16.2）
            "dhcp.snooping.enable": self._handle_dhcp_snooping_enable,
            "dhcp.snooping.binding_enable": self._handle_dhcp_snooping_binding_enable,
            "interface.dhcp_snooping_trust": self._handle_if_dhcp_snooping_trust,
            "interface.dhcp_snooping_action": self._handle_if_dhcp_snooping_action,
            "dhcp.snooping.binding_arp": self._handle_dhcp_snooping_binding_arp,
            "interface.dhcp_snooping_binding_dot1x": self._handle_if_dhcp_snooping_binding_dot1x,
            # IPv6 RA / ND（手册 3.2.2）
            "interface.ipv6_nd": self._handle_if_ipv6_nd,
            # DHCPv6 服务器（手册 14.1.2）
            "ipv6_dhcp.service": self._handle_ipv6_dhcp_service,
            "dhcpv6_pool.command": self._handle_dhcpv6_pool_command,
            "interface.ipv6_dhcp_server": self._handle_if_ipv6_dhcp_server,
            # DHCP 服务器/中继（手册 3.14.3）
            "dhcp.service": self._handle_service_dhcp,
            "dhcp.forward_bootps": self._handle_forward_protocol_bootps,
            "interface.helper_address": self._handle_if_helper_address,
            # OSPFv3（手册 14.5.2）
            "ospfv3.router_id": self._handle_ospfv3_router_id,
            "ospfv3.passive_interface": self._handle_ospfv3_passive_interface,
            "interface.ospfv3": self._handle_if_ospfv3,
            # OSPF MD5 验证（手册 4.4.2）
            "interface.ospf_auth": self._handle_if_ospf_auth,
        }

        handler_fn = dispatch_map.get(state_key)
        if handler_fn is not None:
            # 当处于多端口范围视图 (Config-If-Port-Range) 时，对范围内每个端口依次执行配置
            if (
                    self.engine.current_mode == "if"
                    and not state_key.startswith("show.")
                    and len(self.engine.current_frame.meta.get("targets", [])) > 1
            ):
                targets = self.engine.current_frame.meta["targets"]
                orig_ctx = self.engine.current_frame.context_name
                outputs: List[str] = []
                try:
                    for t_if in targets:
                        self.engine.current_frame.context_name = t_if
                        res = handler_fn(args, is_no)
                        if res and res not in outputs:
                            outputs.append(res)
                finally:
                    self.engine.current_frame.context_name = orig_ctx
                return "\n".join(outputs)

            return handler_fn(args, is_no)

        # 未显式接管的命令交还 engine 默认处理
        return None

    # ========================================================================
    # 2. 视图切换前置状态准备
    # ========================================================================

    def _prepare_view_transition_state(self, state_key: str, args: Dict[str, Any], is_no: bool) -> None:
        """在 engine.py 压入子视图前，确保状态树中的目标对象结构完整"""
        if is_no:
            return
        if state_key == "interface.vlan":
            vid = args.get("<vlan-id>", "1")
            if vid.isdigit():
                self.engine.state["vlans"].setdefault(
                    int(vid), {"name": f"VLAN{int(vid):04d}"}
                )
        elif state_key == "dhcp.pool":
            pool_name = args.get("<name>", "default")
            self.engine.state["dhcp_pools"].setdefault(pool_name, {
                "network": None,
                "default_router": None,
                "options": {},
                "static_hosts": [],
                "pending_mac": None,
                "pending_client_id": None,
            })
        elif state_key == "router.ospf":
            pid = str(args.get("<id>", "1"))
            self.engine.state["ospf"]["processes"].setdefault(pid, {
                "networks": [],
                "neighbors": [],
            })
        elif state_key == "router.rip.address_family":
            vrf_name = str(args.get("<vrf-name>") or "").strip()
            rip = self.engine.state.setdefault("rip", {})
            rip.setdefault("vrfs", {}).setdefault(vrf_name, {
                "networks": [],
                "redistribute": {},
            })
        elif state_key == "route_map.create":
            map_name = str(args.get("<map_name>", "RM"))
            action = str(args.get("{deny | permit}") or "permit").lower()
            seq = str(args.get("<sequence_num>", "10"))
            rmap = self.engine.state.setdefault("route_maps", {}).setdefault(
                map_name, {"entries": []}
            )
            if not any(str(e.get("seq")) == seq and e.get("action") == action for e in rmap["entries"]):
                rmap["entries"].append({"action": action, "seq": seq, "sets": []})
        elif state_key == "ipv6_dhcp.pool":
            pool_name = str(args.get("<poolname>", "default")).strip() or "default"
            pools = self.engine.state.setdefault("ipv6_dhcp", {}).setdefault("pools", {})
            pools.setdefault(pool_name, {
                "network_address": None,
                "dns_servers": [],
                "domain_name": None,
                "excluded_addresses": [],
                "lifetime": None,
            })
        elif state_key == "ospfv3.router":
            tag = str(args.get("<tag>", "1")).strip() or "1"
            procs = self.engine.state.setdefault("ospfv3", {}).setdefault("processes", {})
            procs.setdefault(tag, {
                "router_id": None,
                "passive_interfaces": [],
                "interfaces": {},
            })

    # ========================================================================
    # 3. VLAN 与端口二层模式联动
    # ========================================================================

    @staticmethod
    def _parse_vlan_word(word: str) -> List[int]:
        """解析神州数码 VLAN 列表/范围字符串（如 '10'、'10-20'、'10;20;30-35'、'10,20'）"""
        vlan_ids: Set[int] = set()
        for segment in re.split(r"[;,]+", word):
            seg = segment.strip()
            if not seg:
                continue
            if "-" in seg:
                parts = seg.split("-", 1)
                if parts[0].isdigit() and parts[1].isdigit():
                    start, end = int(parts[0]), int(parts[1])
                    if start > end:
                        start, end = end, start
                    for v in range(max(1, start), min(4094, end) + 1):
                        vlan_ids.add(v)
            elif seg.isdigit():
                v = int(seg)
                if 1 <= v <= 4094:
                    vlan_ids.add(v)
        return sorted(vlan_ids)

    @staticmethod
    def _format_vlan_set(vlan_set: Set[int]) -> str:
        """将 VLAN ID 集合压缩格式化为神州数码标准字符串（VLAN 间以 ';' 分隔，如 '1;10-15;20'）"""
        if not vlan_set:
            return "none"
        if len(vlan_set) == 4094:
            return "all"
        sorted_ids = sorted(vlan_set)
        ranges: List[str] = []
        start = prev = sorted_ids[0]
        for v in sorted_ids[1:]:
            if v == prev + 1:
                prev = v
            else:
                ranges.append(f"{start}-{prev}" if start != prev else str(start))
                start = prev = v
        ranges.append(f"{start}-{prev}" if start != prev else str(start))
        return ";".join(ranges)

    def _handle_vlan_create(self, args: Dict[str, Any], is_no: bool) -> Optional[str]:
        raw_word = str(args.get("WORD") or args.get("<vlan-id>") or "").strip()
        vlan_ids = self._parse_vlan_word(raw_word)
        if not vlan_ids:
            return "% Invalid VLAN ID or range."

        if is_no:
            warnings: List[str] = []
            for vid in vlan_ids:
                if vid == 1:
                    warnings.append("% Default VLAN 1 cannot be deleted.")
                    continue
                self.engine.state["vlans"].pop(vid, None)
                # 同步将划入已删除 VLAN 的 Access 端口回退至 VLAN 1
                for iinfo in self.engine.state["interfaces"].values():
                    if iinfo.get("access_vlan") == vid:
                        iinfo["access_vlan"] = 1
            return "\n".join(warnings)

        # 单个 VLAN 创建：初始化后返回 None 交由 engine.py 进入 Switch(Config-VlanX)#
        if len(vlan_ids) == 1:
            vid = vlan_ids[0]
            self.engine.state["vlans"].setdefault(
                vid, {"name": f"VLAN{vid:04d}"}
            )
            args["<vlan-id>"] = str(vid)
            return None

        # 批量 VLAN 创建 (如 vlan 10-20 或 vlan 10,20,30)：创建全部后停留全局配置模式
        for vid in vlan_ids:
            self.engine.state["vlans"].setdefault(
                vid, {"name": f"VLAN{vid:04d}"}
            )
        return ""

    def _handle_vlan_name(self, args: Dict[str, Any], is_no: bool) -> str:
        ctx = self.engine.current_frame.context_name
        if ctx.isdigit():
            vid = int(ctx)
            vinfo = self.engine.state["vlans"].setdefault(
                vid, {"name": f"VLAN{vid:04d}"}
            )
            vinfo["name"] = f"VLAN{vid:04d}" if is_no else args.get("<vlan-name>", f"VLAN{vid:04d}")
        return ""

    # ------------------------------------------------------------------
    # VRF 实例属性与接口绑定
    # ------------------------------------------------------------------

    def _current_vrf(self) -> Optional[Dict[str, Any]]:
        if self.engine.current_mode != "vrf":
            return None
        vrf_name = self.engine.current_frame.context_name
        return self.engine.state.setdefault("vrfs", {}).setdefault(
            vrf_name, {"rd": None, "rt": []}
        )

    def _handle_vrf_rd(self, args: Dict[str, Any], is_no: bool) -> str:
        vrf = self._current_vrf()
        if vrf is None:
            return "% Command only valid in VRF configuration mode."
        if is_no:
            vrf["rd"] = None
            return ""
        vrf["rd"] = str(args.get("<ASN:nn_or_IP-address:nn>") or "")
        return ""

    def _handle_vrf_rt(self, args: Dict[str, Any], is_no: bool) -> str:
        vrf = self._current_vrf()
        if vrf is None:
            return "% Command only valid in VRF configuration mode."
        direction = str(args.get("{import | export | both}") or "both").lower()
        value = str(args.get("<rt-value>") or "")
        rt_entries = vrf.setdefault("rt", [])
        if is_no:
            vrf["rt"] = [
                entry for entry in rt_entries
                if not (
                    isinstance(entry, dict)
                    and entry.get("direction") == direction
                    and entry.get("value") == value
                )
            ]
            return ""
        if not any(
            isinstance(entry, dict)
            and entry.get("direction") == direction
            and entry.get("value") == value
            for entry in rt_entries
        ):
            rt_entries.append({"direction": direction, "value": value})
        return ""

    def _handle_if_vrf_forwarding(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["vrf"] = None
            return ""
        vrf_name = str(args.get("<vrf-name>") or "").strip()
        if not vrf_name:
            return "% Invalid VRF name."
        if vrf_name not in self.engine.state.setdefault("vrfs", {}):
            return f"% VRF {vrf_name} does not exist."
        if_obj["vrf"] = vrf_name
        # 真机行为：接口从全局路由表切换到 VRF 时，原有 IP 地址被清除
        if_obj["ip_address"] = None
        return ""

    def _get_current_interface(self) -> Optional[Dict[str, Any]]:
        if self.engine.current_mode != "if":
            return None
        return self.engine.state["interfaces"].get(self.engine.current_frame.context_name)

    def _handle_interface_shutdown(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is not None:
            if_obj["shutdown"] = not is_no
        return ""

    def _handle_if_description(self, args: Dict[str, Any], is_no: bool) -> str:
        """配置接口描述；描述文本允许包含空格（由解析器并入 extra）"""
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["description"] = ""
            return ""
        first = str(args.get("<text>") or "").strip()
        rest = str(args.get("extra") or "").strip()
        if_obj["description"] = " ".join(part for part in (first, rest) if part)
        return ""

    def _handle_if_bandwidth(self, args: Dict[str, Any], is_no: bool) -> str:
        """配置接口带宽（kbit/s），Loopback / VLAN 等三层逻辑接口同样支持"""
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["bandwidth"] = None
            return ""
        raw = str(args.get("<bandwidth>") or "").strip()
        if not raw.isdigit() or not (1 <= int(raw) <= 100000000):
            return "% Invalid bandwidth value, range is 1-100000000."
        if_obj["bandwidth"] = int(raw)
        return ""

    def _handle_if_mtu(self, args: Dict[str, Any], is_no: bool) -> str:
        """配置接口 MTU，no 形式恢复设备默认值 1500 字节"""
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["mtu"] = 1500
            return ""
        raw = str(args.get("<mtu-value>") or "").strip()
        if not raw.isdigit() or not (64 <= int(raw) <= 9216):
            return "% Invalid MTU value, range is 64-9216."
        if_obj["mtu"] = int(raw)
        return ""

    def _handle_if_port_loopback(self, args: Dict[str, Any], is_no: bool) -> str:
        """打开/关闭物理端口的环回测试（诊断功能，不写入 running-config）"""
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if_obj["port_loopback"] = not is_no
        return ""

    @staticmethod
    def _loopback_detection_defaults() -> Dict[str, Any]:
        return {"enabled": False, "vlans": [], "control": None, "status": "Normal"}

    def _handle_if_loopback_detection_vlan(self, args: Dict[str, Any], is_no: bool) -> str:
        """在端口上启动/关闭环路检测，并记录需要检测的 VLAN 列表"""
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        ld = if_obj.setdefault("loopback_detection", self._loopback_detection_defaults())
        if is_no:
            ld["enabled"] = False
            ld["vlans"] = []
            return ""
        raw = str(args.get("<vlan-list>") or "").strip()
        vlan_ids = self._parse_vlan_word(raw)
        if not vlan_ids:
            return "% Invalid VLAN list."
        ld["enabled"] = True
        ld["vlans"] = vlan_ids
        return ""

    def _handle_if_loopback_detection_control(self, args: Dict[str, Any], is_no: bool) -> str:
        """配置环路检测受控方式：shutdown / block / learning"""
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        ld = if_obj.setdefault("loopback_detection", self._loopback_detection_defaults())
        if is_no:
            ld["control"] = None
            return ""
        ld["control"] = str(args.get("{shutdown | block | learning}") or "shutdown").lower()
        return ""

    def _handle_loopback_detection_interval(self, args: Dict[str, Any], is_no: bool) -> str:
        ld = self.engine.state.setdefault("loopback_detection", {})
        if is_no:
            ld["interval_time"] = None
            ld["no_loopback_time"] = None
            return ""
        raw_interval = str(args.get("<loopback>") or "").strip()
        raw_no_loop = str(args.get("<no-loopback>") or "").strip()
        if not raw_interval.isdigit() or not raw_no_loop.isdigit():
            return "% Invalid interval time."
        interval, no_loop = int(raw_interval), int(raw_no_loop)
        if not (1 <= interval <= 3600) or not (1 <= no_loop <= 3600):
            return "% Invalid interval time, range is 1-3600."
        ld["interval_time"] = interval
        ld["no_loopback_time"] = no_loop
        return ""

    def _handle_loopback_detection_recovery(self, args: Dict[str, Any], is_no: bool) -> str:
        ld = self.engine.state.setdefault("loopback_detection", {})
        if is_no:
            ld["control_recovery"] = None
            return ""
        ld["control_recovery"] = int(args.get("<0-3600>", 0))
        return ""

    def _handle_switchport_mode(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        mode = "access" if is_no else args.get("{trunk | access | hybrid}", "access")
        if_obj["switchport_mode"] = mode
        if mode == "hybrid":
            if_obj.setdefault("hybrid_allowed_vlans", {"tag": [], "untag": [1]})
        return ""

    def _handle_switchport_access_vlan(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        # 前置条件校验：端口必须处于 access 模式
        if if_obj.get("switchport_mode") != "access":
            return "% Command rejected: interface is not in access mode."

        if is_no:
            if_obj["access_vlan"] = 1
            return ""

        raw_vid = str(args.get("<vlan-id>", "1"))
        if not raw_vid.isdigit() or not (1 <= int(raw_vid) <= 4094):
            return "% Invalid VLAN ID."

        vid = int(raw_vid)
        notice = ""
        # 神州数码特性：若目标 VLAN 不存在，自动创建并输出提示
        if vid not in self.engine.state["vlans"]:
            self.engine.state["vlans"][vid] = {
                "name": f"VLAN{vid:04d}",
                "description": "",
                "shutdown": False,
            }
            notice = f"% Access VLAN {vid} does not exist, creating it."

        if_obj["access_vlan"] = vid
        return notice

    def _handle_switchport_trunk_allowed(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if if_obj.get("switchport_mode") != "trunk":
            return "% Command rejected: interface is not in trunk mode."

        all_vlans = set(range(1, 4095))
        if is_no:
            if_obj["trunk_allowed_vlans"] = "all"
            if_obj["trunk_allowed_vlan_list"] = sorted(all_vlans)
            return ""

        # 初始化当前允许集合
        cur_str = if_obj.get("trunk_allowed_vlans", "all")
        if cur_str == "all":
            current_set = set(all_vlans)
        elif cur_str == "none":
            current_set = set()
        else:
            current_set = set(self._parse_vlan_word(cur_str))

        raw_words = [w.lower() for w in args.get("_raw_words", [])]
        word_arg = str(args.get("WORD", ""))

        if "all" in raw_words:
            current_set = set(all_vlans)
        elif "add" in raw_words:
            current_set |= set(self._parse_vlan_word(word_arg))
        elif "remove" in raw_words:
            current_set -= set(self._parse_vlan_word(word_arg))
        elif "except" in raw_words:
            current_set = all_vlans - set(self._parse_vlan_word(word_arg))
        else:
            current_set = set(self._parse_vlan_word(word_arg))

        if_obj["trunk_allowed_vlans"] = self._format_vlan_set(current_set)
        if_obj["trunk_allowed_vlan_list"] = sorted(current_set)
        return ""

    def _handle_switchport_trunk_native(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        if if_obj.get("switchport_mode") != "trunk":
            return "% Command rejected: interface is not in trunk mode."
        if_obj["trunk_native_vlan"] = 1 if is_no else int(args.get("<vlan-id>", 1))
        return ""

    def _handle_switchport_hybrid_allowed(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        if if_obj.get("switchport_mode") != "hybrid":
            return "% Command rejected: interface is not in hybrid mode."
        tag_mode = args.get("{tag | untag}", "untag")
        word_arg = str(args.get("WORD", ""))
        vids = set(self._parse_vlan_word(word_arg))
        hybrid_cfg = if_obj.setdefault("hybrid_allowed_vlans", {"tag": [], "untag": [1]})
        cur = set(hybrid_cfg.get(tag_mode, []))
        if is_no or "remove" in [w.lower() for w in args.get("_raw_words", [])]:
            cur -= vids
        else:
            cur |= vids
        hybrid_cfg[tag_mode] = sorted(cur)
        return ""

    def _handle_switchport_hybrid_native(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        if if_obj.get("switchport_mode") != "hybrid":
            return "% Command rejected: interface is not in hybrid mode."
        if_obj["hybrid_native_vlan"] = 1 if is_no else int(args.get("<vlan-id>", 1))
        return ""

    # ========================================================================
    # 4. 链路聚合 (Port-Group) 与生成树 (MSTP)
    # ========================================================================

    def _handle_global_port_group(self, args: Dict[str, Any], is_no: bool) -> str:
        pg_id = str(args.get("<port-group-number>", "1"))
        pc_name = f"Port-Channel{pg_id}"
        if is_no:
            pg = self.engine.state["port_groups"].pop(pg_id, None)
            if pg:
                for member in pg.get("members", []):
                    if member in self.engine.state["interfaces"]:
                        self.engine.state["interfaces"][member]["port_group"] = None
            self.engine.state["interfaces"].pop(pc_name, None)
            return ""

        self.engine.state["port_groups"].setdefault(pg_id, {
            "id": pg_id,
            "mode": "on",
            "protocol": "Static",
            "members": [],
        })
        if pc_name not in self.engine.state["interfaces"]:
            self.engine.state["interfaces"][pc_name] = self.engine._default_interface_state(pc_name)
        return ""

    def _handle_if_port_group_member(self, args: Dict[str, Any], is_no: bool) -> str:
        if_name = self.engine.current_frame.context_name
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        if if_name.startswith("Port-Channel"):
            return "% Cannot add a Port-Channel interface to a port-group."

        if is_no:
            old_pg = if_obj.get("port_group")
            if old_pg:
                pg_id = str(old_pg.get("group_id"))
                pg_entry = self.engine.state["port_groups"].get(pg_id)
                if pg_entry and if_name in pg_entry["members"]:
                    pg_entry["members"].remove(if_name)
                if_obj["port_group"] = None
            return ""

        pg_id = str(args.get("<port-group-number>", "1"))
        mode = args.get("{active | passive | on}", "active")
        protocol = "Static" if mode == "on" else "LACP"

        # 确保聚合组与对应逻辑口 Port-Channel<id> 自动创建
        pg_entry = self.engine.state["port_groups"].setdefault(pg_id, {
            "id": pg_id,
            "mode": mode,
            "protocol": protocol,
            "members": [],
        })
        pg_entry["mode"] = mode
        pg_entry["protocol"] = protocol
        if if_name not in pg_entry["members"]:
            pg_entry["members"].append(if_name)

        pc_name = f"Port-Channel{pg_id}"
        if pc_name not in self.engine.state["interfaces"]:
            self.engine.state["interfaces"][pc_name] = self.engine._default_interface_state(pc_name)

        if_obj["port_group"] = {"group_id": pg_id, "mode": mode}
        return ""

    def _handle_if_lacp_timeout(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is not None:
            if_obj["lacp_timeout"] = "long" if is_no else args.get("{short | long}", "long")
        return ""

    def _handle_if_lacp_priority(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is not None:
            if_obj["lacp_port_priority"] = 32768 if is_no else int(args.get("<port-priority>", 32768))
        return ""

    def _handle_global_lacp_priority(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["system"]["lacp_system_priority"] = (
            32768 if is_no else int(args.get("<system-priority>", 32768))
        )
        return ""

    def _handle_stp_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        # 区分端口视图与全局视图，避免端口下 no spanning-tree 误关全局 STP
        if self.engine.current_mode == "if":
            if_obj = self._get_current_interface()
            if if_obj is not None:
                if_obj["stp_enabled"] = not is_no
            return ""
        self.engine.state["spanning_tree"]["enabled"] = not is_no
        return ""

    def _pending_mst_region(self) -> Optional[Dict[str, Any]]:
        if self.engine.current_mode != "mstp-region":
            return None
        return self.engine.current_frame.meta.setdefault(
            "pending_region", {"name": "", "revision": 0, "instances": {}}
        )

    def _handle_stp_region_name(self, args: Dict[str, Any], is_no: bool) -> str:
        region = self._pending_mst_region()
        if region is None:
            return ""
        region["name"] = "" if is_no else str(args.get("<name>", ""))
        return ""

    def _handle_stp_region_revision(self, args: Dict[str, Any], is_no: bool) -> str:
        region = self._pending_mst_region()
        if region is None:
            return ""
        region["revision"] = 0 if is_no else int(args.get("<0-65535>", 0))
        return ""

    def _handle_stp_region_instance(self, args: Dict[str, Any], is_no: bool) -> str:
        region = self._pending_mst_region()
        if region is None:
            return ""
        inst_id = int(args.get("<1-48>", 1))
        instances = region.setdefault("instances", {})
        raw_vlans = str(args.get("<vlan-list>") or "").strip()
        if is_no:
            if not raw_vlans:
                instances.pop(inst_id, None)
            else:
                remove_set = set(self._parse_vlan_word(raw_vlans))
                cur = set(instances.get(inst_id, [])) - remove_set
                if cur:
                    instances[inst_id] = sorted(cur)
                else:
                    instances.pop(inst_id, None)
            return ""
        vids = self._parse_vlan_word(raw_vlans)
        if not vids:
            return "% Invalid VLAN list."
        cur = set(instances.get(inst_id, [])) | set(vids)
        instances[inst_id] = sorted(cur)
        return ""

    def _handle_stp_region_abort(self, args: Dict[str, Any], is_no: bool) -> str:
        if self.engine.current_mode == "mstp-region":
            self.engine.pop_view()
        return ""

    def _format_mst_region(self, region: Dict[str, Any]) -> str:
        name = region.get("name") or "(none)"
        rev = region.get("revision", 0)
        lines = [
            f"Name      [{name}]",
            f"Revision  {rev}",
            f"{'Instance':<10} {'Vlans mapped'}",
            "-" * 42,
        ]
        instances = region.get("instances", {})
        mapped: Set[int] = set()
        for vids in instances.values():
            mapped.update(vids)
        inst0_vlans = self._format_vlan_set(set(range(1, 4095)) - mapped)
        lines.append(f"{0:<10} {inst0_vlans}")
        for inst_id, vids in sorted(instances.items()):
            lines.append(f"{inst_id:<10} {self._format_vlan_set(set(vids))}")
        return "\n".join(lines)

    def _handle_stp_region_show(self, args: Dict[str, Any], is_no: bool) -> str:
        region = self._pending_mst_region()
        if region is None:
            return ""
        return self._format_mst_region(region)

    def _render_show_stp_mst_config(self, args: Dict[str, Any], is_no: bool) -> str:
        region = self.engine.state.get("spanning_tree", {}).get("region", {})
        return self._format_mst_region(region)

    def _handle_if_stp_mst_cost(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        inst_id = int(args.get("<0-48>", 0))
        costs = if_obj.setdefault("stp_mst_cost", {})
        if is_no:
            costs.pop(inst_id, None)
        else:
            costs[inst_id] = int(args.get("<1-200000000>", 20000))
        return ""

    def _handle_if_stp_mst_port_priority(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        inst_id = int(args.get("<0-48>", 0))
        prios = if_obj.setdefault("stp_mst_port_priority", {})
        if is_no:
            prios.pop(inst_id, None)
            return ""
        pri = int(args.get("<0-240>", 128))
        if pri % 16 != 0:
            return "% Port priority must be in increments of 16 (0-240)."
        prios[inst_id] = pri
        return ""

    def _handle_stp_mode(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["spanning_tree"]["mode"] = (
            "mstp" if is_no else args.get("{mstp | stp | rstp}", "mstp")
        )
        return ""

    def _handle_stp_mst_priority(self, args: Dict[str, Any], is_no: bool) -> str:
        raw_inst = str(args.get("<instance-id>", "0"))
        if not raw_inst.isdigit():
            return "% Invalid MST instance ID."
        inst_id = int(raw_inst)

        if is_no:
            self.engine.state["spanning_tree"]["mst_priorities"][inst_id] = 32768
            return ""

        raw_pri = str(args.get("<bridge-priority>", "32768"))
        if not raw_pri.isdigit():
            return "% Bridge priority must be a numeric value."
        pri = int(raw_pri)

        # 神州数码 CS6200 校验：网桥优先级必须为 4096 的整数倍 (0 ~ 61440)
        if pri < 0 or pri > 61440 or (pri % 4096) != 0:
            return "% Bridge priority must be in increments of 4096 (0-61440)."

        self.engine.state["spanning_tree"]["mst_priorities"][inst_id] = pri
        return ""

    def _handle_if_stp_portfast(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is not None:
            if is_no:
                if_obj.pop("stp_portfast", None)
            else:
                if_obj["stp_portfast"] = args.get("[bpdufilter | bpduguard]", "enabled")
        return ""

    # ========================================================================
    # 5. 三层路由 (Static, OSPF) 与 DHCP 地址池联动
    # ========================================================================

    @staticmethod
    def _normalize_prefix_and_mask(prefix_or_ip: str, mask_arg: Optional[str] = None) -> Tuple[str, str, int]:
        """将 `<ip> <mask>` 或 `<ip>/<prefix>` 统一解析为 (network_ip, netmask, prefix_len)"""
        if "/" in prefix_or_ip:
            net = ipaddress.IPv4Network(prefix_or_ip, strict=False)
            return str(net.network_address), str(net.netmask), net.prefixlen
        if mask_arg:
            # 兼容通配符反掩码 (如 0.0.0.255) 与标准掩码 (如 255.255.255.0)
            octets = [int(x) for x in mask_arg.split(".")]
            if octets[0] == 0 and octets[-1] in (255, 127, 63, 31, 15, 7, 3, 1):
                inv_mask = ".".join(str(255 - o) for o in octets)
                net = ipaddress.IPv4Network(f"{prefix_or_ip}/{inv_mask}", strict=False)
            else:
                net = ipaddress.IPv4Network(f"{prefix_or_ip}/{mask_arg}", strict=False)
            return str(net.network_address), str(net.netmask), net.prefixlen
        net = ipaddress.IPv4Network(f"{prefix_or_ip}/32", strict=False)
        return str(net.network_address), "255.255.255.255", 32

    def _handle_if_ip_address(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        if is_no:
            if_obj["ip_address"] = None
            return ""
        ip_str = args.get("<ip-address>", "")
        mask_str = args.get("<mask>", "255.255.255.0")
        try:
            ipaddress.IPv4Interface(f"{ip_str}/{mask_str}")
        except ValueError:
            return "% Invalid IPv4 address or subnet mask."
        if_obj["ip_address"] = f"{ip_str}/{mask_str}"
        return ""

    def _handle_if_ipv6_address(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        v6 = args.get("<ipv6-address/prefix-length>", "")
        v6_list = if_obj.setdefault("ipv6_addresses", [])
        if is_no:
            if v6 in v6_list:
                v6_list.remove(v6)
        elif v6:
            if v6 not in v6_list:
                v6_list.append(v6)
            # CS6200 真机配置 IPv6 地址后接口 IPv6 协议自动进入使能状态
            if_obj["ipv6_enable"] = True
        return ""

    def _handle_if_ipv6_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is not None:
            if_obj["ipv6_enable"] = not is_no
            if_obj["ipv6_enable_explicit"] = not is_no
        return ""

    def _handle_if_autostate(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is not None:
            if_obj["autostate"] = not is_no
        return ""

    def _handle_ip_route_static(self, args: Dict[str, Any], is_no: bool) -> str:
        raw_prefix = args.get("<ip-prefix>", "")
        raw_mask = (
            args.get("<mask> | <prefix-length>")
            or args.get("<mask>")
            or args.get("<prefix-length>")
        )
        next_hop = (
            args.get("<gateway-address> | <gateway-interface>")
            or args.get("<gateway-address>")
            or args.get("<gateway-interface>")
            or ""
        )
        distance = int(args.get("<distance>", 1))

        try:
            net_ip, netmask, plen = self._normalize_prefix_and_mask(raw_prefix, raw_mask)
        except ValueError:
            return "% Invalid destination network or mask."

        routes: List[Dict[str, Any]] = self.engine.state["static_routes"]
        if is_no:
            self.engine.state["static_routes"] = [
                r for r in routes
                if not (
                    r["network"] == net_ip
                    and r["mask"] == netmask
                    and (not next_hop or r["next_hop"] == next_hop)
                )
            ]
            return ""

        # 去重更新
        for r in routes:
            if r["network"] == net_ip and r["mask"] == netmask and r["next_hop"] == next_hop:
                r["distance"] = distance
                return ""

        routes.append({
            "network": net_ip,
            "mask": netmask,
            "prefix_len": plen,
            "next_hop": next_hop,
            "distance": distance,
        })
        return ""

    def _handle_ip_route_blackhole(self, args: Dict[str, Any], is_no: bool) -> str:
        args_copy = dict(args)
        args_copy["<gateway-address> | <gateway-interface>"] = "Null0"
        return self._handle_ip_route_static(args_copy, is_no)

    def _handle_ospf_network(self, args: Dict[str, Any], is_no: bool) -> str:
        ctx = self.engine.current_frame.context_name  # 如 'ospf-1'
        pid = ctx.split("-", 1)[-1] if "-" in ctx else "1"
        proc = self.engine.state["ospf"]["processes"].setdefault(pid, {"networks": [], "neighbors": []})

        raw_net = args.get("<network>", "")
        raw_mask = (
            args.get("<mask> | <prefix>")
            or args.get("<mask>")
            or args.get("<prefix>")
        )
        area_id = str(args.get("<area_id>", "0"))

        try:
            net_ip, netmask, plen = self._normalize_prefix_and_mask(raw_net, raw_mask)
        except ValueError:
            return "% Invalid OSPF network statement."

        entry = {
            "network": net_ip,
            "wildcard_or_mask": raw_mask or f"/{plen}",
            "prefix_len": plen,
            "area": area_id,
        }

        if is_no:
            proc["networks"] = [
                n for n in proc["networks"]
                if not (n["network"] == net_ip and n["area"] == area_id)
            ]
            proc["neighbors"] = [
                nb for nb in proc.get("neighbors", []) if nb.get("area") != area_id
            ]
            return ""

        if not any(n["network"] == net_ip and n["area"] == area_id for n in proc["networks"]):
            proc["networks"].append(entry)

        # 联动生成虚拟 OSPF 邻居状态（匹配直连 L3 接口或基于宣告网段生成）
        self._synthesize_ospf_neighbor(proc, net_ip, plen, area_id)
        return ""

    def _handle_ospf_router_id(self, args: Dict[str, Any], is_no: bool) -> str:
        """配置 OSPF 进程 Router ID（手册 4.4.2）"""
        if self.engine.current_mode != "router-ospf":
            return "% Command only valid in OSPF configuration mode."
        ctx = self.engine.current_frame.context_name  # 如 'ospf-1'
        pid = ctx.split("-", 1)[-1] if "-" in ctx else "1"
        proc = self.engine.state["ospf"]["processes"].setdefault(
            pid, {"networks": [], "neighbors": []}
        )
        if is_no:
            proc["router_id"] = None
            return ""
        router_id = str(args.get("<router_id>") or "").strip()
        try:
            ipaddress.IPv4Address(router_id)
        except ValueError:
            return "% Invalid Router ID."
        proc["router_id"] = router_id
        return ""

    # ------------------------------------------------------------------
    # RIP 与 RIP VRF 地址族
    # ------------------------------------------------------------------

    def _normalize_rip_network(self, args: Dict[str, Any]) -> Optional[str]:
        """把 `network` 的三种形式统一成运行配置中的展示形式"""
        prefix = str(args.get("<A.B.C.D/M>") or "").strip()
        if prefix:
            return prefix
        vlan_id = str(args.get("<vlan-id>") or "").strip()
        if vlan_id.isdigit():
            return f"Vlan{int(vlan_id)}"
        ifname = str(args.get("<ifname>") or "").strip()
        if ifname:
            return self._normalize_generic_interface_name(ifname) or ifname
        return None

    def _rip_state(self) -> Dict[str, Any]:
        rip = self.engine.state.setdefault("rip", {})
        rip.setdefault("enabled", True)
        rip.setdefault("version", None)
        rip.setdefault("networks", [])
        rip.setdefault("redistribute", {})
        rip.setdefault("vrfs", {})
        return rip

    def _handle_rip_network(self, args: Dict[str, Any], is_no: bool) -> str:
        network = self._normalize_rip_network(args)
        if not network:
            return "% Invalid network statement."
        rip = self._rip_state()
        networks = rip.setdefault("networks", [])
        if is_no:
            rip["networks"] = [n for n in networks if n != network]
        elif network not in networks:
            networks.append(network)
        return ""

    def _handle_rip_version(self, args: Dict[str, Any], is_no: bool) -> str:
        rip = self._rip_state()
        if is_no:
            rip["version"] = None
            return ""
        version = str(args.get("{1 | 2}") or "").strip()
        if version not in ("1", "2"):
            return "% Invalid RIP version."
        rip["version"] = int(version)
        return ""

    def _handle_rip_redistribute(self, args: Dict[str, Any], is_no: bool) -> str:
        rip = self._rip_state()
        redistribute = rip.setdefault("redistribute", {})
        if is_no:
            redistribute.pop("ospf", None)
            return ""
        redistribute["ospf"] = {
            "process_id": str(args.get("<process-id>") or "").strip() or None,
            "metric": str(args.get("<value>") or "").strip() or None,
            "route_map": str(args.get("<word>") or "").strip() or None,
        }
        return ""

    def _current_rip_af(self) -> Optional[Tuple[str, Dict[str, Any]]]:
        if self.engine.current_mode != "router-rip-af":
            return None
        vrf_name = self.engine.current_frame.context_name
        rip = self._rip_state()
        info = rip.setdefault("vrfs", {}).setdefault(vrf_name, {
            "networks": [],
            "redistribute": {},
        })
        info.setdefault("networks", [])
        info.setdefault("redistribute", {})
        return vrf_name, info

    def _handle_rip_af_network(self, args: Dict[str, Any], is_no: bool) -> str:
        current = self._current_rip_af()
        if current is None:
            return "% Command only valid in RIP address-family configuration mode."
        _, af_state = current
        network = self._normalize_rip_network(args)
        if not network:
            return "% Invalid network statement."
        networks = af_state.setdefault("networks", [])
        if is_no:
            af_state["networks"] = [n for n in networks if n != network]
        elif network not in networks:
            networks.append(network)
        return ""

    def _handle_rip_af_redistribute(self, args: Dict[str, Any], is_no: bool) -> str:
        current = self._current_rip_af()
        if current is None:
            return "% Command only valid in RIP address-family configuration mode."
        _, af_state = current
        protocol = str(args.get("{connected | static | ospf | bgp}") or "").strip().lower()
        if protocol not in ("connected", "static", "ospf", "bgp"):
            return "% Invalid redistribute protocol."
        redistribute = af_state.setdefault("redistribute", {})
        if is_no:
            redistribute.pop(protocol, None)
        else:
            redistribute[protocol] = True
        return ""

    def _synthesize_ospf_neighbor(self, proc: Dict[str, Any], net_ip: str, plen: int, area_id: str) -> None:
        """为宣告的 OSPF 网段模拟生成 Full/DR 邻接状态"""
        target_net = ipaddress.IPv4Network(f"{net_ip}/{plen}", strict=False)
        matched_if = "Vlan10"
        peer_ip = None

        for if_name, iinfo in self.engine.state["interfaces"].items():
            if iinfo.get("ip_address") and not iinfo.get("shutdown"):
                ip_part = iinfo["ip_address"].split("/")[0]
                if ipaddress.IPv4Address(ip_part) in target_net:
                    matched_if = if_name
                    # 选取同网段下一个可用 IP 作为虚拟对端邻居
                    for host in target_net.hosts():
                        if str(host) != ip_part:
                            peer_ip = str(host)
                            break
                    break

        if peer_ip is None:
            hosts = list(target_net.hosts())
            peer_ip = str(hosts[1]) if len(hosts) > 1 else str(target_net.network_address)

        neighbors: List[Dict[str, Any]] = proc.setdefault("neighbors", [])
        if not any(nb["address"] == peer_ip for nb in neighbors):
            idx = len(neighbors) + 2
            neighbors.append({
                "neighbor_id": f"{idx}.{idx}.{idx}.{idx}",
                "priority": 1,
                "state": "Full/DR",
                "dead_time": "00:00:36",
                "address": peer_ip,
                "interface": matched_if,
                "area": area_id,
            })

    def _get_current_dhcp_pool(self) -> Optional[Tuple[str, Dict[str, Any]]]:
        if self.engine.current_mode != "dhcp-pool":
            return None
        pool_name = self.engine.current_frame.context_name
        pool = self.engine.state["dhcp_pools"].setdefault(pool_name, {
            "network": None,
            "default_router": None,
            "options": {},
            "static_hosts": [],
            "pending_mac": None,
            "pending_client_id": None,
        })
        return pool_name, pool

    def _handle_dhcp_network(self, args: Dict[str, Any], is_no: bool) -> str:
        res = self._get_current_dhcp_pool()
        if not res:
            return ""
        _, pool = res
        if is_no:
            pool["network"] = None
            return ""
        net_num = str(args.get("<network-number>", ""))
        mask = str(args.get("<mask>") or args.get("<prefix-length>") or "").strip()
        if not mask:
            pool["network"] = net_num
        elif mask.isdigit():
            pool["network"] = f"{net_num}/{mask}"
        else:
            pool["network"] = f"{net_num} {mask}"
        return ""

    def _handle_dhcp_default_router(self, args: Dict[str, Any], is_no: bool) -> str:
        res = self._get_current_dhcp_pool()
        if not res:
            return ""
        _, pool = res
        if is_no:
            pool["default_router"] = None
            return ""
        gateways = [
            str(args.get(f"<address{i}>", "")).strip()
            for i in range(1, 9)
            if args.get(f"<address{i}>")
        ]
        pool["default_router"] = " ".join(gateways)
        return ""

    def _handle_dhcp_hardware_address(self, args: Dict[str, Any], is_no: bool) -> str:
        res = self._get_current_dhcp_pool()
        if not res:
            return ""
        pool_name, pool = res
        if is_no:
            pool["pending_mac"] = None
            return ""
        mac = args.get("<hardware-address>", "")
        pool["pending_mac"] = mac
        # 若此前已先配置 host，则合并生成静态绑定
        if pool.get("static_hosts"):
            pool["static_hosts"][-1]["mac"] = mac
            self._sync_dhcp_bindings(pool_name, pool)
        return ""

    def _handle_dhcp_client_id(self, args: Dict[str, Any], is_no: bool) -> str:
        res = self._get_current_dhcp_pool()
        if not res:
            return ""
        _, pool = res
        pool["pending_client_id"] = None if is_no else args.get("<unique-identifier>", "")
        return ""

    def _handle_dhcp_host(self, args: Dict[str, Any], is_no: bool) -> str:
        res = self._get_current_dhcp_pool()
        if not res:
            return ""
        pool_name, pool = res
        ip_addr = args.get("<address>", "")
        mask = args.get("<mask> | <prefix-length>", "255.255.255.0")
        if is_no:
            pool["static_hosts"] = []
            self.engine.state["dhcp_bindings"] = [
                b for b in self.engine.state["dhcp_bindings"] if b.get("pool") != pool_name
            ]
            return ""

        mac = pool.get("pending_mac") or pool.get("pending_client_id") or "0000.0000.0000"
        pool.setdefault("static_hosts", []).append({
            "ip": ip_addr,
            "mask": mask,
            "mac": mac,
        })
        self._sync_dhcp_bindings(pool_name, pool)
        return ""

    def _sync_dhcp_bindings(self, pool_name: str, pool: Dict[str, Any]) -> None:
        """将 DHCP 地址池中的静态绑定同步至全局 dhcp_bindings 表"""
        self.engine.state["dhcp_bindings"] = [
            b for b in self.engine.state["dhcp_bindings"] if b.get("pool") != pool_name
        ]
        for item in pool.get("static_hosts", []):
            self.engine.state["dhcp_bindings"].append({
                "pool": pool_name,
                "ip": item["ip"],
                "mac": item["mac"],
                "lease": "Infinite",
                "type": "Manual",
            })

    def _handle_dhcp_option(self, code: str, fmt: str, args: Dict[str, Any], is_no: bool) -> str:
        res = self._get_current_dhcp_pool()
        if not res:
            return ""
        _, pool = res
        opts = pool.setdefault("options", {})
        if is_no:
            opts.pop(code, None)
            return ""
        val = args.get("LINE") or args.get("WORD") or args.get("A.B.C.D") or ""
        opts[code] = {"format": fmt, "value": val}
        return ""

    # ========================================================================
    # 5.9 QoS：分类表(class-map) / 策略表(policy-map) / 监管(policing)
    #     语法与行为对齐《CS6200 操作手册》6.12 QoS
    #     单位约定：policy <带宽 kbit/s> <突发 KByte>，如 20M 比特/秒 = 20000、4M 字节 = 4000
    # ========================================================================

    QOS_RATE_RANGE = (1, 10_000_000)        # kbit/s
    QOS_BURST_RANGE = (1, 1_000_000)        # KByte
    QOS_WEIGHT_RANGE = (1, 255)
    QOS_INTP_RANGE = (0, 63)
    QOS_COS_RANGE = (0, 7)

    @staticmethod
    def _default_redirect_state() -> Dict[str, Any]:
        """基于流的重定向（手册 6.13）全局状态缺省值"""
        return {
            "port_vlan_maximum": None,  # 每个端口 redirect 的 VLAN 数最大值
            "port_redirects": [],       # 全局 port-redirect 条目
        }

    @staticmethod
    def _default_qos_state() -> Dict[str, Any]:
        return {
            "class_maps": {},
            "policy_maps": {},
            "vlan_service_policies": [],
            "aggregate_policies": {},
            "queue_wdrr_weights": None,
        }

    def _qos(self) -> Dict[str, Any]:
        """获取（并补齐）QoS 状态子树"""
        qos = self.engine.state.get("qos")
        if not isinstance(qos, dict):
            qos = self.engine.state["qos"] = self._default_qos_state()
        for key, default in self._default_qos_state().items():
            if key not in qos:
                qos[key] = copy.deepcopy(default)
        return qos

    @staticmethod
    def _qos_int_list_ok(text: str, low: int, high: int) -> bool:
        """校验 `cos 1,3` / `dscp 10 20` / `cos 1-3` 这类整数/范围列表"""
        items = [p for p in re.split(r"[,\s]+", str(text).strip()) if p]
        if not items:
            return False
        for item in items:
            if "-" in item:
                start, _, end = item.partition("-")
                if not start.isdigit() or not end.isdigit():
                    return False
                if not (low <= int(start) <= int(end) <= high):
                    return False
            elif not (item.isdigit() and low <= int(item) <= high):
                return False
        return True

    def _acl_exists(self, acl: str) -> bool:
        acls = self.engine.state.get("acls", {}) or {}
        for bucket in ("standard_numbered", "extended_numbered", "standard_named", "extended_named"):
            if acl in (acls.get(bucket) or {}):
                return True
        return False

    def _policy_map_refs(self, name: str) -> List[str]:
        """列出策略表当前被引用的位置，用于删除时的一致性校验"""
        refs: List[str] = []
        for binding in self._qos().get("vlan_service_policies") or []:
            if binding.get("policy") == name:
                refs.append(f"service-policy input {name} vlan {binding.get('vlans')}")
        for if_name, iinfo in sorted(self.engine.state.get("interfaces", {}).items()):
            if iinfo.get("service_policy_input") == name:
                refs.append(f"service-policy input {name} (port {if_name})")
        return refs

    def _port_vlan_ids(self, iinfo: Dict[str, Any]) -> Set[int]:
        """获取端口所属 VLAN（access 口：access vlan；trunk 口：allowed vlan）"""
        if iinfo.get("switchport_mode", "access") == "trunk":
            return set(iinfo.get("trunk_allowed_vlan_list") or [])
        vlan_id = iinfo.get("access_vlan", 1)
        return {int(vlan_id)} if str(vlan_id).isdigit() else {1}

    # ------------------------------------------------------------------
    # 5.9.1 分类表 class-map
    # ------------------------------------------------------------------

    def _handle_qos_class_map_create(self, args: Dict[str, Any], is_no: bool) -> str:
        name = str(args.get("<class-map-name>") or "").strip()
        qos = self._qos()
        maps = qos["class_maps"]
        if is_no:
            if name not in maps:
                return f"% Class-map {name} does not exist."
            users = [
                pm_name for pm_name, pdata in qos["policy_maps"].items()
                if any(c.get("name") == name for c in (pdata.get("classes") or []))
            ]
            if users:
                return (f"% Class-map {name} is referenced by policy-map {users[0]}, "
                        f"please remove it from the policy-map first.")
            maps.pop(name, None)
            return ""
        maps.setdefault(name, {"matches": []})
        self.engine.push_view("class-map", context_name=name)
        return ""

    def _handle_qos_class_map_match(self, kind: str, args: Dict[str, Any], is_no: bool) -> str:
        frame = self.engine.current_frame
        qos = self._qos()
        cmap = qos["class_maps"].setdefault(frame.context_name, {"matches": []})
        matches: List[str] = cmap.setdefault("matches", [])
        if is_no:
            matches[:] = [m for m in matches if not m.startswith(kind)]
            return ""

        if kind in ("access-group", "ipv6 access-group"):
            acl = str(args.get("<acl-index-or-name>") or "").strip()
            if kind == "access-group" and not acl.isdigit() and not self._acl_exists(acl):
                return f"% Access-list {acl} does not exist."
            if kind == "access-group" and acl.isdigit() and not self._acl_exists(acl):
                return f"% Access-list {acl} does not exist."
            stmt = f"{kind} {acl}"
        elif kind == "vlan":
            vlan_word = str(args.get("<vlan-list>") or "").strip()
            if not self._parse_vlan_word(vlan_word):
                return "% Invalid VLAN ID or range."
            stmt = f"vlan {vlan_word}"
        elif kind == "cos":
            values = str(args.get("<cos-list>") or "").strip()
            if not self._qos_int_list_ok(values, *self.QOS_COS_RANGE):
                return "% Invalid cos value, the range is <0-7>."
            stmt = f"cos {values}"
        elif kind == "ip dscp":
            values = str(args.get("<dscp-list>") or "").strip()
            if not self._qos_int_list_ok(values, 0, 63):
                return "% Invalid dscp value, the range is <0-63>."
            stmt = f"ip dscp {values}"
        elif kind == "ip precedence":
            values = str(args.get("<precedence-list>") or "").strip()
            if not self._qos_int_list_ok(values, 0, 7):
                return "% Invalid precedence value, the range is <0-7>."
            stmt = f"ip precedence {values}"
        elif kind == "ipv6 dscp":
            values = str(args.get("<dscp-list>") or "").strip()
            if not self._qos_int_list_ok(values, 0, 63):
                return "% Invalid dscp value, the range is <0-63>."
            stmt = f"ipv6 dscp {values}"
        else:  # ipv6 flowlabel
            values = str(args.get("<flowlabel-list>") or "").strip()
            if not self._qos_int_list_ok(values, 0, 1048575):
                return "% Invalid flowlabel value, the range is <0-1048575>."
            stmt = f"ipv6 flowlabel {values}"

        if stmt not in matches:
            matches.append(stmt)
        return ""

    # ------------------------------------------------------------------
    # 5.9.2 策略表 policy-map
    # ------------------------------------------------------------------

    def _handle_qos_policy_map_create(self, args: Dict[str, Any], is_no: bool) -> str:
        name = str(args.get("<policy-map-name>") or "").strip()
        qos = self._qos()
        maps = qos["policy_maps"]
        if is_no:
            if name not in maps:
                return f"% Policy-map {name} does not exist."
            refs = self._policy_map_refs(name)
            if refs:
                return (f"% Policy-map {name} is in use ({refs[0]}), "
                        f"please remove the service-policy first.")
            maps.pop(name, None)
            return ""
        maps.setdefault(name, {"classes": []})
        self.engine.push_view("policy-map", context_name=name)
        return ""

    def _handle_qos_policy_map_class(self, args: Dict[str, Any], is_no: bool) -> str:
        frame = self.engine.current_frame
        pm_name = frame.context_name
        qos = self._qos()
        pmap = qos["policy_maps"].setdefault(pm_name, {"classes": []})
        classes: List[Dict[str, Any]] = pmap.setdefault("classes", [])
        cls_name = str(args.get("<class-map-name>") or "").strip()

        if is_no:
            if not any(c.get("name") == cls_name for c in classes):
                return f"% Class {cls_name} does not exist in policy-map {pm_name}."
            pmap["classes"] = [c for c in classes if c.get("name") != cls_name]
            return ""

        if cls_name not in qos["class_maps"]:
            return f"% Class-map {cls_name} does not exist."

        if not any(c.get("name") == cls_name for c in classes):
            entry: Dict[str, Any] = {
                "name": cls_name,
                "policy": None,
                "policy_text": None,
                "accounting": False,
                "set_cmd": None,
                "action": None,
                "aggregate": None,
            }
            before = str(args.get("<before-class-map-name>") or "").strip()
            if before:
                index = next((i for i, c in enumerate(classes) if c.get("name") == before), None)
                if index is None:
                    return f"% Class-map {before} does not exist in policy-map {pm_name}."
                classes.insert(index, entry)
            else:
                classes.append(entry)

        self.engine.push_view("policy-map-class", context_name=cls_name, meta={"pm": pm_name})
        return ""

    def _qos_current_policy_class(self) -> Optional[Dict[str, Any]]:
        """返回当前 policy-map class 视图对应的策略条目"""
        frame = self.engine.current_frame
        if self.engine.current_mode != "policy-map-class":
            return None
        pm_name = str(frame.meta.get("pm") or "")
        classes = self._qos()["policy_maps"].get(pm_name, {}).get("classes") or []
        return next((c for c in classes if c.get("name") == frame.context_name), None)

    _QOS_POLICY_MODE_ERR = "% Command is only valid in policy-map class configuration mode."

    def _qos_parse_rate_burst(self, args: Dict[str, Any]) -> Tuple[Optional[int], Optional[int], str]:
        rate = str(args.get("<bits_per_second>") or "").strip()
        burst = str(args.get("<normal_burst_bytes>") or "").strip()
        low, high = self.QOS_RATE_RANGE
        if not rate.isdigit() or not (low <= int(rate) <= high):
            return None, None, f"% Bandwidth {rate} is out of range <{low}-{high}> (unit: kbit/s, 20M 比特/秒 = 20000)."
        low_b, high_b = self.QOS_BURST_RANGE
        if not burst.isdigit() or not (low_b <= int(burst) <= high_b):
            return None, None, f"% Burst size {burst} is out of range <{low_b}-{high_b}> (unit: KByte, 4M 字节 = 4000)."
        return int(rate), int(burst), ""

    def _handle_qos_policy(self, args: Dict[str, Any], is_no: bool) -> str:
        entry = self._qos_current_policy_class()
        if entry is None:
            return self._QOS_POLICY_MODE_ERR
        if is_no:
            entry["policy"] = None
            entry["policy_text"] = None
            return ""

        rate, burst, err = self._qos_parse_rate_burst(args)
        if err:
            return err

        action = str(
            args.get("{drop | transmit | policied-intp-transmit}")
            or args.get("{drop | transmit}")
            or ""
        ).strip()
        intp_raw = str(args.get("<new-intp>") or "").strip()
        exceed_intp: Optional[int] = None
        if intp_raw:
            low_i, high_i = self.QOS_INTP_RANGE
            if not intp_raw.isdigit() or not (low_i <= int(intp_raw) <= high_i):
                return f"% Internal priority {intp_raw} is out of range <{low_i}-{high_i}>."
            exceed_intp = int(intp_raw)

        entry["policy"] = {
            "rate": rate,
            "burst": burst,
            "pir": None,
            "max_burst": None,
            "exceed_action": action or None,
            "exceed_intp": exceed_intp,
            "violate_action": None,
        }
        text_parts = ["policy", str(rate), str(burst)]
        if exceed_intp is not None:
            text_parts += ["exceed-action", "set-internal-priority", str(exceed_intp)]
        elif action:
            text_parts += ["exceed-action", action]
        entry["policy_text"] = " ".join(text_parts)
        return ""

    def _handle_qos_policy_dual(self, args: Dict[str, Any], is_no: bool) -> str:
        entry = self._qos_current_policy_class()
        if entry is None:
            return self._QOS_POLICY_MODE_ERR
        if is_no:
            entry["policy"] = None
            entry["policy_text"] = None
            return ""

        rate, burst, err = self._qos_parse_rate_burst(args)
        if err:
            return err
        low, high = self.QOS_RATE_RANGE
        low_b, high_b = self.QOS_BURST_RANGE
        pir = str(args.get("<peak_rate_bps>") or "").strip()
        max_burst = str(args.get("<maximum_burst_bytes>") or "").strip()
        if not pir.isdigit() or not (low <= int(pir) <= high):
            return f"% Peak rate {pir} is out of range <{low}-{high}> (unit: kbit/s)."
        if not max_burst.isdigit() or not (low_b <= int(max_burst) <= high_b):
            return f"% Maximum burst size {max_burst} is out of range <{low_b}-{high_b}> (unit: KByte)."
        if int(pir) < int(rate):
            return "% Peak rate should not be less than the committed rate."

        exceed = str(args.get("{drop | transmit}") or "").strip()
        violate = str(args.get("{drop | transmit | policied-intp-transmit}") or "").strip()
        entry["policy"] = {
            "rate": rate,
            "burst": burst,
            "pir": int(pir),
            "max_burst": int(max_burst),
            "exceed_action": exceed or None,
            "exceed_intp": None,
            "violate_action": violate or None,
        }
        text_parts = ["policy", str(rate), str(burst), "pir", str(pir), str(max_burst)]
        if exceed:
            text_parts += ["exceed-action", exceed]
        if violate:
            text_parts += ["violate-action", violate]
        entry["policy_text"] = " ".join(text_parts)
        return ""

    def _handle_qos_accounting(self, args: Dict[str, Any], is_no: bool) -> str:
        entry = self._qos_current_policy_class()
        if entry is None:
            return self._QOS_POLICY_MODE_ERR
        entry["accounting"] = not is_no
        return ""

    def _handle_qos_set_priority(self, keyword: str, args: Dict[str, Any], is_no: bool) -> str:
        entry = self._qos_current_policy_class()
        if entry is None:
            return self._QOS_POLICY_MODE_ERR
        if is_no:
            entry["set_cmd"] = None
            return ""
        param = "<new-intp>" if "internal" in keyword else "<new-precedence>"
        value = str(args.get(param) or "").strip()
        low, high = self.QOS_INTP_RANGE
        if not value.isdigit() or not (low <= int(value) <= high):
            return f"% Invalid priority {value}, the range is <{low}-{high}>."
        entry["set_cmd"] = f"{keyword} {value}"
        return ""

    def _handle_qos_class_action(self, action: str, args: Dict[str, Any], is_no: bool) -> str:
        entry = self._qos_current_policy_class()
        if entry is None:
            return self._QOS_POLICY_MODE_ERR
        entry["action"] = None if is_no else action
        return ""

    def _handle_qos_policy_aggregate(self, args: Dict[str, Any], is_no: bool) -> str:
        entry = self._qos_current_policy_class()
        if entry is None:
            return self._QOS_POLICY_MODE_ERR
        if is_no:
            entry["aggregate"] = None
            return ""
        name = str(args.get("<aggregate-policy-name>") or "").strip()
        qos = self._qos()
        qos["aggregate_policies"].setdefault(name, {"policy": None})
        entry["aggregate"] = name
        return ""

    # ------------------------------------------------------------------
    # 5.9.3 将策略应用到端口 / VLAN
    # ------------------------------------------------------------------

    def _handle_qos_if_service_policy(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        qos = self._qos()
        name = str(args.get("<policy-map-name>") or "").strip()

        if is_no:
            current = if_obj.get("service_policy_input")
            if name and current != name:
                return f"% Policy-map {name} is not applied on this interface."
            if_obj["service_policy_input"] = None
            return ""

        if name not in qos["policy_maps"]:
            return f"% Policy-map {name} does not exist."
        if not (qos["policy_maps"][name].get("classes") or []):
            return f"% Policy-map {name} has no class configured."

        if_name = self.engine.current_frame.context_name
        if_obj["service_policy_input"] = name

        # 手册 6.12：“建议不要在 VLAN 和属于该 VLAN 的端口上同时使用 policy map”，
        # 同时配置时以端口绑定优先，这里给出告警但保留配置。
        port_vlans = self._port_vlan_ids(if_obj)
        for binding in qos["vlan_service_policies"]:
            if binding.get("policy") != name:
                continue
            vlan_ids = set(self._parse_vlan_word(str(binding.get("vlans", ""))))
            if port_vlans & vlan_ids:
                return (f"% Warning: policy-map {name} is also applied to vlan "
                        f"{binding.get('vlans')} on {if_name}; the port binding takes precedence.")
        return ""

    def _handle_qos_service_policy_vlan(self, args: Dict[str, Any], is_no: bool) -> str:
        qos = self._qos()
        name = str(args.get("<policy-map-name>") or "").strip()
        vlan_word = str(args.get("<vlan-list>") or "").strip()
        vlan_ids = self._parse_vlan_word(vlan_word)
        if not vlan_ids:
            return "% Invalid VLAN ID or range."
        bindings: List[Dict[str, Any]] = qos["vlan_service_policies"]

        if is_no:
            if name:
                kept = [
                    b for b in bindings
                    if not (b.get("policy") == name
                            and set(self._parse_vlan_word(str(b.get("vlans", "")))) & set(vlan_ids))
                ]
                if len(kept) == len(bindings):
                    return f"% Policy-map {name} is not applied to vlan {vlan_word}."
                qos["vlan_service_policies"] = kept
            else:
                qos["vlan_service_policies"] = [
                    b for b in bindings
                    if not (set(self._parse_vlan_word(str(b.get("vlans", "")))) & set(vlan_ids))
                ]
            return ""

        if name not in qos["policy_maps"]:
            return f"% Policy-map {name} does not exist."
        if not (qos["policy_maps"][name].get("classes") or []):
            return f"% Policy-map {name} has no class configured."
        vlans = self.engine.state.get("vlans", {})
        for vlan_id in vlan_ids:
            if vlan_id not in vlans:
                return f"% VLAN {vlan_id} does not exist."

        if not any(b.get("policy") == name and b.get("vlans") == vlan_word for b in bindings):
            bindings.append({"policy": name, "vlans": vlan_word})

        ports = [
            if_name for if_name, iinfo in sorted(self.engine.state.get("interfaces", {}).items())
            if iinfo.get("service_policy_input") and (self._port_vlan_ids(iinfo) & set(vlan_ids))
        ]
        if ports:
            return ("% Warning: service-policy is also applied on port "
                    + ", ".join(ports) + "; the port binding takes precedence.")
        return ""

    def _handle_qos_if_trust(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        kind = str(args.get("{cos | dscp}") or "").strip().lower()
        trusts = [t for t in (if_obj.get("qos_trusts") or []) if t != kind]
        if not is_no and kind:
            trusts.append(kind)
            # 手册排错帮助：EXP > DSCP > COS，回显时按该优先级排序
            trusts.sort(key=lambda t: ({"cos": 3, "dscp": 2}.get(t, 1), t))
        if_obj["qos_trusts"] = trusts
        return ""

    def _handle_if_qos_default_cos(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["qos_default_cos"] = None
            return ""
        raw = str(args.get("<default-cos>") or "").strip()
        low, high = self.QOS_COS_RANGE
        if not raw.isdigit() or not (low <= int(raw) <= high):
            return f"% Invalid cos value {raw}, the range is <{low}-{high}>."
        if_obj["qos_default_cos"] = int(raw)
        return ""

    def _handle_if_qos_default_intp(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["qos_default_intp"] = None
            return ""
        raw = str(args.get("<default-intp>") or "").strip()
        low, high = self.QOS_INTP_RANGE
        if not raw.isdigit() or not (low <= int(raw) <= high):
            return f"% Invalid internal priority {raw}, the range is <{low}-{high}>."
        if_obj["qos_default_intp"] = int(raw)
        return ""

    def _handle_if_qos_pass_through(self, field: str, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        key = "pass_through_cos" if field == "cos" else "pass_through_dscp"
        if_obj[key] = not is_no
        return ""

    def _handle_if_qos_queue_algorithm(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["qos_queue_algorithm"] = None
            return ""
        algo = str(args.get("{sp | wdrr}") or "").strip().lower()
        if_obj["qos_queue_algorithm"] = algo or None
        return ""

    def _handle_qos_global_queue_weight(self, args: Dict[str, Any], is_no: bool) -> str:
        qos = self._qos()
        if is_no:
            qos["queue_wdrr_weights"] = None
            return ""
        low, high = self.QOS_WEIGHT_RANGE
        weights: List[int] = []
        for index in range(8):
            raw = str(args.get(f"<weight{index}>") or "").strip()
            if not raw.isdigit() or not (low <= int(raw) <= high):
                return f"% Invalid queue weight {raw}, the range is <{low}-{high}>."
            weights.append(int(raw))
        qos["queue_wdrr_weights"] = weights
        return ""

    def _handle_qos_clear_statistics(self, args: Dict[str, Any], is_no: bool) -> str:
        for entry in self._qos()["policy_maps"].values():
            for cls in entry.get("classes") or []:
                cls["statistics"] = None
        return ""

    # ------------------------------------------------------------------
    # 5.9.4 配置渲染（running-config / current-mode 复用）
    # ------------------------------------------------------------------

    def _qos_class_map_config_lines(self, name: str) -> List[str]:
        cmap = self._qos()["class_maps"].get(name) or {}
        lines: List[str] = [f"class-map {name}"]
        for match in cmap.get("matches") or []:
            lines.append(f" match {match}")
        return lines

    def _qos_policy_class_lines(self, entry: Dict[str, Any], indent: str = "  ") -> List[str]:
        lines: List[str] = []
        if entry.get("policy_text"):
            lines.append(f"{indent}{entry['policy_text']}")
        if entry.get("aggregate"):
            lines.append(f"{indent}policy aggregate {entry['aggregate']}")
        if entry.get("set_cmd"):
            lines.append(f"{indent}{entry['set_cmd']}")
        if entry.get("action"):
            lines.append(f"{indent}{entry['action']}")
        if entry.get("accounting"):
            lines.append(f"{indent}accounting")
        return lines

    def _qos_policy_map_config_lines(self, name: str) -> List[str]:
        pmap = self._qos()["policy_maps"].get(name) or {}
        lines: List[str] = [f"policy-map {name}"]
        for entry in pmap.get("classes") or []:
            lines.append(f" class {entry.get('name')}")
            lines.extend(self._qos_policy_class_lines(entry))
        return lines

    def _qos_interface_config_lines(self, if_name: str, iinfo: Dict[str, Any]) -> List[str]:
        lines: List[str] = []
        trusts = list(iinfo.get("qos_trusts") or [])
        if trusts:
            lines.append(" mls qos trust " + " ".join(trusts))
        if iinfo.get("qos_default_cos") is not None:
            lines.append(f" mls qos cos {iinfo['qos_default_cos']}")
        if iinfo.get("qos_default_intp") is not None:
            lines.append(f" mls qos internal-priority {iinfo['qos_default_intp']}")
        if iinfo.get("pass_through_cos"):
            lines.append(" pass-through-cos")
        if iinfo.get("pass_through_dscp"):
            lines.append(" pass-through-dscp")
        if iinfo.get("qos_queue_algorithm"):
            lines.append(f" mls qos queue algorithm {iinfo['qos_queue_algorithm']}")
        if iinfo.get("service_policy_input"):
            lines.append(f" service-policy input {iinfo['service_policy_input']}")
        return lines

    # ------------------------------------------------------------------
    # 5.9.5 show 回显
    # ------------------------------------------------------------------

    def _render_show_qos_class_map(self, args: Dict[str, Any], is_no: bool) -> str:
        maps = self._qos()["class_maps"]
        wanted = str(args.get("<class-map-name>") or "").strip()
        if wanted:
            if wanted not in maps:
                return f"% Class-map {wanted} does not exist."
            names = [wanted]
        else:
            names = list(maps)
        if not names:
            return ""
        blocks: List[str] = []
        for name in names:
            lines = [f"Class Map {name}"]
            matches = maps[name].get("matches") or []
            if matches:
                lines.extend(f"  match {m}" for m in matches)
            else:
                lines.append("  no match configured")
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks)

    def _render_show_qos_policy_map(self, args: Dict[str, Any], is_no: bool) -> str:
        maps = self._qos()["policy_maps"]
        wanted = str(args.get("<policy-map-name>") or "").strip()
        if wanted:
            if wanted not in maps:
                return f"% Policy-map {wanted} does not exist."
            names = [wanted]
        else:
            names = list(maps)
        if not names:
            return ""
        blocks: List[str] = []
        for name in names:
            lines = [f"Policy Map {name}"]
            classes = maps[name].get("classes") or []
            if not classes:
                lines.append("  no class configured")
            for entry in classes:
                lines.append(f"  Class {entry.get('name')}")
                body = self._qos_policy_class_lines(entry, indent="    ")
                lines.extend(body or ["    no policy configured"])
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks)

    def _qos_show_interface_names(self, args: Dict[str, Any]) -> Optional[List[str]]:
        raw = str(args.get("<interface-id>") or "").strip()
        if not raw:
            return sorted(
                name for name in self.engine.state.get("interfaces", {})
                if name.startswith("Ethernet")
            )
        name = self._normalize_generic_interface_name(raw)
        if name is None and re.match(r"^\d+/\d+/\d+$", raw):
            name = f"Ethernet{raw}"
        if name is None or name not in self.engine.state.get("interfaces", {}):
            return None
        return [name]

    def _render_show_qos_mls_interface(self, args: Dict[str, Any], is_no: bool) -> str:
        names = self._qos_show_interface_names(args)
        if names is None:
            return f"% Interface {args.get('<interface-id>')} does not exist."
        blocks: List[str] = []
        for if_name in names:
            iinfo = self.engine.state["interfaces"].get(if_name) or {}
            body = self._qos_interface_config_lines(if_name, iinfo)
            if not body:
                body = [" no qos configuration"]
            blocks.append("\n".join([f"interface {if_name}"] + body))
        return "\n\n".join(blocks)

    def _render_show_qos_mls_interface_policy(self, args: Dict[str, Any], is_no: bool) -> str:
        names = self._qos_show_interface_names(args)
        if names is None:
            return f"% Interface {args.get('<interface-id>')} does not exist."
        blocks: List[str] = []
        for if_name in names:
            iinfo = self.engine.state["interfaces"].get(if_name) or {}
            policy_name = iinfo.get("service_policy_input")
            lines = [f"interface {if_name}"]
            if not policy_name:
                lines.append("  no service-policy input")
            else:
                lines.append(f"  service-policy input {policy_name}")
                lines.extend(self._qos_policy_map_config_lines(policy_name))
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks)

    def _render_show_qos_mls_interface_queuing(self, args: Dict[str, Any], is_no: bool) -> str:
        names = self._qos_show_interface_names(args)
        if names is None:
            return f"% Interface {args.get('<interface-id>')} does not exist."
        qos = self._qos()
        weights = qos.get("queue_wdrr_weights") or [1] * 8
        blocks: List[str] = []
        for if_name in names:
            iinfo = self.engine.state["interfaces"].get(if_name) or {}
            algo = iinfo.get("qos_queue_algorithm") or "wdrr"
            lines = [
                f"interface {if_name}",
                f"  queue algorithm {algo}",
                "  queue weight " + " ".join(str(w) for w in weights),
            ]
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks)

    def _render_show_qos_mls_vlan(self, args: Dict[str, Any], is_no: bool) -> str:
        vlan_id = str(args.get("<vlan-id>") or "").strip()
        if not vlan_id.isdigit():
            return "% Invalid VLAN ID or range."
        if int(vlan_id) not in self.engine.state.get("vlans", {}):
            return f"% VLAN {vlan_id} does not exist."
        applied = [
            b.get("policy") for b in self._qos()["vlan_service_policies"]
            if int(vlan_id) in set(self._parse_vlan_word(str(b.get("vlans", ""))))
        ]
        lines = [f"Vlan{vlan_id}"]
        if not applied:
            lines.append("  no service-policy input")
        for policy_name in applied:
            lines.append(f"  service-policy input {policy_name}")
        return "\n".join(lines)

    def _render_show_qos_aggregate_policy(self, args: Dict[str, Any], is_no: bool) -> str:
        agg = self._qos()["aggregate_policies"]
        if not agg:
            return ""
        wanted = str(args.get("<aggregate-policy-name>") or "").strip()
        names = [wanted] if wanted else list(agg)
        blocks = [f"Aggregate Policy Map {name}" for name in names if name in agg]
        return "\n\n".join(blocks)

    # ========================================================================
    # 5.10 基于流的重定向 (Flow-based Redirect, 手册 6.13)
    # ========================================================================
    # 工作机制：把源端口收到的、命中 ACL 的帧改从目的端口转发。
    # 手册 6.13.3 举例：将 1 端口收到的源 IP 为 192.168.1.111 的帧重定向到 6 端口
    #   Switch(config)#access-list 1 permit host 192.168.1.111
    #   Switch(Config-If-Ethernet1/0/1)#access-group 1 redirect to interface ethernet 1/0/6

    REDIRECT_VLAN_MAX_RANGE = (1, 1000)

    def _redirect(self) -> Dict[str, Any]:
        """获取（并补齐）基于流的重定向状态子树"""
        redirect = self.engine.state.get("redirect")
        if not isinstance(redirect, dict):
            redirect = self.engine.state["redirect"] = self._default_redirect_state()
        for key, default in self._default_redirect_state().items():
            if key not in redirect:
                redirect[key] = copy.deepcopy(default)
        return redirect

    def _redirect_port_name(self, raw: Any, role: str = "destination") -> Tuple[Optional[str], str]:
        """解析重定向源/目的端口名，返回 (规范化端口名, 错误信息)"""
        text = str(raw or "").strip()
        name = self._normalize_generic_interface_name(text)
        if name is None or not name.startswith("Ethernet"):
            # 手册排错帮助：重定向源/目的端口必须为物理以太网口
            return None, f"% Invalid interface {text}, the redirect {role} port must be an ethernet port."
        interfaces = self.engine.state.setdefault("interfaces", {})
        if name not in interfaces:
            # 物理端口在真机上始终存在，这里按缺省状态自动补建
            interfaces[name] = self.engine._default_interface_state(name)
        return name, ""

    def _redirect_acl_error(self, acl: str) -> str:
        """校验重定向引用的 ACL：必须存在、必须全部为 permit、不得带 time-range/端口范围"""
        if not self._acl_exists(acl):
            return f"% Access-list {acl} does not exist."
        acls = self.engine.state.get("acls", {}) or {}
        rules: List[str] = []
        for bucket in ("standard_numbered", "extended_numbered", "standard_named", "extended_named"):
            if acl in (acls.get(bucket) or {}):
                rules = list(acls[bucket][acl])
        for rule in rules:
            words = str(rule).split()
            if not words:
                continue
            if words[0].lower() != "permit":
                return (f"% Access-list {acl} must be a permit access-list used by "
                        f"flow-based redirect, but 'deny' rule was found.")
            if "time-range" in str(rule).lower():
                return (f"% Access-list {acl} contains time-range parameter, "
                        f"which cannot be used by flow-based redirect.")
            if any(w.lower() in ("s-port", "d-port", "port") for w in words):
                return (f"% Access-list {acl} contains port parameter, "
                        f"which cannot be used by flow-based redirect.")
        return ""

    def _redirect_cross_vlan(self, src: str, dest: str, src_info: Dict[str, Any]) -> bool:
        """手册排错帮助：不能实现流的重定向的跨 VLAN 转发"""
        dest_info = (self.engine.state.get("interfaces") or {}).get(dest) or {}
        if not dest_info:
            return False
        return not (self._port_vlan_ids(src_info) & self._port_vlan_ids(dest_info))

    def _handle_redirect_access_group(self, args: Dict[str, Any], is_no: bool) -> str:
        """`access-group <acl> redirect to interface ethernet <if>`：端口级流重定向"""
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        src = self.engine.current_frame.context_name
        acl = str(args.get("<aclname>") or "").strip()
        redirects: List[Dict[str, Any]] = if_obj.setdefault("flow_redirects", [])

        if is_no:
            kept = [r for r in redirects if str(r.get("acl")) != acl]
            if len(kept) == len(redirects):
                return f"% access-group {acl} redirect is not configured on {src}."
            redirects[:] = kept
            return ""

        dest, err = self._redirect_port_name(args.get("<IFNAME>"))
        if err:
            return err
        if dest == src:
            return "% The redirect destination port cannot be the same as the source port."
        acl_err = self._redirect_acl_error(acl)
        if acl_err:
            return acl_err

        # 同一源端口内的同一类流（同一 ACL）只能指定一个唯一的目的端口，重复配置覆盖
        for entry in redirects:
            if str(entry.get("acl")) == acl:
                entry["destination"] = dest[len("Ethernet"):]
                break
        else:
            redirects.append({"acl": acl, "destination": dest[len("Ethernet"):]})

        if self._redirect_cross_vlan(src, dest, if_obj):
            return ("% Warning: flow-based redirect cannot forward across vlans, "
                    f"source port {src} and destination port {dest} are in different vlans.")
        return ""

    def _handle_redirect_match_vlan(self, args: Dict[str, Any], is_no: bool) -> str:
        """`match vlan <vid> redirect interface ethernet <if>`：端口 VLAN 重定向"""
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        src = self.engine.current_frame.context_name
        vid = str(args.get("<vlan-id>") or "").strip()
        if not vid.isdigit() or not (1 <= int(vid) <= 4094):
            return "% Invalid VLAN ID or range."
        entries: List[Dict[str, Any]] = if_obj.setdefault("vlan_redirects", [])

        if is_no:
            kept = [e for e in entries if str(e.get("vlan")) != vid]
            if len(kept) == len(entries):
                return f"% match vlan {vid} redirect is not configured on {src}."
            entries[:] = kept
            return ""

        if int(vid) not in self.engine.state.get("vlans", {}):
            return f"% VLAN {vid} does not exist."
        dest, err = self._redirect_port_name(args.get("<IFNAME>"))
        if err:
            return err
        if dest == src:
            return "% The redirect destination port cannot be the same as the source port."

        maximum = self._redirect().get("port_vlan_maximum")
        configured = {str(e.get("vlan")) for e in entries}
        if maximum is not None and vid not in configured and len(configured) >= int(maximum):
            return (f"% The number of redirect vlans on {src} reaches the maximum {maximum}, "
                    f"please adjust it with 'vlan-port-redirect vlan maximum'.")

        for entry in entries:
            if str(entry.get("vlan")) == vid:
                entry["destination"] = dest[len("Ethernet"):]
                break
        else:
            entries.append({"vlan": vid, "destination": dest[len("Ethernet"):]})
        return ""

    def _handle_port_redirect(self, args: Dict[str, Any], is_no: bool) -> str:
        """`port-redirect match vlan <vid> source-port ... destination-port ...`：全局端口 VLAN 重定向"""
        redirect = self._redirect()
        entries: List[Dict[str, Any]] = redirect["port_redirects"]
        vid = str(args.get("<vlan-id>") or "").strip()
        if not vid.isdigit() or not (1 <= int(vid) <= 4094):
            return "% Invalid VLAN ID or range."
        src, src_err = self._redirect_port_name(args.get("<source-ifname>"), role="source")
        if src_err:
            return src_err
        dest, dest_err = self._redirect_port_name(args.get("<dest-ifname>"))
        if dest_err:
            return dest_err

        if is_no:
            kept = [
                e for e in entries
                if (str(e.get("vlan")), f"Ethernet{e.get('source')}", f"Ethernet{e.get('destination')}")
                != (vid, src, dest)
            ]
            if len(kept) == len(entries):
                return (f"% port-redirect match vlan {vid} source-port {src} "
                        f"destination-port {dest} is not configured.")
            redirect["port_redirects"] = kept
            return ""

        if int(vid) not in self.engine.state.get("vlans", {}):
            return f"% VLAN {vid} does not exist."
        if src == dest:
            return "% The redirect destination port cannot be the same as the source port."
        new_entry = {
            "vlan": vid,
            "source": src[len("Ethernet"):],
            "destination": dest[len("Ethernet"):],
        }
        if not any(
            (str(e.get("vlan")), str(e.get("source")), str(e.get("destination")))
            == (vid, new_entry["source"], new_entry["destination"])
            for e in entries
        ):
            entries.append(new_entry)
        return ""

    def _handle_vlan_redirect_maximum(self, args: Dict[str, Any], is_no: bool) -> str:
        """`vlan-port-redirect vlan maximum <1-1000>`：每个端口 redirect 的 VLAN 数最大值"""
        redirect = self._redirect()
        if is_no:
            redirect["port_vlan_maximum"] = None
            return ""
        raw = str(args.get("<1-1000>") or "").strip()
        low, high = self.REDIRECT_VLAN_MAX_RANGE
        if not raw.isdigit() or not (low <= int(raw) <= high):
            return f"% Invalid value {raw}, the range is <{low}-{high}>."
        redirect["port_vlan_maximum"] = int(raw)
        return ""

    def _redirect_interface_lines(self, if_name: str, iinfo: Dict[str, Any]) -> List[str]:
        """单端口上的重定向配置行（供 running-config 与 current-mode 复用）"""
        lines: List[str] = []
        for entry in iinfo.get("flow_redirects") or []:
            lines.append(
                f" access-group {entry.get('acl')} redirect to interface "
                f"ethernet {entry.get('destination')}"
            )
        for entry in iinfo.get("vlan_redirects") or []:
            lines.append(
                f" match vlan {entry.get('vlan')} redirect interface "
                f"ethernet {entry.get('destination')}"
            )
        return lines

    def _render_show_flow_based_redirect(self, args: Dict[str, Any], is_no: bool) -> str:
        """`show flow-based-redirect [interface ...]`：显示基于流的重定向配置"""
        interfaces = self.engine.state.get("interfaces", {}) or {}
        raw = str(args.get("<interface-id>") or "").strip()
        if raw:
            name = self._normalize_generic_interface_name(raw)
            if name is None or name not in interfaces:
                return f"% Interface {raw} does not exist."
            names = [name]
        else:
            names = sorted(interfaces)

        flow_rows: List[Tuple[str, str, str]] = []
        vlan_rows: List[Tuple[str, str, str]] = []
        for if_name in names:
            iinfo = interfaces.get(if_name) or {}
            for entry in iinfo.get("flow_redirects") or []:
                flow_rows.append((if_name, str(entry.get("acl")), f"Ethernet{entry.get('destination')}"))
            for entry in iinfo.get("vlan_redirects") or []:
                vlan_rows.append((if_name, str(entry.get("vlan")), f"Ethernet{entry.get('destination')}"))
        for entry in self._redirect().get("port_redirects") or []:
            source = f"Ethernet{entry.get('source')}"
            if not raw or source in names:
                vlan_rows.append((source, str(entry.get("vlan")), f"Ethernet{entry.get('destination')}"))

        if not flow_rows and not vlan_rows:
            if raw:
                return f"interface name:{names[0]}\n    no flow-based redirect configured"
            return ""

        blocks: List[str] = []
        if flow_rows:
            lines = [
                "Flow-Based Redirect Information:",
                f"  {'Source Port':<15}  {'ACL Name/Number':<16}  Destination Port",
                f"  {'-' * 15}  {'-' * 16}  {'-' * 16}",
            ]
            for source, acl, dest in flow_rows:
                lines.append(f"  {source:<15}  {acl:<16}  {dest}")
            blocks.append("\n".join(lines))
        if vlan_rows:
            lines = [
                "VLAN Redirect Information:",
                f"  {'Source Port':<15}  {'VLAN':<16}  Destination Port",
                f"  {'-' * 15}  {'-' * 16}  {'-' * 16}",
            ]
            for source, vid, dest in vlan_rows:
                lines.append(f"  {source:<15}  {vid:<16}  {dest}")
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks)

    # ========================================================================
    # 6. ACL、防火墙包过滤与端口安全 (Port-Security)
    # ========================================================================

    def _handle_acl_std_numbered(self, args: Dict[str, Any], is_no: bool) -> str:
        num = str(args.get("<num>", "1"))
        std_acls = self.engine.state["acls"]["standard_numbered"]
        if is_no:
            # 手册：`no access-list <num>` 删除整条列表（不支持按单条规则删除）
            return self._acl_numbered_delete(num, args)
        raw_words = args.get("_raw_words", [])
        rule_text = " ".join(raw_words[2:])
        std_acls.setdefault(num, []).append(rule_text)
        return ""

    def _handle_acl_ext_numbered(self, args: Dict[str, Any], is_no: bool) -> str:
        num = str(args.get("<num>", "100"))
        ext_acls = self.engine.state["acls"]["extended_numbered"]
        if is_no:
            return self._acl_numbered_delete(num, args)
        raw_words = args.get("_raw_words", [])
        rule_text = " ".join(raw_words[2:])
        ext_acls.setdefault(num, []).append(rule_text)
        return ""

    def _acl_numbered_delete(self, num: str, args: Dict[str, Any] | None = None) -> str:
        """`no access-list <num>`：删除整条数字 ACL（标准/扩展两类都清），并提示残留引用

        真机不支持按单条规则删除（手册 no 形式为 `no access-list <num>` 整表删除），
        因此当命令行尾部还带了规则内容时，这里只给出操作提示而不做任何删除。
        """
        words = (args or {}).get("_raw_words") or []
        if len(words) > 3:
            return ("% Access-list rules cannot be deleted individually, "
                    f"use 'no access-list {num}' to delete the whole access-list.")
        acls = self.engine.state["acls"]
        existed = False
        for bucket in ("standard_numbered", "extended_numbered"):
            if (acls.get(bucket) or {}).pop(num, None) is not None:
                existed = True
        if not existed:
            return f"% Access-list {num} does not exist."
        refs = self._acl_refs(num)
        if refs:
            return f"% Warning: access-list {num} is still referenced by {refs[0]}."
        return ""

    def _acl_refs(self, acl: str) -> List[str]:
        """列出 ACL 被哪些功能引用（端口包过滤 / QoS 分类），用于 show 计数与删除提示"""
        refs: List[str] = []
        for if_name, iinfo in sorted(self.engine.state.get("interfaces", {}).items()):
            ag = iinfo.get("ip_access_group") or {}
            for direction in ("in", "out"):
                if str(ag.get(direction) or "") == acl:
                    refs.append(f"ip access-group {acl} {direction} on {if_name}")
        qos = self.engine.state.get("qos") or {}
        for cm_name, cmap in sorted((qos.get("class_maps") or {}).items()):
            for match in cmap.get("matches") or []:
                if match.split()[-1:] == [acl]:
                    refs.append(f"match access-group {acl} in class-map {cm_name}")
        for if_name, iinfo in sorted(self.engine.state.get("interfaces", {}).items()):
            for entry in iinfo.get("flow_redirects") or []:
                if str(entry.get("acl")) == acl:
                    refs.append(
                        f"access-group {acl} redirect to interface ethernet "
                        f"{entry.get('destination')} on {if_name}"
                    )
        return refs

    def _render_show_access_lists(self, args: Dict[str, Any], is_no: bool) -> str:
        """`show access-lists`：按手册 6.1.3 案例的格式输出 IPv4 ACL"""
        acls = self.engine.state.get("acls", {}) or {}
        blocks: List[str] = []
        for bucket in ("standard_numbered", "extended_numbered"):
            for num, rules in sorted((acls.get(bucket) or {}).items()):
                used = len(self._acl_refs(str(num)))
                blocks.append(
                    f"access-list {num}(used {used} time(s)) {len(rules)} rule(s)"
                )
                for rule in rules:
                    blocks.append(f"    access-list {num} {rule}")
        for bucket, kind in (("standard_named", "standard"), ("extended_named", "extended")):
            for name, rules in (acls.get(bucket) or {}).items():
                used = len(self._acl_refs(str(name)))
                blocks.append(
                    f"ip access-list {kind} {name}(used {used} time(s)) {len(rules)} rule(s)"
                )
                for rule in rules:
                    blocks.append(f"    {rule}")
        return "\n".join(blocks)

    def _render_show_firewall(self, args: Dict[str, Any], is_no: bool) -> str:
        """`show firewall`：全局包过滤状态"""
        status = "Enable" if self.engine.state.get("firewall_enabled") else "Disable"
        return f"Firewall Status: {status}."

    def _render_show_access_group_interface(self, args: Dict[str, Any], is_no: bool) -> str:
        """`show access-group interface ethernet <id>`：端口上绑定的入/出方向 ACL"""
        raw = str(args.get("<interface-id>") or "").strip()
        name = self._normalize_generic_interface_name(raw)
        if name is None and re.match(r"^\d+/\d+/\d+$", raw):
            name = f"Ethernet{raw}"
        iinfo = self.engine.state.get("interfaces", {}).get(name) if name else None
        if not iinfo:
            return f"% Interface {raw} does not exist."
        ag = iinfo.get("ip_access_group") or {}
        lines = [f"interface name:{name}"]
        used_in = ag.get("in")
        used_out = ag.get("out")
        lines.append(
            "    IP Ingress access-list used is "
            + (str(used_in) if used_in else "none")
            + ", traffic-statistics Disable."
        )
        lines.append(
            "    IP Egress access-list used is "
            + (str(used_out) if used_out else "none")
            + ", traffic-statistics Disable."
        )
        return "\n".join(lines)

    def _handle_acl_std_named_rule(self, args: Dict[str, Any], is_no: bool) -> str:
        acl_name = self.engine.current_frame.context_name
        rules = self.engine.state["acls"]["standard_named"].setdefault(acl_name, [])
        raw_words = args.get("_raw_words", [])
        rule_text = " ".join(raw_words[1:] if is_no else raw_words)
        if is_no:
            if rule_text in rules:
                rules.remove(rule_text)
        else:
            rules.append(rule_text)
        return ""

    def _handle_acl_ext_named_rule(self, args: Dict[str, Any], is_no: bool) -> str:
        acl_name = self.engine.current_frame.context_name
        rules = self.engine.state["acls"]["extended_named"].setdefault(acl_name, [])
        raw_words = args.get("_raw_words", [])
        rule_text = " ".join(raw_words[1:] if is_no else raw_words)
        if is_no:
            if rule_text in rules:
                rules.remove(rule_text)
        else:
            rules.append(rule_text)
        return ""

    def _handle_firewall_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["firewall_enabled"] = not is_no
        return ""

    def _handle_if_ip_access_group(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""

        acl_name = str(args.get("<acl-name>", ""))
        direction = args.get("{in|out}", "in")

        if is_no:
            if_obj.setdefault("ip_access_group", {"in": None, "out": None})[direction] = None
            return ""

        # 前置条件校验：必须先在全局开启 firewall enable
        if not self.engine.state.get("firewall_enabled", False):
            return "% Firewall is not enabled globally."

        if_obj.setdefault("ip_access_group", {"in": None, "out": None})[direction] = acl_name
        return ""

    @staticmethod
    def _normalize_secure_mac(raw: Any) -> Optional[str]:
        s = str(raw or "").strip().lower()
        hexs = "".join(ch for ch in s if ch in "0123456789abcdef")
        if len(hexs) != 12:
            return None
        if s.count(".") == 2:
            parts = s.split(".")
            if len(parts) == 3 and all(len(p) == 4 for p in parts):
                return s
        return hexs[0:4] + "." + hexs[4:8] + "." + hexs[8:12]

    @staticmethod
    def _normalize_ps_if(raw: Any) -> str:
        s = str(raw or "").strip()
        low = s.lower()
        if s and s[0].isdigit():
            return "Ethernet" + s
        for pre in ("ethernet", "eth", "e"):
            if low.startswith(pre) and low[len(pre):][:1].isdigit():
                return "Ethernet" + low[len(pre):]
        for pre in ("port-channel", "portchannel", "po"):
            if low.startswith(pre) and low[len(pre):][:1].isdigit():
                return "Port-Channel" + low[len(pre):]
        return s

    def _handle_clear_port_security(self, args: Dict[str, Any], is_no: bool) -> str:
        which = str(args.get("{all | configured | dynamic | sticky}") or "").strip().lower()
        if which not in ("all", "configured", "dynamic", "sticky"):
            which = ""
        if not which:
            for w in (args.get("_raw_words") or []):
                cand = str(w).lower()
                if cand in ("all", "configured", "dynamic", "sticky"):
                    which = cand
                    break
        if not which:
            return "% Incomplete command."
        target = None
        if args.get("<interface-id>"):
            target = self._normalize_ps_if(args.get("<interface-id>"))
        vlan_id = None
        if str(args.get("<vlan-id>") or "").strip().isdigit():
            vlan_id = int(str(args.get("<vlan-id>")).strip())
        interfaces = self.engine.state.get("interfaces", {})
        if which in ("all", "configured"):
            names = [target] if target else list(interfaces.keys())
            for n in names:
                iinfo = interfaces.get(n)
                if not iinfo:
                    continue
                psec = iinfo.setdefault("port_security", {})
                keep = []
                for m in (psec.get("mac_addresses") or []):
                    if vlan_id is not None and m.get("vlan") != vlan_id:
                        keep.append(m)
                psec["mac_addresses"] = keep
        if which in ("all", "dynamic", "sticky"):
            keep = []
            for e in (self.engine.state.get("mac_address_table") or []):
                etype = str(e.get("type", "DYNAMIC")).upper() if isinstance(e, dict) else "DYNAMIC"
                eport = (e.get("port") or e.get("ports") or "") if isinstance(e, dict) else ""
                evlan = e.get("vlan") if isinstance(e, dict) else None
                drop = True
                if which == "dynamic" and etype != "DYNAMIC":
                    drop = False
                if which == "sticky" and etype != "STICKY":
                    drop = False
                if target and str(eport) != target:
                    drop = False
                if vlan_id is not None and evlan is not None and int(evlan) != vlan_id:
                    drop = False
                if not drop:
                    keep.append(e)
            self.engine.state["mac_address_table"] = keep
        return ""

    def _handle_port_security_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        psec = if_obj.setdefault("port_security", {
            "enabled": False,
            "maximum": 1,
            "violation": "shutdown",
            "mac_addresses": [],
            "aging": {},
        })
        if is_no:
            psec["enabled"] = False
            psec["maximum"] = 1
            psec["violation"] = "shutdown"
            psec["mac_addresses"] = []
            psec["aging"] = {}
        else:
            psec["enabled"] = True
        return ""

    def _ensure_port_security_enabled(self) -> Optional[str]:
        """校验当前接口是否已开启 switchport port-security"""
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if not if_obj.get("port_security", {}).get("enabled", False):
            return "% Port-security is not enabled on this interface."
        return None

    def _handle_port_security_maximum(self, args: Dict[str, Any], is_no: bool) -> str:
        err = self._ensure_port_security_enabled()
        if err:
            return err
        if_obj = self._get_current_interface()
        assert if_obj is not None
        if_obj["port_security"]["maximum"] = 1 if is_no else int(args.get("<value>", 1))
        return ""

    def _handle_port_security_violation(self, args: Dict[str, Any], is_no: bool) -> str:
        err = self._ensure_port_security_enabled()
        if err:
            return err
        if_obj = self._get_current_interface()
        assert if_obj is not None
        action = "shutdown" if is_no else args.get("{protect | recovery | restrict | shutdown}", "shutdown")
        if_obj["port_security"]["violation"] = action
        return ""

    def _handle_port_security_mac(self, args: Dict[str, Any], is_no: bool) -> str:
        err = self._ensure_port_security_enabled()
        if err:
            return err
        if_obj = self._get_current_interface()
        assert if_obj is not None
        mac = self._normalize_secure_mac(args.get("<mac-address>"))
        if mac is None:
            return "% Invalid MAC address."
        vid_raw = args.get("<vlan-id>")
        if vid_raw is not None and str(vid_raw).strip().isdigit():
            vid = int(str(vid_raw).strip())
        else:
            vid = int(if_obj.get("access_vlan", 1))
        mac_list = if_obj["port_security"].setdefault("mac_addresses", [])
        if is_no:
            if_obj["port_security"]["mac_addresses"] = [m for m in mac_list if m["mac"] != mac]
        else:
            if not any(m["mac"] == mac and m["vlan"] == vid for m in mac_list):
                mac_list.append({"mac": mac, "vlan": vid})
        return ""

    def _handle_port_security_aging(self, args: Dict[str, Any], is_no: bool) -> str:
        err = self._ensure_port_security_enabled()
        if err:
            return err
        if_obj = self._get_current_interface()
        assert if_obj is not None
        aging = if_obj["port_security"].setdefault("aging", {})
        raw = " ".join(str(w) for w in (args.get("_raw_words") or []))
        low = raw.lower().strip()
        if low.startswith("no "):
            low = low[3:].strip()
        words = low.split()
        wants_type = ("type" in words) or ("{absolute | inactivity}" in args)
        wants_time = ("time" in words) or ("<value>" in args)
        wants_static = "static" in words
        explicit = wants_type or wants_time or wants_static
        if is_no:
            if not explicit:
                aging.clear()
            elif wants_type:
                aging.pop("type", None)
            elif wants_time:
                aging.pop("time", None)
            else:
                aging.pop("static", None)
        else:
            if wants_type:
                tval = args.get("{absolute | inactivity}")
                if tval:
                    aging["type"] = tval
            elif wants_time:
                tval2 = args.get("<value>")
                if tval2 is not None and str(tval2).strip().isdigit():
                    aging["time"] = int(tval2)
                elif words and words[-1].isdigit():
                    aging["time"] = int(words[-1])
            else:
                aging["static"] = True
        return ""

    # ========================================================================
    # 7. 其他全局辅助处理器
    # ========================================================================

    def _handle_hostname(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["system"]["hostname"] = "Switch" if is_no else args.get("<name>", "Switch")
        return ""

    def _handle_enable_password(self, args: Dict[str, Any], is_no: bool) -> str:
        if is_no:
            self.engine.state["system"]["enable_password"] = None
            self.engine.state["system"]["enable_password_type"] = "0"
        else:
            self.engine.state["system"]["enable_password"] = args.get("<password>", "")
            self.engine.state["system"]["enable_password_type"] = str(
                args.get("[0 | 7]") or "0"
            )
        return ""

    def _handle_load_balance(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["system"]["load_balance"] = (
            "dst-src-mac-ip" if is_no else args.get("{dst-src-mac | dst-src-ip | dst-src-mac-ip }", "dst-src-mac-ip")
        )
        return ""

    def _handle_anti_arpscan(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["anti_arpscan_enabled"] = not is_no
        return ""

    def _handle_isolate_port_group(self, args: Dict[str, Any], is_no: bool) -> str:
        gname = str(args.get("<group-name>", "")).strip()
        if not gname:
            return "% Invalid isolate-port group name."
        groups = self.engine.state.setdefault("isolate_port_groups", {})
        if is_no:
            if gname not in groups:
                return f"% Isolate-port group {gname} does not exist."
            groups.pop(gname, None)
            return ""
        if gname not in groups and len(groups) >= 16:
            return "% Maximum number of isolate-port groups (16) reached."
        groups.setdefault(gname, [])
        return ""

    def _handle_isolate_port_members_eth(self, args: Dict[str, Any], is_no: bool) -> str:
        gname = str(args.get("<group-name>", "")).strip()
        groups = self.engine.state.setdefault("isolate_port_groups", {})
        if gname not in groups:
            return f"% Isolate-port group {gname} does not exist."
        raw_list = str(args.get("<interface-list>", "")).strip()
        members = self.engine._expand_ethernet_list(raw_list)
        if not members:
            return "% Invalid ethernet interface list."
        if is_no:
            groups[gname] = [m for m in groups[gname] if m not in members]
        else:
            for m in members:
                if m not in groups[gname]:
                    groups[gname].append(m)
                if m not in self.engine.state["interfaces"]:
                    self.engine.state["interfaces"][m] = self.engine._default_interface_state(m)
        return ""

    def _handle_isolate_port_members_po(self, args: Dict[str, Any], is_no: bool) -> str:
        gname = str(args.get("<group-name>", "")).strip()
        groups = self.engine.state.setdefault("isolate_port_groups", {})
        if gname not in groups:
            return f"% Isolate-port group {gname} does not exist."
        raw_po = str(args.get("<port-channel-id>", "")).strip()
        digits = "".join(ch for ch in raw_po if ch.isdigit())
        if not digits:
            return "% Invalid port-channel ID."
        po_name = f"Port-Channel{int(digits)}"
        if is_no:
            groups[gname] = [m for m in groups[gname] if m != po_name]
        elif po_name not in groups[gname]:
            groups[gname].append(po_name)
        return ""

    def _handle_isolate_port_apply(self, args: Dict[str, Any], is_no: bool) -> str:
        if is_no:
            self.engine.state["isolate_port_apply"] = "l2"
            return ""
        vals = [str(v).strip().lower() for v in args.values()]
        if "all" in vals:
            mode = "all"
        elif "l3" in vals:
            mode = "l3"
        else:
            mode = "l2"
        self.engine.state["isolate_port_apply"] = mode
        return ""

    def _render_show_isolate_port(self, args: Dict[str, Any], is_no: bool) -> str:
        groups = self.engine.state.get("isolate_port_groups", {})
        apply_mode = self.engine.state.get("isolate_port_apply", "l2")
        target = args.get("<group-name>")
        if target:
            if target not in groups:
                return f"% Isolate-port group {target} does not exist."
            items = [(target, groups[target])]
        else:
            if not groups:
                return "% No isolate-port group configured."
            items = sorted(groups.items())
        lines = [f"Isolate-port apply mode: {apply_mode}"]
        for gname, members in items:
            lines.append(f"Isolate-port group {gname}")
            m_str = ", ".join(members) if members else "None"
            lines.append(f"  The isolate-port group members: {m_str}")
        return chr(10).join(lines)
    def _handle_am_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["am_enabled"] = not is_no
        return ""

    def _handle_am_all(self, args: Dict[str, Any], is_no: bool) -> str:
        if not is_no:
            return "% Invalid input detected."
        raw = " ".join(f"{k} {v}" for k, v in args.items()).lower()
        clear_mac_ip = "mac-ip-pool" in raw
        clear_ip = ("ip-pool" in raw) and not clear_mac_ip
        if not clear_ip and not clear_mac_ip:
            clear_ip = clear_mac_ip = True
        for iinfo in self.engine.state.get("interfaces", {}).values():
            am = iinfo.get("am")
            if isinstance(am, dict):
                if clear_ip:
                    am["ip_pools"] = []
                if clear_mac_ip:
                    am["mac_ip_pools"] = []
        return ""

    def _handle_if_am_port(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        if not is_no and not self.engine.state.get("am_enabled", False):
            return "% AM is not enabled globally."
        am = if_obj.setdefault("am", {"enabled": False, "ip_pools": [], "mac_ip_pools": []})
        am["enabled"] = not is_no
        return ""

    def _handle_if_am_ip_pool(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        am = if_obj.setdefault("am", {"enabled": False, "ip_pools": [], "mac_ip_pools": []})
        if not is_no and not am.get("enabled", False):
            return "% AM is not enabled on this interface."
        ip_addr = str(args.get("<ip-address>", "")).strip()
        num_str = str(args.get("<num>", "")).strip()
        try:
            ipaddress.IPv4Address(ip_addr)
        except ValueError:
            return "% Invalid IPv4 address."
        if not num_str.isdigit() or int(num_str) < 1:
            return "% Invalid IP pool count."
        entry = {"ip": ip_addr, "num": int(num_str)}
        pools = am.setdefault("ip_pools", [])
        if is_no:
            am["ip_pools"] = [p for p in pools if not (p["ip"] == ip_addr and p["num"] == int(num_str))]
        elif entry not in pools:
            pools.append(entry)
        return ""

    def _handle_if_am_mac_ip_pool(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return ""
        am = if_obj.setdefault("am", {"enabled": False, "ip_pools": [], "mac_ip_pools": []})
        if not is_no and not am.get("enabled", False):
            return "% AM is not enabled on this interface."
        mac = str(args.get("<mac-address>", "")).strip()
        ip_addr = str(args.get("<ip-address>", "")).strip()
        try:
            ipaddress.IPv4Address(ip_addr)
        except ValueError:
            return "% Invalid IPv4 address."
        entry = {"mac": mac, "ip": ip_addr}
        pools = am.setdefault("mac_ip_pools", [])
        if is_no:
            am["mac_ip_pools"] = [p for p in pools if not (p["mac"] == mac and p["ip"] == ip_addr)]
        elif entry not in pools:
            pools.append(entry)
        return ""

    def _render_show_am(self, args: Dict[str, Any], is_no: bool) -> str:
        enabled = self.engine.state.get("am_enabled", False)
        lines = [f"AM is {'enabled' if enabled else 'disabled'}"]
        target = args.get("<interface-name>")
        if target:
            norm = self._normalize_generic_interface_name(str(target))
            names = [norm] if norm else []
        else:
            names = sorted(self.engine.state.get("interfaces", {}).keys())
        for if_name in names:
            iinfo = self.engine.state.get("interfaces", {}).get(if_name)
            if not iinfo or if_name.startswith(("Vlan", "Loopback", "Tunnel")):
                continue
            am = iinfo.get("am") or {}
            if not am.get("enabled") and not target:
                continue
            st_word = 'enabled' if am.get('enabled') else 'disabled'
            lines.append(f"Interface {if_name}: AM {st_word}")
            for p in am.get("ip_pools", []):
                lines.append(f"  am ip-pool {p['ip']} {p['num']}")
            for p in am.get("mac_ip_pools", []):
                lines.append(f"  am mac-ip-pool {p['mac']} {p['ip']}")
        return chr(10).join(lines)
    def _handle_authentication_line(self, args: Dict[str, Any], is_no: bool) -> str:
        line_type = str(args.get("{console | vty | web}") or "vty").lower()
        auth_lines = self.engine.state["system"].setdefault("auth_lines", {})
        if is_no:
            auth_lines.pop(line_type, None)
            return ""

        methods: List[str] = []
        for key in ("<method1>", "<method2>"):
            value = args.get(key)
            if value:
                methods.append(str(value).lower())
        # 兼容旧规则模板使用 {local | radius | tacacs | none} 捕获键的写法
        if not methods:
            legacy = args.get("{local | radius | tacacs | none}")
            if legacy:
                methods.append(str(legacy).lower())

        allowed = {"local", "radius", "tacacs", "none"}
        for method in methods:
            if method not in allowed:
                return f"% Invalid authentication method: {method}."
        auth_lines[line_type] = methods or ["local"]
        return ""

    def _handle_authentication_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        if is_no:
            self.engine.state["system"].pop("authentication_enable", None)
            return ""
        methods = [
            str(args[key]).lower()
            for key in ("<method1>", "<method2>")
            if args.get(key)
        ]
        if not methods:
            legacy = args.get("{local | radius | tacacs | enable}")
            if legacy:
                methods.append(str(legacy).lower())
        allowed = {"local", "radius", "tacacs", "enable"}
        for method in methods:
            if method not in allowed:
                return f"% Invalid authentication method: {method}."
        self.engine.state["system"]["authentication_enable"] = methods or ["local"]
        return ""

    def _handle_authentication_securityip(self, args: Dict[str, Any], is_no: bool) -> str:
        ip_addr = str(args.get("<ip-addr>") or "").strip()
        security_ips = self.engine.state["system"].setdefault(
            "authentication_security_ips", []
        )
        if is_no:
            if ip_addr in security_ips:
                security_ips.remove(ip_addr)
                return ""
            return f"% Security IP {ip_addr} is not configured."
        if ip_addr not in security_ips:
            security_ips.append(ip_addr)
        return ""

    def _handle_authorization_line(self, args: Dict[str, Any], is_no: bool) -> str:
        line_type = str(args.get("{console | vty | web}") or "vty").lower()
        authz = self.engine.state["system"].setdefault("authorization_lines", {})
        if is_no:
            authz.pop(line_type, None)
            return ""
        authz[line_type] = str(args.get("{local | radius | tacacs}") or "local").lower()
        return ""

    def _handle_accounting_line(self, args: Dict[str, Any], is_no: bool) -> str:
        line_type = str(args.get("{console | vty}") or "vty").lower()
        level = str(args.get("<1-15>", "15"))
        acct = self.engine.state["system"].setdefault("accounting_lines", {})
        if is_no:
            acct.pop(f"{line_type}-{level}", None)
            return ""
        acct[f"{line_type}-{level}"] = {
            "mode": str(args.get("{start-stop | stop-only | none}") or "stop-only").lower(),
            "method": str(args.get("{radius | tacacs}") or "radius").lower(),
        }
        return ""

    def _handle_username(self, args: Dict[str, Any], is_no: bool) -> str:
        system = self.engine.state["system"]
        users = system.setdefault("users", {})
        name = str(args.get("<username>") or "")
        if not name:
            return "% Invalid username."

        if is_no:
            if name in users:
                users.pop(name, None)
                return ""
            return f"% User {name} does not exist."

        existing = users.get(name)
        existing = existing if isinstance(existing, dict) else {}

        privilege: Any = existing.get("privilege", 15)
        if "<privilege>" in args:
            raw_priv = str(args.get("<privilege>")).strip()
            if not raw_priv.isdigit() or not (1 <= int(raw_priv) <= 15):
                return "% Invalid privilege level, valid range is 1-15."
            privilege = int(raw_priv)

        password_type = str(
            args.get("[0 | 7]") or existing.get("password_type", "0")
        )
        if password_type not in ("0", "7"):
            return "% Invalid password type, valid value is 0 or 7."

        password = args.get("<password>")
        if password is None:
            password = existing.get("password", "")

        users[name] = {
            "privilege": int(privilege),
            "password_type": password_type,
            "password": str(password),
        }
        return ""

    def _handle_web_auth_privilege(self, args: Dict[str, Any], is_no: bool) -> str:
        if is_no:
            self.engine.state["system"]["web_auth_privilege"] = None
            return ""
        raw = str(args.get("<1-15>") or "").strip()
        if not raw.isdigit() or not (1 <= int(raw) <= 15):
            return "% Invalid privilege level, valid range is 1-15."
        self.engine.state["system"]["web_auth_privilege"] = int(raw)
        return ""

    @staticmethod
    def _session_is_vty_line(session: Dict[str, Any], line_no: int) -> bool:
        line = str(session.get("line") or "").strip().lower()
        match = re.fullmatch(r"vty\s*(\d+)", line)
        return bool(match and int(match.group(1)) == line_no)

    def _handle_clear_line_vty(self, args: Dict[str, Any], is_no: bool) -> str:
        raw = str(args.get("<0-31>") or "").strip()
        if not raw.isdigit() or not (0 <= int(raw) <= 31):
            return "% Invalid VTY line number, valid range is 0-31."
        line_no = int(raw)
        sessions = self.engine.state["system"].setdefault("sessions", [])
        remaining = [
            session
            for session in sessions
            if not self._session_is_vty_line(session, line_no)
        ]
        if len(remaining) == len(sessions):
            return f"% Line vty {line_no} has no online user."
        self.engine.state["system"]["sessions"] = remaining
        return ""

    def _handle_reload(self, args: Dict[str, Any], is_no: bool) -> str:
        """热启动：丢弃未保存的 running-config，恢复到 startup-config 快照"""
        startup = self.engine.state.get("startup_config")
        startup = copy.deepcopy(startup) if isinstance(startup, dict) else {}
        merged = self.engine._merge_state_defaults(
            self.engine._init_default_state(), startup
        )
        merged.pop("running_config", None)
        merged.pop("startup_config", None)
        self.engine._normalize_loaded_state(merged)
        self.engine.state = merged
        self.engine.state["running_config"] = copy.deepcopy(
            self.engine._extract_persistable_state()
        )
        self.engine.state["startup_config"] = copy.deepcopy(
            self.engine.state["running_config"]
        )
        return "System is reloading...\n[OK]"

    def _handle_telnet_server(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["system"]["telnet_server"] = not is_no
        return ""

    # ------------------------------------------------------------------
    # SSH 服务器（手册 1.2.2.2）
    # ------------------------------------------------------------------
    def _make_ssh_host_key(self, modulus: int) -> Dict[str, Any]:
        """生成模拟的 RSA 主机密钥元数据（模数与指纹，供 show crypto key 回显）"""
        system = self.engine.state.get("system", {})
        seed = f"{system.get('hostname', 'Switch')}:rsa:{modulus}"
        digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
        fingerprint = ":".join(digest[i:i + 2] for i in range(0, 32, 2))
        return {
            "type": "RSA",
            "modulus": modulus,
            "fingerprint": fingerprint,
        }

    def _handle_ssh_server(self, args: Dict[str, Any], is_no: bool) -> str:
        system = self.engine.state["system"]
        if is_no:
            system["ssh_server"] = False
            return ""
        system["ssh_server"] = True
        # 手册示例只执行 ssh-server enable 即可用密码登录，说明设备自带缺省主机密钥
        if not system.get("ssh_server_host_key"):
            system["ssh_server_host_key"] = self._make_ssh_host_key(
                self.SSH_DEFAULT_HOST_KEY_MODULUS
            )
        return ""

    def _handle_ssh_server_timeout(self, args: Dict[str, Any], is_no: bool) -> str:
        system = self.engine.state["system"]
        if is_no:
            system["ssh_server_timeout"] = None
            return ""
        raw = str(args.get("<timeout>") or "").strip()
        low, high = self.SSH_TIMEOUT_RANGE
        if not raw.isdigit() or not (low <= int(raw) <= high):
            return f"% Invalid SSH authentication timeout, valid range is {low}-{high}."
        system["ssh_server_timeout"] = int(raw)
        return ""

    def _handle_ssh_server_auth_retries(self, args: Dict[str, Any], is_no: bool) -> str:
        system = self.engine.state["system"]
        if is_no:
            system["ssh_server_auth_retries"] = None
            return ""
        raw = str(args.get("<authentication-retries>") or "").strip()
        low, high = self.SSH_AUTH_RETRIES_RANGE
        if not raw.isdigit() or not (low <= int(raw) <= high):
            return (
                "% Invalid SSH authentication retries, "
                f"valid range is {low}-{high}."
            )
        system["ssh_server_auth_retries"] = int(raw)
        return ""

    def _handle_ssh_server_host_key(self, args: Dict[str, Any], is_no: bool) -> str:
        # 手册只给出生成命令，没有 no 形式；is_no 分支仅作防御，正常不会命中
        if is_no:
            self.engine.state["system"]["ssh_server_host_key"] = None
            return ""
        raw = str(args.get("<modulus>") or "").strip()
        low, high = self.SSH_MODULUS_RANGE
        modulus = int(raw) if raw.isdigit() else 0
        if not raw.isdigit() or not (low <= modulus <= high) or modulus % 512 != 0:
            return (
                "% Invalid RSA modulus, "
                f"valid range is {low}-{high} bits (multiple of 512)."
            )
        self.engine.state["system"]["ssh_server_host_key"] = self._make_ssh_host_key(
            modulus
        )
        return ""

    def _handle_crypto_key_clear(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["system"]["ssh_server_host_key"] = None
        return ""

    def _handle_terminal_monitor(self, args: Dict[str, Any], is_no: bool) -> str:
        # 语法为 terminal {monitor | no monitor}，group 分支不记录命中的备选，
        # 因此从原始词序列判断是否带 "no"。
        words = [str(w).lower() for w in (args.get("_raw_words") or [])]
        enabled = not is_no and "no" not in words[1:]
        self.engine.state["system"]["terminal_monitor"] = enabled
        return ""

    def _handle_system_mtu(self, args: Dict[str, Any], is_no: bool) -> str:
        if is_no:
            self.engine.state["system"]["mtu"] = None
            return ""
        raw = str(args.get("<mtu-value>") or "").strip()
        if raw and (not raw.isdigit() or not (64 <= int(raw) <= 12288)):
            return "% Invalid MTU value."
        self.engine.state["system"]["mtu"] = int(raw) if raw else 12288
        return ""

    def _handle_clock_set(self, args: Dict[str, Any], is_no: bool) -> str:
        if is_no:
            return ""
        self.engine.state["system"]["clock"] = {
            "time": args.get("<HH:MM:SS>"),
            "date": args.get("[YYYY.MM.DD]"),
        }
        return ""

    def _handle_ipv6_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state["system"]["ipv6_enabled"] = not is_no
        return ""

    # ========================================================================
    # 7.9 set01 交换机题目所需能力：SNMPv3 / 镜像 / 速率违背 / ARP GUARD /
    #     DHCP Snooping / IPv6 RA / DHCPv6 / OSPFv3 / OSPF MD5 验证
    # ========================================================================

    @staticmethod
    def _raw_words(args: Dict[str, Any]) -> List[str]:
        """返回命令原始词序列（去掉行首 no）"""
        words = [str(w) for w in (args.get("_raw_words") or [])]
        if words and words[0].lower() == "no":
            words = words[1:]
        return words

    def _snmp(self) -> Dict[str, Any]:
        return self.engine.state.setdefault("snmp", {
            "enabled": False,
            "engineid": None,
            "views": {},
            "groups": {},
            "users": {},
            "enable_traps": False,
            "hosts": [],
            "trap_source": None,
            "security_ips": [],
            "securityip_check": None,
            "community": {},
        })

    # ---------------- SNMP（手册 1.2.4） ----------------

    def _handle_snmp_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        self._snmp()["enabled"] = not is_no
        return ""

    def _handle_snmp_community(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        words = self._raw_words(args)
        if is_no:
            name = words[2] if len(words) > 2 else ""
            snmp["community"].pop(name, None)
            return ""
        if len(words) < 4:
            return "% Incomplete command."
        access = words[2].lower()
        ptype = words[3]
        name = words[4] if len(words) > 4 else ""
        snmp["community"][name] = {"access": access, "type": ptype}
        return ""

    def _handle_snmp_engineid(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        if is_no:
            snmp["engineid"] = None
            return ""
        engineid = str(args.get("<engine-string>") or "").strip()
        if not engineid:
            return "% Incomplete command."
        snmp["engineid"] = engineid
        return ""

    @staticmethod
    def _parse_snmp_user_words(words: List[str]) -> Optional[Dict[str, Any]]:
        text = " ".join(words)
        m = re.fullmatch(
            r"snmp-server user (\S+) (\S+)"
            r"(?: (authPriv|authNoPriv)(?: (aes|3des) (\S+))? auth (md5|sha) (\S+))?",
            text,
            re.IGNORECASE,
        )
        if not m:
            return None
        level = (m.group(3) or "").lower() or None
        if level == "authnopriv" and m.group(4):
            # authNoPriv 不允许携带隐私参数
            return None
        parsed: Dict[str, Any] = {
            "name": m.group(1),
            "group": m.group(2),
            "level": level,
            "auth": (m.group(6) or "").lower() or None,
            "key": m.group(7),
        }
        if m.group(4):
            parsed["priv"] = m.group(4).lower()
            parsed["priv_key"] = m.group(5)
        return parsed

    def _handle_snmp_user(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        words = self._raw_words(args)
        if is_no:
            name = words[2] if len(words) > 2 else ""
            if name:
                snmp["users"].pop(name, None)
            return ""
        parsed = self._parse_snmp_user_words(words)
        if parsed is None:
            return "% Invalid input detected at '^' marker."
        name = parsed.pop("name")
        snmp["users"][name] = parsed
        return ""

    def _handle_snmp_group(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        words = self._raw_words(args)
        text = " ".join(words)
        m = re.fullmatch(
            r"snmp-server group (\S+) (noauthnopriv|authnopriv|authpriv)(.*)",
            text,
            re.IGNORECASE,
        )
        if not m:
            return "% Invalid input detected at '^' marker."
        name = m.group(1)
        if is_no:
            snmp["groups"].pop(name, None)
            return ""
        rest = m.group(3).split()
        group: Dict[str, Any] = {"level": m.group(2).lower()}
        i = 0
        while i + 1 < len(rest):
            key = rest[i].lower()
            if key in ("read", "write", "notify"):
                group[key] = rest[i + 1]
                i += 2
            else:
                i += 1
        snmp["groups"][name] = group
        return ""

    def _handle_snmp_view(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        words = self._raw_words(args)
        if len(words) < 5:
            return "% Incomplete command."
        name, oid, action = words[2], words[3], words[4].lower()
        if is_no:
            snmp["views"].pop(name, None)
            return ""
        if action not in ("include", "exclude"):
            return "% Invalid input detected at '^' marker."
        snmp["views"].setdefault(name, [])
        entry = {"oid": oid, "action": action}
        if entry not in snmp["views"][name]:
            snmp["views"][name].append(entry)
        return ""

    def _handle_snmp_enable_traps(self, args: Dict[str, Any], is_no: bool) -> str:
        self._snmp()["enable_traps"] = not is_no
        return ""

    def _handle_snmp_host(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        words = self._raw_words(args)
        text = " ".join(words)
        m = re.fullmatch(
            r"snmp-server host (\S+) (v1|v2c|v3)(?: (noauthnopriv|authnopriv|authpriv))? (\S+)",
            text,
            re.IGNORECASE,
        )
        if not m:
            return "% Invalid input detected at '^' marker."
        entry = {
            "ip": m.group(1),
            "version": m.group(2).lower(),
            "level": (m.group(3) or "").lower() or None,
            "user": m.group(4),
        }
        if is_no:
            snmp["hosts"] = [
                h for h in snmp["hosts"]
                if not (h["ip"] == entry["ip"] and h["version"] == entry["version"]
                        and h["user"] == entry["user"])
            ]
        else:
            if entry not in snmp["hosts"]:
                snmp["hosts"].append(entry)
        return ""

    def _handle_snmp_trap_source(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        if is_no:
            snmp["trap_source"] = None
            return ""
        addr = str(args.get("<ipv4-address>") or "").strip()
        try:
            ipaddress.IPv4Address(addr)
        except ValueError:
            return "% Invalid IPv4 address."
        snmp["trap_source"] = addr
        return ""

    def _handle_snmp_securityip(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        addr = str(
            args.get("<ipv4-address>") or args.get("<ipv6-address>") or ""
        ).strip()
        if not addr:
            return "% Incomplete command."
        if is_no:
            snmp["security_ips"] = [a for a in snmp["security_ips"] if a != addr]
        elif addr not in snmp["security_ips"]:
            snmp["security_ips"].append(addr)
        return ""

    def _handle_snmp_securityip_mode(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        if is_no:
            snmp["securityip_check"] = None
            return ""
        raw = " ".join(self._raw_words(args)).lower()
        snmp["securityip_check"] = "enable" if raw.endswith("enable") else "disable"
        return ""

    def _render_show_snmp_status(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        lines = [
            "SNMP Configuration Information:",
            f"  SNMP agent status           : {'enabled' if snmp['enabled'] else 'disabled'}",
            f"  Local engine ID             : {snmp.get('engineid') or '-'}",
            f"  Trap sending status         : {'enabled' if snmp.get('enable_traps') else 'disabled'}",
            f"  Trap source address         : {snmp.get('trap_source') or '-'}",
        ]
        if snmp.get("security_ips"):
            lines.append(f"  Security IP addresses       : {', '.join(snmp['security_ips'])}")
        if snmp.get("securityip_check"):
            lines.append(f"  Security IP check           : {snmp['securityip_check']}")
        lines.append("  Views:")
        if not snmp.get("views"):
            lines.append("    (none)")
        for name, entries in sorted(snmp["views"].items()):
            for entry in entries:
                lines.append(f"    {name}  oid {entry['oid']}  {entry['action']}")
        lines.append("  Groups:")
        if not snmp.get("groups"):
            lines.append("    (none)")
        for name, info in sorted(snmp["groups"].items()):
            extra = "".join(
                f" {key} {info[key]}" for key in ("read", "write", "notify") if info.get(key)
            )
            lines.append(f"    {name}  {info.get('level')}{extra}")
        lines.append("  Users:")
        if not snmp.get("users"):
            lines.append("    (none)")
        for name, info in sorted(snmp["users"].items()):
            parts: List[str] = []
            if info.get("level"):
                parts.append(info["level"])
            if info.get("priv"):
                parts.append(info["priv"])
            if info.get("auth"):
                parts.extend(["auth", info["auth"]])
            auth = f"  {' '.join(parts)}" if parts else ""
            lines.append(f"    {name}  group {info.get('group')}{auth}")
        lines.append("  Trap hosts:")
        if not snmp.get("hosts"):
            lines.append("    (none)")
        for host in snmp.get("hosts", []):
            level = f" {host['level']}" if host.get("level") else ""
            lines.append(f"    {host['ip']}  {host['version']}{level}  user {host['user']}")
        return "\n".join(lines)

    def _render_show_snmp(self, args: Dict[str, Any], is_no: bool) -> str:
        snmp = self._snmp()
        status = "enabled" if snmp.get("enabled") else "disabled"
        return "\n".join([
            f"SNMP agent is {status}",
            "SNMP packets input        : 0",
            "  Bad SNMP version errors : 0",
            "  Unknown community name  : 0",
            "  Unknown user name       : 0",
            "SNMP packets output       : 0",
        ])

    # ---------------- 端口镜像（手册 8.8.2） ----------------

    def _monitor_session(self, session: str) -> Dict[str, Any]:
        sessions = self.engine.state.setdefault("monitor", {}).setdefault("sessions", {})
        return sessions.setdefault(session, {
            "destinations": [],
            "sources": [],
            "acl_sources": [],
        })

    def _handle_monitor_destination(self, args: Dict[str, Any], is_no: bool) -> str:
        words = self._raw_words(args)
        if len(words) < 3:
            return "% Incomplete command."
        session = words[2]
        sess = self._monitor_session(session)
        if is_no:
            sess["destinations"] = []
            return ""
        raw_list = words[6] if len(words) > 6 else ""
        names = self.engine._expand_ethernet_list(raw_list)
        for name in names:
            if name not in sess["destinations"]:
                sess["destinations"].append(name)
        return ""

    def _handle_monitor_source(self, args: Dict[str, Any], is_no: bool) -> str:
        words = self._raw_words(args)
        if len(words) < 7:
            return "% Incomplete command."
        session = words[2]
        sess = self._monitor_session(session)
        names = self.engine._expand_ethernet_list(words[6])
        direction = words[7].lower() if len(words) > 7 else "both"
        if is_no:
            explicit_direction = len(words) > 7
            sess["sources"] = [
                src for src in sess["sources"]
                if not (
                    src["interface"] in names
                    and (not explicit_direction or src["direction"] == direction)
                )
            ]
            return ""
        for name in names:
            entry = {"interface": name, "direction": direction}
            if entry not in sess["sources"]:
                sess["sources"].append(entry)
        return ""

    def _handle_monitor_source_acl(self, args: Dict[str, Any], is_no: bool) -> str:
        words = self._raw_words(args)
        if len(words) < 9:
            return "% Incomplete command."
        session = words[2]
        sess = self._monitor_session(session)
        names = self.engine._expand_ethernet_list(words[6])
        acl_num = words[8]
        direction = words[9].lower() if len(words) > 9 else "both"
        if is_no:
            sess["acl_sources"] = [
                src for src in sess["acl_sources"]
                if not (src["interface"] in names and src["acl"] == acl_num)
            ]
            return ""
        for name in names:
            entry = {"interface": name, "acl": acl_num, "direction": direction}
            if entry not in sess["acl_sources"]:
                sess["acl_sources"].append(entry)
        return ""

    # ---------------- 端口速率违背 / UP-DOWN Trap ----------------

    def _handle_if_rate_violation(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["rate_violation"] = {"rate": None, "recovery": None}
            return ""
        words = self._raw_words(args)
        if len(words) < 2:
            return "% Incomplete command."
        rate_s = words[1]
        if not rate_s.isdigit() or not (200 <= int(rate_s) <= 2000000):
            return "% Invalid rate value, range is 200-2000000."
        recovery = 300
        if len(words) >= 4 and words[2].lower() == "recovery":
            if not words[3].isdigit() or not (0 <= int(words[3]) <= 86400):
                return "% Invalid recovery time, range is 0-86400."
            recovery = int(words[3])
        if_obj["rate_violation"] = {"rate": int(rate_s), "recovery": recovery}
        return ""

    def _handle_if_updown_notification(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if_obj["updown_notification"] = not is_no
        return ""

    # ---------------- ARP GUARD（手册 3.10.2） ----------------

    def _handle_if_arp_guard(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        addr = str(args.get("<ipv4-address>") or "").strip()
        try:
            ipaddress.IPv4Address(addr)
        except ValueError:
            return "% Invalid IPv4 address."
        guard = if_obj.setdefault("arp_guard", [])
        if is_no:
            if_obj["arp_guard"] = [a for a in guard if a != addr]
        elif addr not in guard:
            guard.append(addr)
        return ""

    # ---------------- DHCP Snooping（手册 3.16.2） ----------------

    def _dhcp_snooping(self) -> Dict[str, Any]:
        return self.engine.state.setdefault("dhcp_snooping", {
            "enabled": False,
            "binding_enabled": False,
            "binding_arp": False,
            "conflict_logging": False,
        })

    def _handle_dhcp_snooping_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        self._dhcp_snooping()["enabled"] = not is_no
        return ""

    def _handle_dhcp_snooping_binding_enable(self, args: Dict[str, Any], is_no: bool) -> str:
        self._dhcp_snooping()["binding_enabled"] = not is_no
        return ""

    def _handle_dhcp_snooping_binding_arp(self, args: Dict[str, Any], is_no: bool) -> str:
        snooping = self._dhcp_snooping()
        if not is_no and not snooping.get("enabled"):
            return "% DHCP snooping is not enabled globally."
        snooping["binding_arp"] = not is_no
        return ""

    def _handle_if_dhcp_snooping_trust(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if not is_no and not self._dhcp_snooping().get("enabled"):
            return "% DHCP snooping is not enabled globally."
        if_obj["dhcp_snooping_trust"] = not is_no
        return ""

    def _handle_if_dhcp_snooping_binding_dot1x(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if_obj["dhcp_snooping_binding_dot1x"] = not is_no
        return ""

    def _handle_if_dhcp_snooping_action(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["dhcp_snooping_action"] = None
            return ""
        if not self._dhcp_snooping().get("enabled"):
            return "% DHCP snooping is not enabled globally."
        words = self._raw_words(args)
        action = words[4].lower() if len(words) > 4 else ""
        if action not in ("shutdown", "blackhole"):
            return "% Invalid action."
        recovery = None
        if len(words) >= 7 and words[5].lower() == "recovery":
            if not words[6].isdigit() or not (0 <= int(words[6]) <= 86400):
                return "% Invalid recovery time, range is 0-86400."
            recovery = int(words[6])
        if_obj["dhcp_snooping_action"] = {"action": action, "recovery": recovery}
        return ""

    # ---------------- IPv6 RA / ND（手册 3.2.2） ----------------

    def _handle_if_ipv6_nd(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if not if_obj.get("ipv6_enable"):
            if_obj["ipv6_enable"] = True
        nd = if_obj.setdefault("ipv6_nd", {
            "ra_lifetime": None,
            "suppress_ra": False,
            "managed_config": False,
            "other_config": False,
            "min_ra_interval": None,
            "max_ra_interval": None,
            "ra_mtu": None,
            "ra_hoplimit": None,
            "reachable_time": None,
            "retrans_timer": None,
            "ns_interval": None,
            "dad_attempts": None,
            "prefixes": [],
        })
        words = self._raw_words(args)
        if len(words) < 3:
            return "% Incomplete command."
        sub = words[2].lower()
        flag_map = {
            "suppress-ra": "suppress_ra",
            "managed-config-flag": "managed_config",
            "other-config-flag": "other_config",
        }
        if sub in flag_map:
            nd[flag_map[sub]] = not is_no
            return ""
        if sub == "prefix":
            if len(words) < 4:
                return "% Incomplete command."
            prefix = words[3]
            if is_no:
                nd["prefixes"] = [p for p in nd["prefixes"] if p.get("prefix") != prefix]
                return ""
            options = [w.lower() for w in words[4:]]
            entry = {
                "prefix": prefix,
                "off_link": "off-link" in options,
                "no_autoconfig": "no-autoconfig" in options,
            }
            nd["prefixes"] = [p for p in nd["prefixes"] if p.get("prefix") != prefix]
            nd["prefixes"].append(entry)
            return ""
        value_map = {
            "ra-lifetime": "ra_lifetime",
            "min-ra-interval": "min_ra_interval",
            "max-ra-interval": "max_ra_interval",
            "ra-mtu": "ra_mtu",
            "ra-hoplimit": "ra_hoplimit",
            "reachable-time": "reachable_time",
            "retrans-timer": "retrans_timer",
            "ns-interval": "ns_interval",
            "dad": "dad_attempts",
        }
        key = value_map.get(sub)
        if key is None:
            return "% Invalid input detected at '^' marker."
        if is_no:
            nd[key] = None
            return ""
        raw_value = words[3] if len(words) > 3 else ""
        if sub == "dad":
            # ipv6 nd dad attempts <value>
            raw_value = words[4] if len(words) > 4 else ""
        if not raw_value.isdigit():
            return "% Invalid value."
        nd[key] = int(raw_value)
        return ""

    # ---------------- DHCPv6 服务器（手册 14.1.2） ----------------

    def _handle_ipv6_dhcp_service(self, args: Dict[str, Any], is_no: bool) -> str:
        self.engine.state.setdefault("ipv6_dhcp", {"service": False, "pools": {}})["service"] = not is_no
        return ""

    def _get_current_dhcpv6_pool(self) -> Optional[Tuple[str, Dict[str, Any]]]:
        if self.engine.current_mode != "dhcpv6-pool":
            return None
        pool_name = self.engine.current_frame.context_name
        pools = self.engine.state.setdefault("ipv6_dhcp", {}).setdefault("pools", {})
        pool = pools.setdefault(pool_name, {
            "network_address": None,
            "dns_servers": [],
            "domain_name": None,
            "excluded_addresses": [],
            "lifetime": None,
        })
        return pool_name, pool

    def _handle_dhcpv6_pool_command(self, args: Dict[str, Any], is_no: bool) -> str:
        res = self._get_current_dhcpv6_pool()
        if res is None:
            return "% Command only valid in DHCPv6 pool configuration mode."
        _, pool = res
        words = self._raw_words(args)
        if not words:
            return "% Incomplete command."
        sub = words[0].lower()
        if sub == "network-address":
            if is_no:
                pool["network_address"] = None
                return ""
            if len(words) < 3:
                return "% Incomplete command."
            start, second = words[1], words[2]
            eui64 = "eui-64" in [w.lower() for w in words[3:]]
            if ":" not in start:
                return "% Invalid IPv6 address."
            if ":" in second:
                network = f"{start} {second}"
            elif second.isdigit():
                network = f"{start}/{second}"
            else:
                return "% Invalid network address."
            pool["network_address"] = network + (" eui-64" if eui64 else "")
            return ""
        if sub == "dns-server":
            if len(words) < 2 or ":" not in words[1]:
                return "% Invalid IPv6 address."
            addr = words[1]
            if is_no:
                pool["dns_servers"] = [a for a in pool["dns_servers"] if a != addr]
            elif addr not in pool["dns_servers"]:
                pool["dns_servers"].append(addr)
            return ""
        if sub == "domain-name":
            if is_no:
                pool["domain_name"] = None
            elif len(words) >= 2:
                pool["domain_name"] = words[1]
            return ""
        if sub == "excluded-address":
            if len(words) < 2 or ":" not in words[1]:
                return "% Invalid IPv6 address."
            addr = words[1]
            if is_no:
                pool["excluded_addresses"] = [a for a in pool["excluded_addresses"] if a != addr]
            elif addr not in pool["excluded_addresses"]:
                pool["excluded_addresses"].append(addr)
            return ""
        if sub == "lifetime":
            if is_no:
                pool["lifetime"] = None
                return ""
            if len(words) < 3:
                return "% Incomplete command."
            pool["lifetime"] = f"{words[1]} {words[2]}"
            return ""
        return "% Invalid input detected at '^' marker."

    def _handle_if_ipv6_dhcp_server(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        if is_no:
            if_obj["ipv6_dhcp_server"] = None
            return ""
        words = self._raw_words(args)
        if len(words) < 4:
            return "% Incomplete command."
        pool_name = words[3]
        pools = self.engine.state.setdefault("ipv6_dhcp", {}).setdefault("pools", {})
        if pool_name not in pools:
            return f"% DHCPv6 pool {pool_name} does not exist."
        server: Dict[str, Any] = {"pool": pool_name, "preference": None,
                                  "rapid_commit": False, "allow_hint": False}
        low = [w.lower() for w in words[4:]]
        if "preference" in low:
            idx = low.index("preference")
            if idx + 1 < len(low) and low[idx + 1].isdigit():
                server["preference"] = int(low[idx + 1])
        server["rapid_commit"] = "rapid-commit" in low
        server["allow_hint"] = "allow-hint" in low
        if_obj["ipv6_dhcp_server"] = server
        return ""

    # ---------------- DHCP 服务器/中继（手册 3.14.3） ----------------

    def _get_dhcp_state(self) -> Dict[str, Any]:
        return self.engine.state.setdefault("dhcp", {
            "service": False,
            "forward_bootps": False,
        })

    def _handle_service_dhcp(self, args: Dict[str, Any], is_no: bool) -> str:
        self._get_dhcp_state()["service"] = not is_no
        return ""

    def _handle_forward_protocol_bootps(self, args: Dict[str, Any], is_no: bool) -> str:
        dhcp = self._get_dhcp_state()
        if not is_no and not dhcp.get("service"):
            return "% DHCP service is not enabled. Run 'service dhcp' first."
        dhcp["forward_bootps"] = not is_no
        return ""

    def _handle_if_helper_address(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        addr = str(args.get("<ipaddress>") or "").strip()
        try:
            ipaddress.IPv4Address(addr)
        except ValueError:
            return "% Invalid IPv4 address."
        helpers = if_obj.setdefault("helper_addresses", [])
        if is_no:
            if_obj["helper_addresses"] = [a for a in helpers if a != addr]
        elif addr not in helpers:
            helpers.append(addr)
        return ""

    # ---------------- OSPFv3（手册 14.5.2） ----------------

    def _current_ospfv3_process(self) -> Optional[Dict[str, Any]]:
        if self.engine.current_mode != "router-ospfv3":
            return None
        tag = str(self.engine.current_frame.meta.get("tag") or "").strip()
        procs = self.engine.state.setdefault("ospfv3", {}).setdefault("processes", {})
        if tag:
            return procs.setdefault(tag, {"router_id": None, "passive_interfaces": [], "interfaces": {}})
        return None

    def _handle_ospfv3_router_id(self, args: Dict[str, Any], is_no: bool) -> str:
        proc = self._current_ospfv3_process()
        if proc is None:
            return "% Command only valid in OSPFv3 configuration mode."
        if is_no:
            proc["router_id"] = None
            return ""
        router_id = str(args.get("<router_id>") or "").strip()
        try:
            ipaddress.IPv4Address(router_id)
        except ValueError:
            return "% Invalid Router ID."
        proc["router_id"] = router_id
        return ""

    def _handle_ospfv3_passive_interface(self, args: Dict[str, Any], is_no: bool) -> str:
        proc = self._current_ospfv3_process()
        if proc is None:
            return "% Command only valid in OSPFv3 configuration mode."
        raw = str(args.get("<ifname>") or "").strip()
        name = self._normalize_generic_interface_name(raw) or raw
        passive = proc.setdefault("passive_interfaces", [])
        if is_no:
            proc["passive_interfaces"] = [n for n in passive if n != name]
        elif name not in passive:
            passive.append(name)
        return ""

    def _handle_if_ospfv3(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        ospfv3 = if_obj.setdefault("ospfv3", {
            "area": None,
            "instance_id": None,
            "cost": None,
            "hello_interval": None,
            "dead_interval": None,
            "priority": None,
        })
        words = self._raw_words(args)
        if words[:3] == ["ipv6", "router", "ospf"]:
            if is_no:
                ospfv3["area"] = None
                ospfv3["instance_id"] = None
                return ""
            if "area" not in words:
                return "% Incomplete command."
            idx = words.index("area")
            if idx + 1 >= len(words):
                return "% Incomplete command."
            area = words[idx + 1]
            instance = None
            if "instance-id" in words:
                iidx = words.index("instance-id")
                if iidx + 1 < len(words) and words[iidx + 1].isdigit():
                    instance = int(words[iidx + 1])
            ospfv3["area"] = area
            ospfv3["instance_id"] = instance
            return ""
        if len(words) < 3:
            return "% Incomplete command."
        sub_map = {
            "cost": ("cost", int),
            "hello-interval": ("hello_interval", int),
            "dead-interval": ("dead_interval", int),
            "priority": ("priority", int),
        }
        key = sub_map.get(words[2].lower())
        if key is None:
            return "% Invalid input detected at '^' marker."
        field, caster = key
        if is_no:
            ospfv3[field] = None
            return ""
        raw_value = words[3] if len(words) > 3 else ""
        if not raw_value.isdigit():
            return "% Invalid value."
        ospfv3[field] = caster(raw_value)
        return ""

    # ---------------- OSPF MD5 验证（手册 4.4.2） ----------------

    def _handle_if_ospf_auth(self, args: Dict[str, Any], is_no: bool) -> str:
        if_obj = self._get_current_interface()
        if if_obj is None:
            return "% Command only valid in interface configuration mode."
        auth = if_obj.setdefault("ospf_auth", {"mode": None, "key": None, "key_type": None})
        words = self._raw_words(args)
        sub = words[2].lower() if len(words) > 2 else ""
        if sub == "authentication-key":
            if is_no:
                auth["key"] = None
                auth["key_type"] = None
                return ""
            if len(words) < 4:
                return "% Incomplete command."
            key_type = None
            value = words[3]
            if value in ("0", "7") and len(words) >= 5:
                key_type = value
                value = words[4]
            auth["key"] = value
            auth["key_type"] = key_type
            return ""
        if is_no:
            auth["mode"] = None
            return ""
        if len(words) < 4:
            return "% Incomplete command."
        mode = words[3].lower()
        if mode not in ("message-digest", "null"):
            return "% Invalid input detected at '^' marker."
        auth["mode"] = mode
        return ""

    # ========================================================================
    # 8. 完整 `show running-config` 与对齐表格渲染器
    # ========================================================================

    def _interface_config_lines(self, if_name: str, iinfo: Dict[str, Any]) -> List[str]:
        """渲染单个接口的配置块（不含结尾 '!'），供 running-config 与 show running-config current-mode 复用"""
        lines: List[str] = [f"interface {if_name}"]
        if iinfo.get("description"):
            lines.append(f" description {iinfo['description']}")
        if iinfo.get("bandwidth"):
            lines.append(f" bandwidth {iinfo['bandwidth']}")
        if iinfo.get("mtu") and int(iinfo.get("mtu") or 1500) != 1500:
            lines.append(f" mtu {iinfo['mtu']}")
        rate_violation = iinfo.get("rate_violation") or {}
        if rate_violation.get("rate") is not None:
            line = f" rate-violation {rate_violation['rate']}"
            if rate_violation.get("recovery") is not None:
                line += f" recovery {rate_violation['recovery']}"
            lines.append(line)
        is_l3_logical = if_name.startswith(("Vlan", "Loopback", "Tunnel"))
        sw_mode = iinfo.get("switchport_mode", "access")
        if not is_l3_logical:
            if sw_mode != "access":
                lines.append(f" switchport mode {sw_mode}")
            if sw_mode == "access" and iinfo.get("access_vlan", 1) != 1:
                lines.append(f" switchport access vlan {iinfo['access_vlan']}")
            if sw_mode == "trunk":
                if iinfo.get("trunk_allowed_vlans") not in (None, "all", "1-4094"):
                    lines.append(f" switchport trunk allowed vlan {iinfo['trunk_allowed_vlans']}")
                if iinfo.get("trunk_native_vlan", 1) != 1:
                    lines.append(f" switchport trunk native vlan {iinfo['trunk_native_vlan']}")
            if iinfo.get("updown_notification"):
                lines.append(" switchport updown notification enable")

        pg = iinfo.get("port_group")
        if not is_l3_logical and pg:
            lines.append(f" port-group {pg['group_id']} mode {pg['mode']}")

        ld = iinfo.get("loopback_detection") or {}
        if ld.get("vlans"):
            lines.append(f" loopback-detection specified-vlan {self._format_vlan_set(set(ld['vlans']))}")
        if ld.get("control"):
            lines.append(f" loopback-detection control {ld['control']}")

        if iinfo.get("vrf"):
            lines.append(f" ip vrf forwarding {iinfo['vrf']}")

        if iinfo.get("ip_address"):
            ip_part, mask_part = iinfo["ip_address"].split("/")
            lines.append(f" ip address {ip_part} {mask_part}")
        for helper in iinfo.get("helper_addresses") or []:
            lines.append(f" ip helper-address {helper}")

        # OSPF MD5 验证（手册 4.4.2）
        ospf_auth = iinfo.get("ospf_auth") or {}
        if ospf_auth.get("mode"):
            lines.append(f" ip ospf authentication {ospf_auth['mode']}")
        if ospf_auth.get("key") is not None:
            key_type = ospf_auth.get("key_type")
            prefix = f" {key_type}" if key_type else ""
            lines.append(f" ip ospf authentication-key{prefix} {ospf_auth['key']}")

        # IPv6 双栈配置（接口使能 / 地址 / autostate）
        # 仅显式执行过 ipv6 enable 时才回显，地址配置触发的隐式使能不写入配置
        if iinfo.get("ipv6_enable_explicit"):
            lines.append(" ipv6 enable")
        for v6_addr in iinfo.get("ipv6_addresses", []):
            lines.append(f" ipv6 address {v6_addr}")
        if iinfo.get("autostate") is False:
            lines.append(" no autostate")

        # IPv6 RA / 邻居发现（手册 3.2.2）
        nd = iinfo.get("ipv6_nd") or {}
        if nd.get("ra_lifetime") is not None:
            lines.append(f" ipv6 nd ra-lifetime {nd['ra_lifetime']}")
        if nd.get("suppress_ra"):
            lines.append(" ipv6 nd suppress-ra")
        if nd.get("managed_config"):
            lines.append(" ipv6 nd managed-config-flag")
        if nd.get("other_config"):
            lines.append(" ipv6 nd other-config-flag")
        if nd.get("min_ra_interval") is not None:
            lines.append(f" ipv6 nd min-ra-interval {nd['min_ra_interval']}")
        if nd.get("max_ra_interval") is not None:
            lines.append(f" ipv6 nd max-ra-interval {nd['max_ra_interval']}")
        if nd.get("ra_mtu") is not None:
            lines.append(f" ipv6 nd ra-mtu {nd['ra_mtu']}")
        if nd.get("ra_hoplimit") is not None:
            lines.append(f" ipv6 nd ra-hoplimit {nd['ra_hoplimit']}")
        if nd.get("reachable_time") is not None:
            lines.append(f" ipv6 nd reachable-time {nd['reachable_time']}")
        if nd.get("retrans_timer") is not None:
            lines.append(f" ipv6 nd retrans-timer {nd['retrans_timer']}")
        if nd.get("ns_interval") is not None:
            lines.append(f" ipv6 nd ns-interval {nd['ns_interval']}")
        if nd.get("dad_attempts") is not None:
            lines.append(f" ipv6 nd dad attempts {nd['dad_attempts']}")
        for prefix_entry in nd.get("prefixes") or []:
            line = f" ipv6 nd prefix {prefix_entry['prefix']}"
            if prefix_entry.get("off_link"):
                line += " off-link"
            if prefix_entry.get("no_autoconfig"):
                line += " no-autoconfig"
            lines.append(line)

        # DHCPv6 服务器绑定（手册 14.1.2）
        dhcpv6_server = iinfo.get("ipv6_dhcp_server")
        if dhcpv6_server:
            line = f" ipv6 dhcp server {dhcpv6_server['pool']}"
            if dhcpv6_server.get("preference") is not None:
                line += f" preference {dhcpv6_server['preference']}"
            if dhcpv6_server.get("rapid_commit"):
                line += " rapid-commit"
            if dhcpv6_server.get("allow_hint"):
                line += " allow-hint"
            lines.append(line)

        # OSPFv3 接口配置（手册 14.5.2）
        ospfv3_if = iinfo.get("ospfv3") or {}
        if ospfv3_if.get("area") is not None:
            line = f" ipv6 router ospf area {ospfv3_if['area']}"
            if ospfv3_if.get("instance_id") is not None:
                line += f" instance-id {ospfv3_if['instance_id']}"
            lines.append(line)
        if ospfv3_if.get("cost") is not None:
            lines.append(f" ipv6 ospf cost {ospfv3_if['cost']}")
        if ospfv3_if.get("hello_interval") is not None:
            lines.append(f" ipv6 ospf hello-interval {ospfv3_if['hello_interval']}")
        if ospfv3_if.get("dead_interval") is not None:
            lines.append(f" ipv6 ospf dead-interval {ospfv3_if['dead_interval']}")
        if ospfv3_if.get("priority") is not None:
            lines.append(f" ipv6 ospf priority {ospfv3_if['priority']}")

        ag = iinfo.get("ip_access_group", {})
        if ag.get("in"):
            lines.append(f" ip access-group {ag['in']} in")
        if ag.get("out"):
            lines.append(f" ip access-group {ag['out']} out")

        # ARP GUARD / DHCP Snooping（手册 3.10.2 / 3.16.2）
        if not is_l3_logical:
            if iinfo.get("dhcp_snooping_trust"):
                lines.append(" ip dhcp snooping trust")
            snooping_action = iinfo.get("dhcp_snooping_action")
            if snooping_action:
                line = f" ip dhcp snooping action {snooping_action['action']}"
                if snooping_action.get("recovery") is not None:
                    line += f" recovery {snooping_action['recovery']}"
                lines.append(line)
            for guarded_ip in iinfo.get("arp_guard") or []:
                lines.append(f" arp-guard ip {guarded_ip}")

        # 基于流的重定向（手册 6.13）：端口级流重定向 / VLAN 重定向
        lines.extend(self._redirect_interface_lines(if_name, iinfo))

        psec = iinfo.get("port_security", {})
        if psec.get("enabled"):
            lines.append(" switchport port-security")
            if psec.get("maximum", 1) != 1:
                lines.append(f" switchport port-security maximum {psec['maximum']}")
            if psec.get("violation", "shutdown") != "shutdown":
                lines.append(f" switchport port-security violation {psec['violation']}")
            for m in psec.get("mac_addresses", []):
                lines.append(f" switchport port-security mac-address {m['mac']} vlan {m['vlan']}")
            aging = psec.get("aging") or {}
            ags = aging.get("static")
            agt = aging.get("time")
            agy = aging.get("type")
            if ags:
                lines.append(" switchport port-security aging static")
            if agt is not None:
                lines.append(" switchport port-security aging time " + str(agt))
            if agy:
                lines.append(" switchport port-security aging type " + str(agy))

        if not is_l3_logical:
            if iinfo.get("stp_enabled", True) is False:
                lines.append(" no spanning-tree")
            for inst_id, cost in sorted((iinfo.get("stp_mst_cost") or {}).items()):
                lines.append(f" spanning-tree mst {inst_id} cost {cost}")
            for inst_id, pri in sorted((iinfo.get("stp_mst_port_priority") or {}).items()):
                lines.append(f" spanning-tree mst {inst_id} port-priority {pri}")
        am = iinfo.get("am") or {}
        if not is_l3_logical and am.get("enabled"):
            lines.append(" am port")
            for p in am.get("ip_pools", []):
                lines.append(f" am ip-pool {p['ip']} {p['num']}")
            for p in am.get("mac_ip_pools", []):
                lines.append(f" am mac-ip-pool {p['mac']} {p['ip']}")
        # QoS：信任模式 / 缺省优先级 / pass-through / 队列算法 / 入方向策略表
        lines.extend(self._qos_interface_config_lines(if_name, iinfo))
        if iinfo.get("shutdown"):
            lines.append(" shutdown")
        return lines

    def _vlan_config_lines(self, vid: Any, vinfo: Dict[str, Any]) -> List[str]:
        lines: List[str] = [f"vlan {vid}"]
        if vinfo.get("name") and vinfo["name"] != f"VLAN{int(vid):04d}":
            lines.append(f" name {vinfo['name']}")
        if vinfo.get("description"):
            lines.append(f" description {vinfo['description']}")
        return lines

    def _dhcp_pool_config_lines(self, pool_name: str, pinfo: Dict[str, Any]) -> List[str]:
        lines: List[str] = [f"ip dhcp pool {pool_name}"]
        if pinfo.get("network"):
            lines.append(f" network-address {pinfo['network']}")
        if pinfo.get("default_router"):
            lines.append(f" default-router {pinfo['default_router']}")
        for sh in pinfo.get("static_hosts", []):
            if sh.get("mac"):
                lines.append(f" hardware-address {sh['mac']}")
            lines.append(f" host {sh['ip']} {sh['mask']}")
        for code, opt in sorted(pinfo.get("options", {}).items()):
            lines.append(f" option {code} {opt['format']} {opt['value']}")
        return lines

    def _ospf_config_lines(self, pid: Any, pdata: Dict[str, Any]) -> List[str]:
        lines: List[str] = [f"router ospf {pid}"]
        if pdata.get("router_id"):
            lines.append(f" router-id {pdata['router_id']}")
        for net in pdata.get("networks", []):
            lines.append(f" network {net['network']} {net['wildcard_or_mask']} area {net['area']}")
        return lines

    def _rip_af_config_lines(self, vrf_name: str, af_state: Dict[str, Any]) -> List[str]:
        lines: List[str] = [f" address-family ipv4 vrf {vrf_name}"]
        for network in af_state.get("networks", []):
            lines.append(f"  network {network}")
        redistribute = af_state.get("redistribute", {})
        for protocol in ("connected", "static", "ospf", "bgp"):
            if redistribute.get(protocol):
                lines.append(f"  redistribute {protocol}")
        lines.append(" exit-address-family")
        return lines

    def _rip_config_lines(self) -> List[str]:
        rip = self.engine.state.get("rip", {})
        if not rip.get("enabled"):
            return []
        lines: List[str] = ["router rip"]
        if rip.get("version") is not None:
            lines.append(f" version {rip['version']}")
        for network in rip.get("networks", []):
            lines.append(f" network {network}")
        ospf_redistribute = (rip.get("redistribute") or {}).get("ospf")
        if ospf_redistribute:
            parts = [" redistribute ospf"]
            if ospf_redistribute.get("process_id"):
                parts.append(str(ospf_redistribute["process_id"]))
            if ospf_redistribute.get("metric"):
                parts.extend(["metric", str(ospf_redistribute["metric"])])
            if ospf_redistribute.get("route_map"):
                parts.extend(["route-map", str(ospf_redistribute["route_map"])])
            lines.append(" ".join(parts))
        for vrf_name, af_state in sorted((rip.get("vrfs") or {}).items()):
            lines.extend(self._rip_af_config_lines(vrf_name, af_state))
        return lines

    def _render_running_config(self, args: Dict[str, Any], is_no: bool) -> str:
        """遍历完整状态树输出神州数码 CS6200 标准配置脚本"""
        st = self.engine.state
        lines: List[str] = [
            "!",
            f"hostname {st['system'].get('hostname', 'Switch')}",
            "!",
        ]

        if st.get("firewall_enabled"):
            lines.append("firewall enable")
        if st.get("anti_arpscan_enabled"):
            lines.append("anti-arpscan enable")
        iso_apply = st.get("isolate_port_apply", "l2")
        if iso_apply and iso_apply != "l2":
            lines.append(f"isolate-port apply {iso_apply}")
        for gname, members in sorted((st.get("isolate_port_groups") or {}).items()):
            lines.append(f"isolate-port group {gname}")
            eths = [m.replace("Ethernet", "") for m in members if m.startswith("Ethernet")]
            if eths:
                eth_str = ";".join(eths)
                lines.append(f"isolate-port group {gname} switchport interface ethernet {eth_str}")
            for m in members:
                if m.startswith("Port-Channel"):
                    po_id = m.replace("Port-Channel", "")
                    lines.append(f"isolate-port group {gname} switchport interface port-channel {po_id}")
        if st.get("am_enabled"):
            lines.append("am enable")

        # 全局 IPv6 使能（CS6200 无 ip routing / ipv6 unicast-routing 命令）
        sys_state = st.get("system", {})
        if sys_state.get("ipv6_enabled"):
            lines.append("ipv6 enable")
        if sys_state.get("mtu"):
            lines.append(f"mtu {sys_state['mtu']}")

        # 远程登录用户/服务/认证方式
        if sys_state.get("telnet_server"):
            lines.append("telnet-server enable")
        if sys_state.get("ssh_server"):
            lines.append("ssh-server enable")
        if sys_state.get("ssh_server_timeout") is not None:
            lines.append(f"ssh-server timeout {sys_state['ssh_server_timeout']}")
        if sys_state.get("ssh_server_auth_retries") is not None:
            lines.append(
                "ssh-server authentication-retries "
                f"{sys_state['ssh_server_auth_retries']}"
            )
        if sys_state.get("enable_password") is not None:
            enable_type = sys_state.get("enable_password_type") or "0"
            lines.append(
                f"enable password {enable_type} {sys_state['enable_password']}"
            )
        for name, uinfo in sorted((sys_state.get("users") or {}).items()):
            line = f"username {name} privilege {uinfo.get('privilege', 15)}"
            if uinfo.get("password") not in (None, ""):
                ptype = uinfo.get("password_type", "0")
                line += f" password {ptype} {uinfo['password']}"
            lines.append(line)
        auth_lines = sys_state.get("auth_lines", {}) or {}
        for line_type in ("console", "vty", "web"):
            methods = auth_lines.get(line_type)
            if isinstance(methods, str):
                methods = [methods] if methods else []
            if methods:
                lines.append(
                    f"authentication line {line_type} login {' '.join(methods)}"
                )
        if sys_state.get("authentication_enable"):
            enable_methods = sys_state["authentication_enable"]
            if isinstance(enable_methods, str):
                enable_methods = [enable_methods]
            lines.append(f"authentication enable {' '.join(enable_methods)}")
        if sys_state.get("web_auth_privilege") is not None:
            lines.append(f"web-auth privilege {sys_state['web_auth_privilege']}")
        for ip_addr in sys_state.get("authentication_security_ips", []):
            lines.append(f"authentication securityip {ip_addr}")
        for line_type, method in sorted((sys_state.get("authorization_lines") or {}).items()):
            lines.append(f"authorization line {line_type} exec {method}")
        for key, info in sorted((sys_state.get("accounting_lines") or {}).items()):
            line_type, level = key.split("-", 1)
            lines.append(
                f"accounting line {line_type} command {level} {info['mode']} {info['method']}"
            )

        # SNMP 配置段（手册 1.2.4）
        snmp = st.get("snmp") or {}
        if snmp.get("enabled"):
            lines.append("snmp-server enable")
        if snmp.get("engineid"):
            lines.append(f"snmp-server engineid {snmp['engineid']}")
        for view_name, entries in sorted((snmp.get("views") or {}).items()):
            for entry in entries:
                lines.append(
                    f"snmp-server view {view_name} {entry['oid']} {entry['action']}"
                )
        for group_name, info in sorted((snmp.get("groups") or {}).items()):
            line = f"snmp-server group {group_name} {info.get('level', 'authpriv')}"
            if info.get("read"):
                line += f" read {info['read']}"
            if info.get("write"):
                line += f" write {info['write']}"
            if info.get("notify"):
                line += f" notify {info['notify']}"
            lines.append(line)
        for user_name, info in sorted((snmp.get("users") or {}).items()):
            line = f"snmp-server user {user_name} {info.get('group')}"
            if info.get("auth"):
                level = info.get("level") or "authPriv"
                if info.get("priv"):
                    line += (
                        f" {level} {info['priv']} {info['priv_key']} "
                        f"auth {info['auth']} {info['key']}"
                    )
                else:
                    line += f" {level} auth {info['auth']} {info['key']}"
            lines.append(line)
        for community, info in sorted((snmp.get("community") or {}).items()):
            lines.append(
                f"snmp-server community {info.get('access', 'ro')} "
                f"{info.get('type', '0')} {community}"
            )
        if snmp.get("enable_traps"):
            lines.append("snmp-server enable traps")
        for host in snmp.get("hosts") or []:
            line = f"snmp-server host {host['ip']} {host['version']}"
            if host.get("level"):
                line += f" {host['level']}"
            line += f" {host['user']}"
            lines.append(line)
        if snmp.get("trap_source"):
            lines.append(f"snmp-server trap-source {snmp['trap_source']}")
        for security_ip in snmp.get("security_ips") or []:
            lines.append(f"snmp-server securityip {security_ip}")
        if snmp.get("securityip_check"):
            lines.append(f"snmp-server securityip {snmp['securityip_check']}")

        # DHCP Snooping 全局配置段（手册 3.16.2）
        snooping = st.get("dhcp_snooping") or {}
        if snooping.get("enabled"):
            lines.append("ip dhcp snooping enable")
        if snooping.get("binding_enabled"):
            lines.append("ip dhcp snooping binding enable")
        if snooping.get("binding_arp"):
            lines.append("ip dhcp snooping binding arp")

        # 端口镜像配置段（手册 8.8.2）
        for session_id, session in sorted(
            ((st.get("monitor") or {}).get("sessions") or {}).items()
        ):
            for dest in session.get("destinations") or []:
                dest_port = str(dest).replace("Ethernet", "")
                lines.append(
                    f"monitor session {session_id} destination interface ethernet {dest_port}"
                )
            for source in session.get("sources") or []:
                src_port = str(source["interface"]).replace("Ethernet", "")
                lines.append(
                    f"monitor session {session_id} source interface ethernet "
                    f"{src_port} {source['direction']}"
                )
            for source in session.get("acl_sources") or []:
                acl_port = str(source["interface"]).replace("Ethernet", "")
                lines.append(
                    f"monitor session {session_id} source interface ethernet "
                    f"{acl_port} access-list {source['acl']} "
                    f"{source['direction']}"
                )

        # 生成树全局配置
        stp = st.get("spanning_tree", {})
        if stp.get("enabled"):
            lines.append("spanning-tree")
            if stp.get("mode"):
                lines.append(f"spanning-tree mode {stp['mode']}")
            for inst_id, pri in sorted(stp.get("mst_priorities", {}).items()):
                if pri != 32768:
                    lines.append(f"spanning-tree mst {inst_id} priority {pri}")
        region = stp.get("region") or {}
        if region.get("name") or region.get("revision") or region.get("instances"):
            lines.append("spanning-tree mst configuration")
            if region.get("name"):
                lines.append(f" name {region['name']}")
            if region.get("revision"):
                lines.append(f" revision-level {region['revision']}")
            for inst_id, vids in sorted(region.get("instances", {}).items()):
                lines.append(f" instance {inst_id} vlan {self._format_vlan_set(set(vids))}")
            lines.append(" exit")

        # 全局环路检测配置段
        ld_global = st.get("loopback_detection", {})
        if ld_global.get("interval_time") is not None and ld_global.get("no_loopback_time") is not None:
            lines.append(
                f"loopback-detection interval-time {ld_global['interval_time']} {ld_global['no_loopback_time']}"
            )
        if ld_global.get("control_recovery") is not None:
            lines.append(f"loopback-detection control-recovery timeout {ld_global['control_recovery']}")
        lines.append("!")

        # VLAN 配置段
        for vid, vinfo in sorted(st.get("vlans", {}).items()):
            if int(vid) == 1:
                continue
            lines.extend(self._vlan_config_lines(vid, vinfo))
            lines.append("!")

        # VRF 实例配置段
        for vrf_name, vrf_info in sorted((st.get("vrfs") or {}).items()):
            lines.append(f"ip vrf {vrf_name}")
            if vrf_info.get("rd"):
                lines.append(f" rd {vrf_info['rd']}")
            for rt_entry in vrf_info.get("rt", []):
                if isinstance(rt_entry, dict):
                    direction = rt_entry.get("direction", "both")
                    value = rt_entry.get("value", "")
                else:
                    parts = str(rt_entry).split(None, 1)
                    if len(parts) == 2 and parts[0] in ("import", "export", "both"):
                        direction, value = parts[0], parts[1]
                    else:
                        direction, value = "both", str(rt_entry)
                lines.append(f" route-target {direction} {value}")
            lines.append("!")

        # DHCP 地址池配置段
        dhcp_state = st.get("dhcp") or {}
        if dhcp_state.get("service"):
            lines.append("service dhcp")
        if dhcp_state.get("forward_bootps"):
            lines.append("ip forward-protocol udp bootps")
        for pool_name, pinfo in st.get("dhcp_pools", {}).items():
            lines.extend(self._dhcp_pool_config_lines(pool_name, pinfo))
            lines.append("!")

        # DHCPv6 服务器配置段（手册 14.1.2）
        ipv6_dhcp = st.get("ipv6_dhcp") or {}
        if ipv6_dhcp.get("service"):
            lines.append("service dhcpv6")
        for pool_name, pool in sorted((ipv6_dhcp.get("pools") or {}).items()):
            lines.append(f"ipv6 dhcp pool {pool_name}")
            if pool.get("network_address"):
                lines.append(f" network-address {pool['network_address']}")
            for dns in pool.get("dns_servers") or []:
                lines.append(f" dns-server {dns}")
            if pool.get("domain_name"):
                lines.append(f" domain-name {pool['domain_name']}")
            for excluded in pool.get("excluded_addresses") or []:
                lines.append(f" excluded-address {excluded}")
            if pool.get("lifetime"):
                lines.append(f" lifetime {pool['lifetime']}")
            lines.append("!")

        # ACL 配置段
        acls = st.get("acls", {})
        for num, rules in sorted(acls.get("standard_numbered", {}).items()):
            for r in rules:
                lines.append(f"access-list {num} {r}")
        for num, rules in sorted(acls.get("extended_numbered", {}).items()):
            for r in rules:
                lines.append(f"access-list {num} {r}")
        for name, rules in acls.get("standard_named", {}).items():
            lines.append(f"ip access-list standard {name}")
            for r in rules:
                lines.append(f" {r}")
            lines.append("!")
        for name, rules in acls.get("extended_named", {}).items():
            lines.append(f"ip access-list extended {name}")
            for r in rules:
                lines.append(f" {r}")
            lines.append("!")

        # QoS 配置段：class-map / policy-map / 全局队列权重 / VLAN 接口策略绑定
        qos = self._qos()
        for cm_name in qos["class_maps"]:
            lines.extend(self._qos_class_map_config_lines(cm_name))
            lines.append("!")
        for pm_name in qos["policy_maps"]:
            lines.extend(self._qos_policy_map_config_lines(pm_name))
            lines.append("!")
        if qos.get("queue_wdrr_weights"):
            weights = " ".join(str(w) for w in qos["queue_wdrr_weights"])
            lines.append(f"mls qos queue wdrr weight {weights}")
            lines.append("!")
        for binding in qos.get("vlan_service_policies") or []:
            lines.append(f"service-policy input {binding.get('policy')} vlan {binding.get('vlans')}")
        if qos.get("vlan_service_policies"):
            lines.append("!")

        # 基于流的重定向全局配置段（手册 6.13）
        redirect_state = self._redirect()
        if redirect_state.get("port_vlan_maximum") is not None:
            lines.append(f"vlan-port-redirect vlan maximum {redirect_state['port_vlan_maximum']}")
            lines.append("!")
        for entry in redirect_state.get("port_redirects") or []:
            lines.append(
                f"port-redirect match vlan {entry.get('vlan')} "
                f"source-port ethernet {entry.get('source')} "
                f"destination-port ethernet {entry.get('destination')}"
            )
        if redirect_state.get("port_redirects"):
            lines.append("!")

        # route-map 配置段
        for map_name, rmap in sorted(st.get("route_maps", {}).items()):
            for entry in rmap.get("entries", []):
                lines.append(f"route-map {map_name} {entry.get('action', 'permit')} {entry.get('seq', '10')}")
                for set_cmd in entry.get("sets", []):
                    lines.append(f" {set_cmd}")
                lines.append("!")

        # 接口配置段
        for if_name, iinfo in st.get("interfaces", {}).items():
            lines.extend(self._interface_config_lines(if_name, iinfo))
            lines.append("!")

        # 静态路由与 OSPF 配置段
        for rt in st.get("static_routes", []):
            dist_suffix = f" {rt['distance']}" if rt.get("distance", 1) != 1 else ""
            lines.append(f"ip route {rt['network']} {rt['mask']} {rt['next_hop']}{dist_suffix}")

        for pid, pdata in sorted(st.get("ospf", {}).get("processes", {}).items()):
            lines.extend(self._ospf_config_lines(pid, pdata))
            lines.append("!")

        # OSPFv3 配置段（手册 14.5.2）
        for tag, proc in sorted((st.get("ospfv3") or {}).get("processes", {}).items()):
            lines.append(f"router ipv6 ospf {tag}")
            if proc.get("router_id"):
                lines.append(f" router-id {proc['router_id']}")
            for passive in proc.get("passive_interfaces") or []:
                lines.append(f" passive-interface {passive}")
            lines.append("!")

        rip_lines = self._rip_config_lines()
        if rip_lines:
            lines.extend(rip_lines)
            lines.append("!")

        lines.append("end")
        return "\n".join(lines)

    def _render_startup_config(self, args: Dict[str, Any], is_no: bool) -> str:
        return self._render_running_config(args, is_no)

    def _render_show_vlan(self, args: Dict[str, Any], is_no: bool) -> str:
        header = f"{'VLAN':<6} {'Name':<20} {'Status':<10} {'Ports'}"
        sep = "-" * 68
        rows = [header, sep]

        for vid, vinfo in sorted(self.engine.state.get("vlans", {}).items()):
            vid_int = int(vid)
            members: List[str] = []
            for if_name, iinfo in self.engine.state.get("interfaces", {}).items():
                if if_name.startswith(("Vlan", "Loopback", "Tunnel")) or iinfo.get("port_group"):
                    continue
                sw_mode = iinfo.get("switchport_mode", "access")
                if sw_mode == "access" and iinfo.get("access_vlan", 1) == vid_int:
                    members.append(if_name)
                elif sw_mode == "trunk":
                    allowed = iinfo.get("trunk_allowed_vlan_list")
                    if allowed is None or vid_int in allowed:
                        members.append(f"{if_name}(T)")

            status = "active"
            port_str = ", ".join(members) if members else "-"
            rows.append(f"{vid_int:<6} {vinfo.get('name', ''):<20} {status:<10} {port_str}")
        return "\n".join(rows)

    def _render_show_switchport_interface(self, args: Dict[str, Any], is_no: bool) -> str:
        interfaces = self.engine.state.get("interfaces", {})
        raw_pc = str(args.get("<port-channel-number>") or "").strip()
        raw_list = str(args.get("<interface-list>") or "").strip()
        if raw_pc:
            target_names = [f"Port-Channel{raw_pc}"]
        elif raw_list:
            try:
                target_names = self.engine._expand_ethernet_list(raw_list)
            except Exception:
                target_names = [self.engine.normalize_interface_name("ethernet", raw_list)]
        else:
            target_names = [
                name for name in sorted(interfaces.keys())
                if not name.startswith(("Vlan", "Loopback", "Tunnel"))
            ]
        blocks: List[str] = []
        nl_sep = chr(10)
        for if_name in target_names:
            iinfo = interfaces.get(if_name)
            if not iinfo:
                blocks.append(f"% Interface {if_name} does not exist.")
                continue
            pg = iinfo.get("port_group")
            eff_info = iinfo
            pc_line = ""
            if isinstance(pg, dict) and pg.get("group_id"):
                gid = pg.get("group_id")
                pc_name = f"Port-Channel{gid}"
                if pc_name in interfaces:
                    eff_info = interfaces[pc_name]
                pc_line = f"  Port-Channel : {pc_name}"
            mode = str(eff_info.get("switchport_mode") or "access").lower()
            if mode == "trunk":
                native_vlan = eff_info.get("trunk_native_vlan", 1)
                allowed = eff_info.get("trunk_allowed_vlans", "all")
                allowed_str = "1-4094" if allowed in (None, "all") else str(allowed)
                lines = [f"{if_name}"]
                if pc_line:
                    lines.append(pc_line)
                lines.extend([
                    "  Type : Universal",
                    "  Mode : Trunk",
                    f"  Port VID : {native_vlan}",
                    f"  Trunk allowed Vlan : {allowed_str}",
                ])
                blocks.append(nl_sep.join(lines))
            elif mode == "hybrid":
                native_vlan = eff_info.get("hybrid_native_vlan", 1)
                hcfg = eff_info.get("hybrid_allowed_vlans") or {}
                tag_str = self._format_vlan_set(set(hcfg.get("tag", [])))
                untag_str = self._format_vlan_set(set(hcfg.get("untag", [])))
                lines = [f"{if_name}"]
                if pc_line:
                    lines.append(pc_line)
                lines.extend([
                    "  Type : Universal",
                    "  Mode : Hybrid",
                    f"  Port VID : {native_vlan}",
                    f"  Hybrid tag Vlan : {tag_str}",
                    f"  Hybrid untag Vlan : {untag_str}",
                ])
                blocks.append(nl_sep.join(lines))
            else:
                access_vlan = eff_info.get("access_vlan", 1)
                lines = [f"{if_name}"]
                if pc_line:
                    lines.append(pc_line)
                lines.extend([
                    "  Type : Universal",
                    "  Mode : Access",
                    f"  Port VID : {access_vlan}",
                ])
                blocks.append(nl_sep.join(lines))
        return nl_sep.join(blocks) if blocks else "% No switchport interfaces found."

    def _render_show_spanning_tree(self, args: Dict[str, Any], is_no: bool) -> str:
        stp = self.engine.state.get("spanning_tree", {})
        if not stp.get("enabled", False):
            return "% Spanning-tree protocol is currently disabled."

        inst_id = int(args.get("<0-48>", 0))
        mode = stp.get("mode", "mstp").upper()
        pri = stp.get("mst_priorities", {}).get(inst_id, 32768)
        out = [
            f"Spanning tree enabled protocol {mode}",
            f"  MST{inst_id:02d}  Root ID    Priority    {pri}",
            "                    Address     0003.0f12.3400",
            "                    This bridge is the root",
            f"         Bridge ID  Priority    {pri}  (priority {pri} sys-id-ext {inst_id})",
            "                    Address     0003.0f12.3400",
            "",
            f"{'Interface':<22} {'Role':<8} {'Sts':<6} {'Cost':<10} {'Prio.Nbr':<10} {'Type'}",
            "-" * 68,
        ]
        for idx, (if_name, iinfo) in enumerate(self.engine.state.get("interfaces", {}).items(), start=1):
            if if_name.startswith(("Vlan", "Loopback", "Tunnel")) or iinfo.get("shutdown"):
                continue
            if iinfo.get("stp_enabled", True) is False:
                continue
            cost = iinfo.get("stp_mst_cost", {}).get(inst_id, 20000)
            port_pri = iinfo.get("stp_mst_port_priority", {}).get(inst_id, 128)
            out.append(f"{if_name:<22} {'Desg':<8} {'FWD':<6} {cost:<10} {f'{port_pri}.{idx}':<10} {'P2p'}")
        return "\n".join(out)
    def _render_show_port_group(self, args: Dict[str, Any], is_no: bool) -> str:
        pgs = self.engine.state.get("port_groups", {})
        if not pgs:
            return "% No port-group configured."

        header = f"{'Group':<8} {'Port-Channel':<18} {'Protocol':<10} {'Mode':<10} {'Member Ports'}"
        rows = [header, "-" * 74]
        for pg_id, pg in sorted(pgs.items()):
            pc_name = f"Port-Channel{pg_id}"
            members = ", ".join(pg.get("members", [])) or "None"
            rows.append(
                f"{pg_id:<8} {pc_name:<18} {pg.get('protocol', 'LACP'):<10} {pg.get('mode', 'active'):<10} {members}"
            )
        return "\n".join(rows)

    def _render_show_ip_route(self, args: Dict[str, Any], is_no: bool) -> str:
        target_vrf = str(args.get("<vrf-name>") or "").strip() or None
        if target_vrf and target_vrf not in (self.engine.state.get("vrfs") or {}):
            return f"% VRF {target_vrf} does not exist."

        header_title = (
            f"Routing Table: {target_vrf}" if target_vrf else "Routing Table: default"
        )
        lines = [
            header_title,
            "Codes: C - connected, S - static, R - RIP, O - OSPF, B - BGP, * - candidate default",
            "",
            f"{'Code':<6} {'Destination/Mask':<22} {'AD/Metric':<12} {'Next-Hop':<18} {'Interface'}",
            "-" * 74,
        ]

        # 1) 仅提取属于当前目标路由表（全局或指定 VRF）的活跃直连路由
        for if_name, iinfo in self.engine.state.get("interfaces", {}).items():
            if iinfo.get("vrf") != target_vrf:
                continue
            if iinfo.get("ip_address") and not iinfo.get("shutdown"):
                try:
                    iface = ipaddress.IPv4Interface(iinfo["ip_address"])
                    cidr = str(iface.network)
                    lines.append(f"{'C':<6} {cidr:<22} {'[0/0]':<12} {'directly':<18} {if_name}")
                except ValueError:
                    pass

        # 2) 全局路由表：展示静态路由与 OSPF 路由
        if target_vrf is None:
            for rt in self.engine.state.get("static_routes", []):
                cidr = f"{rt['network']}/{rt['prefix_len']}"
                ad_metric = f"[{rt.get('distance', 1)}/0]"
                nh = rt["next_hop"]
                out_if = "Null0" if nh == "Null0" else "via-gateway"
                lines.append(f"{'S':<6} {cidr:<22} {ad_metric:<12} {nh:<18} {out_if}")

            for pid, pdata in sorted(self.engine.state.get("ospf", {}).get("processes", {}).items()):
                for nb in pdata.get("neighbors", []):
                    rid = nb["neighbor_id"]
                    lines.append(f"{'O':<6} {f'{rid}/32':<22} {'[110/2]':<12} {nb['address']:<18} {nb['interface']}")

        return "\n".join(lines)

    def _resolve_show_interface_names(self, args: Dict[str, Any]) -> List[str]:
        """从 show interface / show ipv6 interface 参数中解析目标接口名列表"""
        if "<loopback-id>" in args:
            return [f"Loopback{args['<loopback-id>']}"]
        if "<vlan-id>" in args:
            return [f"Vlan{args['<vlan-id>']}"]
        if "<port-channel-number>" in args:
            return [f"Port-Channel{args['<port-channel-number>']}"]
        if "<interface-list>" in args:
            raw = str(args["<interface-list>"])
            try:
                return self.engine._expand_ethernet_list(raw)
            except Exception:
                return [self.engine.normalize_interface_name("ethernet", raw)]
        # 未指定接口时遍历全部接口（按名称排序，保证输出稳定）
        return sorted(self.engine.state.get("interfaces", {}).keys())

    @staticmethod
    def _interface_mtu(iinfo: Dict[str, Any]) -> int:
        try:
            return int(iinfo.get("mtu") or 1500)
        except (TypeError, ValueError):
            return 1500

    @staticmethod
    def _interface_bandwidth(if_name: str, iinfo: Dict[str, Any]) -> int:
        """返回接口带宽（kbit/s）；未显式配置时按接口类型给出合理默认值"""
        if iinfo.get("bandwidth"):
            try:
                return int(iinfo["bandwidth"])
            except (TypeError, ValueError):
                pass
        return 8000000 if if_name.startswith("Loopback") else 1000000

    def _render_interface_detail(self, if_name: str) -> str:
        """渲染单个接口的 show interface 详细信息块"""
        iinfo = self.engine.state.get("interfaces", {}).get(if_name)
        if not iinfo:
            return f"% Interface {if_name} does not exist."

        status = "down" if iinfo.get("shutdown") else "up"
        vrf = iinfo.get("vrf") or "default"
        mtu = self._interface_mtu(iinfo)
        bandwidth = self._interface_bandwidth(if_name, iinfo)

        lines: List[str] = [f"{if_name} is {status}, line protocol is {status}"]
        if iinfo.get("description"):
            lines.append(f"  Description: {iinfo['description']}")
        lines.append(f"  MTU {mtu} bytes, BW {bandwidth} Kbit, DLY 5000 usec")
        lines.append(f"  Internet address is {iinfo.get('ip_address') or 'unassigned'}")
        rate_violation = iinfo.get("rate_violation") or {}
        if rate_violation.get("rate") is not None:
            lines.append(
                f"  Rate violation: {rate_violation['rate']}, "
                f"recovery time: {rate_violation.get('recovery') or 300}s"
            )

        if iinfo.get("ipv6_enable") or iinfo.get("ipv6_addresses"):
            lines.append("  IPv6 is enabled")
            for addr in iinfo.get("ipv6_addresses", []):
                lines.append(f"    IPv6 address: {addr}")
            nd = iinfo.get("ipv6_nd") or {}
            if nd.get("ra_lifetime") is not None:
                lines.append(f"  IPv6 RA lifetime: {nd['ra_lifetime']} seconds")
            if nd.get("suppress_ra"):
                lines.append("  IPv6 RA: suppressed")

        ospfv3_if = iinfo.get("ospfv3") or {}
        if ospfv3_if.get("area") is not None:
            lines.append(f"  OSPFv3 area: {ospfv3_if['area']}")
        ospf_auth = iinfo.get("ospf_auth") or {}
        if ospf_auth.get("mode"):
            lines.append(f"  OSPF authentication: {ospf_auth['mode']}")
        if iinfo.get("dhcp_snooping_trust"):
            lines.append("  DHCP snooping trust: enabled")
        for guarded_ip in iinfo.get("arp_guard") or []:
            lines.append(f"  ARP guard ip: {guarded_ip}")

        if iinfo.get("port_loopback"):
            lines.append("  Loopback test: enabled")

        lines.append(f"  VPN Routing/Forwarding \"{vrf}\"")
        return "\n".join(lines)

    def _render_show_interface(self, args: Dict[str, Any], is_no: bool) -> str:
        names = self._resolve_show_interface_names(args)
        if not names:
            return "% Interface does not exist."
        blocks = [self._render_interface_detail(name) for name in names]
        return "\n\n".join(blocks)

    def _render_show_ipv6_interface(self, args: Dict[str, Any], is_no: bool) -> str:
        names = self._resolve_show_interface_names(args)
        if not names:
            return "% Interface does not exist."

        blocks: List[str] = []
        for if_name in names:
            iinfo = self.engine.state.get("interfaces", {}).get(if_name)
            if not iinfo:
                blocks.append(f"% Interface {if_name} does not exist.")
                continue
            status = "down" if iinfo.get("shutdown") else "up"
            lines = [f"{if_name} is {status}, line protocol is {status}"]
            addrs = iinfo.get("ipv6_addresses") or []
            if not iinfo.get("ipv6_enable") and not addrs:
                lines.append("  IPv6 is disabled")
            else:
                lines.append("  IPv6 is enabled")
                if addrs:
                    lines.append("  Global unicast address(es):")
                    for addr in addrs:
                        lines.append(f"    {addr}")
                else:
                    lines.append("  No IPv6 address configured")
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks)

    def _render_show_loopback_detection(self, args: Dict[str, Any], is_no: bool) -> str:
        """显示端口环路检测的全局参数及各端口检测状态"""
        ld_global = self.engine.state.get("loopback_detection", {})
        interval = ld_global.get("interval_time")
        no_loop = ld_global.get("no_loopback_time")
        recovery = ld_global.get("control_recovery")

        lines: List[str] = [
            f"Loopback detection interval time      : {interval if interval is not None else '-'}",
            f"Loopback detection no-loopback time   : {no_loop if no_loop is not None else '-'}",
            f"Loopback detection control recovery   : {recovery if recovery is not None else '-'}",
            "",
        ]

        if "<interface-list>" in args:
            raw = str(args["<interface-list>"])
            try:
                names = self.engine._expand_ethernet_list(raw)
            except Exception:
                names = [self.engine.normalize_interface_name("ethernet", raw)]
        else:
            names = [
                name for name in sorted(self.engine.state.get("interfaces", {}))
                if not name.startswith(("Vlan", "Loopback", "Tunnel"))
            ]

        rows: List[str] = [
            f"{'Interface':<22} {'Detection':<12} {'Control':<12} {'Specified VLAN':<22} {'Status'}",
            "-" * 80,
        ]
        for if_name in names:
            iinfo = self.engine.state.get("interfaces", {}).get(if_name)
            if iinfo is None:
                rows.append(f"{if_name:<22} {'Not Found':<12} {'-':<12} {'-':<22} -")
                continue
            ld = iinfo.get("loopback_detection") or {}
            enabled = bool(ld.get("enabled") or ld.get("vlans"))
            detection = "Enabled" if enabled else "Disabled"
            control = ld.get("control") or "-"
            vlans = self._format_vlan_set(set(ld.get("vlans") or [])) if ld.get("vlans") else "-"
            status = ld.get("status") or "Normal"
            rows.append(f"{if_name:<22} {detection:<12} {control:<12} {vlans:<22} {status}")

        lines.extend(rows)
        return "\n".join(lines)

    def _render_show_current_mode(self, args: Dict[str, Any], is_no: bool) -> str:
        """`show running-config current-mode`：显示当前视图的配置"""
        frame = self.engine.current_frame
        mode = self.engine.current_mode
        st = self.engine.state
        blocks: List[str] = []

        if mode == "if":
            targets = frame.meta.get("targets") or [frame.context_name]
            for if_name in targets:
                iinfo = st.get("interfaces", {}).get(if_name)
                if iinfo:
                    blocks.append("\n".join(self._interface_config_lines(if_name, iinfo)))
        elif mode == "vlan":
            vid = frame.context_name
            if vid.isdigit() and int(vid) in st.get("vlans", {}):
                blocks.append("\n".join(self._vlan_config_lines(int(vid), st["vlans"][int(vid)])))
        elif mode == "router-ospf":
            pid = frame.context_name.split("-", 1)[-1]
            pdata = st.get("ospf", {}).get("processes", {}).get(pid)
            if pdata is not None:
                blocks.append("\n".join(self._ospf_config_lines(pid, pdata)))
        elif mode == "router-rip":
            rip_lines = self._rip_config_lines()
            if rip_lines:
                blocks.append("\n".join(rip_lines))
            else:
                blocks.append("router rip")
        elif mode == "router-rip-af":
            vrf_name = frame.context_name
            af_state = (
                st.get("rip", {})
                .get("vrfs", {})
                .get(vrf_name, {"networks": [], "redistribute": {}})
            )
            blocks.append("\n".join(self._rip_af_config_lines(vrf_name, af_state)))
        elif mode == "router-bgp":
            asn = frame.context_name.split("-", 1)[-1]
            blocks.append(f"router bgp {asn}")
        elif mode == "router-msdp":
            blocks.append("router msdp")
        elif mode == "router-msdp-peer":
            blocks.append(f"peer {frame.context_name}")
        elif mode == "route-map":
            map_name = frame.context_name
            rmap = st.get("route_maps", {}).get(map_name)
            if rmap:
                for entry in rmap.get("entries", []):
                    entry_lines = [
                        f"route-map {map_name} {entry.get('action', 'permit')} {entry.get('seq', '10')}"
                    ]
                    entry_lines.extend(f" {cmd}" for cmd in entry.get("sets", []))
                    blocks.append("\n".join(entry_lines))
        elif mode == "dhcp-pool":
            pool_name = frame.context_name
            pinfo = st.get("dhcp_pools", {}).get(pool_name)
            if pinfo is not None:
                blocks.append("\n".join(self._dhcp_pool_config_lines(pool_name, pinfo)))
        elif mode == "class-map":
            blocks.append("\n".join(self._qos_class_map_config_lines(frame.context_name)))
        elif mode == "policy-map":
            blocks.append("\n".join(self._qos_policy_map_config_lines(frame.context_name)))
        elif mode == "policy-map-class":
            pm_name = str(frame.meta.get("pm") or "")
            pmap = self._qos()["policy_maps"].get(pm_name) or {}
            lines = [f"policy-map {pm_name}", f" class {frame.context_name}"]
            entry = next((c for c in (pmap.get("classes") or [])
                          if c.get("name") == frame.context_name), None)
            lines.extend(self._qos_policy_class_lines(entry or {}))
            blocks.append("\n".join(lines))
        else:
            return self._render_running_config(args, is_no)

        if not blocks:
            return "% No configuration in current mode."
        return "\n!\n".join(blocks) + "\n!"

    def _render_show_version(self, args: Dict[str, Any], is_no: bool) -> str:
        return (
            "Digital China Networks CS6200-28X-EI\n"
            "Copyright (c) 2000-2026 Digital China Networks Ltd.\n"
            "DCNOS Software, Version 1.0.0.0\n"
            f"System uptime is 0 days, 0 hours, 0 minutes"
        )

    def _render_show_privilege(self, args: Dict[str, Any], is_no: bool) -> str:
        level = self.engine.state.get("system", {}).get("enable_level", 15)
        return f"Current privilege level is {level}"

    def _current_sessions(self) -> List[Dict[str, Any]]:
        sessions = self.engine.state.get("system", {}).get("sessions", [])
        return sessions if isinstance(sessions, list) else []

    def _render_show_users(self, args: Dict[str, Any], is_no: bool) -> str:
        rows = [
            f"{'Line':<12} {'User':<16} {'Privilege':<10} {'Protocol':<9} {'Location'}",
            "-" * 72,
        ]
        sessions = sorted(
            self._current_sessions(),
            key=lambda s: (0 if str(s.get("line", "")).lower().startswith("console") else 1,
                           str(s.get("line", ""))),
        )
        if not sessions:
            return "% No online user."
        for session in sessions:
            rows.append(
                f"{str(session.get('line', '-')):<12} "
                f"{str(session.get('username', '-')):<16} "
                f"{str(session.get('privilege', '-')):<10} "
                f"{str(session.get('protocol', '-')):<9} "
                f"{str(session.get('ip', '-'))}"
            )
        return "\n".join(rows)

    def _render_show_telnet_login(self, args: Dict[str, Any], is_no: bool) -> str:
        telnet_sessions = [
            session
            for session in self._current_sessions()
            if str(session.get("protocol", "")).lower() == "telnet"
        ]
        if not telnet_sessions:
            return "% No Telnet user is online."
        rows = [
            f"{'Line':<12} {'User':<16} {'Client IP':<18} {'Protocol'}",
            "-" * 58,
        ]
        for session in sorted(telnet_sessions, key=lambda s: str(s.get("line", ""))):
            rows.append(
                f"{str(session.get('line', '-')):<12} "
                f"{str(session.get('username', '-')):<16} "
                f"{str(session.get('ip', '-')):<18} "
                f"{str(session.get('protocol', '-'))}"
            )
        return "\n".join(rows)

    def _render_show_crypto_key(self, args: Dict[str, Any], is_no: bool) -> str:
        key = self.engine.state.get("system", {}).get("ssh_server_host_key")
        if not isinstance(key, dict):
            return "% SSH server RSA host key is not generated."
        return "\n".join(
            [
                "SSH server RSA host key information:",
                f"  Key type        : {key.get('type', 'RSA')}",
                f"  Key modulus     : {key.get('modulus')} bits",
                f"  Key fingerprint : {key.get('fingerprint', '-')}",
            ]
        )

    def _render_show_history_all_users(self, args: Dict[str, Any], is_no: bool) -> str:
        history = self.engine.state.get("system", {}).get("command_history", [])
        if not history:
            return "% No command history."
        rows = [f"{'Line':<12} {'User':<16} {'Command'}", "-" * 64]
        for entry in history:
            if isinstance(entry, dict):
                rows.append(
                    f"{str(entry.get('line', '-')):<12} "
                    f"{str(entry.get('username', '-')):<16} "
                    f"{str(entry.get('command', ''))}"
                )
            else:
                rows.append(f"{'-':<12} {'-':<16} {entry}")
        return "\n".join(rows)

    def _render_show_slot(self, args: Dict[str, Any], is_no: bool) -> str:
        slot = args.get("<slot-id>", "1")
        member = args.get("<member-id>", "1")
        return (
            f"{'Member':<8} {'Slot':<6} {'Type':<20} {'Status'}\n"
            + "-" * 46 + "\n"
            + f"{member:<8} {slot:<6} {'CS6200-28X-EI':<20} up"
        )

    def _render_show_lldp(self, args: Dict[str, Any], is_no: bool) -> str:
        return (
            "LLDP is enabled\n"
            f"{'Interface':<22} {'Tx-Interval':<12} {'Status'}\n"
            + "-" * 46 + "\n"
            + f"{'All ports':<22} {'30':<12} {'Enabled'}"
        )

    def _render_show_transceiver(self, args: Dict[str, Any], is_no: bool) -> str:
        if "<interface-list>" in args:
            names = self.engine._expand_ethernet_list(str(args["<interface-list>"]))
        else:
            names = [n for n in sorted(self.engine.state.get("interfaces", {}))
                     if n.startswith("Ethernet")]
        rows = [
            f"{'Interface':<16} {'Temp(C)':<10} {'Voltage(V)':<12} {'RX Power(dBm)':<16} {'TX Power(dBm)'}",
            "-" * 76,
        ]
        for name in names:
            rows.append(f"{name:<16} {'N/A':<10} {'N/A':<12} {'N/A':<16} {'N/A'}")
        return "\n".join(rows)

    def _render_show_port_security(self, args: Dict[str, Any], is_no: bool) -> str:
        interfaces = self.engine.state.get("interfaces", {})
        raw_words = [str(w).lower() for w in (args.get("_raw_words") or [])]
        sub = None
        if "address" in raw_words:
            sub = "address"
        elif "vlan" in raw_words:
            sub = "vlan"
        if sub is None:
            for key in args:
                kl = str(key).lower()
                if "address" in kl:
                    sub = "address"
                    break
                if "vlan" in kl:
                    sub = "vlan"
                    break
        target_name = None
        if args.get("<port-channel-id>"):
            digits = "".join(ch for ch in str(args.get("<port-channel-id>")) if ch.isdigit())
            if digits:
                target_name = "Port-Channel" + str(int(digits))
        elif args.get("<interface-id>"):
            target_name = self._normalize_ps_if(args.get("<interface-id>"))
        names = [k for k in interfaces if not k.startswith(("Vlan", "Loopback", "Tunnel"))]
        if target_name is not None:
            if target_name not in interfaces:
                return "% Interface " + target_name + " does not exist."
            names = [target_name]
        if sub == "address":
            rows = ["Vlan".ljust(8) + " " + "Mac Address".ljust(20) + " " + "Type".ljust(12) + " Ports", "-" * 58]
            for n in names:
                for m in interfaces[n].get("port_security", {}).get("mac_addresses", []):
                    rows.append(str(m.get("vlan", 1)).ljust(8) + " " + str(m.get("mac", "")).ljust(20) + " " + "STATIC".ljust(12) + " " + n)
            if len(rows) == 2:
                rows.append("(no secure mac address configured)")
            return chr(10).join(rows)
        if sub == "vlan":
            rows = ["Vlan".ljust(8) + " " + "Secure Mac Count", "-" * 32]
            agg = {}
            for n in names:
                for m in interfaces[n].get("port_security", {}).get("mac_addresses", []):
                    vid = m.get("vlan", 1)
                    agg[vid] = agg.get(vid, 0) + 1
            for vid in sorted(agg):
                rows.append(str(vid).ljust(8) + " " + str(agg[vid]))
            if len(rows) == 2:
                rows.append("(no secure mac address configured)")
            return chr(10).join(rows)
        header = "Secure Port".ljust(20) + " " + "Enabled".ljust(10) + " " + "MaxAddr".ljust(9) + " " + "CurrentAddr".ljust(13) + " SecurityViolation"
        rows = [header, "-" * 72]
        for n in names:
            psec = interfaces[n].get("port_security", {})
            enabled = "Enabled" if psec.get("enabled") else "Disabled"
            rows.append(n.ljust(20) + " " + enabled.ljust(10) + " " + str(psec.get("maximum", 1)).ljust(9) + " " + str(len(psec.get("mac_addresses", []))).ljust(13) + " " + str(psec.get("violation", "shutdown")))
        out = chr(10).join(rows)
        if target_name is not None:
            psec = interfaces[target_name].get("port_security", {})
            aging = psec.get("aging") or {}
            tm = aging.get("time")
            tp = aging.get("type")
            detail = ["", "Port Security Detail: " + target_name, "-" * 40]
            detail.append("Port Security        : " + ("Enabled" if psec.get("enabled") else "Disabled"))
            detail.append("Max Secure MAC       : " + str(psec.get("maximum", 1)))
            detail.append("Current Secure MAC   : " + str(len(psec.get("mac_addresses", []))))
            detail.append("Violation Mode       : " + str(psec.get("violation", "shutdown")))
            detail.append("Aging Static         : " + ("Enabled" if aging.get("static") else "Disabled"))
            detail.append("Aging Time (minutes) : " + (str(tm) if tm is not None else "N/A"))
            detail.append("Aging Type           : " + (str(tp) if tp else "N/A"))
            macs = psec.get("mac_addresses", [])
            if macs:
                for m in macs:
                    detail.append("Secure MAC           : " + str(m))
            else:
                detail.append("Secure MAC           : (none)")
            out = out + chr(10) + chr(10).join(detail)
        return out

    def _render_show_ospf_neighbor(self, args: Dict[str, Any], is_no: bool) -> str:
        header = f"{'Neighbor ID':<16} {'Pri':<5} {'State':<12} {'Dead Time':<12} {'Address':<16} {'Interface'}"
        rows = [header, "-" * 78]
        found = False
        for pid, pdata in sorted(self.engine.state.get("ospf", {}).get("processes", {}).items()):
            for nb in pdata.get("neighbors", []):
                found = True
                rows.append(
                    f"{nb['neighbor_id']:<16} {nb['priority']:<5} {nb['state']:<12} "
                    f"{nb['dead_time']:<12} {nb['address']:<16} {nb['interface']}"
                )
        if not found:
            return "% OSPF neighbor table is empty."
        return "\n".join(rows)

    def _render_show_mac_table(self, args: Dict[str, Any], is_no: bool) -> str:
        rows = ["Vlan".ljust(8) + " " + "Mac Address".ljust(20) + " " + "Type".ljust(12) + " Ports", "-" * 58]
        for if_name, iinfo in self.engine.state.get("interfaces", {}).items():
            for m in iinfo.get("port_security", {}).get("mac_addresses", []):
                rows.append(str(m.get("vlan", 1)).ljust(8) + " " + str(m.get("mac", "")).ljust(20) + " " + "STATIC".ljust(12) + " " + if_name)
        for e in (self.engine.state.get("mac_address_table") or []):
            if not isinstance(e, dict):
                continue
            etype = str(e.get("type", "DYNAMIC")).upper()
            eport = e.get("port") or e.get("ports") or ""
            rows.append(str(e.get("vlan", 1)).ljust(8) + " " + str(e.get("mac", "")).ljust(20) + " " + etype.ljust(12) + " " + str(eport))
        if len(rows) == 2:
            rows.append("(no mac address entry)")
        return chr(10).join(rows)

    def _render_show_dhcp_binding(self, args: Dict[str, Any], is_no: bool) -> str:
        bindings = self.engine.state.get("dhcp_bindings", [])
        if not bindings:
            return "% No DHCP bindings found."
        header = f"{'IP Address':<18} {'Client-ID / MAC':<22} {'Lease Expiration':<20} {'Type'}"
        rows = [header, "-" * 72]
        for b in bindings:
            rows.append(f"{b['ip']:<18} {b['mac']:<22} {b['lease']:<20} {b['type']}")
        return "\n".join(rows)
