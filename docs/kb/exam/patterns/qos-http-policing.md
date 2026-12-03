---
id: qos-http-policing
device: SW
manual: 6.12.1
rules: ["core_05_qos.json"]
handlers: ["handlers.py:_handle_qos_class_map_create", "handlers.py:_handle_qos_class_map_match", "handlers.py:_handle_qos_policy_map_create", "handlers.py:_handle_qos_policy_map_class", "handlers.py:_handle_qos_policy", "handlers.py:_handle_qos_if_service_policy"]
tests: ["test_qos.py"]
sets: ["set01#T11", "set03#T11", "set05#T11", "set07#T11", "set09#T11"]
status: implemented
---

# pattern: qos-http-policing

## 典型题面（原文）

### set01#T11

> 由于总公司出口带宽有限，需要在交换机上对总公司销售部门访问因特网http服务做流量控制，访问http流量最大带宽限制为20M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。

### set03#T11

> 由于总公司出口带宽有限，需要在交换机上对总公司销售部门访问因特网http服务做流量控制，访问http流量最大带宽限制为20M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#T11 | 由于总公司出口带宽有限，需要在交换机上对总公司销售部门访问因特网http服务做流量控制，访问http流量最大带宽限制为20M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。 |
| set03#T11 | 由于总公司出口带宽有限，需要在交换机上对总公司销售部门访问因特网http服务做流量控制，访问http流量最大带宽限制为20M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。 |
| set05#T11 | 由于总公司出口带宽有限，需要在交换机上对总公司销售部门访问因特网http服务做流量控制，访问http流量最大带宽限制为20M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。 |
| set07#T11 | 由于总公司出口带宽有限，需要在交换机上对总公司销售部门访问因特网http服务做流量控制，访问http流量最大带宽限制为20M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。 |
| set09#T11 | 由于总公司出口带宽有限，需要在交换机上对总公司销售部门访问因特网http服务做流量控制，访问http流量最大带宽限制为20M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。 |

## 实现要点与手册依据

- 手册：`manual 6.12.1` [QoS](../../manual/ch06/6.12.1-QoS.md)。
- 规则文件：`core_05_qos.json`；处理器：`handlers.py:_handle_qos_class_map_create`, `handlers.py:_handle_qos_class_map_match`, `handlers.py:_handle_qos_policy_map_create`, `handlers.py:_handle_qos_policy_map_class`, `handlers.py:_handle_qos_policy`, `handlers.py:_handle_qos_if_service_policy`；测试：`test_qos.py`。
- ACL 匹配 TCP 80 → class-map → policy-map → `policy <kbit/s> <KByte>` → 端口 `service-policy input`（手册 6.12.1 内的 6.12.1.2 小节）。
- 单位：20M 比特/秒 = 20000 kbit/s；4M 字节 = 4000 KByte（手册 6.12 的单位约定）。只支持入方向。

## 验收点（show 回显、状态字段）

- `show class-map`、`show policy-map`、`show mls qos interface <if>` 能看到匹配与监管参数。
- 超出带宽动作按题面应为 drop；注意 `exceed-action`/`violate-action` 的区别。

## 覆盖与缺口

- 状态：**implemented**；涉及 5 套。
- 溯源：`set01#T11`、`set03#T11`、`set05#T11`、`set07#T11`、`set09#T11`。
