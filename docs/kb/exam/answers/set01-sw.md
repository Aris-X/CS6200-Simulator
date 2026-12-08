# set01 交换机（SW）部分答案脚本

> **注意：模拟器不识别 `!` 注释行。** 下面的命令块只包含命令本体；说明文字都在命令块外。
> 题面来自 `docs/kb/exam/sets/set01/tasks.md`，地址来自同套 `ip-plan.md`；不同套请勿照抄本地址。
> 每个命令块都以 `end` 结束，可逐块粘贴；1-2 之前需要先 `enable` 进入特权模式。
> 本文件由 `tests/test_set01_sw.py` 实际回放校验：命令块必须全部被模拟器接受，且关键状态/回显与题目一致。

## 覆盖的 SW 题号

| 题号 | 主题 | 手册依据 | 模拟器能力 |
|---|---|---|---|
| 1-2 | 主机名、VLAN、接口划 VLAN（含 10 口环回测试）、SVI/Loopback 地址 | 2.13.2 / 2.1.2 / 3.2.2 / 1.2.3 | 已有 |
| 2-1 | 两条裸纤骨干链路只放行必要 VLAN（不含 VLAN1） | 2.13.2 | 已有 |
| 2-2 | telnet 登录、本地账号、enable 密码 | 1.2.2 | 已有 |
| 2-3 | 财务 VRF CW + RIP 路由隔离 | 4.3.2 / 10.x | 已有 |
| 2-4 | SW/AC MSTP 负载均衡（域 SKILLS、实例映射、端口开销、关闭非骨干口 STP） | 7.1.2 | 已有（本次补测试） |
| 2-5 | 端口安全 + AM 访问管理 + 端口隔离组 FW | 2.12.2 / 6.4.2 / 2.2.2 | 已有（本次补测试） |
| 2-6 | 销售部门 HTTP 流量监管 20Mbit/s、4MByte | 6.12.1 | 已有 |
| 2-7 | 8 口源 IP 10.0.41.111 重定向到 9 口 | 6.13.2 | 已有 |
| 2-8 | 因特网 VRF internet | 10.x | 已有 |
| 2-9 | 环路检测 + 私设 DHCP 关闭端口 + 防 ARP 网关欺骗 | 2.3.2 / 3.16.2 / 3.10.2 | 本次新增 arp-guard / DHCP snooping action |
| 2-11 | SNMPv3（engineid、视图、组、AES+ SHA 用户、Trap） | 1.2.4 | 本次新增 |
| 2-12 | SW 侧 OSPFv3 | 14.5.2 | 本次新增 |
| 2-13 | IPv6 RA（生存期 2 小时）+ DHCPv6 服务器 | 3.2.2 / 14.1.2 | 本次新增 |
| 2-15 | SW 侧 OSPF area 0 MD5 认证 + 默认路由 | 4.4.2 | 本次新增 OSPF 接口认证与 router-id |
| 2-17 | 11 口收包速率超 30000 关闭端口、恢复 5 分钟；MTU 1600 | 2.1.2 | 本次新增 rate-violation |
| 2-42 | 把 AC 侧流量镜像到 8 口 | 8.8.2 | 本次新增 monitor session |
| 2-45（SW 侧） | DHCP 中继到 AC loopback1 | 3.14.3 | 本次新增 service dhcp / ip helper-address |

## 1-2 设备名称、VLAN 与接口地址

依据 `ip-plan.md`：SW 与 FW 之间有 VLAN21/22/222，与 BC 之间有 VLAN24/25，与 AC 之间 VLAN30/31，
销售/产品/信息部门分别为 VLAN40/50/60，AP 管理 VLAN100，Router-ID 用 Loopback1 `20.0.0.253/32`。
IP 表 VLAN31 行还注明“10口配置Loopback”：`1/0/10` 除划入 VLAN31 外，还要按 `manual 2.1.2`
打开端口环回测试（接口配置模式下的 `loopback`）；该状态只用于诊断，不出现在 `running-config`。

```text
enable
config terminal
hostname SW
vlan 21
vlan 22
vlan 222
vlan 24
vlan 25
vlan 30
name CW-30
vlan 31
name CW-31
vlan 40
name XiaoShou
vlan 50
name ChanPin
vlan 60
name XinXi
vlan 100
name AP-Manage
exit
interface vlan 21
ip address 20.1.0.2 255.255.255.252
no shutdown
exit
interface vlan 22
ip address 20.1.1.2 255.255.255.252
no shutdown
exit
interface vlan 222
ip address 222.22.1.2 255.255.255.248
no shutdown
exit
interface vlan 24
ip address 223.23.1.2 255.255.255.248
no shutdown
exit
interface vlan 25
ip address 20.1.0.9 255.255.255.252
ipv6 enable
ipv6 address 2001:da8:20:1:0::1/96
no shutdown
exit
interface vlan 30
ip address 20.1.0.5 255.255.255.252
no shutdown
exit
interface vlan 31
ip address 20.1.3.1 255.255.255.128
no shutdown
exit
interface vlan 40
ip address 192.168.40.1 255.255.255.0
ipv6 enable
ipv6 address 2001:da8:192:168:40::1/96
no shutdown
exit
interface vlan 50
ip address 192.168.50.1 255.255.255.0
ipv6 enable
ipv6 address 2001:da8:192:168:50::1/96
no shutdown
exit
interface vlan 60
ip address 192.168.60.1 255.255.255.0
ipv6 enable
ipv6 address 2001:da8:192:168:60::1/96
no shutdown
exit
interface vlan 100
ip address 192.168.100.1 255.255.255.0
no shutdown
exit
interface loopback 1
ip address 20.0.0.253 255.255.255.255
exit
interface ethernet 1/0/1;1/0/2
switchport mode trunk
switchport trunk allowed vlan 21;22;222
exit
interface ethernet 1/0/3
switchport mode access
switchport access vlan 25
exit
interface ethernet 1/0/4
switchport mode access
switchport access vlan 30
exit
interface ethernet 1/0/5;1/0/6
switchport mode trunk
switchport trunk allowed vlan 10;20;30;40;50;60;100
exit
interface ethernet 1/0/8;1/0/9
switchport mode access
switchport access vlan 40
exit
interface ethernet 1/0/10;1/0/11;1/0/12
switchport mode access
switchport access vlan 31
exit
interface ethernet 1/0/10
loopback
exit
interface ethernet 1/0/13;1/0/14
switchport mode access
switchport access vlan 50
exit
interface ethernet 1/0/15;1/0/16
switchport mode access
switchport access vlan 60
exit
interface ethernet 1/0/20
switchport mode access
switchport access vlan 100
exit
interface ethernet 1/0/24
switchport mode access
switchport access vlan 24
exit
end
```

## 2-1 两条裸纤骨干链路（SW—AC 1/0/5、1/0/6）

只放行必要业务 VLAN，显式列表不含 VLAN1（`allowed vlan` 用显式列表即不再放行默认的 VLAN1）。

```text
config terminal
interface ethernet 1/0/5;1/0/6
switchport mode trunk
switchport trunk allowed vlan 10;20;30;40;50;60;100
exit
end
```

## 2-2 telnet 登录与 enable 密码

题面账号/密码在赛题原文中以 `***2023` 形式出现，按原文保留；`authentication line vty login local`
对应 telnet（vty）登录本地认证，`enable password 0` 为明文 enable 密码。

```text
config terminal
username ***2023 privilege 15 password 0 ***2023
authentication line vty login local
enable password 0 12345
telnet-server enable
end
```

## 2-3 财务 VRF CW + RIP

财务业务放 VRF 实例 CW：财务 SVI（VLAN31）绑定 VRF，RIP 在 VRF 地址族内通告财务网段。

```text
config terminal
ip vrf CW
interface vlan 31
ip vrf forwarding CW
ip address 20.1.3.1 255.255.255.128
exit
router rip
version 2
address-family ipv4 vrf CW
network 20.1.3.0/25
exit-address-family
exit
end
```

## 2-4 MSTP 负载均衡

MSTP 域 `SKILLS`、修订版本 1；无线用户实例 1（VLAN10/20），信息部门实例 2（VLAN60）；
SW 侧通过 1/0/5、1/0/6 的实例路径开销控制转发路径；非骨干接入口关闭生成树。

```text
config terminal
spanning-tree
spanning-tree mode mstp
spanning-tree mst configuration
name SKILLS
revision-level 1
instance 1 vlan 10;20
instance 2 vlan 60
exit
interface ethernet 1/0/5
spanning-tree mst 1 cost 100
spanning-tree mst 2 cost 1000
exit
interface ethernet 1/0/6
spanning-tree mst 1 cost 1000
spanning-tree mst 2 cost 100
exit
interface ethernet 1/0/13;1/0/14
no spanning-tree
exit
end
```

## 2-5 产品部门端口安全 + AM + 端口隔离

题面要求：最大安全 MAC 20；超限不学习、丢包、发 trap、记 syslog（对应 `violation restrict`）；
老化定时器到期后只老化无流量表项（`aging type inactivity`），时间 10 分钟；
不用 ACL 而用 AM 只放行 IP 主机位 20–50（`am ip-pool 192.168.50.20 31`）；
二层端口间互访用隔离组 FW 实现。

```text
config terminal
am enable
interface ethernet 1/0/13;1/0/14
switchport port-security
switchport port-security maximum 20
switchport port-security violation restrict
switchport port-security aging time 10
switchport port-security aging type inactivity
am port
am ip-pool 192.168.50.20 31
exit
isolate-port group FW
isolate-port group FW switchport interface ethernet 1/0/13;1/0/14
end
```

## 2-6 销售部门 HTTP 流量监管

`20M 比特/秒 = 20000 kbit/s`，突发 `4M 字节 = 4000 KByte`，超限丢弃；VLAN40 为销售部门。

```text
config terminal
access-list 110 permit tcp 192.168.40.0 0.0.0.255 any-destination d-port 80
class-map HTTP_POLICE
match access-group 110
exit
policy-map HTTP_POLICE_P
class HTTP_POLICE
policy 20000 4000 exceed-action drop
exit
exit
service-policy input HTTP_POLICE_P vlan 40
end
```

## 2-7 基于流的重定向

8 口收到源 IP `10.0.41.111` 的帧重定向到 9 口；ACL 必须为 permit，且不能带 time-range/端口范围。

```text
config terminal
access-list 111 permit ip host-source 10.0.41.111 any-destination
interface ethernet 1/0/8
access-group 111 redirect to interface ethernet 1/0/9
exit
end
```

## 2-8 因特网 VRF internet

SW 模拟因特网交换机，本地路由与因特网路由用 VRF `internet` 隔离；公网侧 VLAN24（接 BC）绑定该实例。

```text
config terminal
ip vrf internet
interface vlan 24
ip vrf forwarding internet
ip address 223.23.1.2 255.255.255.248
exit
end
```

## 2-9 VLAN60 安全机制

环路检测 10s、发现环路关闭端口、恢复时间 30 分钟（1800s）；私设 DHCP 服务器关闭端口；
对 VLAN60 网关 `192.168.60.1` 开启 ARP GUARD。

```text
config terminal
loopback-detection interval-time 10 10
loopback-detection control-recovery timeout 1800
ip dhcp snooping enable
interface ethernet 1/0/15;1/0/16
loopback-detection specified-vlan 60
loopback-detection control shutdown
ip dhcp snooping action shutdown
arp-guard ip 192.168.60.1
exit
interface ethernet 1/0/5;1/0/6
ip dhcp snooping trust
exit
end
```

## 2-11 SNMPv3

引擎 ID、读写视图、最高安全级别组、AES 加密 + SHA 认证用户、v3 Trap 目的与源地址（Loopback1）；
财务部门接口（1/0/10~12）关闭端口 UP/DOWN Trap 通知。
手册 1.2.4 的 `snmp-server user` 命令表只列出 `authPriv | authNoPriv` 与 `auth {md5 | sha} <word>`，
未列出 privacy 算法及密钥参数；赛题答案与真机写法为
`authPriv {aes | 3des} <隐私密钥> auth {md5 | sha} <认证密钥>`，本套两者都是 `Pass-1234`，
标 `[手册未收录，赛题答案补全]`。模拟器已支持 `aes | 3des`。
引擎 ID 的字符串格式手册未规定（题面写“引擎 id 分别为 1”），本答案按常见 24 位十六进制形式书写；
若考试环境按题面字面接受 `snmp-server engineid 1`，模拟器同样接受任意 `<engine-string>`。

```text
config terminal
snmp-server enable
snmp-server engineid 000000000000000000000001
snmp-server view SKILLS_R 1 include
snmp-server view SKILLS_W 1 include
snmp-server group GROUP2023 authpriv read SKILLS_R write SKILLS_W
snmp-server user USER2023 GROUP2023 authPriv aes Pass-1234 auth sha Pass-1234
snmp-server enable traps
snmp-server host 20.10.11.99 v3 authpriv USER2023
snmp-server trap-source 20.0.0.253
interface ethernet 1/0/10;1/0/11;1/0/12
no switchport updown notification enable
exit
end
```

## 2-12 OSPFv3

SW 侧启动 OSPFv3 进程 1，Router ID 用 Loopback1 地址；在需要跑 IPv6 的接口上使能 OSPFv3 area 0。
IPv6 地址按 IP 规划表配置在 VLAN25/40/50/60 上；SW 与 AC 的 VLAN30 只做 OSPFv3 使能（该互联未在
IP 表中给出独立 IPv6 地址，标 `[待核对]`）。

```text
config terminal
router ipv6 ospf 1
router-id 20.0.0.253
exit
interface vlan 25
ipv6 router ospf area 0
exit
interface vlan 30
ipv6 router ospf area 0
exit
interface vlan 40
ipv6 router ospf area 0
exit
interface vlan 50
ipv6 router ospf area 0
exit
interface vlan 60
ipv6 router ospf area 0
exit
end
```

## 2-13 IPv6 RA + DHCPv6 服务器

VLAN50 开启路由公告，生存期 2 小时 = 7200s；前缀公告与 DHCPv6 服务器绑定同一 /96 前缀；
DNS 使用 IPv6 DNS，排除网关地址。

```text
config terminal
interface vlan 50
ipv6 nd ra-lifetime 7200
ipv6 nd managed-config-flag
ipv6 nd prefix 2001:da8:192:168:50::/96
exit
service dhcpv6
ipv6 dhcp pool POOLv6-50
network-address 2001:da8:192:168:50:: 96
dns-server 2400:3200::1
excluded-address 2001:da8:192:168:50::1
exit
interface vlan 50
ipv6 dhcp server POOLv6-50
exit
end
```

## 2-15 OSPF area 0 MD5 认证 + 默认路由

SW 与 FW/AC/BC 之间 OSPF area 0 开启基于链路的 MD5 认证（密钥自定义，此处 `Skills-2023`）；
SW 手工配置指向 AC VLAN30 的默认路由。

```text
config terminal
router ospf 1
router-id 20.0.0.253
network 20.1.0.0/30 area 0
network 20.1.1.0/30 area 0
network 222.22.1.0/29 area 0
network 223.23.1.0/29 area 0
network 20.1.0.8/30 area 0
network 20.1.0.4/30 area 0
network 192.168.40.0/24 area 0
network 192.168.50.0/24 area 0
network 192.168.60.0/24 area 0
exit
interface vlan 21
ip ospf authentication message-digest
ip ospf authentication-key 0 Skills-2023
exit
interface vlan 22
ip ospf authentication message-digest
ip ospf authentication-key 0 Skills-2023
exit
interface vlan 222
ip ospf authentication message-digest
ip ospf authentication-key 0 Skills-2023
exit
interface vlan 24
ip ospf authentication message-digest
ip ospf authentication-key 0 Skills-2023
exit
interface vlan 25
ip ospf authentication message-digest
ip ospf authentication-key 0 Skills-2023
exit
interface vlan 30
ip ospf authentication message-digest
ip ospf authentication-key 0 Skills-2023
exit
interface vlan 40
ip ospf authentication message-digest
ip ospf authentication-key 0 Skills-2023
exit
interface vlan 50
ip ospf authentication message-digest
ip ospf authentication-key 0 Skills-2023
exit
interface vlan 60
ip ospf authentication message-digest
ip ospf authentication-key 0 Skills-2023
exit
ip route 0.0.0.0 0.0.0.0 20.1.0.6
end
```

## 2-17 11 口速率违背 + MTU

11 口收包速率超过 30000 时关闭接口，恢复时间 5 分钟 = 300s；同时 MTU 设 1600。

```text
config terminal
interface ethernet 1/0/11
rate-violation 30000 recovery 300
mtu 1600
exit
end
```

## 2-42 端口镜像到 8 口

SW 上把 AC 连接方向（SW 1/0/5、1/0/6，AC—SW 链路）的流量双向镜像到 8 口。

```text
config terminal
monitor session 1 source interface ethernet 1/0/5;1/0/6 both
monitor session 1 destination interface ethernet 1/0/8
end
```

## 2-45（SW 侧）DHCP 中继

题面主体是 AC 的 DHCPv4/DHCPv6 服务器配置（AC 属范围外设备）；其中“SW 上中继地址为 AC loopback1 地址”
对应 SW 侧 DHCP 中继：全局 `service dhcp` + `ip forward-protocol udp bootps`，VLAN50 下指定 AC loopback1
（按 `ip-plan.md` 为 `20.1.1.254`）为 helper server。

```text
config terminal
service dhcp
ip forward-protocol udp bootps
interface vlan 50
ip helper-address 20.1.1.254
exit
end
```

## 验收命令

```text
enable
show vlan
show interface ethernet 1/0/11
show spanning-tree
show spanning-tree mst config
show port-security interface ethernet 1/0/13
show loopback-detection
show ip route
show ipv6 interface vlan 50
show snmp status
show running-config
```

## 未纳入的 set01 题目及原因

| 题号 | 设备/原因 |
|---|---|
| 1-1 / 1-3 / 1-4 / 1-5 | FW / AC / BC / WAF 的接口地址，属其它设备，CS6200 命令不适用 |
| 2-10 | 题面要求销售部门流量往返都经 FW 再到 BC，属于 FW/BC 的策略路由与安全策略；手册 4.1.2 只描述 route-map 可用于策略路由，未收录接口策略路由命令，SW 侧无手册依据，标 `[待核对]` |
| 2-16 / 2-18~2-41 / 2-44 / 2-46~2-50 | FW / BC / WAF / AC 各自的 DHCP、NAT、IPS、WLAN 等配置，属范围外设备 |
| 2-45 | 只纳入 SW 侧 DHCP 中继（见上一节）；AC 的 DHCPv4/DHCPv6 服务器属范围外设备 |
