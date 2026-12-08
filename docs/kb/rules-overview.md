# CS6200 规则库命令总览（自动生成）

> 来源：`rules/*.json`；11 个文件、378 条规则、375 条唯一语法。
> 本文件替代已删除的 `docs/all_rules.txt`，由 `tools/kb.py build` 重建；不要手改。
> 规则是模拟器的语法来源，但**不是手册**：回答前仍要 `kb show` 对应手册节。

## 文件统计

| 文件 | 规则数 |
|---|---|
| `core_01_base.json` | 40 |
| `core_02_l2.json` | 41 |
| `core_03_l3.json` | 57 |
| `core_04_security.json` | 42 |
| `core_05_qos.json` | 43 |
| `core_06_redirect.json` | 6 |
| `01_system.json` | 13 |
| `02_system.json` | 16 |
| `03_system.json` | 39 |
| `04_system.json` | 48 |
| `05_system.json` | 33 |

## core_01_base.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | user, priv | `enable [<1-15>]` | 进入特权用户模式 | `system.enable` | `disable` |
| 2 | priv | `config [terminal]` | 进入全局配置模式 | `system.config` | `exit` |
| 3 | global | `hostname <name>` | 配置交换机名称 | `system.hostname` | `no hostname` |
| 4 | global | `enable password [0 \| 7] <password>` | 配置特权用户口令 | `system.enable_password` | `no enable password` |
| 5 | priv, global, if, vlan, line, router | `show running-config` | 显示当前运行状态下生效的交换机参数配置 | `show.running_config` | `—` |
| 6 | priv, global, if, vlan, line, router | `show startup-config` | 显示当前运行状态下写在Flash Memory中的交换机参数配置 | `show.startup_config` | `—` |
| 7 | priv | `copy <source-url> <destination-url> [ascii \| binary]` | 文件复制或上下载操作 | `system.copy` | `—` |
| 8 | priv | `ping <ip-address>` | 网络连通性测试 | `system.ping` | `—` |
| 9 | priv | `reload` | 热启动交换机 | `system.reload` | `—` |
| 10 | global | `interface ethernet <interface-list>` | 进入业务端口配置模式（物理接口） | `interface.ethernet` | `—` |
| 11 | global | `interface vlan <vlan-id>` | 创建一个 VLAN 接口并进入配置模式（SVI 接口） | `interface.vlan` | `no interface vlan <vlan-id>` |
| 12 | global | `interface port-channel <port-channel-number>` | 进入 port-channel 聚合口配置模式 | `interface.port_channel` | `no interface port-channel <port-channel-number>` |
| 13 | global | `interface loopback <loopback-id>` | 创建或进入 Loopback 环回接口配置模式（三层逻辑接口） | `interface.loopback` | `no interface loopback <loopback-id>` |
| 14 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show running-config current-mode` | 显示当前模式下的配置 | `show.running_config.current_mode` | `—` |
| 15 | global | `authentication line {console \| vty \| web} login <method1> [<method2>]` | 配置远程登录认证方法列表 | `system.authentication_line` | `no authentication line {console \| vty \| web} login` |
| 16 | global | `authentication securityip <ip-addr>` | 配置允许远程登录交换机的安全 IP 地址 | `system.authentication_securityip` | `no authentication securityip <ip-addr>` |
| 17 | global | `username <username> [privilege <privilege>] [password [0 \| 7] <password>]` | 配置Telnet/SSH/Web登录到交换机的本地用户名和口令 | `system.username` | `no username <username>` |
| 18 | global | `web-auth privilege <1-15>` | 配置 Web 登录用户的权限级别 | `system.web_auth_privilege` | `no web-auth privilege` |
| 19 | global | `telnet-server enable` | 打开交换机的 Telnet 服务器功能 | `system.telnet_server` | `no telnet-server enable` |
| 20 | global | `ssh-server enable` | 打开交换机的 SSH 服务器功能 | `system.ssh_server` | `no ssh-server enable` |
| 21 | global | `ssh-server timeout <timeout>` | 设置 SSH 认证超时时间 | `system.ssh_server_timeout` | `no ssh-server timeout` |
| 22 | global | `ssh-server authentication-retries <authentication-retries>` | 设置 SSH 认证重试次数 | `system.ssh_server_auth_retries` | `no ssh-server authentication-retries` |
| 23 | global | `ssh-server host-key create rsa modulus <modulus>` | 生成新的 SSH 服务器的 RSA 主机密钥对 | `system.ssh_server_host_key` | `—` |
| 24 | priv | `terminal {monitor \| no monitor}` | 使登录到交换机的 SSH 客户端显示调试信息 | `system.terminal_monitor` | `—` |
| 25 | priv | `show crypto key` | 显示 ssh 加密密钥 | `show.crypto_key` | `—` |
| 26 | priv | `crypto key clear rsa` | 清除 ssh 加密密钥 | `system.crypto_key_clear` | `—` |
| 27 | global | `authentication enable <method1> [<method2>]` | 配置 enable 认证方法列表 | `system.authentication_enable` | `no authentication enable` |
| 28 | global | `authorization line {console \| vty \| web} exec {local \| radius \| tacacs}` | 配置远程登录授权方法列表 | `system.authorization_line` | `no authorization line {console \| vty \| web} exec` |
| 29 | global | `accounting line {console \| vty} command <1-15> {start-stop \| stop-only \| none} {radius \| tacacs}` | 配置登录记账方法列表 | `system.accounting_line` | `no accounting line {console \| vty} command <1-15>` |
| 30 | global | `snmp-server engineid <engine-string>` | 配置交换机本地 SNMP 引擎号（用于 v3） | `snmp.engineid` | `no snmp-server engineid` |
| 31 | global | `snmp-server user <user-string> <group-string> [{authPriv [{aes \| 3des} <word>] \| authNoPriv} auth {md5 \| sha} <word>]` | 为 SNMP v3 组添加用户并配置 USM 认证与 AES/3DES 加密 | `snmp.user` | `no snmp-server user <user-string>` |
| 32 | global | `snmp-server group <group-string> {noauthnopriv \| authnopriv \| authpriv} [[read <read-string>] [write <write-string>] [notify <notify-string>]]` | 配置 SNMP v3 组及读写视图（VACM） | `snmp.group` | `no snmp-server group <group-string> {noauthnopriv \| authnopriv \| authpriv}` |
| 33 | global | `snmp-server view <view-string> <oid-string> {include \| exclude}` | 配置 SNMP v3 视图 | `snmp.view` | `no snmp-server view <view-string> [<oid-string>]` |
| 34 | global | `snmp-server enable traps` | 允许设备发送 Trap 消息（v1/v2c/v3） | `snmp.enable_traps` | `no snmp-server enable traps` |
| 35 | global | `snmp-server host <host-ipv4-address> {v1 \| v2c \| {v3 {Noauthnopriv \| Authnopriv \| Authpriv}}} <user-string>` | 配置接收 Trap 的网管站 | `snmp.host` | `no snmp-server host <host-ipv4-address> {v1 \| v2c \| {v3 {Noauthnopriv \| Authnopriv \| Authpriv}}} <user-string>` |
| 36 | global | `snmp-server trap-source <ipv4-address>` | 配置发送 Trap 时使用的源地址（常用 Loopback 地址） | `snmp.trap_source` | `no snmp-server trap-source <ipv4-address>` |
| 37 | global | `snmp-server securityip {<ipv4-address> \| <ipv6-address>}` | 配置允许访问本交换机的 NMS 安全地址 | `snmp.securityip` | `no snmp-server securityip {<ipv4-address> \| <ipv6-address>}` |
| 38 | global | `snmp-server securityip {enable \| disable}` | 打开/关闭 NMS 管理站安全 IP 地址检查 | `snmp.securityip_mode` | `—` |
| 39 | any | `show snmp status` | 显示 SNMP 配置信息 | `show.snmp.status` | `—` |
| 40 | any | `show snmp` | 显示 SNMP 收发报文统计信息 | `show.snmp` | `—` |

## core_02_l2.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | global | `vlan WORD` | 创建/删除 VLAN 或进入 VLAN 模式 | `vlan.create` | `no vlan WORD` |
| 2 | vlan | `name <vlan-name>` | 设置 VLAN名称 | `vlan.name` | `no name` |
| 3 | if | `switchport mode {trunk \| access \| hybrid}` | 设置当前端口为 Trunk，Access 端口或Hybrid端口 | `interface.switchport_mode` | `—` |
| 4 | if | `switchport access vlan <vlan-id>` | 将当前端口加入到指定 Access VLAN | `interface.access_vlan` | `no switchport access vlan` |
| 5 | if | `switchport trunk allowed vlan {WORD \| all \| add WORD \| except WORD \| remove WORD}` | 设置 Trunk 端口允许通过的 VLAN | `interface.trunk_allowed_vlan` | `no switchport trunk allowed vlan` |
| 6 | if | `switchport trunk native vlan <vlan-id>` | 设置Trunk 端口的 PVID | `interface.trunk_native_vlan` | `no switchport trunk native vlan` |
| 7 | if | `switchport hybrid allowed vlan {WORD \| all \| add WORD \| except WORD \| remove WORD} {tag \| untag}` | 设置Hybrid端口允许以tag 或 untag方式通过的VLAN | `interface.hybrid_allowed_vlan` | `no switchport hybrid allowed vlan` |
| 8 | if | `switchport hybrid native vlan <vlan-id>` | 设置端口的PVID | `interface.hybrid_native_vlan` | `no switchport hybrid native vlan` |
| 9 | global | `port-group <port-group-number>` | 创建一个port group | `system.port_group.create` | `no port-group <port-group-number>` |
| 10 | if | `port-group <port-group-number> mode {active \| passive \| on}` | 把端口加入port group，并设置聚合模式 | `interface.port_group_member` | `no port-group` |
| 11 | if | `lacp timeout {short \| long}` | 设置当前端口 LACP 协议中的端口 Timeout模式 | `interface.lacp_timeout` | `no lacp timeout` |
| 12 | if | `lacp port-priority <port-priority>` | 设置当前端口LACP协议中的端口优先级 | `interface.lacp_port_priority` | `no lacp port-priority` |
| 13 | global | `lacp system-priority <system-priority>` | 设置 LACP 协议的系统优先级 | `system.lacp_system_priority` | `no lacp system-priority` |
| 14 | global, if | `spanning-tree` | 启动 MSTP协议 | `spanning_tree.enable` | `no spanning-tree` |
| 15 | global | `spanning-tree mode {mstp \| stp \| rstp}` | 设置 MSTP的运行模式 | `spanning_tree.mode` | `no spanning-tree mode` |
| 16 | global | `spanning-tree mst configuration` | 进入 MSTP 域配置模式 | `spanning_tree.mst_configuration` | `no spanning-tree mst configuration` |
| 17 | global | `spanning-tree mst <instance-id> priority <bridge-priority>` | 设置交换机在指定实例的网桥优先级 | `spanning_tree.mst.priority` | `no spanning-tree mst <instance-id> priority` |
| 18 | if | `spanning-tree portfast [bpdufilter \| bpduguard] [recovery <30-3600>]` | 设置端口为边缘端口 | `interface.spanning_tree.portfast` | `no spanning-tree portfast` |
| 19 | if | `loopback` | 打开或关闭指定端口的环回测试功能 | `interface.port_loopback` | `no loopback` |
| 20 | global | `loopback-detection interval-time <loopback> <no-loopback>` | 设置环路检测的时间间隔 | `loopback_detection.interval` | `no loopback-detection interval-time` |
| 21 | global | `loopback-detection control-recovery timeout <0-3600>` | 配置环路检测受控方式是否自动恢复或恢复时间间隔 | `loopback_detection.control_recovery` | `no loopback-detection control-recovery timeout` |
| 22 | if | `loopback-detection specified-vlan <vlan-list>` | 启动或关闭端口的环路检测功能 | `interface.loopback_detection.specified_vlan` | `no loopback-detection specified-vlan` |
| 23 | if | `loopback-detection control {shutdown \| block \| learning}` | 打开或关闭端口的环路检测受控功能 | `interface.loopback_detection.control` | `no loopback-detection control` |
| 24 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show loopback-detection [interface <interface-list>]` | 显示所有或指定端口的环路检测状态和检测结果 | `show.loopback_detection` | `—` |
| 25 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show loopback-detection interface ethernet <interface-list>` | 显示指定以太网端口的环路检测状态和检测结果 | `show.loopback_detection` | `—` |
| 26 | mstp-region | `name <name>` | 配置 MSTP 域名称 | `spanning_tree.mst.region.name` | `no name` |
| 27 | mstp-region | `revision-level <0-65535>` | 配置 MSTP 域修订级别 | `spanning_tree.mst.region.revision` | `no revision-level` |
| 28 | mstp-region | `instance <1-48> vlan <vlan-list>` | 建立 VLAN 与 MSTP 实例的映射关系 | `spanning_tree.mst.region.instance` | `no instance <1-48> [vlan <vlan-list>]` |
| 29 | mstp-region | `abort` | 不保存当前 MSTP 域修改并退回全局配置模式 | `spanning_tree.mst.region.abort` | `—` |
| 30 | mstp-region | `show` | 显示当前 MSTP 域配置（含未保存修改） | `spanning_tree.mst.region.show` | `—` |
| 31 | if | `spanning-tree mst <0-48> cost <1-200000000>` | 配置端口在指定 MST 实例下的路径代价 | `interface.spanning_tree.mst_cost` | `no spanning-tree mst <0-48> cost` |
| 32 | if | `spanning-tree mst <0-48> port-priority <0-240>` | 配置端口在指定 MST 实例下的优先级 | `interface.spanning_tree.mst_port_priority` | `no spanning-tree mst <0-48> port-priority` |
| 33 | priv, global, if, vlan, mstp-region | `show spanning-tree mst config` | 显示 MSTP 域配置信息 | `show.spanning_tree.mst_config` | `—` |
| 34 | priv, global, if, vlan, mstp-region | `show spanning-tree [mst <0-48>]` | 显示生成树协议状态与指定实例端口信息 | `show.spanning_tree` | `—` |
| 35 | priv, global, if, vlan | `show switchport interface [ethernet <interface-list>]` | 显示交换机端口的VLAN端口模式、所属VLAN及Trunk放行信息 | `show.switchport.interface` | `—` |
| 36 | priv, global, if, vlan | `show switchport interface port-channel <port-channel-number>` | 显示指定聚合口的VLAN端口模式、所属VLAN及Trunk放行信息 | `show.switchport.interface` | `—` |
| 37 | global | `monitor session <session> destination interface ethernet <interface-list>` | 指定镜像目的端口（手册 8.8.2） | `monitor.destination` | `no monitor session <session> destination interface` |
| 38 | global | `monitor session <session> source interface ethernet <interface-list> {rx \| tx \| both}` | 指定镜像源端口及方向（手册 8.8.2） | `monitor.source` | `no monitor session <session> source interface ethernet <interface-list>` |
| 39 | global | `monitor session <session> source interface ethernet <interface-list> access-list <num> {rx \| tx \| both}` | 指定流镜像源端口及应用规则（手册 8.8.2） | `monitor.source_acl` | `no monitor session <session> source interface ethernet <interface-list> access-list <num>` |
| 40 | if | `rate-violation <200-2000000> [recovery <0-86400>]` | 端口收包速率超阈值时关闭端口，可配置恢复时间（手册 2.1.2） | `interface.rate_violation` | `no rate-violation` |
| 41 | if | `switchport updown notification enable` | 开启/关闭端口 UP/DOWN 事件发送 Trap 的功能（手册 1.2.4） | `interface.updown_notification` | `no switchport updown notification enable` |

## core_03_l3.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | global | `ip route {<ip-prefix> <mask> \| <ip-prefix>/<prefix-length>} {<gateway-address> \| <gateway-interface>} [<distance>]` | 配置静态路由 | `ip.route.static` | `no ip route {<ip-prefix> <mask> \| <ip-prefix>/<prefix-length>} [<gateway-address> \| <gateway-interface>] [<distance>]` |
| 2 | global | `router ospf [<id>] [vrf <vrf-name>]` | 启动 OSPF协议进程 | `router.ospf` | `no router ospf [process <id>]` |
| 3 | router-ospf | `network {<network> <mask> \| <network>/<prefix>} area <area_id>` | 配置某个网段属于某个区域 | `router.ospf.network` | `no network {<network> <mask> \| <network>/<prefix>} area <area_id>` |
| 4 | global | `ip dhcp pool <name>` | 配置 DHCP 地址池 | `dhcp.pool` | `no ip dhcp pool <name>` |
| 5 | dhcp-pool | `network-address <network-number> <mask>` | 配置地址池可分配的地址范围 | `dhcp.pool.network_address` | `no network-address` |
| 6 | dhcp-pool | `network-address <network-number> <prefix-length>` | 配置地址池可分配的地址范围 | `dhcp.pool.network_address` | `no network-address` |
| 7 | dhcp-pool | `network-address <network-number>` | 配置地址池可分配的地址范围 | `dhcp.pool.network_address` | `no network-address` |
| 8 | dhcp-pool | `default-router <address1> [<address2>] [<address3>] [<address4>] [<address5>] [<address6>] [<address7>] [<address8>]` | 为 DHCP客户机配置缺省网关 | `dhcp.pool.default_router` | `no default-router` |
| 9 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show ip route` | 显示IPv4路由表 | `show.ip.route` | `—` |
| 10 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show ip route vrf <vrf-name>` | 显示全局或指定 VRF 的 IPv4 路由表 | `show.ip.route` | `—` |
| 11 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show ip ospf neighbor` | 显示OSPF邻居状态信息 | `show.ip.ospf.neighbor` | `—` |
| 12 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show ip interface {vlan <vlan-id> \| ethernet <interface-list> \| port-channel <port-channel-number> \| loopback <loopback-id>}` | 显示指定三层接口的IP配置及状态信息 | `show.ip.interface` | `—` |
| 13 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show ip interface <interface-name>` | 显示指定接口的IP配置及状态信息 | `show.ip.interface` | `—` |
| 14 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show interface` | 显示所有接口的物理状态、描述、MTU、带宽及三层地址信息 | `show.interface` | `—` |
| 15 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show interface loopback <loopback-id>` | 显示指定 Loopback 接口的详细状态信息 | `show.interface` | `—` |
| 16 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show interface vlan <vlan-id>` | 显示指定 VLAN 接口的详细状态信息 | `show.interface` | `—` |
| 17 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show interface ethernet <interface-list>` | 显示指定以太网端口的详细状态信息 | `show.interface` | `—` |
| 18 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show interface port-channel <port-channel-number>` | 显示指定聚合口的详细状态信息 | `show.interface` | `—` |
| 19 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show ipv6 interface loopback <loopback-id>` | 显示指定 Loopback 接口的 IPv6 状态与地址信息 | `show.ipv6.interface` | `—` |
| 20 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show ipv6 interface vlan <vlan-id>` | 显示指定 VLAN 接口的 IPv6 状态与地址信息 | `show.ipv6.interface` | `—` |
| 21 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show ipv6 interface ethernet <interface-list>` | 显示指定以太网端口的 IPv6 状态与地址信息 | `show.ipv6.interface` | `—` |
| 22 | priv, global, if, vlan, router, router-ospf, router-rip, router-rip-af, router-bgp, router-msdp, router-msdp-peer, dhcp-pool, line, acl-std, acl-ext, time-range, vrf, tunnel, route-map | `show ipv6 interface port-channel <port-channel-number>` | 显示指定聚合口的 IPv6 状态与地址信息 | `show.ipv6.interface` | `—` |
| 23 | if | `ipv6 nd ra-lifetime <seconds>` | 配置路由器公告生存期（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd ra-lifetime` |
| 24 | if | `ipv6 nd suppress-ra` | 禁止 IPv6 路由器公告（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd suppress-ra` |
| 25 | if | `ipv6 nd managed-config-flag` | 标识地址信息由 DHCPv6 获取（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd managed-config-flag` |
| 26 | if | `ipv6 nd other-config-flag` | 标识除地址外的其他信息由 DHCPv6 获取（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd other-config-flag` |
| 27 | if | `ipv6 nd min-ra-interval <seconds>` | 配置路由器公告最小间隔（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd min-ra-interval` |
| 28 | if | `ipv6 nd max-ra-interval <seconds>` | 配置路由器公告最大间隔（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd max-ra-interval` |
| 29 | if | `ipv6 nd prefix <ipv6-address/prefix-length> [off-link] [no-autoconfig]` | 配置路由器公告的地址前缀及参数（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd prefix <ipv6-address/prefix-length>` |
| 30 | if | `ipv6 nd ra-mtu <value>` | 设置发送路由公告的 MTU（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd ra-mtu` |
| 31 | if | `ipv6 nd ra-hoplimit <value>` | 设置发送路由公告的 hoplimit（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd ra-hoplimit` |
| 32 | if | `ipv6 nd reachable-time <seconds>` | 设置发送路由公告的 reachable-time（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd reachable-time` |
| 33 | if | `ipv6 nd retrans-timer <seconds>` | 设置发送路由公告的 retrans-timer（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd retrans-timer` |
| 34 | if | `ipv6 nd ns-interval <seconds>` | 设置 NS 消息发送间隔（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd ns-interval` |
| 35 | if | `ipv6 nd dad attempts <value>` | 设置重复地址检测次数（手册 3.2.2） | `interface.ipv6_nd` | `no ipv6 nd dad attempts` |
| 36 | global | `service dhcpv6` | 启动 DHCPv6 服务（手册 14.1.2） | `ipv6_dhcp.service` | `no service dhcpv6` |
| 37 | global | `ipv6 dhcp pool <poolname>` | 创建/进入 DHCPv6 地址池配置模式（手册 14.1.2） | `ipv6_dhcp.pool` | `no ipv6 dhcp pool <poolname>` |
| 38 | dhcpv6-pool | `network-address <ipv6-pool-start-address> {<ipv6-pool-end-address> \| <prefix-length>} [eui-64]` | 配置 DHCPv6 地址池可分配的地址范围（手册 14.1.2） | `dhcpv6_pool.command` | `no network-address` |
| 39 | dhcpv6-pool | `dns-server <ipv6-address>` | 为 DHCPv6 客户机配置 DNS 服务器（手册 14.1.2） | `dhcpv6_pool.command` | `no dns-server <ipv6-address>` |
| 40 | dhcpv6-pool | `domain-name <domain-name>` | 为 DHCPv6 客户机配置域名（手册 14.1.2） | `dhcpv6_pool.command` | `no domain-name <domain-name>` |
| 41 | dhcpv6-pool | `excluded-address <ipv6-address>` | 排除地址池中不用于动态分配的地址（手册 14.1.2） | `dhcpv6_pool.command` | `no excluded-address <ipv6-address>` |
| 42 | dhcpv6-pool | `lifetime {<valid-time> \| infinity} {<preferred-time> \| infinity}` | 配置 DHCPv6 地址池动态分配地址的生存期（手册 14.1.2） | `dhcpv6_pool.command` | `no lifetime` |
| 43 | if | `ipv6 dhcp server <poolname> [preference <value>] [rapid-commit] [allow-hint]` | 在接口上启动 DHCPv6 服务器功能（手册 14.1.2） | `interface.ipv6_dhcp_server` | `no ipv6 dhcp server <poolname>` |
| 44 | global | `router ipv6 ospf <tag>` | 启动 OSPFv3 路由进程并进入 OSPFv3 协议配置模式（手册 14.5.2） | `ospfv3.router` | `no router ipv6 ospf <tag>` |
| 45 | router-ospfv3 | `router-id <router_id>` | 配置 OSPFv3 进程的 Router ID（手册 14.5.2） | `ospfv3.router_id` | `no router-id` |
| 46 | router-ospfv3 | `passive-interface <ifname>` | 将接口设置为 OSPFv3 只收不发（手册 14.5.2） | `ospfv3.passive_interface` | `no passive-interface <ifname>` |
| 47 | if | `ipv6 router ospf area <area-id> [instance-id <instance-id>]` | 在接口上使能 OSPFv3 路由（手册 14.5.2） | `interface.ospfv3` | `no ipv6 router ospf area <area-id>` |
| 48 | if | `ipv6 ospf cost <cost>` | 指定接口运行 OSPFv3 的代价（手册 14.5.2） | `interface.ospfv3` | `no ipv6 ospf cost` |
| 49 | if | `ipv6 ospf hello-interval <time>` | 配置接口 OSPFv3 HELLO 间隔（手册 14.5.2） | `interface.ospfv3` | `no ipv6 ospf hello-interval` |
| 50 | if | `ipv6 ospf dead-interval <time>` | 配置接口 OSPFv3 邻居失效时间（手册 14.5.2） | `interface.ospfv3` | `no ipv6 ospf dead-interval` |
| 51 | if | `ipv6 ospf priority <priority>` | 配置接口在 OSPFv3 DR 选举中的优先级（手册 14.5.2） | `interface.ospfv3` | `no ipv6 ospf priority` |
| 52 | if | `ip ospf authentication {message-digest \| null}` | 配置接口接受 OSPF 数据包所需的验证方式（手册 4.4.2） | `interface.ospf_auth` | `no ip ospf authentication` |
| 53 | if | `ip ospf authentication-key [0 \| 7] <password>` | 配置接口发送和接收 OSPF 报文所需的验证密钥（手册 4.4.2） | `interface.ospf_auth` | `no ip ospf authentication-key` |
| 54 | router-ospf | `router-id <router_id>` | 配置运行 OSPF 协议三层交换机的 Router ID（手册 4.4.2） | `ospf.router_id` | `no router-id` |
| 55 | global | `service dhcp` | 启动 DHCP 服务器/中继功能（手册 3.14.3） | `dhcp.service` | `no service dhcp` |
| 56 | global | `ip forward-protocol udp bootps` | 中继转发 UDP 67 端口的 DHCP 广播报文（手册 3.14.3） | `dhcp.forward_bootps` | `no ip forward-protocol udp bootps` |
| 57 | if | `ip helper-address <ipaddress>` | 指定 DHCP 中继转发的目标 IP 地址（手册 3.14.3） | `interface.helper_address` | `no ip helper-address <ipaddress>` |

## core_04_security.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | if | `switchport port-security` | 配置端口的port-security功能 | `interface.port_security.enable` | `no switchport port-security` |
| 2 | if | `switchport port-security mac-address <mac-address> [vlan <vlan-id>]` | 配置端口的静态安全 MAC | `interface.port_security.mac_address` | `no switchport port-security mac-address <mac-address>` |
| 3 | if | `switchport port-security maximum <value> [vlan <vlan-list>]` | 配置端口允许的最大安全 MAC地址数 | `interface.port_security.maximum` | `no switchport port-security maximum <value> [vlan <vlan-list>]` |
| 4 | if | `switchport port-security violation {protect \| recovery \| restrict \| shutdown}` | 配置MAC地址数量违规或非安全MAC访问时引发的安全动作 | `interface.port_security.violation` | `no switchport port-security violation` |
| 5 | if | `switchport port-security aging {static \| time <value> \| type {absolute \| inactivity}}` | 使能端口的 port-security老化表项的功能，指定老化时间以及类型等 | `interface.port_security.aging` | `no switchport port-security aging {static \| time \| type}` |
| 6 | priv | `clear port-security {all \| configured \| dynamic \| sticky} [[address <mac-addr> \| interface <interface-id>] [vlan <vlan-id> ]]` | 清除端口的安全 MAC表项 | `system.port_security.clear` | `—` |
| 7 | priv, global | `show port-security [interface <interface-id>] [address \| vlan]` | 显示 port-security 配置信息 | `show.port_security` | `—` |
| 8 | global | `access-list <num> {deny \| permit} {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}}` | 创建或追加一条数字标准 IPv4访问列表规则(rule) | `acl.ipv4.standard.numbered` | `no access-list <num>` |
| 9 | global | `ip access-list standard <name>` | 创建一条命名标准 IPv4访问列表并进入配置模式 | `acl.ipv4.standard.named` | `no ip access-list standard <name>` |
| 10 | acl-std | `{deny \| permit} {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}}` | 创建一条命名标准 IPv4 访问规则（rule） | `acl.ipv4.standard.named.rule` | `no {deny \| permit} {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}}` |
| 11 | global | `ip access-list extended <name>` | 创建一条命名扩展 IPv4 访问列表并进入配置模式 | `acl.ipv4.extended.named` | `no ip access-list extended <name>` |
| 12 | global | `firewall enable` | 全局打开包过滤功能 | `firewall.enable` | `firewall disable` |
| 13 | if | `ip access-group <acl-name> {in\|out} [traffic-statistic]` | 在端口的入口或出口方向上应用一条 IPv4 access-list | `interface.ip_access_group` | `no ip access-group <acl-name> {in\|out}` |
| 14 | priv | `clear access-group {in \| out} statistic interface { <interface-name> \| ethernet <interface-name> }` | 在指定端口清除出口或入口方向包过滤统计信息 | `acl.statistic.clear` | `—` |
| 15 | global | `time-range <time_range_name>` | 创建一个时间范围名称 | `time_range.create` | `no time-range <time_range_name>` |
| 16 | time-range | `absolute-periodic {Monday \| Tuesday \| Wednesday \| Thursday \| Friday \| Saturday \| Sunday} <start_time> to {Monday \| Tuesday \| Wednesday \| Thursday \| Friday \| Saturday \| Sunday} <end_time>` | 配置一周内的各种不同要求的时间范围，每周循环 | `time_range.absolute_periodic` | `no absolute-periodic` |
| 17 | time-range | `periodic {daily \| weekdays \| weekend \| Monday+Tuesday+Wednesday+Thursday+Friday+Saturday+Sunday} <start_time> to <end_time>` | 配置周期性时段 | `time_range.periodic` | `no periodic` |
| 18 | time-range | `absolute start <start_time> <start_date> [end <end_time> <end_date>]` | 创建一个绝对时间范围 | `time_range.absolute` | `no absolute start <start_time> <start_date> [end <end_time> <end_date>]` |
| 19 | global | `access-list <num> {deny \| permit} {icmp \| igmp \| tcp \| udp \| eigrp \| gre \| igrp \| ipinip \| ip \| ospf \| <protocol-num>} {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}} {{<dIpAddr> <dMask>} \| any-destination \| {host-destination <dIpAddr>}} [s-port {<sPort> \| range <sPortMin> <sPortMax>}] [d-port {<dPort> \| range <dPortMin> <dPortMax>}] [precedence <prec>] [tos <tos>] [time-range <time-range-name>]` | 创建或追加一条数字扩展 IPv4访问列表规则(rule) | `acl.ipv4.extended.numbered` | `—` |
| 20 | global | `am enable` | 全局启动或关闭 AM（访问管理）功能 | `am.enable` | `no am enable` |
| 21 | global | `am all [ip-pool \| mac-ip-pool]` | 删除全部用户配置的 MAC-IP 地址池或 IP 地址池或两个地址池都删除 | `am.all` | `no am all [ip-pool \| mac-ip-pool]` |
| 22 | if | `am port` | 启动或关闭端口的 AM 功能 | `interface.am.port` | `no am port` |
| 23 | if | `am ip-pool <ip-address> <num>` | 配置端口允许转发的 IP 地址池 | `interface.am.ip_pool` | `no am ip-pool <ip-address> <num>` |
| 24 | if | `am mac-ip-pool <mac-address> <ip-address>` | 配置端口允许转发的 MAC-IP 绑定表项 | `interface.am.mac_ip_pool` | `no am mac-ip-pool <mac-address> <ip-address>` |
| 25 | priv, global, if | `show am [interface <interface-name>]` | 显示全部或指定端口的 AM 配置信息 | `show.am` | `—` |
| 26 | global | `isolate-port group <group-name>` | 创建或删除端口隔离组（最多16个） | `isolate_port.group` | `no isolate-port group <group-name>` |
| 27 | global | `isolate-port group <group-name> switchport interface ethernet <interface-list>` | 将以太网端口加入或移出端口隔离组 | `isolate_port.group.members_eth` | `no isolate-port group <group-name> switchport interface ethernet <interface-list>` |
| 28 | global | `isolate-port group <group-name> switchport interface port-channel <port-channel-id>` | 将聚合端口加入或移出端口隔离组 | `isolate_port.group.members_po` | `no isolate-port group <group-name> switchport interface port-channel <port-channel-id>` |
| 29 | global | `isolate-port apply {l2 \| l3 \| all}` | 指定端口隔离生效的流量类型 | `isolate_port.apply` | `no isolate-port apply` |
| 30 | priv, global, if | `show isolate-port group [<group-name>]` | 显示端口隔离组及成员端口信息 | `show.isolate_port` | `—` |
| 31 | priv, global | `show port-security interface ethernet <interface-id> [address \| vlan]` | 显示指定以太网端口的 port-security 配置信息 | `show.port_security` | `—` |
| 32 | priv, global | `show port-security interface port-channel <port-channel-id> [address \| vlan]` | 显示指定聚合端口的 port-security 配置信息 | `show.port_security` | `—` |
| 33 | any | `show access-lists` | 显示 IPv4 访问列表内容、被引用次数与规则条数 | `show.access_lists` | `—` |
| 34 | any | `show firewall` | 显示全局包过滤功能状态 | `show.firewall` | `—` |
| 35 | any | `show access-group interface ethernet <interface-id>` | 显示端口上绑定的访问列表及其方向 | `show.access_group_interface` | `—` |
| 36 | acl-ext | `{deny \| permit} ip {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}} {{<dIpAddr> <dMask>} \| any-destination \| {host-destination <dIpAddr>}} [precedence <prec>] [tos <tos>] [time-range <time-range-name>]` | 命名扩展IP访问列表中创建/删除一条IP规则 | `acl.ipv4.extended.named.rule` | `no {deny \| permit} ip {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}} {{<dIpAddr> <dMask>} \| any-destination \| {host-destination <dIpAddr>}} [precedence <prec>] [tos <tos>] [time-range <time-range-name>]` |
| 37 | acl-ext | `{deny \| permit} {tcp \| udp} {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}} [s-port {<sPort> \| range <sPortMin> <sPortMax>}] {{<dIpAddr> <dMask>} \| any-destination \| {host-destination <dIpAddr>}} [d-port {<dPort> \| range <dPortMin> <dPortMax>}] [precedence <prec>] [tos <tos>] [time-range <time-range-name>]` | 命名扩展IP访问列表中创建/删除一条TCP或UDP规则（支持 s-port / d-port） | `acl.ipv4.extended.named.rule` | `no {deny \| permit} {tcp \| udp} {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}} [s-port {<sPort> \| range <sPortMin> <sPortMax>}] {{<dIpAddr> <dMask>} \| any-destination \| {host-destination <dIpAddr>}} [d-port {<dPort> \| range <dPortMin> <dPortMax>}] [precedence <prec>] [tos <tos>] [time-range <time-range-name>]` |
| 38 | acl-ext | `{deny \| permit} icmp {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}} {{<dIpAddr> <dMask>} \| any-destination \| {host-destination <dIpAddr>}} [<icmp-type> [<icmp-code>]] [precedence <prec>] [tos <tos>] [time-range <time-range-name>]` | 命名扩展IP访问列表中创建/删除一条ICMP规则 | `acl.ipv4.extended.named.rule` | `no {deny \| permit} icmp {{<sIpAddr> <sMask>} \| any-source \| {host-source <sIpAddr>}} {{<dIpAddr> <dMask>} \| any-destination \| {host-destination <dIpAddr>}} [<icmp-type> [<icmp-code>]] [precedence <prec>] [tos <tos>] [time-range <time-range-name>]` |
| 39 | if | `arp-guard ip <ipv4-address>` | 配置受保护的 ARP GUARD 地址（手册 3.10.2） | `interface.arp_guard` | `no arp-guard ip <ipv4-address>` |
| 40 | global | `ip dhcp snooping enable` | 开启 DHCP Snooping 功能（手册 3.16.2） | `dhcp.snooping.enable` | `no ip dhcp snooping enable` |
| 41 | global | `ip dhcp snooping binding enable` | 开启 DHCP Snooping 绑定功能（手册 3.16.2） | `dhcp.snooping.binding_enable` | `no ip dhcp snooping binding enable` |
| 42 | if | `ip dhcp snooping action {shutdown \| blackhole} [recovery <0-86400>]` | 设置端口的 DHCP Snooping 自动防御动作（手册 3.16.2） | `interface.dhcp_snooping_action` | `no ip dhcp snooping action` |

## core_05_qos.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | global | `class-map <class-map-name>` | 建立/进入 class-map（分类表）视图 | `qos.class_map.create` | `no class-map <class-map-name>` |
| 2 | global | `policy-map <policy-map-name>` | 建立/进入 policy-map（策略表）视图 | `qos.policy_map.create` | `no policy-map <policy-map-name>` |
| 3 | global | `service-policy input <policy-map-name> vlan <vlan-list>` | 在交换机 VLAN 接口入方向应用策略表（不支持出口策略表） | `qos.service_policy.input_vlan` | `no service-policy input [<policy-map-name>] vlan <vlan-list>` |
| 4 | global | `mls qos queue wdrr weight <weight0> <weight1> <weight2> <weight3> <weight4> <weight5> <weight6> <weight7>` | 全局配置所有端口的 WDRR 出口队列权重（缺省 1 1 1 1 1 1 1 1） | `qos.global.queue_weight` | `no mls qos queue wdrr weight` |
| 5 | global | `mls qos queue weight <weight0> <weight1> <weight2> <weight3> <weight4> <weight5> <weight6> <weight7>` | 全局配置出口队列权重（与 mls qos queue wdrr weight 等价的简写形式） | `qos.global.queue_weight` | `no mls qos queue weight` |
| 6 | class-map | `match access-group <acl-index-or-name>` | class-map 中按 ACL 匹配数据流 | `qos.class_map.match.access_group` | `no match access-group [<acl-index-or-name>]` |
| 7 | class-map | `match vlan <vlan-list>` | class-map 中按 VLAN ID 匹配数据流 | `qos.class_map.match.vlan` | `no match vlan [<vlan-list>]` |
| 8 | class-map | `match cos <cos-list>` | class-map 中按 L2 CoS 匹配数据流 | `qos.class_map.match.cos` | `no match cos [<cos-list>]` |
| 9 | class-map | `match ip dscp <dscp-list>` | class-map 中按 DSCP 匹配数据流 | `qos.class_map.match.ip_dscp` | `no match ip dscp [<dscp-list>]` |
| 10 | class-map | `match ip precedence <precedence-list>` | class-map 中按 IP Precedence 匹配数据流 | `qos.class_map.match.ip_precedence` | `no match ip precedence [<precedence-list>]` |
| 11 | class-map | `match ipv6 access-group <acl-index-or-name>` | class-map 中按 IPv6 ACL 匹配数据流 | `qos.class_map.match.ipv6_access_group` | `no match ipv6 access-group [<acl-index-or-name>]` |
| 12 | class-map | `match ipv6 dscp <dscp-list>` | class-map 中按 IPv6 DSCP 匹配数据流 | `qos.class_map.match.ipv6_dscp` | `no match ipv6 dscp [<dscp-list>]` |
| 13 | class-map | `match ipv6 flowlabel <flowlabel-list>` | class-map 中按 IPv6 Flow Label 匹配数据流 | `qos.class_map.match.ipv6_flowlabel` | `no match ipv6 flowlabel [<flowlabel-list>]` |
| 14 | policy-map | `class <class-map-name> [insert-before <before-class-map-name>]` | 在策略表中引用分类表并进入策略分类表视图 | `qos.policy_map.class` | `no class <class-map-name>` |
| 15 | policy-map-class | `policy <bits_per_second> <normal_burst_bytes>` | 单速单桶监管：配置承诺带宽与突发值 | `qos.policy_map.policy` | `no policy` |
| 16 | policy-map-class | `policy <bits_per_second> <normal_burst_bytes> exceed-action {drop \| transmit \| policied-intp-transmit}` | 单速单桶监管：配置带宽、突发值与超速动作 | `qos.policy_map.policy` | `—` |
| 17 | policy-map-class | `policy <bits_per_second> <normal_burst_bytes> exceed-action set-internal-priority <new-intp>` | 单速单桶监管：超速报文改写内部优先级后转发 | `qos.policy_map.policy` | `—` |
| 18 | policy-map-class | `policy <bits_per_second> <normal_burst_bytes> pir <peak_rate_bps> <maximum_burst_bytes> [exceed-action {drop \| transmit}] [violate-action {drop \| transmit \| policied-intp-transmit}]` | 双速双桶监管：配置 CIR/PIR 与 exceed/violate 动作 | `qos.policy_map.policy_dual` | `—` |
| 19 | policy-map-class | `accounting` | 为策略分类表开启流量统计（green/yellow/red） | `qos.policy_map.accounting` | `no accounting` |
| 20 | policy-map-class | `set internal priority <new-intp>` | 为分类后的流量分配新的内部优先级 | `qos.policy_map.set_internal_priority` | `no set internal priority` |
| 21 | policy-map-class | `set ip precedence <new-precedence>` | 为分类后的流量分配新的内部优先级（手册案例 3 写法） | `qos.policy_map.set_ip_precedence` | `no set ip precedence` |
| 22 | policy-map-class | `drop` | 对分类后的流量执行丢弃动作 | `qos.policy_map.action_drop` | `no drop` |
| 23 | policy-map-class | `transmit` | 对分类后的流量执行转发动作 | `qos.policy_map.action_transmit` | `no transmit` |
| 24 | policy-map-class | `policy aggregate <aggregate-policy-name>` | 为分类后的流量应用聚合策略 | `qos.policy_map.policy_aggregate` | `no policy aggregate` |
| 25 | if | `service-policy input <policy-map-name>` | 在端口入方向应用策略表（出口方向不支持策略表） | `qos.if.service_policy` | `no service-policy input [<policy-map-name>]` |
| 26 | if | `mls qos trust {cos \| dscp}` | 配置端口信任模式（EXP>DSCP>COS，可同时配置） | `qos.if.trust` | `no mls qos trust {cos \| dscp}` |
| 27 | if | `mls qos cos <default-cos>` | 配置端口缺省 CoS 值 | `qos.if.default_cos` | `no mls qos cos` |
| 28 | if | `mls qos internal-priority <default-intp>` | 配置端口缺省内部优先级值 | `qos.if.default_intp` | `no mls qos internal-priority` |
| 29 | if | `pass-through-cos` | 禁止从本端口进入的报文在出口被重写 L2 CoS 值 | `qos.if.pass_through_cos` | `no pass-through-cos` |
| 30 | if | `pass-through-dscp` | 禁止从本端口进入的报文在出口被重写 DSCP 值 | `qos.if.pass_through_dscp` | `no pass-through-dscp` |
| 31 | if | `mls qos queue algorithm {sp \| wdrr}` | 配置端口队列调度算法 | `qos.if.queue_algorithm` | `no mls qos queue algorithm` |
| 32 | any | `show class-map [<class-map-name>]` | 显示 QoS 分类表信息 | `show.qos.class_map` | `—` |
| 33 | any | `show policy-map [<policy-map-name>]` | 显示 QoS 策略表信息 | `show.qos.policy_map` | `—` |
| 34 | any | `show mls qos interface [<interface-id>]` | 显示 QoS 在交换机端口上的配置信息 | `show.qos.mls_interface` | `—` |
| 35 | any | `show mls qos interface ethernet <interface-id>` | 显示指定以太网端口的 QoS 配置信息 | `show.qos.mls_interface` | `—` |
| 36 | any | `show mls qos interface <interface-id> policy` | 显示端口上应用的策略表及其内容 | `show.qos.mls_interface_policy` | `—` |
| 37 | any | `show mls qos interface ethernet <interface-id> policy` | 显示指定以太网端口应用的策略表及其内容 | `show.qos.mls_interface_policy` | `—` |
| 38 | any | `show mls qos interface <interface-id> queuing` | 显示端口出口队列调度与权重 | `show.qos.mls_interface_queuing` | `—` |
| 39 | any | `show mls qos interface ethernet <interface-id> queuing` | 显示指定以太网端口的出口队列调度与权重 | `show.qos.mls_interface_queuing` | `—` |
| 40 | any | `show mls qos vlan <vlan-id>` | 显示 QoS 在交换机 VLAN 接口上的配置信息 | `show.qos.mls_vlan` | `—` |
| 41 | any | `show mls qos aggregate-policy [<aggregate-policy-name>]` | 显示 QoS 集合策略配置信息 | `show.qos.aggregate_policy` | `—` |
| 42 | priv, global | `clear mls qos statistics` | 清除所有 Policy Map 的 Accounting 统计数据 | `system.qos.clear_statistics` | `—` |
| 43 | priv, global | `clear mls qos statistics {interface <interface-id> \| vlan <vlan-id>}` | 清除指定端口或 VLAN 的 Policy Map Accounting 数据 | `system.qos.clear_statistics` | `—` |

## core_06_redirect.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | if | `access-group <aclname> redirect to interface {ethernet <IFNAME> \| <IFNAME>}` | 为端口指定基于流的重定向：把本端口收到的匹配 ACL 的帧改从指定目的端口转发（手册 6.13.2） | `redirect.if.access_group` | `no access-group <aclname> redirect` |
| 2 | if | `match vlan <vlan-id> redirect interface {ethernet <IFNAME> \| <IFNAME>}` | 配置端口的 VLAN 重定向：把该 VLAN 的帧重定向到指定目的端口（手册 6.13.2） | `redirect.if.match_vlan` | `no match vlan <vlan-id> redirect` |
| 3 | global | `port-redirect match vlan <vlan-id> source-port ethernet <source-ifname> destination-port ethernet <dest-ifname>` | 全局配置端口 VLAN 重定向，指定源端口与目的端口（手册 6.13.2） | `redirect.port_redirect` | `no port-redirect match vlan <vlan-id> source-port ethernet <source-ifname> destination-port ethernet <dest-ifname>` |
| 4 | global | `vlan-port-redirect vlan maximum <1-1000>` | 设置每个端口 redirect 的 VLAN 数最大值（手册 6.13.2） | `redirect.vlan_maximum` | `no vlan-port-redirect vlan maximum` |
| 5 | any | `show flow-based-redirect` | 显示当前系统中配置的基于流的重定向信息（手册 6.13.2） | `show.flow_based_redirect` | `—` |
| 6 | any | `show flow-based-redirect interface {ethernet <interface-id> \| <interface-id>}` | 显示指定端口上配置的基于流的重定向信息（手册 6.13.2） | `show.flow_based_redirect` | `—` |

## 01_system.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | any | `show privilege` | 显示当前用户权限。 | `show.privilege` | `—` |
| 2 | priv | `clock set <HH:MM:SS> [YYYY.MM.DD]` | 设置系统日期和时钟。 | `system.clock` | `—` |
| 3 | priv | `show version` | 显示交换机版本信息。 | `show.version` | `—` |
| 4 | priv | `write` | 将当前运行时配置参数(running-config)保存到 Flash Memory。 | `builtin.write` | `—` |
| 5 | priv | `show users` | 显示通过 telnet 和 ssh 登陆的用户信息，包括线路号，登陆的用户名及用户的IP。 | `show.users` | `—` |
| 6 | priv | `show telnet login` | 显示当前与交换机建立 Telnet 连接的客户端线路、用户名及客户端 IP。 | `show.telnet_login` | `—` |
| 7 | priv | `clear line vty <0-31>` | 删除指定线路上登录的用户，强制 telnet 或 ssh 登录的用户下线。 | `system.clear_line_vty` | `—` |
| 8 | priv | `show history all-users [detail]` | 显示所有登录用户的历史命令记录，可选 detail 参数显示详细信息。 | `show.history_all_users` | `—` |
| 9 | global | `snmp-server enable` | 打开交换机作为 SNMP 代理服务器功能。 | `snmp.enable` | `no snmp-server enable` |
| 10 | global | `snmp-server community {ro \| rw} {0 \| 7} <string> [access {<num-std>\|<name>}] [ipv6-access {<ipv6-num-std>\|<ipv6-name>}] [read <read-view-name>] [write <write-view-name>]` | 设置交换机的 SNMP 团体字符串。 | `snmp.community` | `no snmp-server community <string> [access {<num-std>\|<name>}] [ipv6-access {<ipv6-num-std>\|<ipv6-name>}]` |
| 11 | global | `cluster run [key <WORD>] [vid <VID>]` | 启动或停止交换机本设备的集群功能。 | `cluster.run` | `no cluster run` |
| 12 | priv | `cd usb:` | 进行USB存储设备的挂载，并进入 USB盘符。 | `system.cd` | `—` |
| 13 | priv | `show [member <member-id>] slot <slot-id>` | 显示各板卡基本信息。 | `show.slot` | `—` |

## 02_system.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | if | `lldp tooManyNeighbors {discard\|delete}` | 设置当 Remote Table 满时的操作类型。 | `interface.lldp.too_many` | `—` |
| 2 | priv, global | `show lldp [interface ethernet <IFNAME>]` | 显示当前(或指定端口)LLDP配置信息。 | `show.lldp` | `—` |
| 3 | if | `clear lldp remote-table` | 清空端口Remote-table。 | `interface.lldp.clear` | `—` |
| 4 | global | `mtu [<mtu-value>]` | 启用 mtu帧的收发功能。 | `system.mtu` | `no mtu` |
| 5 | global | `bpdu-tunnel dmac <mac>` | 配置全局隧道MAC地址。 | `system.bpdu_tunnel.dmac` | `no bpdu-tunnel dmac` |
| 6 | if | `bpdu-tunnel {stp\|gvrp\|uldp\|lacp\|dot1x}` | 开启端口上支持隧道功能。 | `interface.bpdu_tunnel` | `no bpdu-tunnel {stp\|gvrp\|uldp\|lacp\|dot1x}` |
| 7 | user, priv, global | `show transceiver [interface ethernet <interface-list>] [detail]` | 显示收发器的监测信息。 | `show.transceiver` | `—` |
| 8 | if | `transceiver threshold {default \| {temperature \| voltage \| bias \| rx-power \| tx-power} {high-alarm \| low-alarm \| high-warn \| low-warn} {<value> \| default}}` | 配置收发器（transceiver）各监测参数的报警或警告阈值。 | `interface.transceiver.threshold` | `—` |
| 9 | global | `transceiver-monitoring interval <minutes>` | 配置收发器（transceiver）的软件监控的时间间隔。 | `system.transceiver_monitoring.interval` | `no transceiver-monitoring interval` |
| 10 | if | `transceiver-monitoring {enable \| disable}` | 设定端口是否开启软件监控功能。开启后系统才会记录异常状态，关闭时清空异常信息。 | `interface.transceiver_monitoring` | `—` |
| 11 | if | `ethernet-oam mode {active \| passive}` | 配置 EFM OAM 的工作模式，默认为 active主动模式。 | `interface.ethernet_oam.mode` | `—` |
| 12 | if | `ethernet-oam` | 使能端口 EFM OAM 功能。 | `interface.ethernet_oam` | `no ethernet-oam` |
| 13 | vlan | `supervlan` | 创建 supervlan。 | `vlan.supervlan` | `no supervlan` |
| 14 | vlan | `subvlan WORD` | 指定 subvlan。 | `vlan.subvlan` | `no subvlan {WORD \| all}` |
| 15 | if | `ip-addr-range <ipv4-address> to <ipv4-address>` | 指定接口的地址范围。 | `interface.ip_addr_range` | `no ip-addr-range` |
| 16 | if | `arp-proxy subvlan {WORD \| all}` | 开启 subvlan 的 arp-proxy 功能。 | `interface.arp_proxy` | `no arp-proxy subvlan {WORD \| all}` |

## 03_system.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | global | `ip vrf <vrf-name>` | 创建VRF实例 | `vrf.instance` | `no ip vrf <vrf-name>` |
| 2 | vrf | `rd <ASN:nn_or_IP-address:nn>` | 配置VRF实例的RD | `vrf.rd` | `—` |
| 3 | vrf | `route-target {import \| export \| both} <rt-value>` | 配置 VRF实例的RT | `vrf.rt` | `no route-target {import \| export \| both} <rt-value>` |
| 4 | if | `ip vrf forwarding <vrf-name>` | 配置 VRF实例与接口关联 | `interface.vrf_forwarding` | `no ip vrf forwarding <vrf-name>` |
| 5 | if | `ip address <ip-address> <mask>` | 配置直连接口的私网 IP地址 | `interface.ip_address` | `no ip address <ip-address> <mask>` |
| 6 | if | `ipv6 address <ipv6-address/prefix-length> [eui-64]` | 配置 IPv6地址，包括可聚合全球单播地址，本地站点地址，本地链路地址 | `interface.ipv6_address` | `no ipv6 address <ipv6-address/prefix-length>` |
| 7 | tunnel | `tunnel nexthop <ipv4-address>` | 配置隧道的下一跳 IPv4地址 | `tunnel.nexthop` | `no tunnel nexthop` |
| 8 | tunnel | `tunnel mode {gre \| ipv6ip [6to4 \| isatap]}` | 配置隧道模式 | `tunnel.mode` | `no tunnel mode` |
| 9 | global | `ipv6 route <ipv6-address/prefix-length> {<interface-type> <interface-number> \| tunnel <tnl-id>}` | 配置隧道路由 | `route.ipv6` | `no ipv6 route <ipv6-address/prefix-length> {<interface-type> <interface-number> \| tunnel <tnl-id>}` |
| 10 | global | `ip fib optimize` | 配置交换机使用优化 IP路由聚合算法 | `ip.fib.optimize` | `no ip fib optimize` |
| 11 | global | `l3-station-move` | 启动或者关闭 l3 station move 功能 | `ip.l3_station_move` | `no l3-station-move` |
| 12 | global | `hardware tunnel-capacity <size>` | 设置硬件隧道和 MPLS容量 | `hardware.tunnel_capacity` | `no hardware tunnel-capacity` |
| 13 | global | `anti-arpscan enable` | 打开防 ARP 扫描功能 | `arp.anti_arpscan.enable` | `no anti-arpscan enable` |
| 14 | if | `anti-arpscan trust port` | 配置端口为防 ARP 扫描的信任端口 | `interface.anti_arpscan.trust` | `no anti-arpscan trust port` |
| 15 | priv | `debug anti-arpscan` | 打开防 ARP 扫描调试开关，查看调试信息 | `debug.anti_arpscan` | `no debug anti-arpscan` |
| 16 | dhcp-pool | `hardware-address <hardware-address> [{Ethernet \| IEEE802\|<type-number>}]` | 在手工分配地址时，指定/删除用户的硬件地址 | `dhcp.pool.hardware_address` | `no hardware-address` |
| 17 | dhcp-pool | `host <address>` | 在手工绑定地址时，配置/删除分配给指定客户机的用户的 IP地址 | `dhcp.pool.host` | `no host` |
| 18 | dhcp-pool | `host <address> <mask>` | 在手工绑定地址时，配置/删除分配给指定客户机的用户的 IP地址 | `dhcp.pool.host` | `no host` |
| 19 | dhcp-pool | `host <address> <prefix-length>` | 在手工绑定地址时，配置/删除分配给指定客户机的用户的 IP地址 | `dhcp.pool.host` | `no host` |
| 20 | dhcp-pool | `client-identifier <unique-identifier>` | 在手工绑定地址时，指定/删除用户的唯一标识 | `dhcp.pool.client_identifier` | `no client-identifier` |
| 21 | global | `ip dhcp conflict logging` | 打开/关闭 DHCP 服务器检测地址冲突的日志功能 | `dhcp.conflict.logging` | `no ip dhcp conflict logging` |
| 22 | priv | `clear ip dhcp conflict {<address> \| all}` | 删除单条地址冲突的记录或全部地址的冲突记录 | `dhcp.conflict.clear` | `—` |
| 23 | global | `ip user helper-address A.B.C.D [port <udpport>] source <ipAddr> [secondary]` | 配置或删除 helper address地址 | `ip.user_helper_address` | `no ip user helper-address [secondary]` |
| 24 | global | `ip dhcp snooping binding arp` | 开启或关闭 DHCP snooping绑定 ARP功能 | `dhcp.snooping.binding_arp` | `no ip dhcp snooping binding arp` |
| 25 | if | `ip dhcp snooping trust` | 设置或删除端口的 DHCP snooping信任属性 | `interface.dhcp_snooping_trust` | `no ip dhcp snooping trust` |
| 26 | if | `ip dhcp snooping binding dot1x` | 开启或关闭 DHCP snooping绑定 dot1x 功能 | `interface.dhcp_snooping_binding_dot1x` | `no ip dhcp snooping binding dot1x` |
| 27 | dhcp-pool | `option 60 ascii LINE` | 在 ip dhcp pool 模式下以ascii 格式配置option 60字符串 | `dhcp.pool.option60.ascii` | `no option 60` |
| 28 | dhcp-pool | `option 43 ascii LINE` | 在 ip dhcp pool 模式下以ascii 格式配置option 43字符串 | `dhcp.pool.option43.ascii` | `no option 43` |
| 29 | dhcp-pool | `option 60 hex WORD` | 在 ip dhcp pool 模式下以 hex 格式配置option 60字符串 | `dhcp.pool.option60.hex` | `no option 60` |
| 30 | dhcp-pool | `option 43 hex WORD` | 在 ip dhcp pool 模式下以 hex 格式配置option 43字符串 | `dhcp.pool.option43.hex` | `no option 43` |
| 31 | dhcp-pool | `option 60 ip A.B.C.D` | 在 ip dhcp pool 模式下以 IP格式配置option 60 字符串 | `dhcp.pool.option60.ip` | `no option 60` |
| 32 | dhcp-pool | `option 43 ip A.B.C.D` | 在 ip dhcp pool 模式下以 IP格式配置option 43 字符串 | `dhcp.pool.option43.ip` | `no option 43` |
| 33 | global | `ipv6 enable` | 在交换机上全局启动IPv6功能 | `ipv6.enable` | `no ipv6 enable` |
| 34 | if | `description <text>` | 配置当前三层/二层接口的描述信息 | `interface.description` | `no description` |
| 35 | if | `bandwidth <bandwidth>` | 配置接口的带宽值 | `interface.bandwidth` | `no bandwidth` |
| 36 | if | `mtu <mtu-value>` | 配置接口的 MTU 值 | `interface.mtu` | `no mtu` |
| 37 | if | `no ip address` | 删除当前接口的全部 IPv4 地址 | `interface.ip_address` | `—` |
| 38 | if | `shutdown` | 关闭或激活当前接口 | `interface.shutdown` | `no shutdown` |
| 39 | global | `interface tunnel <tnl-id>` | 创建或进入 Tunnel 隧道接口配置模式 | `interface.tunnel` | `no interface tunnel <tnl-id>` |

## 04_system.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | route-map | `set aggregator as <as-number> <ip_addr>` | 为 BGP 聚合者分配一个 AS 号 | `route_map.set.aggregator` | `no set aggregator as [<as-number> <ip_addr>]` |
| 2 | route-map | `set as-path prepend <as-num>` | 在 BGP 路由信息的 as-path 系列前加入指定的 AS 号 | `route_map.set.as_path_prepend` | `no set as-path prepend [<as-num>]` |
| 3 | route-map | `set atomic-aggregate` | 设置BGP原子聚合属性 | `route_map.set.atomic_aggregate` | `no set atomic-aggregate` |
| 4 | route-map | `set comm-list {<community-list-name> \| <community-list-num>} delete` | 删除BGP团体属性值 | `route_map.set.comm_list` | `no set comm-list {<community-list-name> \| <community-list-num>} delete` |
| 5 | route-map | `set community [<AA:NN>] [internet] [local-AS] [no-advertise] [no-export] [none] [additive]` | 设置BGP团体属性值 | `route_map.set.community` | `no set community [<AA:NN>] [internet] [local-AS] [no-advertise] [no-export] [none] [additive]` |
| 6 | route-map | `set extcommunity {rt \| soo} <AA:NN>` | 设置BGP扩展团体属性 | `route_map.set.extcommunity` | `no set extcommunity {rt \| soo} [<AA:NN>]` |
| 7 | route-map | `set ip next-hop <ip_addr>` | 设置下一跳IP地址 | `route_map.set.ip_next_hop` | `no set ip next-hop [<ip_addr>]` |
| 8 | route-map | `set local-preference <pre_val>` | 设置本地优先级 | `route_map.set.local_preference` | `no set local-preference [<pre_val>]` |
| 9 | route-map | `set metric <metric_val>` | 设置路由度量值 | `route_map.set.metric` | `no set metric [<metric_val>]` |
| 10 | route-map | `set metric-type {type-1 \| type-2}` | 设置 OSPF 度量类型 | `route_map.set.metric_type` | `no set metric-type [{type-1 \| type-2}]` |
| 11 | route-map | `set origin {egp \| igp \| incomplete}` | 设置BGP路由源 | `route_map.set.origin` | `no set origin [{egp \| igp \| incomplete}]` |
| 12 | route-map | `set originator-id <ip_addr>` | 设置路由起源者 ID | `route_map.set.originator_id` | `no set originator-id [<ip_addr>]` |
| 13 | route-map | `set tag <tag_val>` | 设置 OSPF 路由 tag 值 | `route_map.set.tag` | `no set tag [<tag_val>]` |
| 14 | route-map | `set vpnv4 next-hop <ip_addr>` | 设置 BGP VPNv4 下一跳地址 | `route_map.set.vpnv4_next_hop` | `no set vpnv4 next-hop [<ip_addr>]` |
| 15 | route-map | `set weight <weight_val>` | 设置BGP路由权重 | `route_map.set.weight` | `no set weight [<weight_val>]` |
| 16 | global | `ip prefix-list <list_name> description <description>` | 对前缀列表进行描述 | `ip.prefix_list.description` | `no ip prefix-list <list_name> description` |
| 17 | global | `ip prefix-list <list_name> [seq <sequence_number>] {deny \| permit} {any \| <ip_addr/mask_length> [ge <min_prefix_len>] [le <max_prefix_len>]}` | 配置前缀列表 | `ip.prefix_list.rule` | `no ip prefix-list <list_name> [seq <sequence_number>] [{deny \| permit} {any \| <ip_addr/mask_length> [ge <min_prefix_len>] [le <max_prefix_len>]}]` |
| 18 | priv, global | `show ip rip aggregate` | 显示聚合路由信息 | `show.ip.rip.aggregate` | `—` |
| 19 | router-rip | `redistribute ospf [<process-id>] [metric <value>] [route-map <word>]` | 启动或者关闭RIP引入其他OSPF进程路由功能 | `router.rip.redistribute.ospf` | `no redistribute ospf [<process-id>]` |
| 20 | priv, global | `show ip rip redistribute` | 显示RIP进程引入其它外部路由的配置信息 | `show.ip.rip.redistribute` | `—` |
| 21 | priv | `debug rip redistribute message send` | 打开或关闭 RIP引入其他OSPF进程路由的命令下发调试开关 | `debug.rip.redistribute.message` | `no debug rip redistribute message send` |
| 22 | priv | `debug rip redistribute route receive` | 打开或关闭 RIP 进程收到 nsm 发来的路由信息的调试开关 | `debug.rip.redistribute.route` | `no debug rip redistribute route receive` |
| 23 | router-rip | `address-family ipv4 vrf <vrf-name>` | 配置在 PE路由器上的VRF 配置RIP地址族 | `router.rip.address_family` | `no address-family ipv4 vrf <vrf-name>` |
| 24 | router-rip-af | `exit-address-family` | 退出地址族模式 | `router.address_family.exit` | `—` |
| 25 | if | `ip ospf hello-interval <time>` | 配置接口周期发送 HELLO 数据包的时间间隔 | `interface.ospf.hello_interval` | `no ip ospf hello-interval` |
| 26 | if | `ip ospf dead-interval <time>` | 配置认定相邻三层交换机失效的时间间隔 | `interface.ospf.dead_interval` | `no ip ospf dead-interval` |
| 27 | if | `ip ospf transit-delay <time>` | 设置在接口上传送链路状态广播的时延值 | `interface.ospf.transit_delay` | `no ip ospf transit-delay` |
| 28 | if | `ip ospf retransmit <time>` | 配置接口与邻接三层交换机之间传送链路状态通告时的重传间隔 | `interface.ospf.retransmit` | `no ip ospf retransmit` |
| 29 | router-ospf | `redistribute { bgp \| connected \| static \| rip \| kernel} [ metric-type { 1 \| 2 } ] [ tag <tag> ] [ metric <cost_value> ] [ route-map <WORD>]` | 引入其他协议发现路由和静态路由作为外部路由信息 | `router.ospf.redistribute` | `no redistribute { bgp \| connected \| static \| rip \| kernel }` |
| 30 | router-ospf | `timers spf <interval>` | 配置 OSPF 的 SPF 定时器 | `router.ospf.timers.spf` | `no timers spf` |
| 31 | router-ospf | `overflow database {<max-LSA> [hard \| soft] \| external <max-LSA> <recover-time>}` | 配置当前 OSPF 进程数据库中 LSA 的限制 | `router.ospf.overflow_database` | `no overflow database [external <max-LSA> <recover-time>]` |
| 32 | router-ospf | `area <id> {authentication [message-digest] \| default-cost <cost> \| filter-list {access \| prefix} <WORD> {in \| out} \| nssa [default-information-originate \| no-redistribution \| no-summary \| translator-role] \| range <range> \| stub [no-summary] \| virtual-link <neighbor>}` | 配置OSPF区域下的参数（STUB域，NSSA 域和虚链路） | `router.ospf.area` | `no area <id> {authentication \| default-cost \| filter-list {access \| prefix} <WORD> {in \| out} \| nssa [default-information-originate \| no-redistribution \| no-summary \| translator-role] \| range <range> \| stub [no-summary] \| virtual-link <neighbor>}` |
| 33 | if | `ip ospf priority <priority>` | 配置接口在选举“指定三层交换机”时的优先级 | `interface.ospf.priority` | `no ip ospf priority` |
| 34 | router-ospf | `log-adjacency-changes detail` | 设置是否记录 ospf 邻居变化的日志信息 | `router.ospf.log_adjacency_changes` | `no log-adjacency-changes detail` |
| 35 | router-bgp | `timers bgp <keepalive> <holdtime>` | 设置所有邻居的 BGP 定时器 | `router.bgp.timers` | `no timers bgp` |
| 36 | router-bgp | `neighbor {<ip-address> \| <TAG>} timers <keepalive> <holdtime>` | 设置某个特定的邻居的 keepalve 和 holdtime 定时器时间 | `router.bgp.neighbor.timers` | `no neighbor {<ip-address> \| <TAG>} timers` |
| 37 | router-bgp | `neighbor {<ip-address> \| <TAG>} advertisement-interval <seconds>` | 设置发送BGP路由更新信息之间的最小间隔 | `router.bgp.neighbor.advertisement_interval` | `no neighbor {<ip-address> \| <TAG>} advertisement-interval` |
| 38 | router-bgp | `bgp default local-preference <value>` | 改变默认的本地优先级 | `router.bgp.default.local_preference` | `no bgp default local-preference` |
| 39 | global | `ip route {<ip-prefix> <mask> \| <ip-prefix>/<prefix-length>} null0 [<distance>]` | 配置静态黑洞路由 | `ip.route.blackhole` | `no ip route {<ip-prefix> <mask> \| <ip-prefix>/<prefix-length>} null0` |
| 40 | global | `maximum-paths <1-32>` | 配置等价路由的最大数目 | `router.ecmp.maximum_paths` | `no maximum-paths` |
| 41 | global | `load-balance {dst-src-mac \| dst-src-ip \| dst-src-mac-ip }` | 设置交换机的 load-balance，同时作用于 port-group与 ECMP功能 | `system.load_balance` | `—` |
| 42 | global | `route-map <map_name> {deny \| permit} <sequence_num>` | 配置 route-map 及其节点 | `route_map.create` | `no route-map <map_name>` |
| 43 | global | `router rip` | 打开 RIP 协议 | `router.rip` | `no router rip` |
| 44 | global | `router bgp <as-number>` | 启动 BGP 路由进程 | `router.bgp` | `no router bgp <as-number>` |
| 45 | router-rip | `network {<A.B.C.D/M> \| vlan <vlan-id> \| <ifname>}` | 设定运行 RIP 协议的网段或接口 | `router.rip.network` | `no network {<A.B.C.D/M> \| vlan <vlan-id> \| <ifname>}` |
| 46 | router-rip | `version {1 \| 2}` | 配置 RIP 版本 | `router.rip.version` | `no version` |
| 47 | router-rip-af | `network {<A.B.C.D/M> \| vlan <vlan-id> \| <ifname>}` | 在 VRF 地址族下设定运行 RIP 协议的网段或接口 | `router.rip.af.network` | `no network {<A.B.C.D/M> \| vlan <vlan-id> \| <ifname>}` |
| 48 | router-rip-af | `redistribute {connected \| static \| ospf \| bgp}` | 在 VRF 地址族下配置 RIP 引入其他路由 | `router.rip.af.redistribute` | `no redistribute {connected \| static \| ospf \| bgp}` |

## 05_system.json

| # | mode | syntax | 说明 | state_key | no 形式 |
|---|---|---|---|---|---|
| 1 | if | `ip pim dense-mode` | 启动本接口 PIM-DM 协议 | `interface.pim_dm.enable` | `no ip pim dense-mode` |
| 2 | global | `ip pim multicast-routing` | 全局启动 PIM 组播路由协议 | `global.pim.multicast_routing` | `no ip pim multicast-routing` |
| 3 | if | `ip pim hello-interval <interval>` | 配置接口 PIM-SM hello 报文间隔时间 | `interface.pim_sm.hello_interval` | `no ip pim hello-interval` |
| 4 | if | `ip pim hello-holdtime <value>` | 配置接口 PIM-SM hello报文中的holdtime 域的值 | `interface.pim_sm.hello_holdtime` | `no ip pim hello-holdtime` |
| 5 | if | `ip pim neighbor-filter {<access-list-number> }` | 配置邻居访问列表进行过滤 | `interface.pim_sm.neighbor_filter` | `no ip pim neighbor-filter {<access-list-number> }` |
| 6 | if | `ip pim bsr-border` | 配置接口为 PIM-DM 边缘接口 | `interface.pim_sm.bsr_border` | `no ip pim bsr-border` |
| 7 | global | `ip pim rp-address <A.B.C.D> [<A.B.C.D/M>]` | 为全局或某个组播地址范围的组播组配置静态 RP | `global.pim_sm.rp_address` | `no ip pim rp-address <A.B.C.D> {all \| <A.B.C.D/M>}` |
| 8 | global | `ip multicast unresolved-cache aging-time <value>` | 配置内核组播路由缓存时间 | `global.multicast.unresolved_cache_aging_time` | `no ip multicast unresolved-cache aging-time` |
| 9 | if | `ip pim sparse-mode` | 启动本接口 PIM-SM 协议 | `interface.pim_sm.enable` | `no ip pim sparse-mode` |
| 10 | router-msdp | `peer <peer-address>` | 创建 MSDP Peer | `msdp.peer` | `no peer <peer-address>` |
| 11 | router-msdp-peer | `connect-source <interface-type> <interface-number>` | 配置 MSDP Peer的Connect-Source 接口 | `msdp.peer.connect_source` | `no connect-source` |
| 12 | router-msdp-peer | `description <text>` | 配置 MSDP对等体的描述信息 | `msdp.peer.description` | `no description` |
| 13 | router-msdp-peer | `remote-as <as-num>` | 配置 MSDP Peer的AS号 | `msdp.peer.remote_as` | `no remote-as <as-num>` |
| 14 | router-msdp-peer | `mesh-group <name>` | 配置 MSDP Peer 加入指定全连接组 | `msdp.peer.mesh_group` | `no mesh-group <name>` |
| 15 | router-msdp | `redistribute [list {<acl-list-number> \| <acl-name>}]` | 配置 SA报文创建过滤策略 | `msdp.redistribute` | `no redistribute` |
| 16 | router-msdp | `sa-filter {in \| out}` | 配置 SA报文接收和转发过滤规则 | `msdp.sa_filter` | `no sa-filter {in \| out}` |
| 17 | router-msdp | `sa-filter {in \| out} list {<acl-number> \| <acl-name>}` | 配置 SA报文接收和转发过滤规则 | `msdp.sa_filter` | `no sa-filter {in \| out} list {<acl-number> \| <acl-name>}` |
| 18 | router-msdp | `sa-filter {in \| out} rp-list {<rp-acl-number> \| <rp-acl-name>}` | 配置 SA报文接收和转发过滤规则 | `msdp.sa_filter` | `no sa-filter {in \| out} rp-list {<rp-acl-number> \| <rp-acl-name>}` |
| 19 | router-msdp-peer | `sa-request` | 配置发送 SA请求报文 | `msdp.peer.sa_request` | `no sa-request` |
| 20 | router-msdp | `sa-request-filter [list {<access-list-number> \| <access-list-name>}]` | 配置 SA-Request报文过滤策略 | `msdp.sa_request_filter` | `no sa-request-filter [list {<access-list-number> \| <access-list-name>}]` |
| 21 | global | `ip multicast ssm {default \| range <access-list-number>}` | 配置 pim ssm 组播组地址范围 | `global.pim_ssm.range` | `no ip multicast ssm` |
| 22 | global | `access-list <5000-5099> {deny\|permit} ip {{<source> <source-wildcard>}\|{host-source <source-host-ip>}\|any-source} {{<destination> <destination-wildcard>}\|{host-destination <destination-host-ip>}\|any-destination}` | 配置源受控使用的规则 | `global.access_list.source_control` | `no access-list <5000-5099> {deny\|permit} ip {{<source> <source-wildcard>}\|{host-source <source-host-ip>}\|any-source} {{<destination> <destination-wildcard>}\|{host-destination <destination-host-ip>}\|any-destination}` |
| 23 | if | `ip multicast source-control access-group <5000-5099>` | 把源受控使用的规则配置到端口上 | `interface.multicast.source_control` | `no ip multicast source-control access-group <5000-5099>` |
| 24 | if | `ip dvmrp enable` | 在接口上启动 DVMRP 协议 | `interface.dvmrp.enable` | `no ip dvmrp enable` |
| 25 | vlan | `multicast-vlan` | 配置一个 VLAN 启动组播 VLAN 功能 | `vlan.multicast_vlan` | `no multicast-vlan` |
| 26 | vlan | `multicast-vlan association <vlan-list>` | 将一个组播 VLAN 与多个 VLAN 关联 | `vlan.multicast_vlan.association` | `no multicast-vlan association <vlan-list>` |
| 27 | vlan | `multicast-vlan association interface {ethernet \| port-channel} <IFNAME>` | 将特定端口关联到组播 VLAN 上 | `vlan.multicast_vlan.association.interface` | `no multicast-vlan association interface {ethernet \| port-channel} <IFNAME>` |
| 28 | vlan | `multicast-vlan mode {dynamic\| compatible}` | 配置组播vlan的两种模式 | `vlan.multicast_vlan.mode` | `no multicast-vlan mode {dynamic\| compatible}` |
| 29 | global | `ip igmp snooping vlan <vlan-id>` | 启动组播 VLAN 的 IGMP Snooping 功能 | `global.igmp_snooping.vlan` | `no ip igmp snooping vlan <vlan-id>` |
| 30 | global | `ip igmp snooping` | 启动 IGMP Snooping功能 | `global.igmp_snooping` | `no ip igmp snooping` |
| 31 | global | `ipv6 mld snooping vlan <vlan-id>` | 启动组播 VLAN的 MLD Snooping功能 | `global.mld_snooping.vlan` | `no ipv6 mld snooping vlan <vlan-id>` |
| 32 | global | `ipv6 mld snooping` | 启动 MLD Snooping 功能 | `global.mld_snooping` | `no ipv6 mld snooping` |
| 33 | global | `router msdp` | 启动 MSDP 功能 | `router.msdp` | `no router msdp` |
