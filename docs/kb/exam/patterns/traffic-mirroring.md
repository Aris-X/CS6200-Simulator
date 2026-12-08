---
id: traffic-mirroring
device: SW
manual: 8.8.2
rules: ["core_02_l2.json"]
handlers: ["handlers.py:_handle_monitor_destination", "handlers.py:_handle_monitor_source", "handlers.py:_handle_monitor_source_acl"]
tests: ["test_set01_sw.py"]
sets: ["set02#2-2", "set04#2-2", "set06#2-2", "set08#2-2", "set01#2-42", "set03#2-43", "set05#2-43", "set07#2-42", "set09#2-43"]
status: implemented
---

# pattern: traffic-mirroring

## 典型题面（原文）

### set02#2-2

> 应网监要求，需要对上海总公司用户访问因特网行为进行记录，需要在交换机上做相关配置，把访问因特网的所有数据镜像到交换机1/0/18口便于对用户上网行为进行记录。

### set04#2-2

> 应网监要求，需要对上海总公司用户访问因特网行为进行记录，需要在交换机上做相关配置，把访问因特网的所有数据镜像到交换机1/0/18口便于对用户上网行为进行记录。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set02#2-2 | 应网监要求，需要对上海总公司用户访问因特网行为进行记录，需要在交换机上做相关配置，把访问因特网的所有数据镜像到交换机1/0/18口便于对用户上网行为进行记录。 |
| set04#2-2 | 应网监要求，需要对上海总公司用户访问因特网行为进行记录，需要在交换机上做相关配置，把访问因特网的所有数据镜像到交换机1/0/18口便于对用户上网行为进行记录。 |
| set06#2-2 | 应网监要求，需要对上海总公司用户访问因特网行为进行记录，需要在交换机上做相关配置，把访问因特网的所有数据镜像到交换机1/0/18口便于对用户上网行为进行记录。 |
| set08#2-2 | 应网监要求，需要对上海总公司用户访问因特网行为进行记录，需要在交换机上做相关配置，把访问因特网的所有数据镜像到交换机1/0/18口便于对用户上网行为进行记录。 |
| set01#2-42 | 为了对分公司用户访问因特网行为进行审计和记录，需要把AC连接防火墙的流量镜像到8口。 |
| set03#2-43 | 为了对分公司用户访问因特网行为进行审计和记录，需要把AC连接防火墙的流量镜像到8口。 |
| set05#2-43 | 为了对分公司用户访问因特网行为进行审计和记录，需要把AC连接防火墙的流量镜像到8口。 |
| set07#2-42 | 为了对分公司用户访问因特网行为进行审计和记录，需要把AC连接防火墙的流量镜像到8口。 |
| set09#2-43 | 为了对分公司用户访问因特网行为进行审计和记录，需要把AC连接防火墙的流量镜像到8口。 |

## 实现要点与手册依据

- 手册：`manual 8.8.2` [镜像配置任务序列](../../manual/ch08/8.8.2-镜像配置任务序列.md)。
- 规则文件：`core_02_l2.json`；处理器：`handlers.py:_handle_monitor_destination`、`_handle_monitor_source`、`_handle_monitor_source_acl`；测试：`test_set01_sw.py`。
- 已实现：`monitor session <n> destination interface ethernet <port>`、`source interface ethernet <ports> {rx|tx|both}`、
  `source interface ethernet <ports> access-list <num> {rx|tx|both}`；状态写入 `state["monitor"]["sessions"]`，并由 `show running-config` 回显。
- set02/04/06/08 明确要求在交换机上把流量镜像到 1/0/18；其余套为 AC→防火墙方向，设备归属需人工确认（set01#2-42 按 SW 的 AC 侧端口 1/0/5;1/0/6 处理）。

## 验收点（show 回显、状态字段）

- 手册 8.8.2 未收录 `show monitor`/`show mirror` 命令，验收以 `show running-config` 的 `monitor session ...` 行为准。
- 本 pattern 已由 `test_set01_sw.py`（set01#2-42：1/0/5;1/0/6 → 1/0/8）覆盖。

## 覆盖与缺口

- 状态：**implemented**；涉及 9 套。
- 溯源：`set02#2-2`、`set04#2-2`、`set06#2-2`、`set08#2-2`、`set01#2-42`、`set03#2-43`、`set05#2-43`、`set07#2-42`、`set09#2-43`。
