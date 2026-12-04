---
id: snmp-v3
device: SW
manual: 1.2.4
rules: ["core_01_base.json", "01_system.json"]
handlers: ["handlers.py:_handle_snmp_enable", "handlers.py:_handle_snmp_engineid", "handlers.py:_handle_snmp_user", "handlers.py:_handle_snmp_group", "handlers.py:_handle_snmp_view", "handlers.py:_handle_snmp_enable_traps", "handlers.py:_handle_snmp_host", "handlers.py:_handle_snmp_trap_source", "handlers.py:_render_show_snmp_status"]
tests: ["test_set01_sw.py"]
sets: ["set01#T16", "set02#T27", "set03#T17", "set04#T26", "set05#T17", "set06#T27", "set07#T16", "set08#T26", "set09#T17", "set10#T22"]
status: implemented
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
- 规则文件：`core_01_base.json`（v3 命令）+ `01_system.json`（enable/community）；处理器：`handlers.py:_handle_snmp_*`、`_render_show_snmp_status`；测试：`test_set01_sw.py`。
- 已实现：`snmp-server engineid`、`view`、`group`、`user ... [authPriv [3des <word>] | authNoPriv] auth {md5|sha} <word>`、`enable traps`、
  `host <ip> v3 {noauthnopriv|authnopriv|authpriv} <user>`、`trap-source`、`securityip`、端口 `switchport updown notification enable`；
  `show snmp`/`show snmp status` 与 `show running-config` 均有回显。
- 手册 1.2.4 的命令表只列出 `authPriv | authNoPriv` 与 `auth {md5 | sha} <word>`，**没有** privacy（3DES/AES/DES）参数；
  真机与赛题答案使用 `authPriv 3des <word> auth {md5|sha} <word>`，模拟器已按此支持 3DES；
  AES/DES 仍缺手册依据，标 `[待核对]`（set01 答案用 `auth sha <key>`）。

## 验收点（show 回显、状态字段）

- `show snmp status` 显示 engineid、视图、组、用户、Trap 目的与 Trap 源地址；`show running-config` 回显全部 v3 配置。
- 已由 `test_set01_sw.py`（set01#T16）覆盖；3DES 隐私参数已支持，AES 隐私密钥缺手册依据，暂不验收。

## 覆盖与缺口

- 状态：**implemented**（SW 侧 5 套；另 5 套 SNMP 在 FW，属范围外）；涉及 10 套。
- 溯源：`set01#T16`、`set02#T27`、`set03#T17`、`set04#T26`、`set05#T17`、`set06#T27`、`set07#T16`、`set08#T26`、`set09#T17`、`set10#T22`。
