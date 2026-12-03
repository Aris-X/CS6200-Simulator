---
set: 5
rows: 39
---

# set05 IP 地址规划表

> 原表转录；设备名称列的空单元格已按上一行向下填充。`<br>` 表示原单元格内换行。

| 设备名称 | 接口 | IP地址 | 对端设备 | 接口 |
|---|---|---|---|---|
| 防火墙<br>FW | ETH0/1-2 | 20.1.0.1/30（trust1安全域） | SW | eth1/0/1-2 |
| 防火墙<br>FW | ETH0/1-2 | 20.1.1.1/30（untrust1安全域） | SW | eth1/0/1-2 |
| 防火墙<br>FW | ETH0/1-2 | 222.22.1.1/29（untrust） | SW | eth1/0/1-2 |
| 防火墙<br>FW | ETH0/3 | 20.10.28.1/24(DMZ) | WAF |  |
| 防火墙<br>FW | Eth0/4-5 | 20.1.0.13/30<br>2001:da8:192:168:10:1::1/96 | AC | Eth1/0/21-22 |
| 防火墙<br>FW | Loopback1 | 20.0.0.254/32（trust）<br>Router-id |  |  |
| 防火墙<br>FW | L2TP Pool | 192.168.10.1/26<br>可用IP数量为20 | L2tp VPN地址池 |  |
| 三层<br>交换机<br>SW | ETH1/0/4 | 财务专线 VPN CW | AC | ETH1/0/4 |
| 三层<br>交换机<br>SW | ETH1/0/5 | trunk | AC | ETH1/0/5 |
| 三层<br>交换机<br>SW | ETH1/0/6 | trunk | AC | ETH1/0/6 |
| 三层<br>交换机<br>SW | VLAN21<br>ETH1/0/1-2 | 20.1.0.2/30 | FW | Eth1/0/1-2 |
| 三层<br>交换机<br>SW | VLAN22<br>ETH1/0/1-2 | 20.1.1.2/30 | FW | Eth1/0/1-2 |
| 三层<br>交换机<br>SW | VLAN 222<br>ETH1/0/1-2 | 222.22.1.2/29 | FW | Eth1/0/1-2 |
| 三层<br>交换机<br>SW | VLAN 24<br>ETH1/0/24 | 223.23.1.2/29 | BC | Eth 5 |
| 三层<br>交换机<br>SW | Vlan 25<br>Eth 1/0/3 | 20.1.0.9/30<br>Ipv6:2001:da8:20:1:0::1/96 | BC | Eth 1 |
| 三层<br>交换机<br>SW | VLAN 30<br>ETH1/0/4 | 20.1.0.5/30 | AC<br>1/0/4 | Vlan name<br>CW |
| 三层<br>交换机<br>SW | VLAN 31<br>Eth1/0/10-12<br>10口配置Loopback | 20.1.3.1/25 |  | Vlan name<br>CW |
| 三层<br>交换机<br>SW | VLAN 40<br>ETH1/0/8-9 | 192.168.40.1/24<br>IPV6 2001:DA8:192:168:40::1/96 |  | Vlan name<br>销售 |
| 三层<br>交换机<br>SW | VLAN 50<br>ETH1/0/13-14 | 192.168.50.1/24<br>IPV6 2001:DA8:192:168:50::1/96 | PC3 | Vlan name<br>产品 |
| 三层<br>交换机<br>SW | Vlan 60<br>Eth1/0/15-16 | 192.168.60.1/24<br>IPV6 2001:DA8:192:168:60::1/96 |  | Vlan name<br>信息 |
| 三层<br>交换机<br>SW | VLAN 100<br>ETH 1/0/20 | 需设定 |  | Vlan name<br>AP-Manage |
| 三层<br>交换机<br>SW | Loopback1 | 20.0.0.253/32(router-id) |  |  |
| 无线<br>控制器<br>AC | VLAN 30<br>ETH1/0/4 | 20.1.0.6/30 | SW | Vlan name<br>TO-CW |
| 无线<br>控制器<br>AC | VLAN 10 | Ipv4:需设定<br>2001:da8:172:16:1::1/96 | 无线1 | Vlan name<br>WIFI-vlan10 |
| 无线<br>控制器<br>AC | VLAN 20 | Ipv4:需设定<br>2001:da8:172:16:2::1/96 | 无线2 | Vlan name<br>WIFI-vlan20 |
| 无线<br>控制器<br>AC | VLAN 31 | 20.1.3.129/25 |  | Vlan name<br>CW |
| 无线<br>控制器<br>AC | VLAN 140<br>ETH1/0/5 | 172.16.40.1/24 | SW<br>1/0/5 | Vlan name<br>销售 |
| 无线<br>控制器<br>AC | Vlan 150<br>Eth1/0/13-14 | 172.16.50.1/24<br>IPV6 2001:DA8:172:16:60::1/96 |  | Vlan name<br>产品 |
| 无线<br>控制器<br>AC | Vlan 60<br>Eth1/0/15-18 | 192.168.60.2/24<br>IPV6 2001:DA8:192:168:60::2/96 |  | Vlan name<br>信息 |
| 无线<br>控制器<br>AC | Vlan 70<br>Eth1/0/21-22 | 20.1.0.14/30<br>2001:da8:192:168:10:1::1/96 | FW | Eth1/0/4-5 |
| 无线<br>控制器<br>AC | Loopback1 | 20.1.1.254/24(router-id) |  |  |
| 日志<br>服务器<br>BC | Eth1 | 20.1.0.10/30<br>Ipv6:2001:da8:20:1:0::2/96 | SW | Eth1/0/3 |
| 日志<br>服务器<br>BC | Eth5 | 223.23.1.1/29 | SW |  |
| 日志<br>服务器<br>BC | eth3 | 192.168.28.1/24 | WAF |  |
| 日志<br>服务器<br>BC | PPTP-pool | 192.168.10.129/26（10个地址） |  |  |
| WEB应用防火墙WAF | ETH2 | 192.168.28.2/24 | SERVER |  |
| WEB应用防火墙WAF | ETH3 | 192.168.28.2/24 | FW |  |
| AP | Eth1 |  | SW（20口） |  |
| SERVER | 网卡 | 192.168.28.10/24 |  |  |
