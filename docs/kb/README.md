# CS6200 知识库使用说明（给 AI 的检索协议）

> 这是**检索协议**，不是手册替代品。开始任何“命令怎么写/赛题怎么答”的问题前，先读本页与 `INDEX.md`。

## 0. 这个知识库是什么

- `manual/`：688 页《CS6200-28X-pro 3.1.5 操作手册》按**三级标题**切分的 467 个 Markdown 节，带 PDF 页序/印刷页码/tokens；四级小节并入父节。
- `exam/sets/setNN/`：10 套赛题，每套自包含（背景、IP/IPv6/VLAN、任务原文、raw 全文、拓扑图）。
- `exam/patterns/`：22 个可复用题型索引（SW 18 个 + FW/AC/BC/WAF 4 个 range-out）。
- `exam/coverage.md`：pattern × 10 套的覆盖矩阵，是后续开发路线图。
- `rules-overview.md`：从 `rules/*.json` 生成的命令总览（378 条 / 375 唯一语法）。

## 1. 先读什么

```text
1) docs/kb/INDEX.md                 # 总入口
2) 手册问题：manual/INDEX.md        # 14 章 → 三级节
3) 赛题问题：exam/INDEX.md          # 10 套 → setNN/README.md
4) 能力问题：exam/coverage.md       # pattern 状态 → 缺口
```

**禁止**：直接翻 `docs/CS6200-*.pdf`、整章 `cat`、凭记忆写命令、跨套套地址。

## 2. 手册检索

```bash
.venv/bin/python tools/kb.py find "重定向"          # 标题+正文，命中手册/赛题/pattern
.venv/bin/python tools/kb.py toc 6                  # 第 6 章三级节目录
.venv/bin/python tools/kb.py show 6.13.2            # 单节全文（≈tokens 在文末）
.venv/bin/python tools/kb.py syntax 6               # 第 6 章命令索引
.venv/bin/python tools/kb.py syntax                 # 全部命令索引
```

- 节文件 front matter：`id` / `chapter` / `title` / `pages`（印刷页码）/ `pdf_pages`（PDF 页序）/ `tokens` / `keywords`。
- 正文里的 `<!-- PDF 431 | 6-104 -->` 是页边界，便于回查 PDF。
- 单节通常 0.3–3k tokens；`6.1.2`、`6.12.1` 等大节可达 9–17k，按需截取，不要整章拼接。
- 本手册**没有** `6.12.2`：QoS 配置在 `6.12.1` 文件内的 `6.12.1.2` 小节；`kb show 6.12.1` 才能看到。

## 3. 赛题检索

```bash
.venv/bin/python tools/kb.py set 3                  # 场景+IP/IPv6/VLAN+拓扑+任务清单（≈7k tokens）
.venv/bin/python tools/kb.py task 3 2-1               # set03 上下文 + 2-1 原文
.venv/bin/python tools/kb.py task 3 2-1 --no-context  # 只要 2-1 原文
```

每套目录：

```text
setNN/
├── README.md        # 公司背景、设备、拓扑摘要、邻接表、阅读顺序
├── ip-plan.md       # IP 规划表（原表转录，设备名 fill-forward）
├── ipv6-plan.md     # IPv6 表；无独立表时给自动抽取（标待核对）
├── vlan-plan.md     # 从任务抽取的 VLAN 号/原句（不推断）
├── tasks.md         # 模块一原文，题号 `1-x`（任务1）/`2-x`（任务2）
├── raw.md           # 全量原文（含模块二/三）
└── assets/topology.png
```

**回答赛题前必须**：读该套 `README.md` + `ip-plan.md`；引用 `setNN#任务号-题号`（如 `set01#2-6`）；禁止用其他套的地址。
拓扑以图片为准；README 的视觉摘要和邻接表都是辅助，邻接表明确标注“表格反推，待核对”。

## 4. pattern 与覆盖

- `exam/patterns/<id>.md` front matter：`device` / `manual` / `rules` / `handlers` / `tests` / `sets` / `status`。
- 只有 `device: SW` 进入实现范围；`out-of-scope` 只用于说明“该套还考了什么”，不要驱动 CS6200 开发。
- `coverage.md` 里 `implemented / partial / missing / out-of-scope` 是当前代码+测试的真实状态；不要把它当成“题面已经支持”的承诺。

## 5. 回答格式

- 手册依据：`manual 6.13.2`（必要时加 PDF/印刷页码）。
- 赛题依据：`set01#2-6`；引用题面保留原文。
- 代码依据：`rules/core_05_qos.json`、`handlers.py:_handle_qos_policy`、`tests/test_qos.py`。
- 不确定：保留原文 + `[待核对]`；不要写“应该可以”。

## 6. 重建与校验

```bash
.venv/bin/python tools/kb.py build --all
.venv/bin/python tools/kb.py check
.venv/bin/python tools/kb.py stats
```

- 构建期依赖：`python-docx`、`pdfplumber`、`Pillow`；`cs6200/` 运行时不得 import 它们。
- 源 PDF/docx 被 `.gitignore` 忽略；只提交生成的 Markdown/JSON/PNG。
- `build --manual` 会重建 467 节与语法索引；`build --exam` 会重建 10 套并**保留** README 的视觉摘要块，邻接表每次重算。
- `manifest.json` 记录源文件 sha256、页/节/套/任务计数、文件路径；`check` 会核对 hash、计数、链接、pattern 引用。

## 7. 已知边界

- 手册切分以 PDF 文字层为准：`-layout` 抽取的表格/命令行可能有多列串行、坏字（如 `1-bn4094`），已保留原文，未臆改。
- 手册 TOC 实际为 121 个二级 + 467 个三级；任务书写的“约 484”是正文正则行数（含重复/列表误匹配），以 manifest 的 467 为准。
- 10 套 docx 的结构不完全一致：表 14/15 张、图 5 处、任务 55–57 条；以每套 README 的 front matter 和 `manifest.json` 为准。
- 5 套没有公司背景段落（set02/04/06/08/10），README 明确标注“原文未提供”，没有补写。
- 拓扑图只有 3 个不同 hash；相同 hash 的套共用同一张图，摘要已注明。
