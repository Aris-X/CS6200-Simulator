---
id: acl-filtering
device: SW
manual: 6.1.2
rules: ["core_04_security.json"]
handlers: ["handlers.py:_handle_acl_std_numbered", "handlers.py:_handle_acl_ext_numbered", "handlers.py:_handle_acl_std_named_rule", "handlers.py:_handle_acl_ext_named_rule", "handlers.py:_handle_firewall_enable", "handlers.py:_handle_if_ip_access_group"]
tests: ["test_simulator.py"]
sets: ["set02#2-20", "set04#2-19", "set06#2-20", "set08#2-19", "set01#2-5", "set03#2-5", "set05#2-5", "set07#2-5", "set09#2-5"]
status: implemented
---

# pattern: acl-filtering

## 典型题面（原文）

### set02#2-20

> 交换机的端口 10不希望用户使用 ftp，也不允许外网 ping 此网段的任何一台主机。

### set04#2-19

> 交换机的端口 10不希望用户使用 ftp，也不允许外网 ping 此网段的任何一台主机。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set02#2-20 | 交换机的端口 10不希望用户使用 ftp，也不允许外网 ping 此网段的任何一台主机。 |
| set04#2-19 | 交换机的端口 10不希望用户使用 ftp，也不允许外网 ping 此网段的任何一台主机。 |
| set06#2-20 | 交换机的端口 10不希望用户使用 ftp，也不允许外网 ping 此网段的任何一台主机。 |
| set08#2-19 | 交换机的端口 10不希望用户使用 ftp，也不允许外网 ping 此网段的任何一台主机。 |
| set01#2-5 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |
| set03#2-5 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |
| set05#2-5 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |
| set07#2-5 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |
| set09#2-5 | 总公司产品部门启用端口安全功能，最大安全MAC地址数为20，当超过设定MAC地址数量的最大值，不学习新的MAC、丢弃数据包、发 snmp trap、同时在syslog日志中记录，端口的老化定时器到期后，在老化周期中没有流量的部分表项老化，有流量的部分依旧保留，恢复时间为10分钟；禁止采用访问控制列表… |

## 实现要点与手册依据

- 手册：`manual 6.1.2` [ACL 配置](../../manual/ch06/6.1.2-ACL-配置.md)。
- 规则文件：`core_04_security.json`；处理器：`handlers.py:_handle_acl_std_numbered`, `handlers.py:_handle_acl_ext_numbered`, `handlers.py:_handle_acl_std_named_rule`, `handlers.py:_handle_acl_ext_named_rule`, `handlers.py:_handle_firewall_enable`, `handlers.py:_handle_if_ip_access_group`；测试：`test_simulator.py`。
- 先 `firewall enable`，再在接口 `ip access-group <acl> in`；ACL 规则要 permit 目标流量。
- CS6200 的 ACL 关键字/方向与 Cisco 不完全相同，必须按手册 6.1.2 写，禁止套 Cisco 语法。

## 验收点（show 回显、状态字段）

- `show access-lists`、`show firewall`、`show access-group interface <if>` 显示规则与绑定。

## 覆盖与缺口

- 状态：**implemented**；涉及 9 套。
- 溯源：`set02#2-20`、`set04#2-19`、`set06#2-20`、`set08#2-19`、`set01#2-5`、`set03#2-5`、`set05#2-5`、`set07#2-5`、`set09#2-5`。
