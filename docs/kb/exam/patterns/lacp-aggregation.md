---
id: lacp-aggregation
device: SW
manual: 2.7.4
rules: ["core_02_l2.json"]
handlers: ["handlers.py:_handle_global_port_group", "handlers.py:_handle_if_port_group_member", "handlers.py:_handle_if_lacp_timeout", "handlers.py:_handle_if_lacp_priority"]
tests: ["test_simulator.py"]
sets: ["set02#T08", "set04#T08", "set06#T08", "set08#T08"]
status: implemented
---

# pattern: lacp-aggregation

## 典型题面（原文）

### set02#T08

> 尽可能加大上海总公司核心和出口之间带宽，端口模式采用lacp模式。

### set04#T08

> 尽可能加大上海总公司核心和出口之间带宽，端口模式采用lacp模式。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set02#T08 | 尽可能加大上海总公司核心和出口之间带宽，端口模式采用lacp模式。 |
| set04#T08 | 尽可能加大上海总公司核心和出口之间带宽，端口模式采用lacp模式。 |
| set06#T08 | 尽可能加大上海总公司核心和出口之间带宽，端口模式采用lacp模式。 |
| set08#T08 | 尽可能加大上海总公司核心和出口之间带宽，端口模式采用lacp模式。 |

## 实现要点与手册依据

- 手册：`manual 2.7.4` [Port Channel 配置任务序列](../../manual/ch02/2.7.4-Port-Channel-配置任务序列.md)。
- 规则文件：`core_02_l2.json`；处理器：`handlers.py:_handle_global_port_group`, `handlers.py:_handle_if_port_group_member`, `handlers.py:_handle_if_lacp_timeout`, `handlers.py:_handle_if_lacp_priority`；测试：`test_simulator.py`。
- `port-group <id> mode active` 创建聚合组，接口下 `port-group <id>` 加入；成员口模式需一致。
- 题面只写“采用 lacp 模式”，组号/成员口需按本套拓扑与 IP 表确定，不要照抄他套。

## 验收点（show 回显、状态字段）

- `show port-group` 显示成员口与 LACP 模式；Port-Channel 的 trunk 放行列表正确。

## 覆盖与缺口

- 状态：**implemented**；涉及 4 套。
- 溯源：`set02#T08`、`set04#T08`、`set06#T08`、`set08#T08`。
