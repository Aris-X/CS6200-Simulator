---
id: mstp-load-balancing
device: SW
manual: 7.1.2
rules: ["core_02_l2.json"]
handlers: ["handlers.py:_handle_stp_region_name", "handlers.py:_handle_stp_region_revision", "handlers.py:_handle_stp_region_instance", "handlers.py:_handle_stp_mode", "handlers.py:_handle_stp_mst_priority", "handlers.py:_handle_if_stp_mst_cost", "handlers.py:_handle_if_stp_mst_port_priority"]
tests: ["test_set01_sw.py"]
sets: ["set01#2-4", "set03#2-4", "set05#2-4", "set07#2-4", "set09#2-4"]
status: implemented
---

# pattern: mstp-load-balancing

## 典型题面（原文）

### set01#2-4

> SW和AC之间启用MSTP，实现网络二层负载均衡和冗余备份，要求如下：无线用户关联实例 1，信息部门关联实例2，名称为SKILLS，修订版本为1，设置AC为根交换机，走5口链路转发、信息部门通过6口链路转发，同时实现链路备份。除了骨干接口，关闭其他接口生成树协议。

### set03#2-4

> SW和AC之间启用MSTP，实现网络二层负载均衡和冗余备份，要求如下：无线用户关联实例 1，信息部门关联实例2，名称为SKILLS，修订版本为1，设置AC为根交换机，走5口链路转发、信息部门通过6口链路转发，同时实现链路备份。除了骨干接口，关闭其他接口生成树协议。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#2-4 | SW和AC之间启用MSTP，实现网络二层负载均衡和冗余备份，要求如下：无线用户关联实例 1，信息部门关联实例2，名称为SKILLS，修订版本为1，设置AC为根交换机，走5口链路转发、信息部门通过6口链路转发，同时实现链路备份。除了骨干接口，关闭其他接口生成树协议。 |
| set03#2-4 | SW和AC之间启用MSTP，实现网络二层负载均衡和冗余备份，要求如下：无线用户关联实例 1，信息部门关联实例2，名称为SKILLS，修订版本为1，设置AC为根交换机，走5口链路转发、信息部门通过6口链路转发，同时实现链路备份。除了骨干接口，关闭其他接口生成树协议。 |
| set05#2-4 | SW和AC之间启用MSTP，实现网络二层负载均衡和冗余备份，要求如下：无线用户关联实例 1，信息部门关联实例2，名称为SKILLS，修订版本为1，设置AC为根交换机，走5口链路转发、信息部门通过6口链路转发，同时实现链路备份。除了骨干接口，关闭其他接口生成树协议。 |
| set07#2-4 | SW和AC之间启用MSTP，实现网络二层负载均衡和冗余备份，要求如下：无线用户关联实例 1，信息部门关联实例2，名称为SKILLS，修订版本为1，设置AC为根交换机，走5口链路转发、信息部门通过6口链路转发，同时实现链路备份。除了骨干接口，关闭其他接口生成树协议。 |
| set09#2-4 | SW和AC之间启用MSTP，实现网络二层负载均衡和冗余备份，要求如下：无线用户关联实例 1，信息部门关联实例2，名称为SKILLS，修订版本为1，设置AC为根交换机，走5口链路转发、信息部门通过6口链路转发，同时实现链路备份。除了骨干接口，关闭其他接口生成树协议。 |

## 实现要点与手册依据

- 手册：`manual 7.1.2` [MSTP 配置](../../manual/ch07/7.1.2-MSTP-配置.md)。
- 规则文件：`core_02_l2.json`；处理器：`handlers.py:_handle_stp_region_name`, `handlers.py:_handle_stp_region_revision`, `handlers.py:_handle_stp_region_instance`, `handlers.py:_handle_stp_mode`, `handlers.py:_handle_stp_mst_priority`, `handlers.py:_handle_if_stp_mst_cost`, `handlers.py:_handle_if_stp_mst_port_priority`；测试：无。
- MSTP 域名/修订版本/实例、实例与 VLAN 映射、根桥优先级、接口 cost/port-priority。
- 题面要求 AC 为根交换机；AC 侧配置超出本模拟器范围，本 pattern 只覆盖 SW 侧。

## 验收点（show 回显、状态字段）

- `show spanning-tree` 显示实例/根桥/端口角色，`show spanning-tree mst config` 显示域名、修订版本、实例与 VLAN 映射。
- 已由 `test_set01_sw.py`（set01#2-4：域 SKILLS/revision 1、实例 1→VLAN10/20、实例 2→VLAN60、1/0/5 与 1/0/6 实例开销、非骨干口 `no spanning-tree`）覆盖。

## 覆盖与缺口

- 状态：**implemented**；涉及 5 套（AC 为根交换机的配置属范围外）。
- 溯源：`set01#2-4`、`set03#2-4`、`set05#2-4`、`set07#2-4`、`set09#2-4`。
