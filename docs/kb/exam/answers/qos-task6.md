# QoS 第 6 题答案脚本（set01#T11）

> **注意：模拟器不识别 `!` 注释行。** 下面的命令块只包含命令本体；说明文字都在命令块外。
> 本文件原名 `qos_task6_example.txt`，现按知识库规范重建为 Markdown。题面来自 **set01#T11**（任务 2 的 HTTP 限速题；不同套题号可能不同）。

## 题面（原文）

> 由于总公司出口带宽有限，需要在交换机上对总公司销售部门访问因特网http服务做流量控制，访问http流量最大带宽限制为20M比特/秒，突发值设为4M字节，超过带宽的该网段内的报文一律丢弃。

## 本脚本采用的地址（set01）

- 销售部门：VLAN 40，网段 `192.168.40.0/24`（见 `set01/ip-plan.md`）。
- 其他套必须换成该套的销售 VLAN/网段，禁止照抄本地址。
- 带宽单位：`20M 比特/秒 = 20000 kbit/s`；突发 `4M 字节 = 4000 KByte`。
- 前置：脚本已包含 `vlan 40` 的创建；若目标套的销售 VLAN 不是 40，请同步替换。

## 命令脚本（逐行输入；不含 `!` 注释）

```text
enable
config
vlan 40
exit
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
show class-map
show policy-map
show mls qos vlan 40
```

## 验收回显（模拟器）

重点看：

```text
Class Map HTTP_POLICE
  match access-group 110

Policy Map HTTP_POLICE_P
  Class HTTP_POLICE
    policy 20000 4000 exceed-action drop

Vlan40
  service-policy input HTTP_POLICE_P
```

## 排错

- 先创建绑定用的 VLAN（脚本已含 `vlan 40`）；否则 `show mls qos vlan 40` 会报 `% VLAN 40 does not exist.`。
- 先 `firewall enable`？QoS 的 ACL 匹配不要求防火墙开启；但 ACL 本身要先创建并含 `permit`。
- `policy` 只支持入方向；VLAN 绑定用全局 `service-policy input <name> vlan <id>`，端口绑定进接口后用 `service-policy input <name>`。
- 单位写错（把 20M 写成 20）会被范围校验拒绝或得到错误限速。
- 不要写 `policy 20000 4000 action drop`：手册/规则的关键字是 `exceed-action drop`。
