---
id: dhcp-server
device: SW
manual: 3.14.2
rules: ["core_03_l3.json"]
handlers: ["handlers.py:_handle_dhcp_network", "handlers.py:_handle_dhcp_default_router", "handlers.py:_handle_dhcp_option", "handlers.py:_sync_dhcp_bindings", "handlers.py:_handle_service_dhcp", "handlers.py:_handle_forward_protocol_bootps", "handlers.py:_handle_if_helper_address"]
tests: ["test_simulator.py", "test_set01_sw.py"]
sets: ["set02#2-18", "set04#2-17", "set06#2-18", "set08#2-17"]
status: implemented
---

# pattern: dhcp-server

## 典型题面（原文）

### set02#2-18

> 总公司交换机上开启dhcp server 为无线用户分配ip地址，地址租约时间为10小时，dns-server 为114.114.114.114，前20个地址不参与分配,第一个地址为网关地址。

### set04#2-17

> 总公司交换机上开启dhcp server 为无线用户分配ip地址，地址租约时间为10小时，dns-server 为114.114.114.114，前20个地址不参与分配,第一个地址为网关地址。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set02#2-18 | 总公司交换机上开启dhcp server 为无线用户分配ip地址，地址租约时间为10小时，dns-server 为114.114.114.114，前20个地址不参与分配,第一个地址为网关地址。 |
| set04#2-17 | 总公司交换机上开启dhcp server 为无线用户分配ip地址，地址租约时间为10小时，dns-server 为114.114.114.114，前20个地址不参与分配,第一个地址为网关地址。 |
| set06#2-18 | 总公司交换机上开启dhcp server 为无线用户分配ip地址，地址租约时间为10小时，dns-server 为114.114.114.114，前20个地址不参与分配,第一个地址为网关地址。 |
| set08#2-17 | 总公司交换机上开启dhcp server 为无线用户分配ip地址，地址租约时间为10小时，dns-server 为114.114.114.114，前20个地址不参与分配,第一个地址为网关地址。 |

## 实现要点与手册依据

- 手册：`manual 3.14.2` [DHCP 服务器配置](../../manual/ch03/3.14.2-DHCP-服务器配置.md)。
- 规则文件：`core_03_l3.json`；处理器：`handlers.py:_handle_dhcp_network`, `handlers.py:_handle_dhcp_default_router`, `handlers.py:_handle_dhcp_option`, `handlers.py:_sync_dhcp_bindings`；测试：`test_simulator.py`。
- `ip dhcp pool <name>` → `network`/`default-router`/`dns-server`/`lease`/`option`；排除地址用全局 `ip dhcp excluded-address`。
- DHCP 中继（手册 3.14.3）：`service dhcp`、`ip forward-protocol udp bootps`、接口 `ip helper-address <ip>` 已实现（set01#2-45 的 SW 侧，由 `test_set01_sw.py` 覆盖）。
- 本 pattern 只覆盖 IPv4 地址池；题面中的 IPv6 DHCP Server/RA（set01/03/05/07/09/10）归入 `ipv6-addressing`（partial）。

## 验收点（show 回显、状态字段）

- `show ip dhcp binding`、`show running-config` 显示地址池参数；租约/网关/DNS 与本套题面一致。

## 覆盖与缺口

- 状态：**implemented**；涉及 4 套。
- 溯源：`set02#2-18`、`set04#2-17`、`set06#2-18`、`set08#2-17`。
