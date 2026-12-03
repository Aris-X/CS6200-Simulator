# 手册章节 ↔ 规则/处理器/测试 ↔ pattern/set 映射

> 本表是“读到某章时该看哪些代码/题”的索引，不代表章节全部内容都已实现。

| 手册章 | 主题 | 规则文件 | 关键处理器 | 测试 | pattern |
|---|---|---|---|---|---|
| 1 | 核心/基础命令、SNMP | core_01_base.json, 01_system.json | _handle_hostname, _handle_enable_password, _handle_authentication_line | test_user_auth.py, test_rules_alignment.py | [snmp-v3](patterns/snmp-v3.md) |
| 2 | 二层：VLAN/端口/聚合/环路/端口安全 | core_02_l2.json, core_04_security.json | _handle_vlan_create, _handle_switchport_mode, _handle_global_port_group, _handle_port_security_enable, _handle_loopback_detection_interval | test_simulator.py | [vlan-access](patterns/vlan-access.md), [lacp-aggregation](patterns/lacp-aggregation.md), [port-security](patterns/port-security.md), [loop-detection](patterns/loop-detection.md) |
| 3 | IP/ARP/DHCP/VRF | core_03_l3.json, 03_system.json | _handle_if_ip_address, _handle_dhcp_network, _handle_anti_arpscan, _handle_if_vrf_forwarding | test_simulator.py, test_vrf.py | [dhcp-server](patterns/dhcp-server.md), [vrf-isolation](patterns/vrf-isolation.md), [arp-security](patterns/arp-security.md), [ipv6-addressing](patterns/ipv6-addressing.md) |
| 4 | 路由协议 | core_03_l3.json, 04_system.json | _handle_ospf_network, _synthesize_ospf_neighbor | test_simulator.py | [ospf-routing](patterns/ospf-routing.md) |
| 5 | 组播 | 05_system.json | — | — | [multicast-igmp](patterns/multicast-igmp.md) |
| 6 | ACL/QoS/重定向 | core_04_security.json, core_05_qos.json, core_06_redirect.json | _handle_acl_ext_numbered, _handle_qos_policy, _handle_redirect_access_group | test_qos.py, test_redirect.py | [acl-filtering](patterns/acl-filtering.md), [qos-http-policing](patterns/qos-http-policing.md), [qos-subnet-policing](patterns/qos-subnet-policing.md), [flow-redirect](patterns/flow-redirect.md) |
| 7 | 可靠性 MSTP | core_02_l2.json | _handle_stp_region_instance, _handle_stp_mst_priority | — | [mstp-load-balancing](patterns/mstp-load-balancing.md) |
| 8 | 维护/镜像/端口限速 | 02_system.json | _handle_if_mtu | test_loopback.py | [traffic-mirroring](patterns/traffic-mirroring.md), [port-rate-limit](patterns/port-rate-limit.md) |
| 9 | NTP/DNS | — | — | — | — |
| 10 | VPN/VRF | 03_system.json | _handle_vrf_rd, _handle_vrf_rt | test_vrf.py | [vrf-isolation](patterns/vrf-isolation.md) |
| 11 | 虚拟化 VSF | — | — | — | — |
| 12 | OpenFlow | — | — | — | — |
| 13 | POE | — | — | — | — |
| 14 | IPv6 业务 | core_03_l3.json, 03_system.json | _handle_if_ipv6_address | test_001sw.py | [ipv6-addressing](patterns/ipv6-addressing.md) |

## 规则规模

- 11 份规则文件；本次统计 316 条规则 / 314 条唯一语法，与 README 基线一致。
- 规则文件与手册章节不是一一对应：`core_02_l2.json` 覆盖第 2/7 章，`core_04_security.json` 同时服务 ACL/端口安全。
