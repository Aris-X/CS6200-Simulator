---
set: 6
rows: 38
---

# set06 IP 地址规划表

> 原表转录；设备名称列的空单元格已按上一行向下填充。`<br>` 表示原单元格内换行。

| 设备名称 | 接口 | IP地址 | 对端设备 | 接口 |
|---|---|---|---|---|
| 防火墙FW | ETH0/1-2 | 10.10.255.1/30（trust安全域）<br>2001:DA8:10:10:255::1/127 | SW | eth1/0/1-2 |
| 防火墙FW | ETH0/1-2 | 10.10.255.5/30（trust安全域）<br>2001:DA8:10:10:255::5/127 | SW | eth1/0/1-2 |
| 防火墙FW | ETH0/3 | 20.23.1.1/30（untrust安全域）<br>223.20.23.1/29(nat-pool)<br>2001:DA8:223:20:23::1/64 | SW | Eth1/0/23 |
| 防火墙FW | Loopback1 | 10.0.0.254/32（trust）<br>Router-id |  |  |
| 防火墙FW | SSL Pool | 192.168.10.1/26<br>可用IP数量为20 | SSL VPN地址池 |  |
| 三层<br>交换机<br>SW | ETH1/0/4 | 专线 | AC ETH1/0/4 |  |
| 三层<br>交换机<br>SW | ETH1/0/5 | 专线 | AC ETH1/0/5 |  |
| 三层<br>交换机<br>SW | VLAN21<br>ETH1/0/1-2 | 10.10.255.2/30<br>2001:DA8:10:10:255::2/127 | FW | Vlan name<br>TO-FW1 |
| 三层<br>交换机<br>SW | VLAN22<br>ETH1/0/1-2 | 10.10.255.6/30<br>2001:DA8:10:10:255::6/127 | FW | Vlan name<br>TO-FW2 |
| 三层<br>交换机<br>SW | VLAN 23<br>ETH1/0/23 | 20.23.1.2/30<br>2001:DA8:223:20:23::2/127 | FW | Vlan name<br>TO-internet |
| 三层<br>交换机<br>SW | VLAN 24<br>ETH1/0/24 | 223.20.23.10/29<br>2001:DA8:223:20:23::10/127 | BC | Vlan name<br>TO-BC |
| 三层<br>交换机<br>SW | VLAN 10 | 172.16.10.1/24 | 无线1 | Vlan name<br>WIFI-vlan10 |
| 三层<br>交换机<br>SW | VLAN 20 | 172.16.20.1/24 | 无线2 | Vlan name<br>WIFI-vlan20 |
| 三层<br>交换机<br>SW | VLAN 30<br>ETH1/0/6-7 | 192.168.30.1/24<br>2001:DA8:192:168:30:1::1/96 |  | Vlan name<br>XZ |
| 三层<br>交换机<br>SW | VLAN 31<br>Eth1/0/8-9 | 192.168.31.1/24<br>2001:DA8:192:168:31:1::1/96 |  | Vlan name<br>sales |
| 三层<br>交换机<br>SW | VLAN 40<br>ETH1/0/10-11 | 192.168.40.1/24<br>2001:DA8:192:168:40:1::1/96 |  | Vlan name<br>CW |
| 三层<br>交换机<br>SW | Vlan 50<br>Eth1/0/13-14 | 192.168.50.1/24<br>2001:DA8:192:168:50:1::1/96 |  | Vlan name<br>manage |
| 三层<br>交换机<br>SW | Vlan1001 | 10.10.255.9/30<br>2001:DA8:10:10:255::9/127 |  | TO-AC1 |
| 三层<br>交换机<br>SW | Vlan1002 | 10.10.255.13/30<br>2001:DA8:10:10:255::13/127 |  | TO-AC2 |
| 三层<br>交换机<br>SW | VLAN 1000<br>ETH 1/0/20 | 172.16.100.1/24 |  | Vlan name<br>AP-Manage |
| 三层<br>交换机<br>SW | Loopback1 | 10.0.0.253/32(router-id) |  |  |
| 无线<br>控制器<br>AC | VLAN 10 | 192.168.10.1/24<br>2001:DA8:192:168:10:1::1/96 |  | Vlan name<br>TO-CW |
| 无线<br>控制器<br>AC | VLAN 20 | 192.168.20.1/24<br>2001:DA8:192:168:20:1::1/96 |  | Vlan name<br>CW |
| 无线<br>控制器<br>AC | VLAN 1001 | 10.10.255.10/30<br>2001:DA8:10:10:255::10/127 |  |  |
| 无线<br>控制器<br>AC | VLAN 1002 | 10.10.255.14/30<br>2001:DA8:10:10:255::14/127 |  |  |
| 无线<br>控制器<br>AC | Vlan 60<br>Eth1/0/13-14 | 192.168.60.1/24<br>2001:DA8:192:168:60:1::1/96 |  | Vlan name<br>sales |
| 无线<br>控制器<br>AC | Vlan 61<br>Eth1/0/15-18 | 192.168.61.1/24<br>2001:DA8:192:168:61:1::1/96 |  | Vlan name<br>BG |
| 无线<br>控制器<br>AC | Vlan 100<br>Eth1/0/21 | 10.10.255.17/30<br>2001:DA8:10:10:255::17/127 | BC<br>eth2 | Vlan name<br>TO-BC |
| 无线<br>控制器<br>AC | VLAN 2000<br>ETH 1/0/19 | 192.168.100.1/24 | 沙盒 |  |
| 无线<br>控制器<br>AC | Loopback1 | 10.1.1.254/32(router-id) |  |  |
| 日志<br>服务器<br>BC | eth2 | 10.10.255.18/30<br>2001:DA8:10:10:255::18/127 | AC |  |
| 日志<br>服务器<br>BC | ETH3 | 223.20.23.9/29<br>2001:DA8:223:20:23::9/127 | SW |  |
| 日志<br>服务器<br>BC | PPTP-pool | 192.168.10.129/26（10个地址） |  |  |
| WEB<br>应用<br>防火墙WAF | ETH2 | 192.168.50.2/24 | PC3 |  |
| WEB<br>应用<br>防火墙WAF | ETH3 | 192.168.50.2/24 | SWEth1/0/13 |  |
| AP | Eth1 |  | SW（20口） |  |
| PC1 | 网卡 | eth1/0/7 | SW |  |
| 沙盒 |  | 192.168.100.10/24 | AC<br>ETH1/0/19 |  |
