# CS6200 知识库构建报告

> 构建对象：`docs/CS6200-28X-pro_3.1.5_操作手册.pdf`（688 页）+ 10 套 `GZ032 信息安全管理与评估赛题第N套.docx` + 赛项规程 PDF。
> 构建入口：`tools/kb.py`；本报告记录本次构建的统计、抽检与已知差异。**源 PDF/docx 未入库**（`.gitignore` 覆盖）。

## 1. 环境与依赖

| 项 | 值 |
|---|---|
| Python | 3.14.10（`.venv`） |
| python-docx | 1.2.0（仅构建期） |
| pdfplumber | 0.11.11（仅构建期；本次实际主要用 `pdftotext -layout`） |
| pdfminer.six | 20260107（pdfplumber 依赖） |
| Pillow | 13.0.0（图片尺寸/导出校验） |
| lxml | 6.2.1（python-docx 依赖） |
| 系统工具 | `pdftotext` / `pdfinfo` / `pdftoppm`（poppler） |

- 运行时 `cs6200/` **没有** import 上述构建依赖；`grep -r "docx\|pdfplumber\|PIL" cs6200/` 为空。
- 环境注意：`.venv/bin/pip` 的 shebang 仍指向旧路径 `.../CS6200/.venv/bin/python3`；安装请用 `.venv/bin/python -m pip`，不要直接执行 `.venv/bin/pip`。

## 2. 源文件与 hash

| 源 | 大小 | sha256 |
|---|---|---|
| `CS6200-28X-pro_3.1.5_操作手册.pdf` | 30,323,287 B | `bbb97fabe1cac38551b9565b737a374a6dc27190d57bfbb6391f25f0e650dba7` |
| `GZ032  信息安全管理与评估赛项规程（2026）.pdf` | 839,913 B | `628f1fe3ba2d459dc4fe3eb51b84a087474884f7cf54954fb6216dc7cd396482` |

10 套 docx 的 sha256（前 16 位；完整值见 `manifest.json` → `sources.exam.docx`）：

| 套 | sha256 前缀 |
|---|---|
| set01 | `e041e3829ada41e8` |
| set02 | `c299a4a070a49924` |
| set03 | `6b11633fb00f57ac` |
| set04 | `2fb7a0e1a1339e10` |
| set05 | `702130d175e67981` |
| set06 | `475f460f04768034` |
| set07 | `4c5c27c7ee191324` |
| set08 | `2ef09e7f139879c8` |
| set09 | `3edd7c98d2f4d267` |
| set10 | `b900660f78e8bf6e` |

## 3. 手册知识库

| 指标 | 实测 | 任务书/预估 | 说明 |
|---|---|---|---|
| PDF 页数 | 688 | 688 | `pdftotext -layout` 分页，页序号 1..688 |
| 章 | 14 | 14 | 章标题在正文页顶部识别，并与 TOC 标题比对 |
| 二级节 | 121 | 122 | TOC 实际条目，逐条在正文定位 |
| 三级节文件 | **467** | 约 484 | 差异见 §7.1 |
| 目录条目总数 | 602 | 约 606 | 14 章 + 121 二级 + 467 三级 |
| 印刷页码标签 | 671 个唯一 | — | 17 页目录无页码；正文 671 页标签连续、无重复 |
| 三级节 tokens | ≈593,504 | — | `ceil(字符数×0.7)`；均值 1,271，中位 637，最大 17,157（6.1.2），最小 29（8.2.2，原文为“无”） |
| 唯一命令行 | 2,168 | — | 从正文/示例抽取，去重；`syntax/all-commands.txt` |

- 章节计数：ch01=21、ch02=87、ch03=58、ch04=37、ch05=51、ch06=61、ch07=20、ch08=41、ch09=14、ch10=13、ch11=4、ch12=7、ch13=4、ch14=49 个三级节。
- 每节 front matter 同时记录 `pages`（印刷页码，如 `6-104`）与 `pdf_pages`（PDF 页序，如 `[431,432]`）；正文内 `<!-- PDF 431 | 6-104 -->` 标记页边界。
- 清洗：删除 `CS6200_操作手册.doc` 页眉、页脚页码行、目录点线页；合并被硬换行切断的中文行；命令行/表格/`<参数>` 不折行、不改写；表格行因多列空格不参与合并。

### 3.1 手册抽检（随机 10 节，seed=6200）

| 节 | 标题 | PDF 页 | 印刷页 | 起始页标题 | 正文首行 |
|---|---|---|---|---|---|
| 3.6.2 | l3 station movement 配置 | 160 | 3-17 | ✅ | ✅ |
| 2.1.2 | 业务端口配置 | 62–63 | 2-1–2-2 | ✅ | ✅ |
| 14.5.2 | OSPFv3 配置 | 636–639 | 14-28–14-31 | ✅ | ✅ |
| 1.5.3 | USB 功能举例 | 59–60 | 1-42–1-43 | ✅ | ✅ |
| 1.3.2 | 文件系统操作任务配置序列 | 52–53 | 1-35–1-36 | ✅ | ✅ |
| 6.8.3 | VLAN-ACL 功能配置案例 | 382–383 | 6-55–6-56 | ✅ | ✅ |
| 2.18.4 | Voice VLAN 排错帮助 | 130 | 2-69 | ✅ | ✅（PDF 行首有缩进/项目符号差异，已人工确认） |
| 3.7.2 | 隧道硬件容量配置 | 161 | 3-18 | ✅ | ✅ |
| 6.8.1 | VLAN-ACL 功能简介 | 380–381 | 6-53–6-54 | ✅ | ✅ |
| 6.9.4 | 认证白名单功能配置 | 392–393 | 6-65–6-66 | ✅ | ✅ |

另对全部 467 节做了“起始页标题 + 印刷页码 == TOC 页码”的机器校验，异常 0（3.12.3 的 TOC 页码 3-29 与正文标题页 3-29 一致，正文延续到 3-30）。

## 4. 赛题知识库

| 套 | 表 | 图片引用 | 任务总数 | 任务1 | 任务2 | IP 行 | IPv6 行 | 拓扑图 |
|---|---|---|---|---|---|---|---|---|
| set01 | 14 | 5 | 55 | 5 | 50 | 39 | 0（独立表） | 1490×1053，`faef5e2420af` |
| set02 | 14 | 5 | 57 | 5 | 52 | 38 | 0 | 1490×1053，`f9f27e02b5ae` |
| set03 | 14 | 5 | 56 | 5 | 51 | 39 | 0 | 1490×1053，`faef5e2420af` |
| set04 | 14 | 5 | 56 | 5 | 51 | 38 | 0 | 1490×1053，`f9f27e02b5ae` |
| set05 | 14 | 5 | 57 | 5 | 52 | 39 | 0 | 1490×1053，`faef5e2420af` |
| set06 | 14 | 5 | 57 | 5 | 52 | 38 | 0 | 1490×1053，`f9f27e02b5ae` |
| set07 | 14 | 5 | 55 | 5 | 50 | 39 | 0 | 1490×1053，`faef5e2420af` |
| set08 | 14 | 5 | 55 | 5 | 50 | 38 | 0 | 1490×1053，`f9f27e02b5ae` |
| set09 | 14 | 5 | 55 | 5 | 50 | 39 | 0 | 1490×1053，`faef5e2420af` |
| set10 | 15 | 5 | 55 | 5 | 50 | 38 | 2 | 1490×1053，`a75290ad2534` |

- “图片引用”是文档中 `a:blip` 的出现次数：封面小图 ×3（同一 `image2`/`image1` 复用）+ 网络拓扑图 ×1 + 附录 A 拓扑图 ×1。
- 拓扑图按“`网络拓扑图` 标题之后的第一张图”选取，不按 `image3.png` 文件名硬编码；set05/06 的拓扑图实际是 `image2.png`，已正确识别。
- IPv6：只有 set10 有独立的“业务 / IPV6地址”表（2 行）；其余 9 套的 `ipv6-plan.md` 是“无独立表 + 从 IP 表/任务自动抽取”的索引，标 [待核对]。
- VLAN：`vlan-plan.md` 只抽取 VLAN 号与包含该号的原句，不推断名称/端口；set01 抽到 6 个号（1/10/20/50/60/100）。

### 4.1 赛题计数与逐字核对

- 10 套 `tasks.md` 共 **558 条**；逐套与 docx 原文逐条逐字比对（仅允许空白差异），**0 差异**。
- 10 套 `ip-plan.md` 与 docx IP 表逐单元格比对（设备名 fill-forward 后），**0 差异**；行数 38–39 数据行（含表头分别为 39–40 行）。
- `raw.md` 均包含模块二、模块三标记；模块二/三表格以 Markdown 还原，图片以注释占位。

### 4.2 赛题 3 套人工抽检

- **set01**：公司背景、7 个设备、IP 表 39 行、任务 55 条；拓扑摘要与图一致（北京总公司/南京分公司；SW—FW 2 条黑线、SW—AC 3 条红线、FW—AC 2 条黑线）。
- **set05**：任务 57 条（任务2 52 条），IP 39 行；与 set01 共用同一拓扑图（hash 相同），摘要已注明。
- **set10**：表 15 张（多 IPv6 表）、任务 55 条；拓扑为北京/南京，SW—AC 两条红线且标“专线”，BC—SW 2 条、SW—FW 2 条、FW—AC 2 条；与 set01/set02 均不同。

## 5. 拓扑、pattern 与覆盖

- 10 套均有：`assets/topology.png`、`## 拓扑` 图片、`### 拓扑摘要（视觉模型生成，待人工核对）`、`## 邻接关系（表格反推，待与拓扑图核对）` + Mermaid。
- 视觉摘要：用 `read_image` 实际打开 3 张不同 hash 的图，并对关键区域放大核对线数与“专线”文字；相同 hash 的套在摘要中注明“共用该图”，没有重复臆写。
- 邻接表：20–25 行/套（端点去重后），每套附 Mermaid；接口 `?` 表示原表为空或原格写的是 VLAN 名称。**图上的平行线数通常少于表中逻辑链路数**（表按 VLAN/子接口逐条列），README 已写明“冲突以图为准”。
- pattern：**22 个**（SW 18 + FW/AC/BC/WAF 4 个 out-of-scope）。
  - implemented 17：vlan-access、port-security、loop-detection、qos-http-policing、qos-subnet-policing、flow-redirect、lacp-aggregation、acl-filtering、dhcp-server（含 DHCP 中继）、ospf-routing、vrf-isolation、mstp-load-balancing、ipv6-addressing（RA/DHCPv6 服务器）、port-rate-limit、arp-security（ARP GUARD）、traffic-mirroring、snmp-v3。
  - partial 1：multicast-igmp（规则有、处理器/测试缺）。
  - missing 0。
  - 2026-12-03 更新：按 set01 交换机题目补齐镜像、SNMPv3、rate-violation、ARP GUARD、DHCP Snooping、DHCP 中继、IPv6 RA/DHCPv6、OSPFv3、OSPF MD5；由 `tests/test_set01_sw.py` 回放 `answers/set01-sw.md` 锁定；AES privacy 与 DHCPv6 中继仍缺手册/实现依据，见 pattern 备注。
  - out-of-scope 4：fw-security-policy、ac-wireless、bc-egress-nat、waf-web-protection。
- `coverage.md` 为 22×10 矩阵，状态统计与 pattern front matter 一致；`mapping.md` 给出 14 章 ↔ 规则/处理器/测试 ↔ pattern 映射。

## 6. 工具、答案与索引

- `tools/kb.py` 命令全部跑通：`build [--manual|--exam|--all]`、`stats`、`toc [N|exam]`、`find`、`show`、`set`、`task`、`syntax`、`check`。
- `rules-overview.md`：从 11 份规则 JSON 生成，378 条 / 375 唯一语法（2026-12-07 更新），替代已删除的 `docs/all_rules.txt`。
- `exam/answers/qos-task6.md`、`redirect-task7.md`：按 set01#2-6 / set01#2-7 生成；命令块内无 `!` 注释，开头注明模拟器不识别 `!` 注释行；两条脚本已在模拟器中实际执行验证。
- `docs/kb/INDEX.md`：全局入口；`docs/kb/README.md`：AI 检索协议；`AGENTS.md`：项目规则/检索协议/完成定义/常见坑。

## 7. 已知差异与未决项

### 7.1 手册“约 484 个三级节” vs 实测 467

- 任务书的“约 484”与正文中“形如 `6.12.2` 的行”的朴素计数一致；实测该口径有 484 行，但包含：
  - 6 条列表/正文误匹配（1.2.6–1.2.11，原文是 RADIUS 属性说明/排错条目）；
  - 7 行重复标题（如 1.1.1、1.1.2 在正文出现两次）；
  - 4 个错号四级标题（4.1.2 下的 1.1.3/1.1.4、14.4.3 下的 1.1.5/1.1.6）。
- 按 TOC 的 121 个二级 + 467 个三级切分，去重后 **467** 个三级节文件；四级小节并入父节。差异已在 `manifest.json` 与本节记录，未为了凑数生成假节。

### 7.2 手册没有 `6.12.2`

- 本手册的 QoS 是 `6.12.1` 文件，`6.12.1.2` 是其中的**四级小节**（QoS 配置）；任务书示例的 `6.12.2` 不存在。
- 因此 `kb show 6.12.2` 会报“没有手册节”；正确命令是 `kb show 6.12.1`。pattern 的 `manual` 已写 `6.12.1`。
- `6.13.2` 存在（基于流的重定向配置任务序列），验收命令可用。

### 7.3 赛题结构与任务书预估不同

- 表：set01–09 为 14 张，set10 为 15 张（多 IPv6 表），不是每套 15 张。
- 图：每套 5 处图片引用（封面小图复用 3 次 + 拓扑图 + 附录图），不是 4 张。
- 任务：任务1 固定 5 条；任务2 为 50–52 条，故总任务 55–57 条，不是统一 50。
- 5 套（set02/04/06/08/10）docx 在“赛项环境设置”后直接进入“网络拓扑图”，**原文没有公司背景段落**；README 明确写“原文未提供”，没有补写。

### 7.4 拓扑只有 3 个不同 hash

- set01/03/05/07/09 共用 `faef…`；set02/04/06/08 共用 `f9f2…`；set10 为 `a752…`。
- 摘要按 hash 分组生成，每套都有完整摘要；相同图在摘要中注明共用关系。

### 7.5 PDF 文字层问题（保留原文，不臆改）

- 少量命令/表格串行：如 `1-bn4094`、`policy ... action` 缺字、`Switch(config)#` 与下一行挤在一起；
- 部分表格列被 `pdftotext -layout` 合并/折断；
- 这些内容在节文件中保留原样；`syntax/` 抽取时跳过明显串行/括号不平衡的行，命令索引不是“规范语法”的替代品。

### 7.6 大节与上下文成本

- 467 节平均 ≈1,271 tokens，但 6.1.2（17,157）、10.3.3（15,763）、4.5.3（10,367）、6.12.1（9,531）等大节远超 1–2k；按需截取，不要整章拼接。
- `set 3` 输出 ≈7.7k tokens；`task 3 6` 默认上下文 ≈2.8k tokens；`raw.md` 含模块二/三，默认不加载。

## 8. 构建幂等性

- 连续两次 `build --all`，除 `manifest.json` 的 `generated_at` 外，全部生成文件 **0 变化**。
- 拓扑摘要在 `TOPOLOGY_SUMMARY_START/END` 块中保留；邻接表每次从 IP 表重算。
- `manifest.json` 记录源 hash、页/章/节/套/任务计数、文件路径；`kb.py check` 校验 hash、计数、链接、pattern 引用与答案说明。

## 9. 最终验收记录

| 命令 | 结果 |
|---|---|
| `.venv/bin/python tools/kb.py check` | `CHECK PASSED`（14 章/467 节；10 套；22 pattern；311 条链接） |
| `.venv/bin/python tools/kb.py stats` | 688 页 / 14 章 / 121 二级 / 467 三级 / 558 任务 / 22 pattern |
| `.venv/bin/python tools/kb.py set 3` | 含公司背景、IP 表、VLAN、拓扑摘要、任务清单，≈7.7k tokens |
| `.venv/bin/python tools/kb.py task 3 2-1` | 默认带 set03 背景 + 拓扑摘要 + IP 表前 26 行 + 2-1 原文，≈2.8k tokens |
| `.venv/bin/python tools/kb.py show 6.13.2` | 只输出该节 + ≈tokens 行 |
| `.venv/bin/python tests/run_all.py` | 11/11 通过 |
| `printf 'enable\nquit\n' \| .venv/bin/python main.py` | 退出码 0 |

## 10. 剩余风险

1. **大节上下文**：6.1.2/10.3.3 等大节超过常用上下文预算，回答时需二次截取；建议后续按四级小节再切“分片”，但会破坏“一节一文件”的约定。
2. **拓扑摘要无接口号**：图上没有接口/VLAN 文本，摘要只能到设备/区域/线数级；接口级结论必须回 `ip-plan.md`，且邻接表是逻辑链路反推，不能当物理连线图。
3. **残余能力缺口**：三层组播（multicast-igmp）、DHCPv6 中继、SNMPv3 privacy（AES/DES）仍是缺口；其余 set01 涉及的 SW 能力已由 `test_set01_sw.py` 覆盖。
4. **源文件依赖**：PDF/docx 按约定不入库；换机器重建必须把两份原始资料放回原路径，且赛项规程路径含中文与双空格。
5. **`.venv/bin/pip` shebang 过期**：安装依赖必须用 `.venv/bin/python -m pip`。
6. **未执行 git commit**：按任务要求，所有改动留在工作区，等待用户确认。
