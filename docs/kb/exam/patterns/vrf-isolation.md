---
id: vrf-isolation
device: SW
manual: 3.1.2
rules: ["03_system.json"]
handlers: ["handlers.py:_handle_if_vrf_forwarding", "handlers.py:_handle_vrf_rd", "handlers.py:_handle_vrf_rt"]
tests: ["test_vrf.py"]
sets: ["set01#2-8", "set02#2-9", "set03#2-8", "set04#2-9", "set05#2-8", "set06#2-9", "set07#2-8", "set08#2-9", "set09#2-8", "set10#2-7"]
status: implemented
---

# pattern: vrf-isolation

## 典型题面（原文）

### set01#2-8

> 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。

### set02#2-9

> 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#2-8 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |
| set02#2-9 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |
| set03#2-8 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |
| set04#2-9 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |
| set05#2-8 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |
| set06#2-9 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |
| set07#2-8 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |
| set08#2-9 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |
| set09#2-8 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |
| set10#2-7 | 总公司SW交换机模拟因特网交换机，通过某种技术实现本地路由和因特网路由进行隔离，因特网路由实例名internet。 |

## 实现要点与手册依据

- 手册：`manual 3.1.2` [三层接口配置](../../manual/ch03/3.1.2-三层接口配置.md)。
- 规则文件：`03_system.json`；处理器：`handlers.py:_handle_if_vrf_forwarding`, `handlers.py:_handle_vrf_rd`, `handlers.py:_handle_vrf_rt`；测试：`test_vrf.py`。
- `ip vrf <name>` 创建实例，接口 `ip vrf forwarding <name>` 绑定；路由实例名按本套题面（internet / SW / CW）。
- 题面还涉及财务 VPN 实例与 RIP/静态路由，见 `ospf-routing` 与各套 `tasks.md`。

## 验收点（show 回显、状态字段）

- `show ip vrf`、`show running-config` 显示实例与接口绑定；`show ip route vrf <name>` 路由表隔离。

## 覆盖与缺口

- 状态：**implemented**；涉及 10 套。
- 溯源：`set01#2-8`、`set02#2-9`、`set03#2-8`、`set04#2-9`、`set05#2-8`、`set06#2-9`、`set07#2-8`、`set08#2-9`、`set09#2-8`、`set10#2-7`。
