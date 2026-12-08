# CS6200 知识库总索引

> 唯一入口：先读本页，再按“手册 / 赛题 / pattern”分流。**不要直接翻 PDF，不要整章加载。**

## 一、手册知识库（688 页 / 14 章）

| 章 | 主题 | 三级节 | PDF 页 | 入口 |
|---|---|---|---|---|
| 1 | 基本管理操作 | 21 | 18–61 | [ch01](manual/ch01/_chapter.md) |
| 2 | 二层业务操作 | 87 | 62–143 | [ch02](manual/ch02/_chapter.md) |
| 3 | IP 业务操作 | 58 | 144–196 | [ch03](manual/ch03/_chapter.md) |
| 4 | 路由协议相关操作 | 37 | 197–275 | [ch04](manual/ch04/_chapter.md) |
| 5 | 组播协议相关操作 | 51 | 276–327 | [ch05](manual/ch05/_chapter.md) |
| 6 | 安全功能操作 | 61 | 328–444 | [ch06](manual/ch06/_chapter.md) |
| 7 | 可靠性操作 | 20 | 445–473 | [ch07](manual/ch07/_chapter.md) |
| 8 | 维护及调试操作 | 41 | 474–505 | [ch08](manual/ch08/_chapter.md) |
| 9 | 网络时间及域名管理操作 | 14 | 506–516 | [ch09](manual/ch09/_chapter.md) |
| 10 | vpn 操作 | 13 | 517–575 | [ch10](manual/ch10/_chapter.md) |
| 11 | 虚拟化操作 | 4 | 576–589 | [ch11](manual/ch11/_chapter.md) |
| 12 | openflow 操作 | 7 | 590–604 | [ch12](manual/ch12/_chapter.md) |
| 13 | POE 操作 | 4 | 605–608 | [ch13](manual/ch13/_chapter.md) |
| 14 | IPV6 业务操作 | 49 | 609–688 | [ch14](manual/ch14/_chapter.md) |

完整索引：[manual/INDEX.md](manual/INDEX.md)；命令速查：[all-commands.txt](manual/syntax/all-commands.txt)。

## 二、赛题知识库（10 套，自包含）

| 套 | 任务 | IP 行 | 入口 |
|---|---|---|---|
| set01 | 55 | 39 | [README](exam/sets/set01/README.md) · [tasks](exam/sets/set01/tasks.md) · [raw](exam/sets/set01/raw.md) |
| set02 | 57 | 38 | [README](exam/sets/set02/README.md) · [tasks](exam/sets/set02/tasks.md) · [raw](exam/sets/set02/raw.md) |
| set03 | 56 | 39 | [README](exam/sets/set03/README.md) · [tasks](exam/sets/set03/tasks.md) · [raw](exam/sets/set03/raw.md) |
| set04 | 56 | 38 | [README](exam/sets/set04/README.md) · [tasks](exam/sets/set04/tasks.md) · [raw](exam/sets/set04/raw.md) |
| set05 | 57 | 39 | [README](exam/sets/set05/README.md) · [tasks](exam/sets/set05/tasks.md) · [raw](exam/sets/set05/raw.md) |
| set06 | 57 | 38 | [README](exam/sets/set06/README.md) · [tasks](exam/sets/set06/tasks.md) · [raw](exam/sets/set06/raw.md) |
| set07 | 55 | 39 | [README](exam/sets/set07/README.md) · [tasks](exam/sets/set07/tasks.md) · [raw](exam/sets/set07/raw.md) |
| set08 | 55 | 38 | [README](exam/sets/set08/README.md) · [tasks](exam/sets/set08/tasks.md) · [raw](exam/sets/set08/raw.md) |
| set09 | 55 | 39 | [README](exam/sets/set09/README.md) · [tasks](exam/sets/set09/tasks.md) · [raw](exam/sets/set09/raw.md) |
| set10 | 55 | 38 | [README](exam/sets/set10/README.md) · [tasks](exam/sets/set10/tasks.md) · [raw](exam/sets/set10/raw.md) |

完整索引：[exam/INDEX.md](exam/INDEX.md)。

## 三、pattern 与覆盖

- 覆盖矩阵：[exam/coverage.md](exam/coverage.md)（22 个 pattern × 10 套，含状态统计）
- 手册↔代码↔题面映射：[exam/mapping.md](exam/mapping.md)
- 赛项规程摘要：[exam/rules-2026.md](exam/rules-2026.md)
- pattern 目录：[exam/patterns/](exam/patterns/)；SW 范围内 18 个，FW/AC/BC/WAF 4 个标 out-of-scope。

## 四、构建记录与答案

- 构建统计/抽检/已知差异：[BUILD_REPORT.md](BUILD_REPORT.md)
- 规则命令总览：[rules-overview.md](rules-overview.md)
- 答案脚本：[exam/answers/qos-task6.md](exam/answers/qos-task6.md)、[exam/answers/redirect-task7.md](exam/answers/redirect-task7.md)、
  [exam/answers/set01-sw.md](exam/answers/set01-sw.md)（set01 全部 SW 题，由 `tests/test_set01_sw.py` 回放校验）、
  [exam/answers/set01-device-basics.md](exam/answers/set01-device-basics.md)（set01 第 1/3/4/5 题的非交换机设备地址核对表）

## 五、检索命令

```bash
.venv/bin/python tools/kb.py stats
.venv/bin/python tools/kb.py find "重定向"
.venv/bin/python tools/kb.py show 6.13.2
.venv/bin/python tools/kb.py set 3
.venv/bin/python tools/kb.py task 3 6
.venv/bin/python tools/kb.py syntax 6
.venv/bin/python tools/kb.py check
```

## 六、回答规范

- 手册内容必须给 `manual <id>`；赛题内容必须给 `setNN#任务号-题号`（如 `set01#2-6`）；
- 赛题答案先读 `setNN/README.md` + `ip-plan.md`，禁止套用其他套地址；
- 手册没有的命令不要写；不确定的原文标 `[待核对]`；
- 拓扑摘要由视觉模型生成，图片是权威来源；邻接表由 IP 表反推，使用前对照图片。
