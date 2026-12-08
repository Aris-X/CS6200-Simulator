---
id: multicast-igmp
device: SW
manual: 5.10.2
rules: ["05_system.json"]
handlers: []
tests: []
sets: ["set10#2-49", "set10#2-50"]
status: partial
---

# pattern: multicast-igmp

## 典型题面（原文）

### set10#2-49

> SW、AC运行静态组播路由和因特网组管理协议第二版本；总公司办公段和分公司办公段启用组播协议，总公司采用三层组播，使用密集模式，分公司采用二层组播。

### set10#2-50

> PC1启用组播，使用VLC工具串流播放视频文件1.mpg，组地址228.10.10.10，端口：1234，实现PC2可以通过组播查看视频播放。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set10#2-49 | SW、AC运行静态组播路由和因特网组管理协议第二版本；总公司办公段和分公司办公段启用组播协议，总公司采用三层组播，使用密集模式，分公司采用二层组播。 |
| set10#2-50 | PC1启用组播，使用VLC工具串流播放视频文件1.mpg，组地址228.10.10.10，端口：1234，实现PC2可以通过组播查看视频播放。 |

## 实现要点与手册依据

- 手册：`manual 5.10.2` [IGMP Snooping 配置任务](../../manual/ch05/5.10.2-IGMP-Snooping-配置任务.md)。
- 规则文件：`05_system.json`；处理器：无；测试：无。
- set10 要求 SW/AC 运行静态组播路由 + IGMPv2，总公司 PIM-DM、分公司 IGMP Snooping。
- 当前 `05_system.json` 有 PIM/组播 VLAN 规则，但没有对应状态处理器与测试；三层组播转发无法验收。

## 验收点（show 回显、状态字段）

- 目标能力：`show ip igmp groups`/`show ip mroute`；当前只能做配置存在性检查。

## 覆盖与缺口

- 状态：**partial**；涉及 2 套。
- 溯源：`set10#2-49`、`set10#2-50`。
