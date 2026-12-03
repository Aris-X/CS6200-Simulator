---
id: snmp-v3
device: SW
manual: 1.2.4
rules: ["01_system.json"]
handlers: []
tests: []
sets: ["set01#T16", "set02#T27", "set03#T17", "set04#T26", "set05#T17", "set06#T27", "set07#T16", "set08#T26", "set09#T17", "set10#T22"]
status: missing
---

# pattern: snmp-v3

## 典型题面（原文）

### set01#T16

> 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异常时，需要用本地的环回地址loopback1发送v3 Trap消息至集团网管服务器20.10.11.99、采用最高安全级别；当财务部门对应的用户接口发生UP DOWN事件时，禁止发送trap消息至上述集团网管服务器。

### set02#T27

> 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#T16 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set02#T27 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。 |
| set03#T17 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set04#T26 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。 |
| set05#T17 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set06#T27 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。 |
| set07#T16 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set08#T26 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。 |
| set09#T17 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set10#T22 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启SSH、HTTPS功能。 |

## 实现要点与手册依据

- 手册：`manual 1.2.4` [SNMP 配置](../../manual/ch01/1.2.4-SNMP-配置.md)。
- 规则文件：`01_system.json`；处理器：无；测试：无。
- 题面要求 SNMPv3：engine id、组、视图、用户、AES/SHA、Trap 目的。
- 当前规则只有 `snmp-server enable` 与 `snmp-server community`，没有 v3 group/user/view/host；处理器也没有 SNMP 逻辑。

## 验收点（show 回显、状态字段）

- 目标能力：`show snmp`/`show running-config` 显示 v3 用户与组；当前无法验收。

## 覆盖与缺口

- 状态：**missing**；涉及 10 套。
- 溯源：`set01#T16`、`set02#T27`、`set03#T17`、`set04#T26`、`set05#T17`、`set06#T27`、`set07#T16`、`set08#T26`、`set09#T17`、`set10#T22`。
