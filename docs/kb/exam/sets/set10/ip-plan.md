---
set: 10
rows: 38
---

# set10 IP 地址规划表

> 原表转录；设备名称列的空单元格已按上一行向下填充。`<br>` 表示原单元格内换行。

| 设备名称 | 接口 | IP地址 | 对端设备 | 接口 |
|---|---|---|---|---|
| 防火墙<br>FW | ETH0/1-2 | 20.1.0.1/30（trust1安全域） | SW | eth1/0/1-2 |
| 防火墙<br>FW | ETH0/1-2 | 20.1.1.1/30（untrust1安全域） | SW | eth1/0/1-2 |
| 防火墙<br>FW | ETH0/1-2 | 202.22.1.1/29（untrust） | SW | eth1/0/1-2 |
| 防火墙<br>FW | ETH0/3 | 20.10.28.1/24(DMZ) | WAF |  |
| 防火墙<br>FW | Eth0/4-5 | 20.1.0.14/30 | AC | Eth1/0/21-22 |
| 防火墙<br>FW | Loopback1 | 20.0.0.254/32（trust）<br>Router-id |  |  |
| 防火墙<br>FW | SSL Pool | 192.168.10.1/26<br>可用IP数量为20 | SSL VPN地址池 |  |
| 三层交换机SW | ETH1/0/4 | 财务专线 | AC ETH1/0/4 |  |
| 三层交换机SW | ETH1/0/5 | 办公专线 | AC ETH1/0/5 |  |
| 三层交换机SW | VLAN21<br>ETH1/0/1-2 | 20.1.0.2/30 | FW | Vlan name<br>TO-FW1 |
| 三层交换机SW | VLAN22<br>ETH1/0/1-2 | 20.1.1.2/30 | FW | Vlan name<br>TO-FW2 |
| 三层交换机SW | VLAN 23<br>ETH1/0/1-2 | 202.22.1.2/29 | FW | Vlan name<br>TO-internet |
| 三层交换机SW | VLAN 24<br>ETH1/0/24 | 203.23.1.1/29 | BC | Vlan name<br>TO-BC |
| 三层交换机SW | Vlan 25<br>Eth 1/0/18-19 | 20.1.0.17/30 | BC | Vlan name<br>TO-BC-N |
| 三层交换机SW | VLAN 10 | 需设定 | 无线1 | Vlan name<br>WIFI-vlan10 |
| 三层交换机SW | VLAN 20 | 需设定 | 无线2 | Vlan name<br>WIFI-vlan20 |
| 三层交换机SW | VLAN 30<br>ETH1/0/4 | 20.1.0.5/30 | AC<br>1/0/4 | Vlan name<br>T0-SW |
| 三层交换机SW | VLAN 31<br>Eth1/0/10-12 | 20.1.3.1/25 |  | Vlan name<br>SW |
| 三层交换机SW | VLAN 40<br>ETH1/0/5 | 20.1.0.9/30 | AC<br>1/0/5 | Vlan name<br>TO-IPV6 |
| 三层交换机SW | VLAN 41<br>ETH1/0/6-9 | 20.1.41.1/24 | PC3 | Vlan name<br>BG |
| 三层交换机SW | Vlan 50<br>Eth1/0/13-14 | 20.1.50.1/24<br>IPV6 2001:DA8:50::1/64 |  | Vlan name<br>Sales |
| 三层交换机SW | VLAN 100<br>ETH 1/0/20 | 需设定 |  | Vlan name<br>AP-Manage |
| 三层交换机SW | Loopback1 | 20.0.0.253/32(router-id) |  |  |
| 无线控制器AC | VLAN 30<br>ETH1/0/4 | 20.1.0.6/30 | SW<br>1/0/4 | Vlan name<br>TO-SW |
| 无线控制器AC | VLAN 31 | 20.1.3.129/25 |  | Vlan name<br>SW |
| 无线控制器AC | VLAN 40<br>ETH1/0/5 | 20.1.0.10/30 | SW<br>1/0/5 | Vlan name<br>TO-IPV6 |
| 无线控制器AC | Vlan 60<br>Eth1/0/13-14 | 20.1.60.1/24<br>IPV6 2001:DA8:60::1/64 |  | Vlan name<br>sales |
| 无线控制器AC | Vlan 61<br>Eth1/0/15-18 | 20.1.61.1/24 |  | Vlan name<br>BG |
| 无线控制器AC | Vlan 100<br>Eth1/0/21-22 | 20.1.0.13/30 | FW<br>Eth1/0/4-5 | Vlan name<br>TO-FW |
| 无线控制器AC | Loopback1 | 20.1.1.254/32(router-id) |  |  |
| 日志服务器BC | LAN2-3 | 20.1.0.18/30 | SW |  |
| 日志服务器BC | WAN2 | 203.23.1.2/29 | SW |  |
| 日志服务器BC | PPTP-pool | 192.168.10.129/26（10个地址） |  |  |
| WEB应用防火墙WAF | ETH2 | 20.10.28.2/24 | SERVER |  |
| WEB应用防火墙WAF | ETH3 | 20.10.28.2/24 | FW |  |
| AP | Eth1 |  | SW（20口） |  |
| PC1 | 网卡 | eth1/0/7 | SW |  |
| SERVER | 网卡 | 20.10.28.10/24 |  |  |
