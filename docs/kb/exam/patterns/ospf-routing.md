---
id: ospf-routing
device: SW
manual: 4.4.2
rules: ["core_03_l3.json", "04_system.json"]
handlers: ["handlers.py:_handle_ospf_network", "handlers.py:_synthesize_ospf_neighbor", "handlers.py:_ospf_config_lines"]
tests: ["test_simulator.py"]
sets: ["set01#2-15", "set02#2-16", "set03#2-16", "set04#2-15", "set05#2-16", "set06#2-16", "set07#2-15", "set08#2-15", "set09#2-16", "set10#2-14"]
status: implemented
---

# pattern: ospf-routing

## 典型题面（原文）

### set01#2-15

> FW、SW、AC、BC之间配置OSPF area 0 开启基于链路的MD5认证，密钥自定义，SW与AC手动配置 INTERNET 默认路由，让总公司和分公司内网用户能够相互访问包含AC上loopback1地址。

### set02#2-16

> FW、SW、AC之间配置OSPF，实现ipv4网络互通。要求如下：区域为 0 同时开启基于链路的MD5认证，密钥自定义，传播访问INTERNET 默认路由，分公司内网用户能够与总公司相互访问包含loopback地址；分公司AC和BC之间运行静态路由。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#2-15 | FW、SW、AC、BC之间配置OSPF area 0 开启基于链路的MD5认证，密钥自定义，SW与AC手动配置 INTERNET 默认路由，让总公司和分公司内网用户能够相互访问包含AC上loopback1地址。 |
| set02#2-16 | FW、SW、AC之间配置OSPF，实现ipv4网络互通。要求如下：区域为 0 同时开启基于链路的MD5认证，密钥自定义，传播访问INTERNET 默认路由，分公司内网用户能够与总公司相互访问包含loopback地址；分公司AC和BC之间运行静态路由。 |
| set03#2-16 | FW、SW、AC、BC之间配置OSPF area 0 开启基于链路的MD5认证，密钥自定义，SW与AC手动配置 INTERNET 默认路由，让总公司和分公司内网用户能够相互访问包含AC上loopback1地址。 |
| set04#2-15 | FW、SW、AC之间配置OSPF，实现ipv4网络互通。要求如下：区域为 0 同时开启基于链路的MD5认证，密钥自定义，传播访问INTERNET 默认路由，分公司内网用户能够与总公司相互访问包含loopback地址；分公司AC和BC之间运行静态路由。 |
| set05#2-16 | FW、SW、AC、BC之间配置OSPF area 0 开启基于链路的MD5认证，密钥自定义，SW与AC手动配置 INTERNET 默认路由，让总公司和分公司内网用户能够相互访问包含AC上loopback1地址。 |
| set06#2-16 | FW、SW、AC之间配置OSPF，实现ipv4网络互通。要求如下：区域为 0 同时开启基于链路的MD5认证，密钥自定义，传播访问INTERNET 默认路由，分公司内网用户能够与总公司相互访问包含loopback地址；分公司AC和BC之间运行静态路由。 |
| set07#2-15 | FW、SW、AC、BC之间配置OSPF area 0 开启基于链路的MD5认证，密钥自定义，SW与AC手动配置 INTERNET 默认路由，让总公司和分公司内网用户能够相互访问包含AC上loopback1地址。 |
| set08#2-15 | FW、SW、AC之间配置OSPF，实现ipv4网络互通。要求如下：区域为 0 同时开启基于链路的MD5认证，密钥自定义，传播访问INTERNET 默认路由，分公司内网用户能够与总公司相互访问包含loopback地址；分公司AC和BC之间运行静态路由。 |
| set09#2-16 | FW、SW、AC、BC之间配置OSPF area 0 开启基于链路的MD5认证，密钥自定义，SW与AC手动配置 INTERNET 默认路由，让总公司和分公司内网用户能够相互访问包含AC上loopback1地址。 |
| set10#2-14 | SW与AC，AC与FW之间配置OSPF area 0 开启基于链路的MD5认证，密钥自定义，传播访问INTERNET 默认路由，让总公司和分公司内网用户能够相互访问包含AC上loopback1地址；分公司SW和BC之间运行静态路由协议。 |

## 实现要点与手册依据

- 手册：`manual 4.4.2` [OSPF 配置](../../manual/ch04/4.4.2-OSPF-配置.md)。
- 规则文件：`core_03_l3.json`, `04_system.json`；处理器：`handlers.py:_handle_ospf_network`, `handlers.py:_synthesize_ospf_neighbor`, `handlers.py:_ospf_config_lines`；测试：`test_simulator.py`。
- `router ospf <id>` → `network <net> <wildcard> area <area>`；区域和 MD5 认证按题面。
- 题面常同时要求静态默认路由、OSPF 引入默认路由、AC/FW 侧配置；只覆盖 SW 侧。

## 验收点（show 回显、状态字段）

- `show ip ospf neighbor`、`show ip route` 有对应网段/默认路由；`show running-config` 有 router ospf 段。

## 覆盖与缺口

- 状态：**implemented**；涉及 10 套。
- 溯源：`set01#2-15`、`set02#2-16`、`set03#2-16`、`set04#2-15`、`set05#2-16`、`set06#2-16`、`set07#2-15`、`set08#2-15`、`set09#2-16`、`set10#2-14`。
