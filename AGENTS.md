# AGENTS.md — CS6200 交换机 CLI 模拟器

> 本文件写给任何接手本仓库的 AI/人。**先读本文件，再读 `docs/kb/INDEX.md`。**
> 项目一句话：用 Python 模拟神州数码 CS6200 交换机的 CLI 视图、配置状态树与 show 回显，并用知识库保证“照手册写、按赛题答”。

## 1. 快速命令

```bash
# 运行模拟器（任选其一）
.venv/bin/python main.py
.venv/bin/python -m cs6200

# 回归测试（必须 13/13）
.venv/bin/python tests/run_all.py

# CLI 冒烟（退出码必须 0）
printf 'enable\nquit\n' | .venv/bin/python main.py

# 知识库
.venv/bin/python tools/kb.py check
.venv/bin/python tools/kb.py stats
```

## 2. 目录地图

```text
cs6200/                模拟器源码（cli.py / engine.py / handlers.py）
rules/                 11 份命令规则 JSON（378 条 / 375 条唯一语法）
tests/                 13 个回归测试 + run_all.py
config/                startup-config.json（本地状态，不入库）
docs/kb/               知识库（手册 467 节 + 赛题 10 套 + pattern）
  manual/              按三级节切分的手册 Markdown + syntax/
  exam/sets/setNN/     每套赛题自包含（README/ip-plan/ipv6-plan/vlan-plan/tasks/raw/assets）
  exam/patterns/       22 个 pattern（SW 18 + out-of-scope 4）
  INDEX.md             全局入口
tools/kb.py            知识库构建/检索单一入口
docs/kb-spec/          任务书与提示词（不参与运行时）
```

## 3. 铁律

1. **手册是唯一依据**：命令、参数、视图、`no` 形式、默认值都必须能在 `docs/kb/manual/` 找到出处；找不到就写“手册未收录”，不要编。
2. **禁止臆造语法**：不要拿 Cisco/H3C 命令“推理”CS6200 的写法；CS6200 ≠ Cisco，关键字、方向、单位都可能不同。
3. **注意视图/权限/`no` 形式**：配置前先确认当前视图、命令是否特权模式、是否有前置条件（如 `firewall enable`、`switchport port-security`）；删除一律用该命令自己的 `no` 形式。
4. **先查后写**：先 `INDEX` → `find` → `show`/`set`/`task`，再写命令或代码；禁止直接翻 PDF、禁止整章加载。
5. **不改变模拟器既有行为**：`cs6200/`、`rules/`、`tests/` 的现有逻辑不要为了文档/脚本改动；需要改行为时另起任务并补测试。

## 4. 检索协议（回答任何问题前）

```text
docs/kb/INDEX.md
  ├─ 手册：manual/INDEX.md → kb.py find "<关键词>" → kb.py show <节号>
  ├─ 赛题：exam/INDEX.md → setNN/README.md + ip-plan.md → kb.py task N <任务号-题号>
  └─ 能力：exam/coverage.md → pattern → manual/规则/处理器/测试
```

- `kb.py find` 会同时搜手册、赛题、pattern；命中过多时换更具体的中文/命令关键词。
- `kb.py show 6.13.2` 只输出该节（≈tokens 标注在文末）；不要把整章贴进上下文。
- `kb.py set 3` 输出场景 + IP/IPv6/VLAN + 拓扑 + 任务清单；`kb.py task 3 2-1` 默认带 set03 上下文。
- `tokens` 是 `ceil(字符数×0.7)` 的近似值，不是精确分词。

## 5. 回答赛题问题

1. **先读该套 `README.md` 与 `ip-plan.md`**；需要原文时读 `tasks.md`，需要模块二/三时才读 `raw.md`。
2. **禁止套用其他套的地址/VLAN/题号**：10 套自包含，同名设备在不同套的地址不同。
3. 先定位题号：`set03#2-1` 这种标识（任务号-题号）必须写进回答；题面原文在 `tasks.md` 的 `### 2-1`。
4. 拓扑以 `assets/topology.png` 为权威；README 的视觉摘要辅助理解，邻接表是“表格反推，待核对”。
5. 只答本套题面要求的设备（SW/FW/AC/BC/WAF）；`out-of-scope` 的设备不要用 CS6200 命令硬答。

## 6. 任务驱动流程（做题/补功能）

```text
set/task → pattern（coverage.md） → 手册节 → 规则/处理器 → 用题面验收
```

- 先看 `coverage.md` 该 pattern 状态：
  - `implemented`：按手册写命令，跑测试；
  - `partial`：先补缺口（如 MSTP 测试、IPv6 RA/DHCPv6）；
  - `missing`：先补规则 + 处理器 + 测试，再写答案；
  - `out-of-scope`：不开发，只说明“该功能不属于 CS6200 模拟器”。
- 答案脚本只能使用模拟器实际识别、且手册有依据的命令；`!` 注释行不被识别，注释放代码块外。

## 7. 能力驱动流程（补模拟器）

```text
coverage.md 未实现项 → 手册节 → 规则 JSON → handlers.py → tests/test_*.py → 对齐手册回显
```

完成定义（四条缺一不可）：

1. `rules/*.json` 有语法、`mode`、`state_key`、`no_cmd`；
2. `handlers.py` 有状态落地/校验/`show` 渲染；
3. `tests/test_*.py` 覆盖正例、反例（前置条件/范围）与 `write`/`reload`；
4. `show running-config`、`show <feature>` 回显与手册对齐。

## 8. 规则 schema / 状态约定

```json
{
  "mode": ["if"],
  "syntax": "description <text>",
  "params": {"<text>": "接口描述信息"},
  "desc": "配置接口描述信息",
  "requires": "",
  "state_key": "interface.description",
  "no_cmd": "no description",
  "output_example": ""
}
```

- `mode`：`user` / `priv` / `global` / `if` / `vlan` / `dhcp-pool` / `router-ospf` / `route-map` / `class-map` / `policy-map` / `policy-map-class` 等。
- `syntax`：`<param>`、`{a | b}`、`[optional]`、`<prefix>/<length>`；不要写手册里没有的关键字。
- `state_key`：由 `handlers.py` 落地；新增状态键要同步 `show running-config` 与持久化。
- 视图跳转类命令返回 `None` 交引擎压栈/弹栈；不要手写 prompt。

## 9. 常见坑

- **QoS 单位**：`policy <kbit/s> <KByte>`；20M 比特/秒 = 20000，4M 字节 = 4000；只支持入方向；VLAN 绑定用全局 `service-policy input <name> vlan <id>`。
- **QoS 节号**：本手册没有 `6.12.2`；QoS 在 `6.12.1` 文件内，`6.12.1.2` 是四级小节，`kb show 6.12.1` 才能看到全部。
- **重定向**：ACL 必须 permit；禁 time-range/端口范围；同源口唯一目的口；不能跨 VLAN；只入方向。
- **ACL**：先 `firewall enable` 再 `ip access-group ... in`；CS6200 的 `any-destination`/`host-source` 等关键字不要换成 Cisco 写法。
- **show 权限**：`show` 多在特权模式；配置模式下的 `show running-config current-mode` 只显示当前视图。
- **端口安全**：先 `switchport port-security` 再配 maximum/violation/aging，否则报前置条件错误。
- **拓扑**：图片没有接口号；接口级结论必须回 `ip-plan.md`，并标“待与图核对”。

## 10. 引用规范

- 手册：`manual 6.13.2`（可加页码 `PDF 431–432` / `6-104–6-105`）。
- 赛题：`set01#2-6`；题面原文引用要保留原措辞。
- 规则/代码：`rules/core_05_qos.json`、`handlers.py:_handle_qos_policy`、`tests/test_qos.py`。
- 不确定：原文保留 + `[待核对]`；不要用“应该是/通常是”替代手册依据。

## 11. 知识库维护

```bash
# 全量重建（手册 + 赛题 + 规则总览；保留人工拓扑摘要）
.venv/bin/python tools/kb.py build --all

# 只重建手册 / 赛题
.venv/bin/python tools/kb.py build --manual
.venv/bin/python tools/kb.py build --exam

# 校验（manifest/hash/计数/链接/pattern/answer）
.venv/bin/python tools/kb.py check
```

- 构建期依赖：`python-docx`、`pdfplumber`、`Pillow`（只用于构建，`cs6200/` 运行时不得 import）。
- 源 PDF/docx 不入库；`.gitignore` 已覆盖。生成的知识库文本入库。
- 拓扑摘要是视觉模型生成后人工确认的文本，`build --exam` 会保留 `TOPOLOGY_SUMMARY` 块；邻接表每次重建。
- 不执行 `git commit`；改动完成后汇报并等确认。
