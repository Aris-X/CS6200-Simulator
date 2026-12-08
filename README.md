# CS6200 交换机 CLI 模拟器

基于《神州数码 CS6200 系列交换机操作手册》实现的可交互命令行模拟器，用于网络配置练习、命令验证与自动化测试。模拟器只仿真 **CLI 视图、配置状态树与 show 回显**，不进行真实数据面转发。

> 非官方项目，仅供学习与实验使用。

## 功能特性

- **完整视图栈**：用户模式 / 特权模式 / 全局配置 / 接口 / VLAN / 路由协议 / DHCP 地址池 / ACL / time-range / VRF / route-map / MSDP Peer 等
- **378 条规则、375 条唯一语法**，来源于 11 份规则文件（另有内置命令 9 条与处理器动态注册 6 条，运行时共 393 条）
- **交互增强**：
  - `Tab` 真机风格补全：关键字唯一匹配自动补全并补空格，多匹配按终端宽度分栏列出；
    参数槽位同样可补全（`<IFNAME>` → `1/0/1`~`1/0/24`、`<aclname>` → 已配置 ACL、
    `<vlan-id>` → 已创建 VLAN），端口候选按数值序排列
  - `?` 即时上下文帮助（无需回车）
  - `Ctrl+Z` 直接退回特权模式 `Switch#`
- **配置持久化**：`write` 保存到 `config/startup-config.json`，下次启动自动恢复
- **状态导出**：`export-json [file]` 导出完整状态树，便于调试与自动化断言
- **二层业务**：VLAN、Access / Trunk / Hybrid、LACP、STP/MSTP、端口安全、端口环路检测、LLDP、BPDU Tunnel、EFM OAM
- **端口镜像（手册 8.8.2）**：`monitor session <n> destination interface ethernet ...` / `source ... {rx|tx|both}` / `source ... access-list <num> ...`，running-config 回显源/目的端口与方向
- **端口速率违背（手册 2.1.2）**：`rate-violation <200-2000000> [recovery <0-86400>]`，超限关闭端口并可配置恢复时间；`show interface` 显示阈值/恢复时间
- **SNMPv3（手册 1.2.4）**：`snmp-server engineid / view / group / user ... {authPriv [3des <word>] | authNoPriv} auth {md5|sha} <word> / enable traps / host ... v3 ... / trap-source`，`show snmp`、`show snmp status` 与 running-config 回显
- **ARP GUARD / DHCP Snooping（手册 3.10.2 / 3.16.2）**：接口 `arp-guard ip <addr>`、全局 `ip dhcp snooping enable|binding enable`、信任端口与 `ip dhcp snooping action {shutdown|blackhole} [recovery]`
- **DHCP 中继 / 服务器（手册 3.14.3）**：`service dhcp`、`ip forward-protocol udp bootps`、接口 `ip helper-address <ip>`，running-config 回显
- **IPv6 RA / DHCPv6 服务器（手册 3.2.2 / 14.1.2）**：`ipv6 nd ra-lifetime / prefix / managed-config-flag / suppress-ra ...`、`service dhcpv6`、`ipv6 dhcp pool`（network-address/dns-server/excluded-address/lifetime）、接口 `ipv6 dhcp server <pool>`
- **OSPFv3 / OSPF MD5（手册 14.5.2 / 4.4.2）**：`router ipv6 ospf <tag>`、接口 `ipv6 router ospf area <id>`、`ip ospf authentication message-digest` + `ip ospf authentication-key`、`router-id`
- **本地用户与登录审计**：`username` 本地账号、`enable password`、`authentication line`、`show users`、`show telnet login`、`clear line vty <0-31>` 强制下线
- **SSH 服务器（手册 1.2.2.2）**：`ssh-server enable`、`ssh-server timeout`、`ssh-server authentication-retries`、`ssh-server host-key create rsa modulus`、`show crypto key`、`crypto key clear rsa`、`terminal monitor`；running-config 与主机密钥回显。手册未给出 timeout / retries / modulus 的缺省值与范围，模拟器暂按 120 / 3 / 1024 与 1-120 / 1-10 / 512-2048 处理并标注 `[待核对]`；`show crypto key` 的回显格式也为模拟器约定
- **三层业务**：SVI / Loopback / Tunnel、IPv4 / IPv6、静态路由与黑洞路由、DHCP、OSPF / RIP / BGP / MSDP、VRF、ACL、route-map、prefix-list、time-range
- **QoS（手册 6.12）**：`class-map` / `policy-map` / `class` / `policy`（单桶与双桶监管、exceed/violate action）/ `accounting` / `set internal priority` / `service-policy input`（端口与 VLAN 两种绑定）/ `mls qos trust|cos|internal-priority` / `pass-through-cos|dscp` / 队列算法与 WDRR 权重 / `show class-map`、`show policy-map`、`show mls qos interface|vlan`
- **基于流的重定向（手册 6.13）**：`access-group <acl> redirect to interface [ethernet] <if>` / `no access-group <acl> redirect` / 端口 VLAN 重定向 `match vlan <vid> redirect interface …` / 全局 `port-redirect match vlan … source-port … destination-port …` / `vlan-port-redirect vlan maximum <1-1000>` / `show flow-based-redirect [interface …]`，含 ACL 类型（必须 permit、禁 time-range 与端口范围）、同源口唯一目的口、跨 VLAN 告警等手册排错约束
- **Loopback 完整配置**：`ip address`、`ipv6 address`、`description`、`bandwidth`、`mtu`、`vrf forwarding`、`shutdown` 等
- **丰富的 show 输出**：`show running-config`、`show interface`、`show ip interface`、`show ip route`、`show vlan`、`show spanning-tree`、`show port-security`、`show loopback-detection` 等
- **真机对齐**：视图权限、`no` 形式、参数校验、`show running-config current-mode`、`% Invalid input detected at '^' marker.` 错误定位、QoS 监管单位与 kbit/s / KByte 校验、策略表引用完整性（class-map 被引用、policy-map 已绑定端口/VLAN 时禁止删除）

## 环境要求

- Python **3.10+**
- [prompt_toolkit](https://github.com/prompt-toolkit/python-prompt-toolkit) 3.x

## 安装与运行

```bash
# 1. 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. 安装依赖
pip install prompt_toolkit

# 3. 启动模拟器（任选其一）
python main.py
# 或
python -m cs6200
```

启动后会看到类似输出：

```text
==============================================================================
  Digital China Networks (神州数码) CS6200-28X-EI Switch CLI Simulator
  Loaded 11 JSON rule modules | Interactive TTY Mode Ready
------------------------------------------------------------------------------
  <Tab>                  Auto-complete command keyword or list candidates
  <?>                    Instant context-sensitive help (no Enter needed)
  <Ctrl+Z>               Exit current config view directly to Switch#
  write / write memory   Save running-config to startup-config.json
  export-json [file]     Export engine state tree to JSON
  quit / exit-cli        Terminate local CLI simulator session
==============================================================================
```

## 快速体验

```text
Switch> enable
Switch# config terminal
Switch(config)# hostname CS6200-Core
CS6200-Core(config)# vlan 10
CS6200-Core(Config-Vlan10)# name OFFICE
CS6200-Core(Config-Vlan10)# exit

CS6200-Core(config)# interface loopback 1
CS6200-Core(Config-If-Loopback1)# description Router-ID
CS6200-Core(Config-If-Loopback1)# ip address 10.255.255.1 255.255.255.255
CS6200-Core(Config-If-Loopback1)# mtu 3924
CS6200-Core(Config-If-Loopback1)# exit

CS6200-Core(config)# interface vlan 10
CS6200-Core(Config-If-Vlan10)# ip address 192.168.10.1 255.255.255.0
CS6200-Core(Config-If-Vlan10)# no shutdown
CS6200-Core(Config-If-Vlan10)# exit

CS6200-Core(config)# end
CS6200-Core# write memory
Building configuration...
[OK]

CS6200-Core# show ip route
CS6200-Core# show running-config current-mode
```

## 快捷键与本地命令

| 输入 | 作用 |
|---|---|
| `Tab` | 补全命令关键字 / 参数值（接口名、ACL 号、VLAN 号）或列出候选 |
| `?` | 显示当前上下文帮助 |
| `Ctrl+Z` | 立即退回 `Switch#` |
| `write` / `write memory` | 保存运行配置到 `config/startup-config.json` |
| `export-json [文件名]` | 导出状态树 JSON（默认 `cs6200_state.json`） |
| `quit` / `exit-cli` | 退出模拟器 |

## 配置持久化

- `write` 会将当前运行配置写入 `config/startup-config.json`
- 下次运行 `python main.py` 时自动加载并恢复
- 想恢复出厂状态，删除 `config/startup-config.json` 后重新启动即可
- `config/startup-config.json` 中不保存 `port_loopback` 等运行时诊断状态
- 该文件仅保存在本地，不纳入版本管理（可能含本机口令）

## 项目结构

```text
.
├── main.py                    # 启动入口（python main.py 或 python -m cs6200）
├── cs6200/                    # 模拟器源码包
│   ├── cli.py                 # 交互终端：规则加载、Tab/`?`/`Ctrl+Z`、持久化恢复
│   ├── engine.py              # CLI 状态机：词法解析、视图栈、命令匹配、错误定位
│   └── handlers.py            # 命令语义：状态树更新、校验、show 表格渲染
├── rules/                     # 11 份命令规则
│   ├── core_01_base.json      # 基础系统命令（enable/config/hostname/认证/接口）
│   ├── core_02_l2.json        # 二层（VLAN、switchport、LACP、STP、环路检测）
│   ├── core_03_l3.json        # 三层（IP 地址、路由、DHCP、show ip interface）
│   ├── core_04_security.json  # 安全（ACL、端口安全、time-range、防火墙）
│   ├── core_05_qos.json       # QoS（class-map / policy-map / 监管 / mls qos）
│   ├── core_06_redirect.json  # 基于流的重定向（手册 6.13）
│   └── 01_system.json ~ 05_system.json   # 手册章节命令摘录
├── config/
│   └── startup-config.json    # write 保存的本地启动配置（不入库）
├── docs/
│   ├── CS6200-28X-pro_3.1.5_操作手册.pdf   # 源手册（git 忽略，不入库）
│   ├── 楚怡杯 GZ032 信息安全管理与评估/      # 10 套赛题 + 规程（git 忽略）
│   ├── kb-spec/               # 任务书、拓扑视觉提示词
│   └── kb/                    # 生成的知识库（入库）
│       ├── manual/            # 688 页手册 → 467 个三级节 + syntax/
│       ├── exam/sets/         # 10 套赛题（README/IP/VLAN/tasks/raw/assets）
│       ├── exam/patterns/     # 22 个题型索引 + coverage/mapping
│       └── BUILD_REPORT.md    # 构建统计、抽检、已知差异
├── tools/
│   └── kb.py                  # 知识库构建/检索单一入口
├── tests/
│   ├── run_all.py             # 统一测试入口
│   └── test_*.py              # 13 个验收/回归测试
├── README.md
├── AGENTS.md                  # 给 AI/接手者的项目规则与检索协议
└── .gitignore
```

## 知识库

手册与 10 套赛题已构建为 `docs/kb/`，回答命令/赛题问题前先读 `AGENTS.md` 与 `docs/kb/INDEX.md`：

```bash
.venv/bin/python tools/kb.py stats
.venv/bin/python tools/kb.py find "重定向"
.venv/bin/python tools/kb.py show 6.13.2
.venv/bin/python tools/kb.py set 3
.venv/bin/python tools/kb.py task 3 6
.venv/bin/python tools/kb.py check
```

- 手册：14 章、121 个二级节、467 个三级节文件，带 PDF 页序/印刷页码/tokens；
- 赛题：10 套自包含，模块一任务 55–57 条/套，含拓扑图与视觉摘要；
- 覆盖矩阵与缺口见 `docs/kb/exam/coverage.md`；
- 源 PDF/docx 不入库，重建需把原始资料放回 `docs/` 原路径。

## 规则文件格式

每条规则采用统一扁平结构：

```json
{
  "mode": ["if"],
  "syntax": "description <text>",
  "params": { "<text>": "接口描述信息" },
  "desc": "配置接口描述信息",
  "requires": "",
  "state_key": "interface.description",
  "no_cmd": "no description",
  "output_example": ""
}
```

- `mode`：命令所属视图，支持 `user` / `priv` / `global` / `if` / `vlan` / `dhcp-pool` / `router-ospf` / `route-map` / `class-map` / `policy-map` / `policy-map-class` 等
- `syntax`：正反向语法模板，支持 `<param>`、`{a | b}`、`[optional]`、`<prefix>/<length>` 复合参数
- `no_cmd`：`no` 形式；留空表示该命令没有 `no` 形式
- `state_key`：状态树键名，由 `handlers.py` 负责落地

## 运行测试

```bash
# 运行 tests/ 下全部测试（在项目根目录执行）
python tests/run_all.py

# 只运行指定测试，也可加上 -x 在首个失败时停止
python tests/run_all.py test_qos.py
python tests/run_all.py test_redirect.py -x

# 单个测试同样可以独立运行
python tests/test_qos.py
```

| 测试脚本 | 覆盖内容 |
|---|---|
| `test_rules_alignment.py` | 规则库结构、模式、重复、禁用命令、视图隔离、current-mode |
| `test_loopback.py` | Loopback 创建/删除、IPv4/IPv6、description/bandwidth/mtu、show 与持久化 |
| `test_simulator.py` | VLAN、端口安全、LACP、SVI、DHCP、静态路由、OSPF、ACL、环路检测 |
| `test_view_navigation.py` | 视图跳转、子视图直达全局命令、show 不跳视图 |
| `test_persistence.py` | `write` 保存、重启恢复、损坏配置容错 |
| `test_001sw.py` | 完整园区网配置流程与 001SW 场景兼容性 |
| `test_user_auth.py` | 本地用户、AAA line、在线会话查看/踢出、write/reload 持久化 |
| `test_vrf.py` | VRF 创建/删除、rd/route-target、接口绑定与 write/reload 持久化 |
| `test_qos.py` | QoS 全链路：ACL→class-map→policy-map→policy→service-policy、单位与范围校验、show/running-config、write/reload |
| `test_redirect.py` | 基于流的重定向：8 口源 IP 10.0.41.111→9 口、`show flow-based-redirect`、ACL permit/time-range/端口范围校验、同端口与跨 VLAN 分支、VLAN 重定向上限、write/reload |
| `test_tab_completion.py` | Tab 补全：视图隔离、唯一前缀补全、参数槽位、数值序与分栏渲染、第 7 题整链 |
| `test_set01_sw.py` | set01 交换机题全量回放：1-2/2-1/2-2/2-3/2-4/2-5/2-6/2-7/2-8/2-9/2-11/2-12/2-13/2-15/2-17/2-42，含 show/running-config/write-reload 与反例 |

## 已知限制

- 仅模拟 CLI 与配置状态，不模拟真实报文转发、ARP 学习、STP 收敛等数据面行为
- `show` 输出为结构化模拟结果，不保证与所有固件版本逐字节一致
- 个别协议（RIP/BGP/MSDP）以视图与命令可执行性为主，协议状态机为简化实现
- QoS 仿真配置与 show 回显，不产生真实限速/丢包统计（`clear mls qos statistics` 仅占位）
- 基于流的重定向只仿真配置与 show 回显，不实际改写报文转发路径（`show flow-based-redirect` 表头为模拟格式）
- 手册 1.2.4 的 `snmp-server user` 未列出 privacy 密钥参数；按真机/赛题答案补了 `authPriv 3des <word> auth {md5|sha} <word>`，AES/DES 等其他隐私算法仍缺手册依据，标 `[待核对]`
- 端口镜像/OSPFv3/DHCPv6 的手册章节未收录对应 `show` 命令，验收以 `show running-config` 为主；DHCPv6 中继（14.1.3）尚未实现
