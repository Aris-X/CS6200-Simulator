---
id: snmp-v3
device: SW
manual: 1.2.4
rules: ["core_01_base.json", "01_system.json"]
handlers: ["handlers.py:_handle_snmp_enable", "handlers.py:_handle_snmp_engineid", "handlers.py:_handle_snmp_user", "handlers.py:_handle_snmp_group", "handlers.py:_handle_snmp_view", "handlers.py:_handle_snmp_enable_traps", "handlers.py:_handle_snmp_host", "handlers.py:_handle_snmp_trap_source", "handlers.py:_render_show_snmp_status"]
tests: ["test_set01_sw.py"]
sets: ["set01#2-11", "set02#2-22", "set03#2-12", "set04#2-21", "set05#2-12", "set06#2-22", "set07#2-11", "set08#2-21", "set09#2-12", "set10#2-17"]
status: implemented
---

# pattern: snmp-v3

## 典型题面（原文）

### set01#2-11

> 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异常时，需要用本地的环回地址loopback1发送v3 Trap消息至集团网管服务器20.10.11.99、采用最高安全级别；当财务部门对应的用户接口发生UP DOWN事件时，禁止发送trap消息至上述集团网管服务器。

### set02#2-22

> 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#2-11 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set02#2-22 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。 |
| set03#2-12 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set04#2-21 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。 |
| set05#2-12 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set06#2-22 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。 |
| set07#2-11 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set08#2-21 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启ping、SSH、HTTPS功能。 |
| set09#2-12 | 总部核心交换机上配置 SNMP，引擎 id 分别为 1；创建组 GROUP2023，采用最高安全级别，配置组的读、写视图分别为：SKILLS_R、SKILLS_W；创建认证用户为USER2023，采用aes算法进行加密，密钥为Pass-1234，哈希算法为sha，密钥为Pass-1234；当设备有异… |
| set10#2-17 | 为实现对防火墙的安全管理，在防火墙FW的Trust安全域开启PING,HTTP，telnet，SNMP功能，Untrust安全域开启SSH、HTTPS功能。 |

## 实现要点与手册依据

- 手册：`manual 1.2.4` [SNMP 配置](../../manual/ch01/1.2.4-SNMP-配置.md)。
- 规则文件：`core_01_base.json`（v3 命令）+ `01_system.json`（enable/community）；处理器：`handlers.py:_handle_snmp_*`、`_render_show_snmp_status`；测试：`test_set01_sw.py`。
- 已实现：`snmp-server engineid`、`view`、`group`、`user ... [authPriv [{aes | 3des} <word>] | authNoPriv] auth {md5|sha} <word>`、`enable traps`、
  `host <ip> v3 {noauthnopriv|authnopriv|authpriv} <user>`、`trap-source`、`securityip`、端口 `switchport updown notification enable`；
  `show snmp`/`show snmp status` 与 `show running-config` 均有回显。
- 手册 1.2.4 的命令表只列出 `authPriv | authNoPriv` 与 `auth {md5 | sha} <word>`，**没有** privacy（AES/3DES/DES）参数；
  真机与 2023 年赛项答案使用 `authPriv {aes | 3des} <word> auth {md5|sha} <word>`，模拟器已按此支持 AES 与 3DES。
  该 privacy 语法属 `[手册未收录，赛题答案补全]`，AES/3DES 之外的其他算法未实现。

## 验收点（show 回显、状态字段）

- `show snmp status` 显示 engineid、视图、组、用户、Trap 目的与 Trap 源地址；`show running-config` 回显全部 v3 配置。
- 已由 `test_set01_sw.py`（set01#2-11）覆盖：AES 正例、3DES 兼容、未知算法与 `authNoPriv` 带隐私参数的反例，以及 `write`/`reload` 持久化。

## 覆盖与缺口

- 状态：**implemented**（SW 侧 5 套；另 5 套 SNMP 在 FW，属范围外）；涉及 10 套。
- 溯源：`set01#2-11`、`set02#2-22`、`set03#2-12`、`set04#2-21`、`set05#2-12`、`set06#2-22`、`set07#2-11`、`set08#2-21`、`set09#2-12`、`set10#2-17`。
