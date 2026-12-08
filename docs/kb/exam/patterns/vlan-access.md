---
id: vlan-access
device: SW
manual: 2.13.2
rules: ["core_02_l2.json"]
handlers: ["handlers.py:_handle_vlan_create", "handlers.py:_handle_vlan_name", "handlers.py:_handle_switchport_mode", "handlers.py:_handle_switchport_access_vlan"]
tests: ["test_simulator.py"]
sets: ["set01#1-2", "set02#1-2", "set03#1-2", "set04#1-2", "set05#1-2", "set06#1-2", "set07#1-2", "set08#1-2", "set09#1-2", "set10#1-2"]
status: implemented
---

# pattern: vlan-access

## 典型题面（原文）

### set01#1-2

> 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。

### set02#1-2

> 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。 |
| set02#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。 |
| set03#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。 |
| set04#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。 |
| set05#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。 |
| set06#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。 |
| set07#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。 |
| set08#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。 |
| set09#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。 |
| set10#1-2 | 根据网络拓扑图所示，按照IP地址参数表，对SW的名称进行配置，创建VLAN并将相应接口划入VLAN。设备名称根据网络拓扑图所示配置；（16分） |

## 实现要点与手册依据

- 手册：`manual 2.13.2` [VLAN 的配置任务序列](../../manual/ch02/2.13.2-VLAN-的配置任务序列.md)。
- 规则文件：`core_02_l2.json`；处理器：`handlers.py:_handle_vlan_create`, `handlers.py:_handle_vlan_name`, `handlers.py:_handle_switchport_mode`, `handlers.py:_handle_switchport_access_vlan`；测试：`test_simulator.py`。
- 手工创建 VLAN、命名、把 access/trunk 端口划入 VLAN；VLAN 号 1–4094，vlan 1 为缺省 VLAN。
- trunk 放行列表用 `switchport trunk allowed vlan`；不要套用其他套的 VLAN 号，先看本套 `ip-plan.md`/`vlan-plan.md`。

## 验收点（show 回显、状态字段）

- `show vlan` 能看到 VLAN 与端口归属；`show running-config` 有 `vlan <id>` / `switchport access vlan <id>`。
- 端口模式与 VLAN 号必须与本套 IP 规划表一致。

## 覆盖与缺口

- 状态：**implemented**；涉及 10 套。
- 溯源：`set01#1-2`、`set02#1-2`、`set03#1-2`、`set04#1-2`、`set05#1-2`、`set06#1-2`、`set07#1-2`、`set08#1-2`、`set09#1-2`、`set10#1-2`。
