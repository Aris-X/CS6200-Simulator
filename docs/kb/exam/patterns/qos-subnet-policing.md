---
id: qos-subnet-policing
device: SW
manual: 6.12.1
rules: ["core_05_qos.json"]
handlers: ["handlers.py:_handle_qos_class_map_create", "handlers.py:_handle_qos_class_map_match", "handlers.py:_handle_qos_policy_map_create", "handlers.py:_handle_qos_policy_map_class", "handlers.py:_handle_qos_policy", "handlers.py:_handle_qos_if_service_policy"]
tests: ["test_qos.py"]
sets: ["set10#2-5"]
status: implemented
---

# pattern: qos-subnet-policing

## 典型题面（原文）

### set10#2-5

> 总公司核心交换机端口ethernet1/0/6上，将属于网段20.1.41.0内的报文带宽限制为10M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set10#2-5 | 总公司核心交换机端口ethernet1/0/6上，将属于网段20.1.41.0内的报文带宽限制为10M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。 |

## 实现要点与手册依据

- 手册：`manual 6.12.1` [QoS](../../manual/ch06/6.12.1-QoS.md)。
- 规则文件：`core_05_qos.json`；处理器：`handlers.py:_handle_qos_class_map_create`, `handlers.py:_handle_qos_class_map_match`, `handlers.py:_handle_qos_policy_map_create`, `handlers.py:_handle_qos_policy_map_class`, `handlers.py:_handle_qos_policy`, `handlers.py:_handle_qos_if_service_policy`；测试：`test_qos.py`。
- 按源/目的网段匹配（ACL）→ class-map → policy-map → 端口入方向绑定；set10 的网段为 20.1.41.0。
- 题面给 10M 比特/秒、4M 字节，分别换算为 10000 kbit/s、4000 KByte。

## 验收点（show 回显、状态字段）

- `show policy-map` 与 `show mls qos interface ethernet1/0/6` 显示策略绑定；ACL 必须存在且含 permit。

## 覆盖与缺口

- 状态：**implemented**；涉及 1 套。
- 溯源：`set10#2-5`。
