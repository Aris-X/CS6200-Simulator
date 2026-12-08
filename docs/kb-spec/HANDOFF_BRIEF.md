# CS6200 AI 知识库建设任务书（交接版 v1）

> **状态：已完成（2026-12-03）。** 本文件保留为构建规范与历史交接，实际结果以
> `docs/kb/BUILD_REPORT.md` 与 `docs/kb/manifest.json` 为准：
> 手册 467 个三级节、每套 55–57 条任务（任务 1 的 5 条 + 任务 2 的 50–52 条）、
> `kb set` 约 12k tokens。现行检索与维护见 `docs/kb/README.md`。

> 交接对象：新对话中的执行 agent
> 工作目录：项目根目录（本仓库根）
> 本文件是唯一需求来源；开始前先完整阅读本文件与两份配套提示词：
> - `docs/kb-spec/HANDOFF_PROMPT.md`（新对话提示词）
> - `docs/kb-spec/TOPOLOGY_VISION_PROMPT.md`（拓扑视觉摘要模板）

---

## 1. 目标

把现有两份原始资料，转成 AI 可按需检索的知识库，并让任何新接手的 AI 一眼知道"必须照手册写项目"：

1. **手册知识库**：688 页操作手册 → 按三级标题切分的 Markdown，每节约 1–2k tokens，带页码溯源；
2. **赛题知识库**：10 套赛题 docx → 每套一个自包含目录（公司背景、拓扑、IP/VLAN 表、任务原文），回答某套题时默认整包加载；
3. **导航与工具**：`AGENTS.md`、`docs/kb/README.md`、`tools/kb.py`（build/toc/find/show/set/task/syntax/check）；
4. **不改变模拟器运行行为**：`cs6200/`、`rules/`、`tests/` 的现有逻辑保持不动（只新增文档与构建脚本）。

---

## 2. 现状核对（执行前先验证）

### 2.1 代码与测试

```
cs6200/        cli.py engine.py handlers.py __init__.py __main__.py
rules/         11 份 JSON，316 条规则 / 314 条唯一语法
config/        startup-config.json
tests/         11 个 test_*.py + run_all.py
main.py        python main.py / python -m cs6200
```

- 当前测试基线：`python tests/run_all.py` → **11/11 通过**，收尾时必须仍为 11/11；
- CLI 冒烟：`printf 'enable\nquit\n' | python main.py` 退出码 0。

### 2.2 原始资料（不要修改、不要提交）

| 资料 | 路径 | 实测 |
|---|---|---|
| 操作手册 PDF | `docs/CS6200-28X-pro_3.1.5_操作手册.pdf` | 688 页，1,106,665 字符，14 章；实测 121 个二级节 + 467 个三级节（早期估算 484，以实测为准） |
| 赛题 | `docs/楚怡杯 GZ032 信息安全管理与评估/GZ032 信息安全管理与评估赛题第1套.docx` … `第10套.docx` | 每套约 1.6 万字符，每套 14–15 张表、4–5 张图；任务 2 实际 50–52 条，每套合计 55–57 条 |
| 赛项规程 | `docs/楚怡杯 GZ032 信息安全管理与评估/GZ032  信息安全管理与评估赛项规程（2026）.pdf` | 34 页，2.99 万字符，9 章 |

### 2.3 已知问题（P0 处理）

- `.gitignore` 仍是旧文件名 `CS6200_part1.pdf` / `CS6200_part2.pdf`，**新 PDF 与赛题目录均未被忽略**；
- `docs/all_rules.txt` 和两份赛题示例 `qos_task6_example.txt` / `redirect_task7_example.txt` 已被删除；知识库建好后应重新生成替代物（见 7.6）；
- 目录名包含中文与空格，所有脚本必须用 `pathlib.Path`，不要拼接字符串。

---

## 3. 已确认的决策（不要重新讨论）

1. **每套赛题独立自包含**：不做 `common.md`、不做跨套参数归一化、不把 10 套合并；
2. **保留每套 `raw.md` 全文**（含模块二/三），但默认不加载；
3. **pattern 只做索引与覆盖矩阵**，不替代套题上下文；每个 pattern 必须链接回具体 `setNN` 条目；
4. **拓扑摘要由视觉模型生成**，同时用 IP 规划表反推邻接关系，两者互相印证；
5. **原始文件 git 忽略，生成的知识库文本入库**（内部项目；若仓库公开，执行前向用户确认版权风险）；
6. **构建期不调用大模型**（拓扑视觉摘要除外），切分、清洗、聚类全部确定性脚本；
7. **v1 不生成 10 套验收测试骨架**；先在 `coverage.md` 里记录验收点，测试骨架留到 KB 稳定后另起任务。

---

## 4. 目标目录结构

```
docs/
├── CS6200-28X-pro_3.1.5_操作手册.pdf          # 保持原位，git 忽略
├── 楚怡杯 GZ032 信息安全管理与评估/             # 保持原位，git 忽略
└── kb/
    ├── README.md                # 给 AI 的检索协议（先读什么、禁止什么）
    ├── INDEX.md                 # 全局入口：手册 14 章 + 赛题 10 套 + pattern 清单
    ├── mapping.md               # 手册章节 ↔ rules/handlers/tests ↔ pattern/set
    ├── manifest.json            # 机器可读元数据（源 hash、文件、页码、tokens）
    ├── BUILD_REPORT.md          # 本次构建统计与自检结果
    ├── manual/
    │   ├── INDEX.md
    │   ├── ch01/ … ch14/
    │   │   ├── _chapter.md      # 章导读（5–10 行，可人工写）
    │   │   └── 6.12.2-配置任务.md
    │   └── syntax/
    │       ├── all-commands.txt
    │       └── ch06.txt
    └── exam/
        ├── INDEX.md
        ├── rules-2026.md        # 规程摘要（≤1k tokens）
        ├── patterns/
        │   ├── qos-http-policing.md
        │   └── flow-redirect.md
        ├── coverage.md
        └── sets/
            └── set01/
                ├── README.md        # 公司背景 + 设备清单 + 拓扑摘要 + 图片引用
                ├── ip-plan.md       # IP 规划表（原样）
                ├── ipv6-plan.md     # IPv6 表
                ├── vlan-plan.md     # VLAN 归属（从任务抽取）
                ├── tasks.md         # 任务 1/2 原文，稳定锚点 1-1…2-50（任务号-题号）
                ├── raw.md           # 该套完整原文（含模块二/三）
                └── assets/topology.png
```

`tools/kb.py` 与 `AGENTS.md` 放仓库根/`tools/`，见第 7、8 节。

---

## 5. 手册 KB 规范

### 5.1 切分

- 以 `pdftotext -layout` 输出为准，按分页符 `\f` 建立 **PDF 页序号 → 文本** 映射；
- 章节识别：`^第\s*(\d+)\s*章`；节识别：`^(\d+(?:\.\d+){1,3})\s+(.+)$`；
- **在三级标题切文件**（如 `6.12.2`），四级小节并入父文件；实测 467 个（以 manifest 为准）；
- 丢弃目录页（含 `......` 点线的行）与纯图片页，但页码映射仍要连续。

### 5.2 清洗

必须去掉：页眉 `CS6200_操作手册.doc`、页脚 `第 N 章…`、页码行（如 `6-91`）、图表空行；
合并被折断的中文行：当前行不以 `。；：！？` 结尾、下一行以中文开头且不是标题时拼接；
命令行、配置示例、`<参数>` 保持原样，不折行、不改写、不做语法"美化"。

### 5.3 每节文件格式

```markdown
---
id: 6.12.2
chapter: 6
title: QoS 配置任务
pages: ["6-98", "6-100"]
pdf_pages: [438, 440]
tokens: 1420
keywords: [class-map, policy-map, service-policy]
---

# 6.12.2 QoS 配置任务

（正文，原文顺序）
```

`tokens` 用 `ceil(字符数 * 0.7)` 估算即可，标注为近似值。

### 5.4 语法速查

从正文抽取"看起来是命令"的行：不含中文、不属于普通句子、包含已知关键字或以字母开头且含 `<...>`；
按章输出 `syntax/chNN.txt`，全量去重输出 `syntax/all-commands.txt`；每行保留来源节 id 注释（如 `# 6.12.2`）。

### 5.5 页码

同时记录**印刷页码**（`6-98`，从页脚解析）和 **PDF 页序**（1..688，由 `\f` 计数）；
两者都要写进 front matter，便于人工翻 PDF 核对。

---

## 6. 赛题 KB 规范

### 6.1 解析方式

用 `python-docx` 或直接解析 `word/document.xml`，**必须按文档顺序处理段落与表格**（`w:p` / `w:tbl`）；
表格按 `w:tr`/`w:tc` 还原，合并单元格要"向下/向右填充"（IP 表中设备名为空的行属于同一设备）。

### 6.2 表格分类（按表头）

| 表头 | 目标文件 |
|---|---|
| `设备名称 / 接口 / IP地址 / 对端设备 / 接口` | `ip-plan.md` |
| `业务 / IPV6地址` | `ipv6-plan.md` |
| `题号 / 网络需求` | `tasks.md` 的"任务概览" |
| `竞赛阶段 / 任务阶段…` | 丢弃 |
| 取证/渗透类（模块二、三） | 只进 `raw.md` |

每套表数量以实测为准（第 1 套 15 张、IP 表 40 行），不要假设 10 套完全一样。

### 6.3 每套文件要求

- `README.md`：公司背景原文、设备与角色表、**拓扑视觉摘要**、`![拓扑](assets/topology.png)`、阅读顺序说明；
- `tasks.md`：从"任务1：网络平台搭建"到"模块二"之间的原文，按“任务号-题号”逐条编号 `1-1`…`2-50`；**不得改写、不得合并、不得删减**；
- `raw.md`：该套全文（含模块二/三），按标题分节，供备查；
- `vlan-plan.md`：从任务描述中抽取 VLAN 号、名称、端口归属；抽取不确定时保留原文句子，不猜。

### 6.4 pattern 文件

```markdown
---
id: qos-http-policing
device: SW              # SW / FW / AC / BC / WAF / server
manual: 6.12.2
rules: [core_05_qos.json]
handlers: [handlers.py:_handle_policy_map]
tests: [test_qos.py]
sets: [set01#2-1, set03#1-5, set05#2-2]
status: implemented     # implemented / partial / missing / out-of-scope
---

## 典型题面（原文）
## 可变参数（各套差异）
## 实现要点与手册依据
## 验收点（show 回显、状态字段）
```

只有 `device: SW` 的 pattern 进入实现范围；其余标 `out-of-scope`，保留但不要驱动开发。

### 6.5 coverage.md

一行一个 pattern，列为 10 套 + 状态 + 备注；同时给出"已实现 / 未实现 / 范围外"统计。
这张表就是后续开发的路线图。

### 6.6 拓扑

1. 从 docx `word/media/` 导出图片到 `assets/`；不要按编号猜哪张是拓扑图，按图片尺寸与邻近"网络拓扑图"标题判断并人工确认；
2. 用视觉模型按 `docs/kb-spec/TOPOLOGY_VISION_PROMPT.md` 生成摘要，写入 `README.md`，不确定处标 `[待核对]`；
3. 从 `ip-plan.md` 的"设备/接口/对端设备/对端接口"生成邻接表和 Mermaid 图，标注"表格反推，待与拓扑图核对"；
4. 图片是权威来源，文字摘要是辅助；两者冲突时以图片为准并记录差异。

---

## 7. `tools/kb.py` 规范

单一入口，纯标准库优先；构建期可安装 `python-docx`、`pdfplumber`（只用于构建，不得被 `cs6200/` 运行时导入）。

```bash
python tools/kb.py build [--manual] [--exam] [--all]
python tools/kb.py stats
python tools/kb.py toc [6|exam]
python tools/kb.py find "重定向"
python tools/kb.py show 6.12.2          # 手册单节，打印时标注 ≈tokens
python tools/kb.py set 3                # 场景+IP/IPv6/VLAN 表+拓扑+任务清单（实际约 12k tokens）
python tools/kb.py task 3 6             # 默认带 set03 上下文 + 第 6 题原文
python tools/kb.py task 3 6 --no-context
python tools/kb.py syntax 6
python tools/kb.py check                # 校验 manifest/链接/计数/空节
```

`build` 要求幂等：同一输入重复构建，除 `generated_at` 外内容一致；manifest 记录源文件 sha256。

### 7.6 重新生成

- `docs/kb/rules-overview.md`：从 `rules/*.json` 生成命令总览（替代已删除的 `all_rules.txt`）；
- `docs/kb/exam/answers/qos-task6.md`、`redirect-task7.md`：按对应 pattern + 某套题面生成答案脚本（替代已删除的两份 txt），开头注明"模拟器不识别 `!` 注释行"。

---

## 8. `AGENTS.md` 必须包含

1. 项目一句话、快速命令（`python main.py`、`python tests/run_all.py`）；
2. 目录地图（`cs6200/`、`rules/`、`tests/`、`docs/kb/`）；
3. **铁律**：手册是唯一依据、禁止臆造语法、CS6200 ≠ Cisco、注意视图/权限/`no` 形式、先查后写；
4. **检索协议**：先 `docs/kb/INDEX.md` → `find` → `show`/`set`/`task`；禁止直接翻 PDF、禁止整章读；
5. **回答赛题问题前必须先读 `sets/setNN/README.md` 与 `ip-plan.md`**，禁止套用其他套的地址；
6. 任务驱动流程：set/task → pattern → 手册节 → 规则/处理器 → 用题面验收；
7. 能力驱动流程：`coverage.md` 未实现项 → 补功能 → 补测试；
8. 规则 schema、state_key/视图约定、完成定义（规则+处理器+测试+对齐）；
9. 常见坑：QoS 单位 kbit/s + KByte、只支持入方向、重定向不能跨 VLAN、同源口唯一目的口、show 权限；
10. 引用规范：回答中必须给出 `setNN#任务号-题号`（如 `set01#2-6`）、`manual 6.12.2` 之类的溯源标识。

---

## 9. 质量门槛与验收

### 9.1 计数核对

- 手册：688 PDF 页、14 章、实测 121 个二级 + 467 个三级节文件；
- 每套：14–15 张表（以实际为准）、4–5 张图、任务 2 为 50–52 条（合计 55–57）；**逐套与 docx 原文核对**，条数不一致要查明是原文如此还是解析丢失；
- IP 表行数逐套核对；设备名 fill-forward 后不允许出现空设备行。

### 9.2 抽样核对

- 随机抽 10 个手册节，对照 PDF 页码和原文；
- 抽 3 套的拓扑摘要，与图片人工比对；
- 抽 10 条任务原文，与 docx 逐字比对（允许空白差异，不允许改词）。

### 9.3 工具与链接

- `kb.py check` 通过：manifest 文件存在、id 唯一、链接可达、无空节、源 hash 一致；
- `kb set 3` 输出包含公司背景、IP 表、拓扑、任务清单；
- `kb task 3 6` 默认带上下文；
- `kb show 6.13.2` 只输出该节。

### 9.4 回归

```bash
python tests/run_all.py          # 11/11
printf 'enable\nquit\n' | python main.py   # 退出码 0
```

### 9.5 交付报告

`docs/kb/BUILD_REPORT.md` 写明：源文件 hash、页/章/节数、每套表/图/任务数、tokens 统计、抽检记录、已知差异。

---

## 10. 阶段与交付清单

| 阶段 | 内容 | 自检 |
|---|---|---|
| P0 | 核对基线；更新 `.gitignore` 忽略两份原始资料；安装构建依赖（如需要） | 测试 11/11；`git status` 不再出现源文件 |
| P1 | 手册解析/清洗/切分 + INDEX + syntax + manifest | 抽查第 2、6 章；节数与页码正确 |
| P2 | 赛题解析：每套目录、表格、任务、raw；图片导出 | 每套计数核对；3 套人工抽检 |
| P3 | 视觉拓扑摘要 + 表格反推邻接 + pattern + coverage + mapping | 拓扑抽查；pattern 链接可达 |
| P4 | `AGENTS.md`、`docs/kb/README.md`、`kb.py` 检索命令、重新生成 rules-overview/answers、BUILD_REPORT | 全部命令跑通；测试 11/11 |

最终交付：`docs/kb/` 全量、`tools/kb.py`、`AGENTS.md`、`.gitignore` 更新。

---

## 11. 禁止事项

1. 不修改 `cs6200/`、`rules/`、`tests/` 的现有行为（只允许新增文档、工具、测试可选）；
2. 不把 PDF、docx 提交进 git；
3. 不臆造手册中不存在的命令或参数；不确定就保留原文并标 `[待核对]`；
4. 构建期不调用大模型（拓扑视觉除外）；
5. 不执行 `git commit`，完成后汇报并等待用户确认；
6. 不引入运行时依赖；构建期依赖要在 `BUILD_REPORT.md` 写明版本。

---

## 12. 已知坑

- **印刷页码 ≠ PDF 页序**（如 `6-91` 对应 PDF 第 438 页左右），必须两套都记；
- 页眉页脚会插进表格中间，清洗要在切表之前做；
- docx 合并单元格：空单元格可能不是真的空，是 `vMerge` 延续，需 fill-forward；
- 每套图有 4 张，尺寸可能跨套重复，不能按 `image3` 硬编码拓扑图；
- 目录页的节标题带点线，会干扰正则，先剔除 `......` 行；
- 中文行被硬换行切断，合并规则要保守，宁可保留换行也不要拼错命令；
- 文件名含空格与中文，shell 命令必须加引号，Python 用 `Path`；
- 模拟器不识别 `!` 注释行，答案脚本中要说明"只输入命令本体"。
