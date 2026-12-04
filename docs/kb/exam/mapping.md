# 手册章节 ↔ 规则/处理器/测试 ↔ pattern/set 映射

> 本表是“读到某章时该看哪些代码/题”的索引，不代表章节全部内容都已实现。

| 手册章 | 主题 | 规则文件 | 关键处理器 | 测试 | pattern |
|---|---|---|---|---|---|
| 1 | 核心/基础命令、SNMP | core_01_base.json, 01_system.json | _handle_hostname, _handle_enable_password, _handle_authentication_line, _handle_snmp_enable, _handle_snmp_user, _handle_snmp_group, _handle_snmp_view, _handle_snmp_host, _render_show_snmp_status | test_user_auth.py, test_rules_alignment.py, test_set01_sw.py | [snmp-v3](patterns/snmp-v3.md) |
| 2 | 二层：VLAN/端口/聚合/环路/端口安全/镜像/限速 | core_02_l2.json, core_04_security.json | _handle_vlan_create, _handle_switchport_mode, _handle_global_port_group, _handle_port_security_enable, _handle_loopback_detection_interval, _handle_monitor_destination, _handle_monitor_source, _handle_if_rate_violation | test_simulator.py, test_set01_sw.py | [vlan-access](patterns/vlan-access.md), [lacp-aggregation](patterns/lacp-aggregation.md), [port-security](patterns/port-security.md), [loop-detection](patterns/loop-detection.md), [traffic-mirroring](patterns/traffic-mirroring.md), [port-rate-limit](patterns/port-rate-limit.md) |
| 3 | IP/ARP/DHCP/VRF/DHCP Snooping | core_03_l3.json, 03_system.json, core_04_security.json | _handle_if_ip_address, _handle_dhcp_network, _handle_anti_arpscan, _handle_if_arp_guard, _handle_if_vrf_forwarding, _handle_service_dhcp, _handle_if_helper_address, _handle_dhcp_snooping_enable, _handle_if_dhcp_snooping_action | test_simulator.py, test_vrf.py, test_set01_sw.py | [dhcp-server](patterns/dhcp-server.md), [vrf-isolation](patterns/vrf-isolation.md), [arp-security](patterns/arp-security.md), [ipv6-addressing](patterns/ipv6-addressing.md) |
| 4 | 路由协议（OSPF/OSPFv3/RIP） | core_03_l3.json, 04_system.json | _handle_ospf_network, _handle_ospf_router_id, _handle_if_ospf_auth, _handle_ospfv3_router_id, _handle_if_ospfv3, _synthesize_ospf_neighbor | test_simulator.py, test_set01_sw.py | [ospf-routing](patterns/ospf-routing.md) |
| 5 | 组播 | 05_system.json | — | — | [multicast-igmp](patterns/multicast-igmp.md) |
| 6 | ACL/QoS/重定向 | core_04_security.json, core_05_qos.json, core_06_redirect.json | _handle_acl_ext_numbered, _handle_qos_policy, _handle_redirect_access_group | test_qos.py, test_redirect.py | [acl-filtering](patterns/acl-filtering.md), [qos-http-policing](patterns/qos-http-policing.md), [qos-subnet-policing](patterns/qos-subnet-policing.md), [flow-redirect](patterns/flow-redirect.md) |
| 7 | 可靠性 MSTP | core_02_l2.json | _handle_stp_region_instance, _handle_stp_mst_priority | — | [mstp-load-balancing](patterns/mstp-load-balancing.md) |
| 8 | 维护/镜像/端口限速 | 02_system.json, core_02_l2.json | _handle_if_mtu, _handle_monitor_destination, _handle_monitor_source, _handle_if_rate_violation | test_loopback.py, test_set01_sw.py | [traffic-mirroring](patterns/traffic-mirroring.md), [port-rate-limit](patterns/port-rate-limit.md) |
| 9 | NTP/DNS | — | — | — | — |
| 10 | VPN/VRF | 03_system.json | _handle_vrf_rd, _handle_vrf_rt | test_vrf.py | [vrf-isolation](patterns/vrf-isolation.md) |
| 11 | 虚拟化 VSF | — | — | — | — |
| 12 | OpenFlow | — | — | — | — |
| 13 | POE | — | — | — | — |
| 14 | IPv6 业务 | core_03_l3.json, 03_system.json | _handle_if_ipv6_address, _handle_if_ipv6_nd, _handle_ipv6_dhcp_service, _handle_dhcpv6_pool_command, _handle_if_ipv6_dhcp_server | test_001sw.py, test_loopback.py, test_set01_sw.py | [ipv6-addressing](patterns/ipv6-addressing.md) |

## 规则规模

- 11 份规则文件；本次统计 371 条规则 / 368 条唯一语法，与 README 基线一致。
- 规则文件与手册章节不是一一对应：`core_02_l2.json` 覆盖第 2/7 章，`core_04_security.json` 同时服务 ACL/端口安全。
