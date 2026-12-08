# 赛题覆盖矩阵（pattern × 10 套）

> 一行一个 pattern；单元格是题号（`2-6` 等，即“任务号-题号”），`—` 表示该套未出现该需求。
> 只有 `device: SW` 进入实现范围；FW/AC/BC/WAF 的 pattern 标 `out-of-scope`，只做索引。

| pattern | device | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [`vlan-access`](patterns/vlan-access.md) | SW | [1-2](sets/set01/tasks.md) | [1-2](sets/set02/tasks.md) | [1-2](sets/set03/tasks.md) | [1-2](sets/set04/tasks.md) | [1-2](sets/set05/tasks.md) | [1-2](sets/set06/tasks.md) | [1-2](sets/set07/tasks.md) | [1-2](sets/set08/tasks.md) | [1-2](sets/set09/tasks.md) | [1-2](sets/set10/tasks.md) | implemented |
| [`mstp-load-balancing`](patterns/mstp-load-balancing.md) | SW | [2-4](sets/set01/tasks.md) | — | [2-4](sets/set03/tasks.md) | — | [2-4](sets/set05/tasks.md) | — | [2-4](sets/set07/tasks.md) | — | [2-4](sets/set09/tasks.md) | — | implemented |
| [`port-security`](patterns/port-security.md) | SW | [2-5](sets/set01/tasks.md) | — | [2-5](sets/set03/tasks.md) | — | [2-5](sets/set05/tasks.md) | — | [2-5](sets/set07/tasks.md) | — | [2-5](sets/set09/tasks.md) | [2-4](sets/set10/tasks.md) | implemented |
| [`loop-detection`](patterns/loop-detection.md) | SW | [2-9](sets/set01/tasks.md) | [2-11](sets/set02/tasks.md) | [2-10](sets/set03/tasks.md) | [2-10](sets/set04/tasks.md) | [2-10](sets/set05/tasks.md) | [2-11](sets/set06/tasks.md) | [2-9](sets/set07/tasks.md) | [2-10](sets/set08/tasks.md) | [2-10](sets/set09/tasks.md) | [2-8](sets/set10/tasks.md) | implemented |
| [`qos-http-policing`](patterns/qos-http-policing.md) | SW | [2-6](sets/set01/tasks.md) | — | [2-6](sets/set03/tasks.md) | — | [2-6](sets/set05/tasks.md) | — | [2-6](sets/set07/tasks.md) | — | [2-6](sets/set09/tasks.md) | — | implemented |
| [`qos-subnet-policing`](patterns/qos-subnet-policing.md) | SW | — | — | — | — | — | — | — | — | — | [2-5](sets/set10/tasks.md) | implemented |
| [`flow-redirect`](patterns/flow-redirect.md) | SW | [2-7](sets/set01/tasks.md) | — | [2-7](sets/set03/tasks.md) | — | [2-7](sets/set05/tasks.md) | — | [2-7](sets/set07/tasks.md) | — | [2-7](sets/set09/tasks.md) | [2-6](sets/set10/tasks.md) | implemented |
| [`lacp-aggregation`](patterns/lacp-aggregation.md) | SW | — | [2-3](sets/set02/tasks.md) | — | [2-3](sets/set04/tasks.md) | — | [2-3](sets/set06/tasks.md) | — | [2-3](sets/set08/tasks.md) | — | — | implemented |
| [`traffic-mirroring`](patterns/traffic-mirroring.md) | SW | [2-42](sets/set01/tasks.md) | [2-2](sets/set02/tasks.md) | [2-43](sets/set03/tasks.md) | [2-2](sets/set04/tasks.md) | [2-43](sets/set05/tasks.md) | [2-2](sets/set06/tasks.md) | [2-42](sets/set07/tasks.md) | [2-2](sets/set08/tasks.md) | [2-43](sets/set09/tasks.md) | — | implemented |
| [`acl-filtering`](patterns/acl-filtering.md) | SW | [2-5](sets/set01/tasks.md) | [2-20](sets/set02/tasks.md) | [2-5](sets/set03/tasks.md) | [2-19](sets/set04/tasks.md) | [2-5](sets/set05/tasks.md) | [2-20](sets/set06/tasks.md) | [2-5](sets/set07/tasks.md) | [2-19](sets/set08/tasks.md) | [2-5](sets/set09/tasks.md) | — | implemented |
| [`dhcp-server`](patterns/dhcp-server.md) | SW | — | [2-18](sets/set02/tasks.md) | — | [2-17](sets/set04/tasks.md) | — | [2-18](sets/set06/tasks.md) | — | [2-17](sets/set08/tasks.md) | — | — | implemented |
| [`ospf-routing`](patterns/ospf-routing.md) | SW | [2-15](sets/set01/tasks.md) | [2-16](sets/set02/tasks.md) | [2-16](sets/set03/tasks.md) | [2-15](sets/set04/tasks.md) | [2-16](sets/set05/tasks.md) | [2-16](sets/set06/tasks.md) | [2-15](sets/set07/tasks.md) | [2-15](sets/set08/tasks.md) | [2-16](sets/set09/tasks.md) | [2-14](sets/set10/tasks.md) | implemented |
| [`snmp-v3`](patterns/snmp-v3.md) | SW | [2-11](sets/set01/tasks.md) | [2-22](sets/set02/tasks.md) | [2-12](sets/set03/tasks.md) | [2-21](sets/set04/tasks.md) | [2-12](sets/set05/tasks.md) | [2-22](sets/set06/tasks.md) | [2-11](sets/set07/tasks.md) | [2-21](sets/set08/tasks.md) | [2-12](sets/set09/tasks.md) | [2-17](sets/set10/tasks.md) | implemented |
| [`ipv6-addressing`](patterns/ipv6-addressing.md) | SW | [2-13](sets/set01/tasks.md) | [2-14](sets/set02/tasks.md) | [2-14](sets/set03/tasks.md) | [2-13](sets/set04/tasks.md) | [2-14](sets/set05/tasks.md) | [2-14](sets/set06/tasks.md) | [2-13](sets/set07/tasks.md) | [2-13](sets/set08/tasks.md) | [2-14](sets/set09/tasks.md) | [2-12](sets/set10/tasks.md) | implemented |
| [`port-rate-limit`](patterns/port-rate-limit.md) | SW | [2-17](sets/set01/tasks.md) | [2-19](sets/set02/tasks.md) | [2-18](sets/set03/tasks.md) | [2-18](sets/set04/tasks.md) | [2-18](sets/set05/tasks.md) | [2-19](sets/set06/tasks.md) | [2-17](sets/set07/tasks.md) | [2-18](sets/set08/tasks.md) | [2-18](sets/set09/tasks.md) | [2-16](sets/set10/tasks.md) | implemented |
| [`vrf-isolation`](patterns/vrf-isolation.md) | SW | [2-8](sets/set01/tasks.md) | [2-9](sets/set02/tasks.md) | [2-8](sets/set03/tasks.md) | [2-9](sets/set04/tasks.md) | [2-8](sets/set05/tasks.md) | [2-9](sets/set06/tasks.md) | [2-8](sets/set07/tasks.md) | [2-9](sets/set08/tasks.md) | [2-8](sets/set09/tasks.md) | [2-7](sets/set10/tasks.md) | implemented |
| [`arp-security`](patterns/arp-security.md) | SW | [2-9](sets/set01/tasks.md) | [2-8](sets/set02/tasks.md) | [2-10](sets/set03/tasks.md) | [2-8](sets/set04/tasks.md) | [2-10](sets/set05/tasks.md) | [2-8](sets/set06/tasks.md) | [2-9](sets/set07/tasks.md) | [2-8](sets/set08/tasks.md) | [2-10](sets/set09/tasks.md) | [2-8](sets/set10/tasks.md) | implemented |
| [`multicast-igmp`](patterns/multicast-igmp.md) | SW | — | — | — | — | — | — | — | — | — | [2-49](sets/set10/tasks.md) | partial |
| [`fw-security-policy`](patterns/fw-security-policy.md) | FW | [2-19](sets/set01/tasks.md) | [2-23](sets/set02/tasks.md) | [2-21](sets/set03/tasks.md) | [2-22](sets/set04/tasks.md) | [2-21](sets/set05/tasks.md) | [2-23](sets/set06/tasks.md) | [2-19](sets/set07/tasks.md) | [2-22](sets/set08/tasks.md) | [2-21](sets/set09/tasks.md) | [2-20](sets/set10/tasks.md) | out-of-scope |
| [`ac-wireless`](patterns/ac-wireless.md) | AC | [2-46](sets/set01/tasks.md) | [2-47](sets/set02/tasks.md) | [2-47](sets/set03/tasks.md) | [2-46](sets/set04/tasks.md) | [2-47](sets/set05/tasks.md) | [2-47](sets/set06/tasks.md) | [2-46](sets/set07/tasks.md) | [2-46](sets/set08/tasks.md) | [2-47](sets/set09/tasks.md) | [2-43](sets/set10/tasks.md) | out-of-scope |
| [`bc-egress-nat`](patterns/bc-egress-nat.md) | BC | [2-26](sets/set01/tasks.md) | [2-30](sets/set02/tasks.md) | [2-27](sets/set03/tasks.md) | [2-29](sets/set04/tasks.md) | [2-27](sets/set05/tasks.md) | [2-30](sets/set06/tasks.md) | [2-26](sets/set07/tasks.md) | [2-29](sets/set08/tasks.md) | [2-27](sets/set09/tasks.md) | [2-25](sets/set10/tasks.md) | out-of-scope |
| [`waf-web-protection`](patterns/waf-web-protection.md) | WAF | [2-37](sets/set01/tasks.md) | [2-42](sets/set02/tasks.md) | [2-38](sets/set03/tasks.md) | [2-41](sets/set04/tasks.md) | [2-38](sets/set05/tasks.md) | [2-42](sets/set06/tasks.md) | [2-37](sets/set07/tasks.md) | [2-41](sets/set08/tasks.md) | [2-38](sets/set09/tasks.md) | [2-37](sets/set10/tasks.md) | out-of-scope |

## 统计

- 已实现（implemented）：17
- 部分实现（partial）：1（multicast-igmp）
- 未实现（missing）：0
- 范围外（out-of-scope）：4
- 合计：22 个 pattern；SW 范围内 18 个。
- 2026-12-03：为 set01 SW 题目补齐镜像、SNMPv3、rate-violation、ARP GUARD、DHCP Snooping、
  IPv6 RA/DHCPv6、OSPFv3、OSPF MD5 认证；由 `tests/test_set01_sw.py` 回放 `set01-sw.md` 锁定。

## 范围外说明

- FW / AC / BC / WAF 的题面很多，但本项目只模拟 CS6200 交换机；这些 pattern 只用于回答“该套还考了什么”，不驱动 `cs6200/` 开发。
- 需要完整设备答案时，应查对应厂商手册，不能拿 CS6200 手册硬套。
- set01 模块一的 1-1/1-3/1-4/1-5 分别是 FW/AC/BC/WAF 的“名称 + 接口 IP”，不属于交换机题目；
  地址核对表见 `answers/set01-device-basics.md`，CLI 需对应厂商手册（本仓库未收录）。
