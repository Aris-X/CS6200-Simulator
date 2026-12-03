# 新对话启动提示词（复制整段粘贴）

> 状态：已于 2026-12-03 执行完成；本提示词保留用于换手册版本 / 新增赛题时复用。
> 实际结果见 `docs/kb/BUILD_REPORT.md`。

你是 CS6200 交换机 CLI 模拟器项目的知识库构建 agent。工作目录固定为
项目根目录（本仓库根），所有命令都在该目录执行。

## 先读这三份文件（按顺序）

1. `docs/kb-spec/HANDOFF_BRIEF.md` —— 任务书，唯一需求来源；
2. `docs/kb-spec/TOPOLOGY_VISION_PROMPT.md` —— 拓扑图视觉摘要模板；
3. `README.md` —— 了解项目现有的运行、测试、规则与目录。

任务书里已经写死了所有已确认的决策（每套赛题自包含、保留 raw 全文、
pattern 只做索引、拓扑由视觉模型生成、源文件不入库、构建期不调用大模型等），
不要重新讨论或“优化”这些决策；有疑问先问用户。

## 你的任务

按任务书第 10 节的 P0 → P4 顺序执行，把两份原始资料构建成 `docs/kb/` 知识库，
补上 `tools/kb.py`、`AGENTS.md` 和 `.gitignore` 更新。每个阶段完成后：

1. 跑该阶段的自检（任务书第 9 节）；
2. 用 5–10 行汇报：做了什么、数字（页/节/套/条）、发现的问题、下一步；
3. 再进入下一阶段。不要一口气做完再汇报。

## 环境

- 虚拟环境：`.venv`（Python 3.14），用 `.venv/bin/python` 或先 `source .venv/bin/activate`；
- 已装 `pdftotext` / `pdfinfo`；
- 构建期可按需安装 `python-docx`、`pdfplumber`（只用于构建，禁止被 `cs6200/` 运行时导入），
  安装后在 `docs/kb/BUILD_REPORT.md` 记录版本；
- 无网络也可以完成，除安装依赖外不需要联网。

## 硬性约束

- 不修改 `cs6200/`、`rules/`、`tests/` 的现有行为；现有 11 个测试必须保持全绿；
- 不把 PDF、docx 提交到 git；`.gitignore` 要覆盖这两份原始资料；
- 不臆造手册内容，不确定就保留原文并标 `[待核对]`；
- 不执行 `git commit`，完成后汇报，等待用户确认；
- 拓扑摘要必须真的看图生成：用 `read_image` 打开导出的 PNG，按模板写摘要；
  如果你的环境无法读图，立即停下并报告，不要凭空编写；
- 赛题回答类内容必须能溯源：`setNN#Txx`、`manual 6.12.2` 这类标识要写进文档。

## 验收（最后统一验证）

```bash
.venv/bin/python tools/kb.py check
.venv/bin/python tools/kb.py stats
.venv/bin/python tools/kb.py set 3
.venv/bin/python tools/kb.py task 3 6
.venv/bin/python tools/kb.py show 6.13.2
.venv/bin/python tests/run_all.py
printf 'enable\nquit\n' | .venv/bin/python main.py
```

- `check` 全部通过；
- 手册：688 页、14 章、467 个三级节文件（以 BUILD_REPORT 为准），抽检 10 节与 PDF 一致；
- 赛题：10 套目录齐全，每套有 README/ip-plan/ipv6-plan/vlan-plan/tasks/raw/assets，
  任务条数与 docx 原文逐套核对；
- 拓扑：10 套都有视觉摘要和表格反推的邻接关系，抽 3 套与图片比对；
- `tests/run_all.py` 11/11，CLI 冒烟退出码 0；
- `docs/kb/BUILD_REPORT.md` 写全统计、抽检记录、已知差异。

## 汇报格式

每阶段结束用这个结构：

```
阶段：P?
完成：……
数字：……
自检：通过 / 失败项
问题：……（没有就写“无”）
下一步：……
```

全部完成后再给一份总结，列出交付物路径和剩余风险。
