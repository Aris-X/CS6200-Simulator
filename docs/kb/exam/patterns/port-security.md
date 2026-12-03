---
id: port-security
device: SW
manual: 2.12.2
rules: ["core_04_security.json"]
handlers: ["handlers.py:_handle_port_security_enable", "handlers.py:_handle_port_security_maximum", "handlers.py:_handle_port_security_violation", "handlers.py:_handle_port_security_mac", "handlers.py:_handle_port_security_aging"]
tests: ["test_simulator.py"]
sets: ["set01#T10", "set03#T10", "set05#T10", "set07#T10", "set09#T10", "set10#T09"]
status: implemented
---

# pattern: port-security

## 典型题面（原文）

### set01#T10

> 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表，只允许IP主机位为20-50的数据包进行转发；禁止配置访问控制列表，实现端口间二层流量无法互通，组名称FW。

### set03#T10

> 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表，只允许IP主机位为20-50的数据包进行转发；禁止配置访问控制列表，实现端口间二层流量无法互通，组名称FW。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#T10 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |
| set03#T10 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |
| set05#T10 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |
| set07#T10 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |
| set09#T10 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |
| set10#T09 | 为防止终端产生MAC地址泛洪攻击，请配置端口安全，已划分VLAN41的端口最多学习到5个MAC 地址，发生违规阻止后续违规流量通过，不影响已有流量并产生LOG 日志；连接PC1 的接口为专用接口，限定只允许PC1的MAC 地址可以连接。 |

## 实现要点与手册依据

- 手册：`manual 2.12.2` [PORT SECURITY 配置任务序列](../../manual/ch02/2.12.2-PORT-SECURITY-配置任务序列.md)。
- 规则文件：`core_04_security.json`；处理器：`handlers.py:_handle_port_security_enable`, `handlers.py:_handle_port_security_maximum`, `handlers.py:_handle_port_security_violation`, `handlers.py:_handle_port_security_mac`, `handlers.py:_handle_port_security_aging`；测试：`test_simulator.py`。
- 先 `switchport port-security` 再配 maximum/violation/aging；未开启时配参数应报错。
- 题面同一段还含 ACL、端口隔离等要求，分别见 `acl-filtering` 等 pattern，不要混为一条命令。

## 验收点（show 回显、状态字段）

- `show port-security` 显示最大 MAC 数、违规动作、老化时间；`show running-config` 有对应 switchport 行。

## 覆盖与缺口

- 状态：**implemented**；涉及 6 套。
- 溯源：`set01#T10`、`set03#T10`、`set05#T10`、`set07#T10`、`set09#T10`、`set10#T09`。
