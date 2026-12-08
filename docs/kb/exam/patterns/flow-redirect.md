---
id: flow-redirect
device: SW
manual: 6.13.2
rules: ["core_06_redirect.json"]
handlers: ["handlers.py:_handle_redirect_access_group", "handlers.py:_handle_redirect_match_vlan", "handlers.py:_handle_port_redirect", "handlers.py:_handle_vlan_redirect_maximum"]
tests: ["test_redirect.py"]
sets: ["set01#2-7", "set03#2-7", "set05#2-7", "set07#2-7", "set09#2-7", "set10#2-6"]
status: implemented
---

# pattern: flow-redirect

## 典型题面（原文）

### set01#2-7

> 在SW上配置将8端口收到的源IP为10.0.41.111的帧重定向到9端口，即从8端口收到的源IP为10.0.41.111的帧通过9端口转发出去。

### set03#2-7

> 在SW上配置将8端口收到的源IP为10.0.41.111的帧重定向到9端口，即从8端口收到的源IP为10.0.41.111的帧通过9端口转发出去。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#2-7 | 在SW上配置将8端口收到的源IP为10.0.41.111的帧重定向到9端口，即从8端口收到的源IP为10.0.41.111的帧通过9端口转发出去。 |
| set03#2-7 | 在SW上配置将8端口收到的源IP为10.0.41.111的帧重定向到9端口，即从8端口收到的源IP为10.0.41.111的帧通过9端口转发出去。 |
| set05#2-7 | 在SW上配置将8端口收到的源IP为10.0.41.111的帧重定向到9端口，即从8端口收到的源IP为10.0.41.111的帧通过9端口转发出去。 |
| set07#2-7 | 在SW上配置将8端口收到的源IP为10.0.41.111的帧重定向到9端口，即从8端口收到的源IP为10.0.41.111的帧通过9端口转发出去。 |
| set09#2-7 | 在SW上配置将8端口收到的源IP为10.0.41.111的帧重定向到9端口，即从8端口收到的源IP为10.0.41.111的帧通过9端口转发出去。 |
| set10#2-6 | 在SW上配置将8端口收到的源IP为20.1.41.111的帧重定向到9端口，即从8端口收到的源IP为20.1.41.111的帧通过9端口转发出去。 |

## 实现要点与手册依据

- 手册：`manual 6.13.2` [基于流的重定向配置任务序列](../../manual/ch06/6.13.2-基于流的重定向配置任务序列.md)。
- 规则文件：`core_06_redirect.json`；处理器：`handlers.py:_handle_redirect_access_group`, `handlers.py:_handle_redirect_match_vlan`, `handlers.py:_handle_port_redirect`, `handlers.py:_handle_vlan_redirect_maximum`；测试：`test_redirect.py`。
- ACL 必须先 permit 目标源 IP；再 `access-group <acl> redirect to interface ethernet <if>`。
- 约束：ACL 不能带 time-range/端口范围；同源口只能一个目的口；跨 VLAN 会告警；仅入方向。

## 验收点（show 回显、状态字段）

- `show flow-based-redirect` 显示源端口、ACL、目的端口；`show running-config` 有 access-group redirect 行。

## 覆盖与缺口

- 状态：**implemented**；涉及 6 套。
- 溯源：`set01#2-7`、`set03#2-7`、`set05#2-7`、`set07#2-7`、`set09#2-7`、`set10#2-6`。
