---
id: ac-wireless
device: AC
manual: —
rules: []
handlers: []
tests: []
sets: ["set01#2-46", "set02#2-47", "set03#2-47", "set04#2-46", "set05#2-47", "set06#2-47", "set07#2-46", "set08#2-46", "set09#2-47", "set10#2-43"]
status: out-of-scope
---

# pattern: ac-wireless

## 典型题面（原文）

### set01#2-46

> 在NETWORK下配置SSID，需求如下：NETWORK 1下设置SSID ***2023，VLAN10，加密模式为wpa-personal,其口令为20232023。

### set02#2-47

> AC上配置DHCP，管理VLAN 为VLAN1000,为AP 下发管理地址，AP通过DHCP opion 43注册，AC地址为loopback1地址。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#2-46 | 在NETWORK下配置SSID，需求如下：NETWORK 1下设置SSID ***2023，VLAN10，加密模式为wpa-personal,其口令为20232023。 |
| set02#2-47 | AC上配置DHCP，管理VLAN 为VLAN1000,为AP 下发管理地址，AP通过DHCP opion 43注册，AC地址为loopback1地址。 |
| set03#2-47 | 在NETWORK下配置SSID，需求如下：NETWORK 1下设置SSID ***2023，VLAN10，加密模式为wpa-personal,其口令为20232023。 |
| set04#2-46 | AC上配置DHCP，管理VLAN 为VLAN1000,为AP 下发管理地址，AP通过DHCP opion 43注册，AC地址为loopback1地址。 |
| set05#2-47 | 在NETWORK下配置SSID，需求如下： |
| set06#2-47 | AC上配置DHCP，管理VLAN 为VLAN1000,为AP 下发管理地址，AP通过DHCP opion 43注册，AC地址为loopback1地址。 |
| set07#2-46 | 在NETWORK下配置SSID，需求如下：NETWORK 1下设置SSID ***2023，VLAN10，加密模式为wpa-personal,其口令为20232023。 |
| set08#2-46 | AC上配置DHCP，管理VLAN 为VLAN1000,为AP 下发管理地址，AP通过DHCP opion 43注册，AC地址为loopback1地址。 |
| set09#2-47 | 在NETWORK下配置SSID，需求如下： |
| set10#2-43 | 在NETWORK下配置SSID，需求如下：NETWORK 1下设置SSID ABC4321，VLAN10，加密模式为wpa-peSWonal,其口令为43214321。 |

## 实现要点与手册依据

- 手册：`manual —`。
- 规则文件：无；处理器：无；测试：无。
- SSID、AP 上线、无线认证/流控属于 AC，超出 CS6200 模拟器范围。
- 只作为题面索引。

## 验收点（show 回显、状态字段）

- 不适用（out-of-scope）。

## 覆盖与缺口

- 状态：**out-of-scope**；涉及 10 套。
- 溯源：`set01#2-46`、`set02#2-47`、`set03#2-47`、`set04#2-46`、`set05#2-47`、`set06#2-47`、`set07#2-46`、`set08#2-46`、`set09#2-47`、`set10#2-43`。
