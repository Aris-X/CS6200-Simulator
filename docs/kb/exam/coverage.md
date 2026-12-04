# 赛题覆盖矩阵（pattern × 10 套）

> 一行一个 pattern；单元格是题号（`T11` 等），`—` 表示该套未出现该需求。
> 只有 `device: SW` 进入实现范围；FW/AC/BC/WAF 的 pattern 标 `out-of-scope`，只做索引。

| pattern | device | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| [`vlan-access`](patterns/vlan-access.md) | SW | [T02](sets/set01/tasks.md) | [T02](sets/set02/tasks.md) | [T02](sets/set03/tasks.md) | [T02](sets/set04/tasks.md) | [T02](sets/set05/tasks.md) | [T02](sets/set06/tasks.md) | [T02](sets/set07/tasks.md) | [T02](sets/set08/tasks.md) | [T02](sets/set09/tasks.md) | [T02](sets/set10/tasks.md) | implemented |
| [`mstp-load-balancing`](patterns/mstp-load-balancing.md) | SW | [T09](sets/set01/tasks.md) | — | [T09](sets/set03/tasks.md) | — | [T09](sets/set05/tasks.md) | — | [T09](sets/set07/tasks.md) | — | [T09](sets/set09/tasks.md) | — | implemented |
| [`port-security`](patterns/port-security.md) | SW | [T10](sets/set01/tasks.md) | — | [T10](sets/set03/tasks.md) | — | [T10](sets/set05/tasks.md) | — | [T10](sets/set07/tasks.md) | — | [T10](sets/set09/tasks.md) | [T09](sets/set10/tasks.md) | implemented |
| [`loop-detection`](patterns/loop-detection.md) | SW | [T14](sets/set01/tasks.md) | [T16](sets/set02/tasks.md) | [T15](sets/set03/tasks.md) | [T15](sets/set04/tasks.md) | [T15](sets/set05/tasks.md) | [T16](sets/set06/tasks.md) | [T14](sets/set07/tasks.md) | [T15](sets/set08/tasks.md) | [T15](sets/set09/tasks.md) | [T13](sets/set10/tasks.md) | implemented |
| [`qos-http-policing`](patterns/qos-http-policing.md) | SW | [T11](sets/set01/tasks.md) | — | [T11](sets/set03/tasks.md) | — | [T11](sets/set05/tasks.md) | — | [T11](sets/set07/tasks.md) | — | [T11](sets/set09/tasks.md) | — | implemented |
| [`qos-subnet-policing`](patterns/qos-subnet-policing.md) | SW | — | — | — | — | — | — | — | — | — | [T10](sets/set10/tasks.md) | implemented |
| [`flow-redirect`](patterns/flow-redirect.md) | SW | [T12](sets/set01/tasks.md) | — | [T12](sets/set03/tasks.md) | — | [T12](sets/set05/tasks.md) | — | [T12](sets/set07/tasks.md) | — | [T12](sets/set09/tasks.md) | [T11](sets/set10/tasks.md) | implemented |
| [`lacp-aggregation`](patterns/lacp-aggregation.md) | SW | — | [T08](sets/set02/tasks.md) | — | [T08](sets/set04/tasks.md) | — | [T08](sets/set06/tasks.md) | — | [T08](sets/set08/tasks.md) | — | — | implemented |
| [`traffic-mirroring`](patterns/traffic-mirroring.md) | SW | [T47](sets/set01/tasks.md) | [T07](sets/set02/tasks.md) | [T48](sets/set03/tasks.md) | [T07](sets/set04/tasks.md) | [T48](sets/set05/tasks.md) | [T07](sets/set06/tasks.md) | [T47](sets/set07/tasks.md) | [T07](sets/set08/tasks.md) | [T48](sets/set09/tasks.md) | — | implemented |
| [`acl-filtering`](patterns/acl-filtering.md) | SW | [T10](sets/set01/tasks.md) | [T25](sets/set02/tasks.md) | [T10](sets/set03/tasks.md) | [T24](sets/set04/tasks.md) | [T10](sets/set05/tasks.md) | [T25](sets/set06/tasks.md) | [T10](sets/set07/tasks.md) | [T24](sets/set08/tasks.md) | [T10](sets/set09/tasks.md) | — | implemented |
| [`dhcp-server`](patterns/dhcp-server.md) | SW | — | [T23](sets/set02/tasks.md) | — | [T22](sets/set04/tasks.md) | — | [T23](sets/set06/tasks.md) | — | [T22](sets/set08/tasks.md) | — | — | implemented |
| [`ospf-routing`](patterns/ospf-routing.md) | SW | [T20](sets/set01/tasks.md) | [T21](sets/set02/tasks.md) | [T21](sets/set03/tasks.md) | [T20](sets/set04/tasks.md) | [T21](sets/set05/tasks.md) | [T21](sets/set06/tasks.md) | [T20](sets/set07/tasks.md) | [T20](sets/set08/tasks.md) | [T21](sets/set09/tasks.md) | [T19](sets/set10/tasks.md) | implemented |
| [`snmp-v3`](patterns/snmp-v3.md) | SW | [T16](sets/set01/tasks.md) | [T27](sets/set02/tasks.md) | [T17](sets/set03/tasks.md) | [T26](sets/set04/tasks.md) | [T17](sets/set05/tasks.md) | [T27](sets/set06/tasks.md) | [T16](sets/set07/tasks.md) | [T26](sets/set08/tasks.md) | [T17](sets/set09/tasks.md) | [T22](sets/set10/tasks.md) | implemented |
| [`ipv6-addressing`](patterns/ipv6-addressing.md) | SW | [T18](sets/set01/tasks.md) | [T19](sets/set02/tasks.md) | [T19](sets/set03/tasks.md) | [T18](sets/set04/tasks.md) | [T19](sets/set05/tasks.md) | [T19](sets/set06/tasks.md) | [T18](sets/set07/tasks.md) | [T18](sets/set08/tasks.md) | [T19](sets/set09/tasks.md) | [T17](sets/set10/tasks.md) | implemented |
| [`port-rate-limit`](patterns/port-rate-limit.md) | SW | [T22](sets/set01/tasks.md) | [T24](sets/set02/tasks.md) | [T23](sets/set03/tasks.md) | [T23](sets/set04/tasks.md) | [T23](sets/set05/tasks.md) | [T24](sets/set06/tasks.md) | [T22](sets/set07/tasks.md) | [T23](sets/set08/tasks.md) | [T23](sets/set09/tasks.md) | [T21](sets/set10/tasks.md) | implemented |
| [`vrf-isolation`](patterns/vrf-isolation.md) | SW | [T13](sets/set01/tasks.md) | [T14](sets/set02/tasks.md) | [T13](sets/set03/tasks.md) | [T14](sets/set04/tasks.md) | [T13](sets/set05/tasks.md) | [T14](sets/set06/tasks.md) | [T13](sets/set07/tasks.md) | [T14](sets/set08/tasks.md) | [T13](sets/set09/tasks.md) | [T12](sets/set10/tasks.md) | implemented |
| [`arp-security`](patterns/arp-security.md) | SW | [T14](sets/set01/tasks.md) | [T13](sets/set02/tasks.md) | [T15](sets/set03/tasks.md) | [T13](sets/set04/tasks.md) | [T15](sets/set05/tasks.md) | [T13](sets/set06/tasks.md) | [T14](sets/set07/tasks.md) | [T13](sets/set08/tasks.md) | [T15](sets/set09/tasks.md) | [T13](sets/set10/tasks.md) | implemented |
| [`multicast-igmp`](patterns/multicast-igmp.md) | SW | — | — | — | — | — | — | — | — | — | [T54](sets/set10/tasks.md) | partial |
| [`fw-security-policy`](patterns/fw-security-policy.md) | FW | [T24](sets/set01/tasks.md) | [T28](sets/set02/tasks.md) | [T26](sets/set03/tasks.md) | [T27](sets/set04/tasks.md) | [T26](sets/set05/tasks.md) | [T28](sets/set06/tasks.md) | [T24](sets/set07/tasks.md) | [T27](sets/set08/tasks.md) | [T26](sets/set09/tasks.md) | [T25](sets/set10/tasks.md) | out-of-scope |
| [`ac-wireless`](patterns/ac-wireless.md) | AC | [T51](sets/set01/tasks.md) | [T52](sets/set02/tasks.md) | [T52](sets/set03/tasks.md) | [T51](sets/set04/tasks.md) | [T52](sets/set05/tasks.md) | [T52](sets/set06/tasks.md) | [T51](sets/set07/tasks.md) | [T51](sets/set08/tasks.md) | [T52](sets/set09/tasks.md) | [T48](sets/set10/tasks.md) | out-of-scope |
| [`bc-egress-nat`](patterns/bc-egress-nat.md) | BC | [T31](sets/set01/tasks.md) | [T35](sets/set02/tasks.md) | [T32](sets/set03/tasks.md) | [T34](sets/set04/tasks.md) | [T32](sets/set05/tasks.md) | [T35](sets/set06/tasks.md) | [T31](sets/set07/tasks.md) | [T34](sets/set08/tasks.md) | [T32](sets/set09/tasks.md) | [T30](sets/set10/tasks.md) | out-of-scope |
| [`waf-web-protection`](patterns/waf-web-protection.md) | WAF | [T42](sets/set01/tasks.md) | [T47](sets/set02/tasks.md) | [T43](sets/set03/tasks.md) | [T46](sets/set04/tasks.md) | [T43](sets/set05/tasks.md) | [T47](sets/set06/tasks.md) | [T42](sets/set07/tasks.md) | [T46](sets/set08/tasks.md) | [T43](sets/set09/tasks.md) | [T42](sets/set10/tasks.md) | out-of-scope |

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
- set01 模块一的 T01/T03/T04/T05 分别是 FW/AC/BC/WAF 的“名称 + 接口 IP”，不属于交换机题目；
  地址核对表见 `answers/set01-device-basics.md`，CLI 需对应厂商手册（本仓库未收录）。
