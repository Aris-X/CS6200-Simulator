---
id: loop-detection
device: SW
manual: 2.3.2
rules: ["core_02_l2.json"]
handlers: ["handlers.py:_handle_if_loopback_detection_vlan", "handlers.py:_handle_if_loopback_detection_control", "handlers.py:_handle_loopback_detection_interval", "handlers.py:_handle_loopback_detection_recovery"]
tests: ["test_simulator.py"]
sets: ["set01#2-9", "set02#2-11", "set03#2-10", "set04#2-10", "set05#2-10", "set06#2-11", "set07#2-9", "set08#2-10", "set09#2-10", "set10#2-8"]
status: implemented
---

# pattern: loop-detection

## 典型题面（原文）

### set01#2-9

> 对SW上VLAN60开启以下安全机制：启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗。

### set02#2-11

> 业务内部终端相互二层隔离，启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗攻击。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#2-9 | 对SW上VLAN60开启以下安全机制：启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗。 |
| set02#2-11 | 业务内部终端相互二层隔离，启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗攻击。 |
| set03#2-10 | 启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗。 |
| set04#2-10 | 对SW上VLAN40开启以下安全机制：业务内部终端相互二层隔离，启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗攻击。 |
| set05#2-10 | 启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗。 |
| set06#2-11 | 业务内部终端相互二层隔离，启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗攻击。 |
| set07#2-9 | 对SW上VLAN60开启以下安全机制：启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗。 |
| set08#2-10 | 对SW上VLAN40开启以下安全机制：业务内部终端相互二层隔离，启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗攻击。 |
| set09#2-10 | 启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP网关欺骗； |
| set10#2-8 | 对SW上VLAN50开启以下安全机制。业务内部终端相互二层隔离，启用环路检测，环路检测的时间间隔为10s，发现环路以后关闭该端口，恢复时间为30分钟； 如私设DHCP服务器关闭该端口;开启防止ARP欺骗攻击。 |

## 实现要点与手册依据

- 手册：`manual 2.3.2` [端口环路检测功能配置任务序列](../../manual/ch02/2.3.2-端口环路检测功能配置任务序列.md)。
- 规则文件：`core_02_l2.json`；处理器：`handlers.py:_handle_if_loopback_detection_vlan`, `handlers.py:_handle_if_loopback_detection_control`, `handlers.py:_handle_loopback_detection_interval`, `handlers.py:_handle_loopback_detection_recovery`；测试：`test_simulator.py`。
- 全局 interval/recovery，接口下指定受检 VLAN 与控制动作（shutdown/block）。
- 题面常同时要求 DHCP Snooping、防 ARP 欺骗；本 pattern 只覆盖环路检测部分。

## 验收点（show 回显、状态字段）

- `show loopback-detection` 显示间隔、恢复时间、受检 VLAN；`show running-config` 有 loopback-detection 行。

## 覆盖与缺口

- 状态：**implemented**；涉及 10 套。
- 溯源：`set01#2-9`、`set02#2-11`、`set03#2-10`、`set04#2-10`、`set05#2-10`、`set06#2-11`、`set07#2-9`、`set08#2-10`、`set09#2-10`、`set10#2-8`。
