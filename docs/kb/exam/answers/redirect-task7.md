# 基于流的重定向第 7 题答案脚本（set01#T12）

> **注意：模拟器不识别 `!` 注释行。** 下面的命令块只包含命令本体；说明文字都在命令块外。
> 本文件原名 `redirect_task7_example.txt`，现按知识库规范重建为 Markdown。题面来自 **set01#T12**（不同套题号/地址可能不同）。

## 题面（原文）

> 在SW上配置将8端口收到的源IP为10.0.41.111的帧重定向到9端口，即从8端口收到的源IP为10.0.41.111的帧通过9端口转发出去。

## 命令脚本（逐行输入；不含 `!` 注释）

```text
enable
config
access-list 111 permit ip host-source 10.0.41.111 any-destination
interface ethernet 1/0/8
access-group 111 redirect to interface ethernet 1/0/9
end
show flow-based-redirect
```

## 验收回显（模拟器）

```text
Flow-Based Redirect Information:
  Source Port      ACL Name/Number   Destination Port
  ---------------  ----------------  ----------------
  Ethernet1/0/8    111               Ethernet1/0/9
```

## 约束与排错

- ACL 必须是 `permit` 规则；deny 规则不能作为重定向的匹配条件。
- ACL 不能带 `time-range`，也不能带源/目的端口范围；否则重定向配置会被拒绝。
- 同一个源端口只能指定一个重定向目的端口；不同源端口可以有不同的目的端口。
- 重定向不能跨 VLAN；源/目的端口若不在同一 VLAN，模拟器会给出告警。
- 源 IP 必须写在本套题面给的地址上；其他套请先看该套 `tasks.md` 与 `ip-plan.md`。
