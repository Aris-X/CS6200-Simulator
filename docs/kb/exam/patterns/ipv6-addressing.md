---
id: ipv6-addressing
device: SW
manual: 3.2.2
rules: ["core_03_l3.json", "03_system.json"]
handlers: ["handlers.py:_handle_if_ipv6_address", "handlers.py:_handle_if_ipv6_enable", "handlers.py:_handle_ipv6_enable", "handlers.py:_handle_if_ipv6_nd", "handlers.py:_handle_ipv6_dhcp_service", "handlers.py:_handle_dhcpv6_pool_command", "handlers.py:_handle_if_ipv6_dhcp_server"]
tests: ["test_001sw.py", "test_loopback.py", "test_set01_sw.py"]
sets: ["set01#2-13", "set02#2-14", "set03#2-14", "set04#2-13", "set05#2-14", "set06#2-14", "set07#2-13", "set08#2-13", "set09#2-14", "set10#2-12"]
status: implemented
---

# pattern: ipv6-addressing

## 典型题面（原文）

### set01#2-13

> 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能。

### set02#2-14

> 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能，ipv6地址范围2001:da8:192:168:31:1::2-2001:da8:192:168:31:1::100。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#2-13 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能。 |
| set02#2-14 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能，ipv6地址范围2001:da8:192:168:31:1::2-2001:da8:19… |
| set03#2-14 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能。 |
| set04#2-13 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能，ipv6地址范围2001:da8:192:168:31:1::2-2001:da8:19… |
| set05#2-14 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能。 |
| set06#2-14 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能，ipv6地址范围2001:da8:192:168:31:1::2-2001:da8:19… |
| set07#2-13 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能。 |
| set08#2-13 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能，ipv6地址范围2001:da8:192:168:31:1::2-2001:da8:19… |
| set09#2-14 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能。 |
| set10#2-12 | 在总公司核心交换机SW配置IPv6地址，开启路由公告功能，路由器公告的生存期为2小时，确保销售部门的IPv6终端可以通过DHCP SERVER 获取IPv6地址，在SW上开启IPV6 dhcp server功能，ipv6地址范围2001:da8:50::2-2001:da8:50::100。 |

## 实现要点与手册依据

- 手册：`manual 3.2.2` [IP 配置](../../manual/ch03/3.2.2-IP-配置.md)。
- 规则文件：`core_03_l3.json`, `03_system.json`；处理器：`handlers.py:_handle_if_ipv6_address`, `handlers.py:_handle_if_ipv6_enable`, `handlers.py:_handle_ipv6_enable`；测试：`test_001sw.py`, `test_loopback.py`。
- 接口 `ipv6 enable` + `ipv6 address <prefix>/<len>`；SVI/物理口/Loopback 都按本套 `ipv6-plan.md`。
- RA：`ipv6 nd ra-lifetime / min-ra-interval / max-ra-interval / prefix / managed-config-flag / other-config-flag / suppress-ra / ra-mtu / ra-hoplimit / reachable-time / retrans-timer / ns-interval / dad attempts` 已实现。
- DHCPv6 服务器：`service dhcpv6`、`ipv6 dhcp pool`、`network-address / dns-server / domain-name / excluded-address / lifetime`、接口 `ipv6 dhcp server <pool>` 已实现；DHCPv6 中继（手册 14.1.3）尚未覆盖，属残余缺口。

## 验收点（show 回显、状态字段）

- `show ipv6 interface`/`show running-config` 显示地址、RA 参数、DHCPv6 池与接口绑定；已由 `test_set01_sw.py`（set01#2-13：RA lifetime 7200、POOLv6-50、DNS 2400:3200::1、排除网关）覆盖。

## 覆盖与缺口

- 状态：**implemented**（RA + DHCPv6 服务器；DHCPv6 中继未覆盖）；涉及 10 套。
- 溯源：`set01#2-13`、`set02#2-14`、`set03#2-14`、`set04#2-13`、`set05#2-14`、`set06#2-14`、`set07#2-13`、`set08#2-13`、`set09#2-14`、`set10#2-12`。
