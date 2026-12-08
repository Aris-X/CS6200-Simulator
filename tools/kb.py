#!/usr/bin/env python3
"""CS6200 知识库构建与检索工具（单一入口）。

只用标准库即可完成检索类命令；构建手册需要系统命令 pdftotext；
构建赛题需要构建期依赖 python-docx / pdfplumber（不会被 cs6200/ 运行时导入）。

    python tools/kb.py build [--manual] [--exam] [--all]
    python tools/kb.py stats
    python tools/kb.py toc [6|exam]
    python tools/kb.py find "重定向"
    python tools/kb.py show 6.12.2
    python tools/kb.py set 3
    python tools/kb.py task 3 2-1 [--no-context]
    python tools/kb.py syntax 6
    python tools/kb.py check
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
KB = DOCS / "kb"
CACHE = KB / ".cache"

MANUAL_PDF = DOCS / "CS6200-28X-pro_3.1.5_操作手册.pdf"
EXAM_SRC = DOCS / "楚怡杯 GZ032 信息安全管理与评估"
EXAM_PDF = EXAM_SRC / "GZ032  信息安全管理与评估赛项规程（2026）.pdf"

MANUAL_DIR = KB / "manual"
EXAM_DIR = KB / "exam"
SETS_DIR = EXAM_DIR / "sets"
PATTERNS_DIR = EXAM_DIR / "patterns"
MANUAL_INDEX = MANUAL_DIR / "INDEX.md"
EXAM_INDEX = EXAM_DIR / "INDEX.md"
MANIFEST = KB / "manifest.json"

MANUAL_TEXT_CACHE = CACHE / "manual.txt"
DOCX_CACHE = CACHE / "docx"

HEADER_RE = re.compile(r"CS6200_操作手册|CS6200_操作手册\.doc")
FOOTER_RE = re.compile(r"^\s*(\d+)-(\d+)\s*$")
CHAPTER_RE = re.compile(r"^第\s*(\d+)\s*章\s*(.+?)\s*$")
SECTION_RE = re.compile(r"^(\d+(?:\.\d+){1,3})\s+(.+?)\s*$")
TOC_CHAPTER_RE = re.compile(r"^\s*第\s*(\d+)\s*章\s*(.+?)\s*\.{3,}\s*(\d+-\d+)\s*$")
TOC_SECTION_RE = re.compile(r"^\s*(\d+(?:\.\d+){0,3})\s+(.+?)\s*\.{3,}\s*(\d+-\d+)\s*$")
PROMPT_RE = re.compile(
    r"^\s*(?:[A-Za-z][\w.-]*\s*(?:\([^)]*\))?\s*[#>]|\[Boot\]:)\s*")
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
CJK_START_RE = re.compile(r"^[\u3400-\u4dbf\u4e00-\u9fff（《“【]")
TABLE_GAP_RE = re.compile(r"\S[ \t]{2,}\S")
TERMINAL_RE = re.compile(r"[。；：！？][”\"’）)]?$")

STOP_KEYWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "are", "was", "were",
    "not", "you", "can", "will", "use", "used", "using", "when", "then", "than",
    "into", "have", "has", "had", "its", "it's", "all", "any", "may", "must",
    "第", "章", "节", "配置", "功能", "命令", "模式", "交换机", "使用", "如下",
}


def eprint(*args: object) -> None:
    print(*args, file=sys.stderr)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def token_estimate(text: str) -> int:
    """按任务书约定：字符数 × 0.7 向上取整（近似值）。"""
    return int(math.ceil(len(text) * 0.7))


def slugify(title: str, limit: int = 40) -> str:
    s = unicodedata.normalize("NFKC", title)
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", s)
    s = re.sub(r"\s+", "-", s.strip())
    s = re.sub(r"-{2,}", "-", s).strip("-.")
    return s[:limit].rstrip("-.") or "section"


def find_manual_section(section_id: str) -> dict | None:
    manifest = load_manifest()
    for sec in manifest.get("manual", {}).get("sections", []):
        if sec["id"] == section_id:
            return sec
    return None


def load_manifest() -> dict:
    if MANIFEST.exists():
        return read_json(MANIFEST)
    return {}


def _pattern_files() -> list[Path]:
    if not PATTERNS_DIR.exists():
        return []
    return sorted(PATTERNS_DIR.glob("*.md"))


def _pattern_fm(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    fm: dict = {}
    if not m:
        return fm
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip(), val.strip()
        if val.startswith("[") and val.endswith("]"):
            try:
                fm[key] = json.loads(val)
                continue
            except json.JSONDecodeError:
                pass
        fm[key] = val.strip('"')
    return fm


# ---------------------------------------------------------------------------
# 手册：解析 PDF
# ---------------------------------------------------------------------------

def _run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"命令失败({proc.returncode}): {' '.join(cmd)}\n{proc.stderr}")


def extract_pdf_text() -> list[str]:
    CACHE.mkdir(parents=True, exist_ok=True)
    if not MANUAL_TEXT_CACHE.exists() or MANUAL_TEXT_CACHE.stat().st_mtime < MANUAL_PDF.stat().st_mtime:
        _run(["pdftotext", "-layout", str(MANUAL_PDF), str(MANUAL_TEXT_CACHE)])
    raw = MANUAL_TEXT_CACHE.read_text(encoding="utf-8", errors="replace")
    pages = raw.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def parse_toc(pages: list[str]) -> tuple[list[dict], int]:
    """返回目录条目（按文档顺序）与正文起始页（1-based PDF 页）。"""
    entries: list[dict] = []
    content_start = None
    for pno, page in enumerate(pages, 1):
        lines = page.splitlines()
        nonempty = [ln for ln in lines if ln.strip()]
        # 正文首页：第一个非空行是章标题且不含点线
        if content_start is None and pno > 3:
            for ln in nonempty[:3]:
                m = CHAPTER_RE.match(ln.strip())
                if m and "...." not in ln and len(ln.strip()) <= 24:
                    content_start = pno
                    break
        if content_start is not None:
            break
        for ln in lines:
            if "...." not in ln:
                continue
            s = ln.strip()
            m = TOC_CHAPTER_RE.match(s)
            if m:
                entries.append({
                    "level": 1, "id": m.group(1), "title": m.group(2).strip(),
                    "toc_page": m.group(3),
                })
                continue
            m = TOC_SECTION_RE.match(s)
            if m:
                num = m.group(1)
                entries.append({
                    "level": num.count(".") + 1, "id": num,
                    "title": m.group(2).strip(), "toc_page": m.group(3),
                })
    if content_start is None:
        raise SystemExit("未能定位正文起始页（目录解析失败）")
    return entries, content_start


def page_printed_label(page: str) -> str | None:
    last = None
    for ln in page.splitlines():
        m = FOOTER_RE.match(ln)
        if m:
            last = f"{m.group(1)}-{m.group(2)}"
    return last


def body_chapters(pages: list[str], start: int, expected: dict[int, str]) -> list[dict]:
    out = []
    for pno in range(start, len(pages) + 1):
        nonempty = [(i, ln) for i, ln in enumerate(pages[pno - 1].splitlines()) if ln.strip()]
        for rank, (idx, ln) in enumerate(nonempty[:6]):
            s = ln.strip()
            m = CHAPTER_RE.match(s)
            if not m or "...." in s or len(s) > 24:
                continue
            num = int(m.group(1))
            if num not in expected:
                continue
            title = m.group(2).strip()
            if re.search(r"[。，；：]", title):
                continue
            if re.sub(r"\s+", "", title) != re.sub(r"\s+", "", expected[num]):
                continue
            out.append({"level": 1, "id": str(num), "title": title, "pdf_page": pno,
                        "line": idx, "text": s})
            break
    return out


def body_sections(pages: list[str], start: int) -> list[dict]:
    out = []
    for pno in range(start, len(pages) + 1):
        for idx, ln in enumerate(pages[pno - 1].splitlines()):
            s = ln.strip()
            if not s or "...." in s or HEADER_RE.search(s):
                continue
            m = SECTION_RE.match(s)
            if not m:
                continue
            num, title = m.group(1), m.group(2).strip()
            if len(title) > 70 or re.search(r"[。；]$", title):
                continue
            out.append({"level": num.count(".") + 1, "id": num, "title": title,
                        "pdf_page": pno, "line": idx, "text": s})
    return out


def match_outline(toc: list[dict], chapters: list[dict], sections: list[dict]) -> list[dict]:
    """按 TOC 顺序在正文中定位每个条目；正文中的错号/列表编号被忽略。"""
    ch_by_id = {c["id"]: c for c in chapters}
    numeric = [s for s in sections]
    pos = 0
    used: set[int] = set()
    matched: list[dict] = []
    for ent in toc:
        if ent["level"] == 1:
            ch = ch_by_id.get(ent["id"])
            if not ch:
                raise SystemExit(f"正文缺少章标题: 第{ent['id']}章 {ent['title']}")
            matched.append({**ent, "pdf_page": ch["pdf_page"], "line": ch["line"]})
            continue
        found = None
        for j in range(pos, len(numeric)):
            if j in used:
                continue
            cand = numeric[j]
            if cand["id"] == ent["id"] and cand["level"] == ent["level"]:
                found = j
                break
        if found is None:
            raise SystemExit(f"正文缺少节标题: {ent['id']} {ent['title']}")
        # 只允许向前推进；重复编号（如章内 1.1.1）在 TOC 已消费后不会再次匹配
        cand = numeric[found]
        used.add(found)
        pos = found
        matched.append({**ent, "pdf_page": cand["pdf_page"], "line": cand["line"],
                        "text": cand["text"]})
    return matched


def clean_page_lines(page: str) -> list[str | None]:
    """按原始行号返回清洗后的行；被删除的页眉/页脚用 None 占位以保持行号对齐。"""
    lines = page.splitlines()
    footer_idx = None
    for i, ln in enumerate(lines):
        if FOOTER_RE.match(ln):
            footer_idx = i
    out: list[str | None] = []
    for i, ln in enumerate(lines):
        if i == footer_idx:
            out.append(None)
            continue
        if HEADER_RE.search(ln):
            out.append(None)
            continue
        s = ln.replace("\uf043", "-").replace("\uf046", "-").replace("\uf0b7", "-")
        s = s.replace("\uf02d", "-").replace("\uf0a7", "-")
        s = s.rstrip()
        out.append(s)
    return out


def _looks_like_table_or_code(line: str) -> bool:
    s = line.strip()
    if not s:
        return False
    if PROMPT_RE.match(line):
        return True
    if TABLE_GAP_RE.search(s):
        return True
    if s.startswith(("命令", "解释", "全局配置模式", "特权", "接口配置模式", "路由器配置模式")):
        return True
    if re.match(r"^(?:interface|ip|no|show|debug|clear|undo|vlan|router|access-list|"
                r"class-map|policy-map|service-policy|mls|switchport|spanning-tree|"
                r"username|enable|line|snmp-server|aaa|radius-server|ntp|dhcp|"
                r"bootrom|copy|write|reload|ping|telnet|ssh|acl|time-range)\b", s, re.I):
        # 只有整行像命令（ASCII 为主且没有明显中文句子）才判定
        if not CJK_RE.search(s) or re.match(r"^[a-z][a-z0-9 _/<>|.,[\]{}-]*$", s, re.I):
            return True
    return False


def merge_lines(items: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """保守合并被硬换行切断的中文行；表格、命令行不合并。"""
    out: list[tuple[int, str]] = []
    for pno, raw in items:
        s = raw.rstrip()
        if not s.strip():
            if out and out[-1][1] == "":
                continue
            out.append((pno, ""))
            continue
        stripped = s.strip()
        # 表格/命令行保留原始缩进与换行
        if _looks_like_table_or_code(s):
            out.append((pno, s))
            continue
        if out:
            prev_p, prev = out[-1]
            if prev and not _is_heading_text(prev) and not _looks_like_table_or_code(prev):
                prev_s = prev.strip()
                mergeable = (
                    CJK_RE.search(prev_s) and CJK_START_RE.match(stripped)
                    and not TERMINAL_RE.search(prev_s)
                    and not _is_heading_text(stripped)
                    and not stripped.startswith(("图 ", "表 ", "第 ", "- "))
                )
                if mergeable:
                    joiner = " " if re.search(r"[A-Za-z0-9.]$", prev_s) else ""
                    out[-1] = (prev_p, prev_s + joiner + stripped)
                    continue
        out.append((pno, stripped))
    # 去掉首尾空行、压缩连续空行
    while out and not out[0][1]:
        out.pop(0)
    while out and not out[-1][1]:
        out.pop()
    return out


def _is_heading_text(line: str) -> bool:
    s = line.strip()
    if CHAPTER_RE.match(s) and len(s) <= 24 and not re.search(r"[。，；：]", s):
        return True
    m = SECTION_RE.match(s)
    return bool(m and len(m.group(2)) <= 70 and not re.search(r"[。；]$", m.group(2)))


def _keyword_list(body: str) -> list[str]:
    counts: dict[str, int] = {}
    for word in re.findall(r"[A-Za-z][A-Za-z0-9_.-]{1,}", body):
        w = word.lower().strip(".-_")
        if len(w) < 3 or w in STOP_KEYWORDS or w.isdigit():
            continue
        counts[w] = counts.get(w, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, _ in ranked[:8]]


def _section_body_lines(matched: list[dict], pages: list[str],
                        idx: int) -> list[tuple[int, str]]:
    """收集第 idx 个 TOC 条目对应的正文行（含页内页）。"""
    ent = matched[idx]
    start_page, start_line = ent["pdf_page"], ent["line"]
    nxt = matched[idx + 1] if idx + 1 < len(matched) else None
    if nxt is None:
        end_page, end_line = len(pages), 10 ** 9
    else:
        end_page, end_line = nxt["pdf_page"], nxt["line"]
    items: list[tuple[int, str]] = []
    for pno in range(start_page, min(end_page, len(pages)) + 1):
        lines = clean_page_lines(pages[pno - 1])
        lo = start_line + 1 if pno == start_page else 0
        hi = end_line if pno == end_page else len(lines)
        for i in range(lo, min(hi, len(lines))):
            if lines[i] is not None:
                items.append((pno, lines[i]))
    return items


def build_manual() -> dict:
    if not MANUAL_PDF.exists():
        raise SystemExit(f"缺少手册 PDF: {MANUAL_PDF}")
    pages = extract_pdf_text()
    toc, content_start = parse_toc(pages)
    toc_chapters = {int(e["id"]): e["title"] for e in toc if e["level"] == 1}
    chapters = body_chapters(pages, content_start, toc_chapters)
    sections = body_sections(pages, content_start)
    matched = match_outline(toc, chapters, sections)
    labels = {pno: page_printed_label(page) for pno, page in enumerate(pages, 1)}

    # 清理旧文件，保证幂等（只清生成目录）
    for sub in ("ch",):
        for p in MANUAL_DIR.glob(f"{sub}*"):
            if p.is_dir():
                shutil.rmtree(p)
    (MANUAL_DIR / "syntax").mkdir(parents=True, exist_ok=True)
    for p in (MANUAL_DIR / "syntax").glob("*.txt"):
        p.unlink()

    # 计算每个三级节的起止：以 TOC 的 l2/l3 边界为准
    sections_meta: list[dict] = []
    chapter_meta: list[dict] = []
    chapter_dirs: dict[int, Path] = {}
    used_names: dict[Path, set[str]] = {}

    # 先建立结构：chapter -> l2 -> l3，并把 l2 引言附到首个 l3
    current_chapter = None
    current_l2 = None
    l3_entries: list[tuple[int, int, dict]] = []  # (chapter, index in matched, entry)
    chapter_first_idx: dict[int, int] = {}
    l2_first_l3: dict[str, str] = {}
    l2_children: dict[str, list[str]] = {}
    l2_index: dict[str, int] = {}
    l2_titles: dict[str, str] = {}
    for i, ent in enumerate(matched):
        if ent["level"] == 1:
            current_chapter = int(ent["id"])
            chapter_first_idx[current_chapter] = i
            current_l2 = None
        elif ent["level"] == 2:
            current_l2 = ent["id"]
            l2_index[ent["id"]] = i
            l2_titles[ent["id"]] = ent["title"]
            l2_children.setdefault(current_l2, [])
        else:
            l3_entries.append((current_chapter, i, ent))
            if current_l2:
                l2_children[current_l2].append(ent["id"])
                l2_first_l3.setdefault(current_l2, ent["id"])

    # 建立从 TOC index 到 三级节 的映射，用于确定正文范围
    for chapter_num in sorted(chapter_first_idx):
        ch_entries = [e for e in matched if e["level"] == 1 and int(e["id"]) == chapter_num]
        ch = ch_entries[0]
        ch_title = ch["title"]
        ch_dir = MANUAL_DIR / f"ch{chapter_num:02d}"
        chapter_dirs[chapter_num] = ch_dir
        ch_dir.mkdir(parents=True, exist_ok=True)
        used_names[ch_dir] = set()

    # 写三级节文件
    for chapter_num, mi, ent in l3_entries:
        ch_dir = chapter_dirs[chapter_num]
        items = _section_body_lines(matched, pages, mi)
        merged = merge_lines(items)
        # 去掉紧邻的下一个标题行（防御）
        title_line = ent.get("text") or f"{ent['id']} {ent['title']}"
        body_parts: list[str] = []
        prev_page = None
        base_name = f"{ent['id']}-{slugify(ent['title'])}.md"
        name = base_name
        n = 2
        while name in used_names[ch_dir]:
            name = f"{ent['id']}-{slugify(ent['title'])}-{n}.md"
            n += 1
        used_names[ch_dir].add(name)
        path = ch_dir / name

        # 二级节引言（标题与第一个三级节之间的正文）附到首个子节，避免丢内容
        parent_l2 = ".".join(ent["id"].split(".")[:2])
        intro_text = ""
        if l2_first_l3.get(parent_l2) == ent["id"] and parent_l2 in l2_index:
            intro_items = merge_lines(_section_body_lines(matched, pages, l2_index[parent_l2]))
            if any(line.strip() for _, line in intro_items):
                intro_parts = [f"## {parent_l2} {l2_titles.get(parent_l2, '')} 节引言", ""]
                iprev = None
                for ipno, iline in intro_items:
                    if ipno != iprev:
                        intro_parts.append(f"<!-- PDF {ipno} | {labels.get(ipno) or '?'} -->")
                        iprev = ipno
                    intro_parts.append(iline)
                intro_text = "\n".join(intro_parts).strip() + "\n"

        for pno, line in merged:
            if pno != prev_page:
                label = labels.get(pno) or "?"
                body_parts.append(f"<!-- PDF {pno} | {label} -->")
                prev_page = pno
            body_parts.append(line)
        body = "\n".join(body_parts).strip()
        body = re.sub(r"\n{3,}", "\n\n", body)
        # 四级标题加 ###，便于阅读（仅当父节匹配）
        body = re.sub(
            r"(?m)^(" + re.escape(ent["id"]) + r"\.\d+)\s+(.+)$",
            lambda m: f"### {m.group(1)} {m.group(2)}", body,
        )
        body_all = (intro_text + "\n" + body).strip() if intro_text else body
        content = f"# {ent['id']} {ent['title']}\n\n{body_all}\n" if body_all else \
            f"# {ent['id']} {ent['title']}\n\n（本节在 PDF 中只有标题，无正文。）\n"

        content_pages = sorted({p for p, line in merged if line.strip()})
        start_page = ent["pdf_page"]
        end_page = max(content_pages) if content_pages else start_page
        pdf_pages = [start_page, max(start_page, end_page)]
        plabels = [labels[p] for p in range(pdf_pages[0], pdf_pages[1] + 1) if labels.get(p)]
        pages_fm = [plabels[0], plabels[-1]] if plabels else []
        tokens = token_estimate(content)
        keywords = _keyword_list(body)
        fm = [
            "---",
            f"id: {ent['id']}",
            f"chapter: {chapter_num}",
            f"title: {ent['title']}",
            f"pages: {json.dumps(pages_fm, ensure_ascii=False)}",
            f"pdf_pages: {json.dumps(pdf_pages)}",
            f"tokens: {tokens}",
            f"keywords: {json.dumps(keywords, ensure_ascii=False)}",
            "---",
            "",
        ]
        write_text(path, "\n".join(fm) + content)
        sections_meta.append({
            "id": ent["id"], "chapter": chapter_num, "title": ent["title"],
            "pages": pages_fm, "pdf_pages": pdf_pages, "tokens": tokens,
            "keywords": keywords, "path": str(path.relative_to(KB)),
            "anchor": f"manual/{chapter_num:02d}/{name}",
        })

    # 写章导读
    for chapter_num in sorted(chapter_dirs):
        ch_dir = chapter_dirs[chapter_num]
        ch_ent = next(e for e in matched if e["level"] == 1 and int(e["id"]) == chapter_num)
        children = [s for s in sections_meta if s["chapter"] == chapter_num]
        start_p = ch_ent["pdf_page"]
        end_p = len(pages)
        for e in matched:
            if e["level"] == 1 and int(e["id"]) == chapter_num + 1:
                end_p = e["pdf_page"] - 1
                break
        p_labels = [labels[p] for p in range(start_p, end_p + 1) if labels.get(p)]
        lines = [
            "---",
            f"chapter: {chapter_num}",
            f"title: {ch_ent['title']}",
            f"pdf_pages: {json.dumps([start_p, end_p])}",
            f"pages: {json.dumps([p_labels[0], p_labels[-1]] if p_labels else [], ensure_ascii=False)}",
            f"level2: {sum(1 for e in matched if e['level'] == 2 and e['id'].split('.')[0] == str(chapter_num))}",
            f"level3: {len(children)}",
            "---",
            "",
            f"# 第 {chapter_num} 章 {ch_ent['title']}",
            "",
            f"本章覆盖 PDF 第 {start_p}–{end_p} 页"
            + (f"，印刷页码 {p_labels[0]}–{p_labels[-1]}" if p_labels else "") + "。",
            f"共 {len(children)} 个三级节；四级小节已并入父节文件。",
            "",
            "## 本章小节",
            "",
        ]
        for s in children:
            lines.append(f"- [{s['id']} {s['title']}]({s['path'].split('/')[-1]}) "
                         f"— PDF {s['pdf_pages'][0]}–{s['pdf_pages'][1]}，≈{s['tokens']} tokens")
        lines.append("")
        lines.append("> 本章导读写给检索者：先看小节标题定位，再 `kb show <id>`；不要整章加载。")
        write_text(ch_dir / "_chapter.md", "\n".join(lines))
        chapter_meta.append({
            "chapter": chapter_num, "title": ch_ent["title"],
            "pdf_pages": [start_p, end_p],
            "pages": [p_labels[0], p_labels[-1]] if p_labels else [],
            "level2": sum(1 for e in matched
                          if e["level"] == 2 and e["id"].split(".")[0] == str(chapter_num)),
            "level3": len(children),
            "dir": str(ch_dir.relative_to(KB)),
        })

    # 手册 INDEX
    idx_lines = [
        "# CS6200 操作手册知识库索引",
        "",
        f"- 源文件：`{MANUAL_PDF.name}`（sha256 `{sha256_file(MANUAL_PDF)}`）",
        f"- PDF 页数：{len(pages)}；章节：{len(chapter_meta)}；"
        f"二级节：{sum(c['level2'] for c in chapter_meta)}；"
        f"三级节文件：{len(sections_meta)}",
        "- 构建命令：`tools/kb.py build --manual`；源文件 hash 与生成时间见 `manifest.json`。",
        "",
        "> 检索协议：先看本页 → `kb find` / `kb toc` → `kb show <id>`。"
        "单节约 1–2k tokens，禁止整章读取。",
        "",
        "## 章",
        "",
        "| 章 | 标题 | 三级节 | PDF 页 | 印刷页 | 入口 |",
        "|---|---|---|---|---|---|",
    ]
    for c in chapter_meta:
        idx_lines.append(
            f"| {c['chapter']} | {c['title']} | {c['level3']} | "
            f"{c['pdf_pages'][0]}–{c['pdf_pages'][1]} | "
            f"{'–'.join(c['pages']) if c['pages'] else '—'} | "
            f"[ch{c['chapter']:02d}]({Path(c['dir']).name}/_chapter.md) |"
        )
    idx_lines += [
        "",
        "## 语法速查",
        "",
        "- [all-commands.txt](syntax/all-commands.txt)：全量去重命令索引",
        "- [ch06.txt](syntax/ch06.txt) 等：按章命令索引",
        "",
        "## 说明",
        "",
        "- 页码同时记录印刷页码（如 `6-98`）与 PDF 页序（1..688）；",
        "- `tokens` 为 `ceil(字符数 × 0.7)` 的近似值；",
        "- 正文中的 `<!-- PDF n | x-y -->` 是页边界标记，便于回查 PDF。",
        "",
    ]
    write_text(MANUAL_INDEX, "\n".join(idx_lines))

    # 语法索引
    syntax_stats = build_syntax(pages, matched, labels)

    manifest = load_manifest()
    manifest["schema"] = 1
    manifest["generated_at"] = now_iso()
    manifest.setdefault("sources", {})
    manifest["sources"]["manual"] = {
        "path": str(MANUAL_PDF.relative_to(ROOT)),
        "sha256": sha256_file(MANUAL_PDF),
        "size": MANUAL_PDF.stat().st_size,
        "pages": len(pages),
    }
    manifest["manual"] = {
        "pdf_pages": len(pages),
        "toc_entries": len(toc),
        "chapters": chapter_meta,
        "sections": sections_meta,
        "syntax": syntax_stats,
        "index": str(MANUAL_INDEX.relative_to(KB)),
    }
    write_text(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return manifest


# ---------------------------------------------------------------------------
# 语法索引
# ---------------------------------------------------------------------------

def _known_keywords() -> set[str]:
    kws = set()
    for p in (ROOT / "rules").glob("*.json"):
        try:
            data = read_json(p)
        except Exception:
            continue
        if not isinstance(data, list):
            continue
        for rule in data:
            syn = str(rule.get("syntax", "")).strip()
            if not syn:
                continue
            first = syn.split()[0].strip("[]{}()")
            if re.match(r"^[a-z][a-z0-9-]*$", first):
                kws.add(first)
    kws.update({
        "show", "debug", "clear", "ping", "traceroute", "telnet", "ssh", "copy",
        "write", "reload", "reboot", "enable", "disable", "exit", "quit", "end",
        "interface", "ip", "ipv6", "vlan", "router", "access-list", "class-map",
        "policy-map", "service-policy", "mls", "snmp-server", "ntp", "clock",
        "username", "line", "aaa", "radius-server", "tacacs-server", "dhcp",
        "spanning-tree", "switchport", "channel-group", "port-group", "link-aggregation",
        "monitor", "mirror", "qos", "acl", "firewall", "time-range", "route-map",
        "prefix-list", "bootrom", "boot", "config", "hostname", "description",
        "shutdown", "no", "undo", "set", "match", "policy", "accounting",
    })
    return kws


def _command_candidate(line: str, known: set[str]) -> str | None:
    s = PROMPT_RE.sub("", line).strip()
    if re.match(r"^\[no\]\s+", s, re.I):
        s = re.sub(r"^\[no\]\s+", "", s, flags=re.I)
    if not s or len(s) < 2 or len(s) > 180:
        return None
    if CJK_RE.search(s) or "...." in s or s.startswith("#"):
        return None
    if not re.match(r"^[A-Za-z]", s):
        return None
    if re.match(r"^[A-Za-z]$", s):
        return None
    if s[0] in "<[({|,;":
        return None
    if s.endswith(":") or re.match(r"^(?:Switch|Router|SW|FW|AC|BC)\s+[A-Z0-9_.-]+$", s):
        return None
    for a, b in ("<>", "[]", "{}", "()"):
        if s.count(a) != s.count(b):
            return None
    first = s.split()[0].strip("[]{}()").lower()
    has_param = "<" in s and ">" in s
    if first not in known and not has_param:
        return None
    if s.startswith(("图 ", "表 ", "注：", "注意")):
        return None
    # 过短的纯英文单词/表头不算命令
    if " " not in s and not has_param:
        return None
    return re.sub(r"\s{2,}", " ", s).strip()


def build_syntax(pages: list[str], matched: list[dict], labels: dict[int, str]) -> dict:
    known = _known_keywords()
    # 从带提示符的示例中补充命令首词（如 network / redistribute / set）
    for i, ent in enumerate(matched):
        if ent["level"] != 3:
            continue
        for _, raw in _section_body_lines(matched, pages, i):
            m = PROMPT_RE.match(raw)
            if not m:
                continue
            rest = raw[m.end():].strip()
            if " " not in rest:
                continue
            tok = rest.split()[0].strip("[]{}()").lower()
            if re.match(r"^[a-z][a-z0-9-]*$", tok):
                known.add(tok)
    all_rows: list[tuple[str, str]] = []
    seen: set[str] = set()
    chapter_rows: dict[int, list[tuple[str, str]]] = {}
    # 复用三级节边界，逐节抽取
    for i, ent in enumerate(matched):
        if ent["level"] != 3:
            continue
        items = _section_body_lines(matched, pages, i)
        for _, raw in items:
            cand = _command_candidate(raw, known)
            if not cand:
                continue
            key = re.sub(r"\s+", " ", cand).lower()
            if key in seen:
                continue
            seen.add(key)
            chap = int(ent["id"].split(".")[0])
            all_rows.append((ent["id"], cand))
            chapter_rows.setdefault(chap, []).append((ent["id"], cand))

    def render(rows: list[tuple[str, str]], title: str) -> str:
        out = [f"# {title}", "# 自动抽取，仅供检索；命令与参数以手册原文为准。", ""]
        last = None
        for sid, cmd in rows:
            if sid != last:
                out.append(f"# {sid}")
                last = sid
            out.append(cmd)
        out.append("")
        return "\n".join(out)

    syntax_dir = MANUAL_DIR / "syntax"
    syntax_dir.mkdir(parents=True, exist_ok=True)
    write_text(syntax_dir / "all-commands.txt",
               render(all_rows, f"CS6200 手册命令索引（{len(all_rows)} 条唯一命令行）"))
    for chap, rows in sorted(chapter_rows.items()):
        write_text(syntax_dir / f"ch{chap:02d}.txt",
                   render(rows, f"第 {chap} 章命令索引（{len(rows)} 条）"))
    return {"unique_commands": len(all_rows),
            "chapters": {f"ch{c:02d}": len(r) for c, r in sorted(chapter_rows.items())}}


def build_rules_overview() -> dict:
    """从 rules/*.json 生成命令总览，替代已删除的 docs/all_rules.txt。"""
    files = sorted((ROOT / "rules").glob("*.json"),
                   key=lambda p: (0 if p.name.startswith("core_") else 1, p.name))
    total = 0
    syntaxes: set[str] = set()
    sections = []
    for p in files:
        data = read_json(p)
        if not isinstance(data, list):
            continue
        rows = []
        for i, r in enumerate(data, 1):
            syn = str(r.get("syntax", "")).strip()
            syntaxes.add(syn)
            modes = ", ".join(r.get("mode", [])) if isinstance(r.get("mode"), list) else str(r.get("mode", ""))
            rows.append(f"| {i} | {modes} | `{syn.replace('|', '\\|')}` | "
                        f"{str(r.get('desc', '')).replace('|', '\\|')} | "
                        f"`{r.get('state_key', '')}` | "
                        f"`{str(r.get('no_cmd', '') or '—').replace('|', '\\|')}` |")
        total += len(data)
        sections.append((p.name, rows))
    lines = [
        "# CS6200 规则库命令总览（自动生成）",
        "",
        f"> 来源：`rules/*.json`；{len(files)} 个文件、{total} 条规则、{len(syntaxes)} 条唯一语法。",
        "> 本文件替代已删除的 `docs/all_rules.txt`，由 `tools/kb.py build` 重建；不要手改。",
        "> 规则是模拟器的语法来源，但**不是手册**：回答前仍要 `kb show` 对应手册节。",
        "",
        "## 文件统计",
        "",
        "| 文件 | 规则数 |",
        "|---|---|",
    ]
    for name, rows in sections:
        lines.append(f"| `{name}` | {len(rows)} |")
    for name, rows in sections:
        lines += ["", f"## {name}", "",
                  "| # | mode | syntax | 说明 | state_key | no 形式 |",
                  "|---|---|---|---|---|---|"] + rows
    lines.append("")
    write_text(KB / "rules-overview.md", "\n".join(lines))
    return {"files": len(files), "rules": total, "unique_syntax": len(syntaxes)}


# ---------------------------------------------------------------------------
# 检索命令
# ---------------------------------------------------------------------------

def cmd_stats(_args) -> int:
    m = load_manifest()
    manual = m.get("manual", {})
    secs = manual.get("sections", [])
    rules = sorted((ROOT / "rules").glob("*.json"))
    rule_total = 0
    rule_syntax = set()
    for p in rules:
        try:
            data = read_json(p)
        except Exception:
            continue
        if isinstance(data, list):
            rule_total += len(data)
            rule_syntax.update(str(r.get("syntax", "")) for r in data if r.get("syntax"))
    pats = _pattern_files()
    status_count: dict[str, int] = {}
    for p in pats:
        fm = _pattern_fm(p)
        status_count[fm.get("status", "?")] = status_count.get(fm.get("status", "?"), 0) + 1
    print("CS6200 知识库统计")
    print(f"  生成时间      : {m.get('generated_at', '—')}")
    print(f"  手册 PDF 页   : {manual.get('pdf_pages', 0)}")
    print(f"  章 / 二级 / 三级: {len(manual.get('chapters', []))} / "
          f"{sum(c.get('level2', 0) for c in manual.get('chapters', []))} / {len(secs)}")
    toks = sum(s.get("tokens", 0) for s in secs)
    print(f"  三级节 tokens : ≈{toks}（字符数×0.7）")
    print(f"  语法唯一命令  : {manual.get('syntax', {}).get('unique_commands', 0)}")
    print(f"  规则文件/规则 : {len(rules)} / {rule_total}（唯一语法 {len(rule_syntax)}）")
    exam = m.get("exam", {})
    print(f"  赛题套数      : {len(exam.get('sets', []))}")
    total_tasks = sum(s.get("tasks", 0) for s in exam.get("sets", []))
    print(f"  赛题任务条数  : {total_tasks}")
    print(f"  pattern 数    : {len(pats)} "
          f"({', '.join(f'{k}={v}' for k, v in sorted(status_count.items()))})")
    print(f"  answers       : {len(list((EXAM_DIR / 'answers').glob('*.md'))) if (EXAM_DIR / 'answers').exists() else 0}")
    return 0


def cmd_toc(args) -> int:
    m = load_manifest()
    if args.target == "exam":
        path = EXAM_INDEX
        if path.exists():
            print(path.read_text(encoding="utf-8"))
        else:
            eprint("赛题目录尚未构建，先运行 build --exam")
            return 1
        return 0
    chapters = m.get("manual", {}).get("chapters", [])
    if not chapters:
        eprint("手册尚未构建，先运行 build --manual")
        return 1
    if args.target and args.target.isdigit():
        num = int(args.target)
        ch = next((c for c in chapters if c["chapter"] == num), None)
        if not ch:
            eprint(f"没有第 {num} 章")
            return 1
        secs = [s for s in m["manual"]["sections"] if s["chapter"] == num]
        print(f"第 {num} 章 {ch['title']}（PDF {ch['pdf_pages'][0]}–{ch['pdf_pages'][1]}）")
        for s in secs:
            print(f"  {s['id']:<8} {s['title']}  [PDF {s['pdf_pages'][0]}–{s['pdf_pages'][1]}, ≈{s['tokens']} tok]")
        return 0
    for c in chapters:
        print(f"第 {c['chapter']:>2} 章  {c['title']:<20} 三级节 {c['level3']:>3}  "
              f"PDF {c['pdf_pages'][0]}–{c['pdf_pages'][1]}")
    return 0


def cmd_find(args) -> int:
    q = args.query
    pat = re.compile(re.escape(q), re.I)
    m = load_manifest()
    hits = 0
    seen = set()
    limit = args.limit

    def snippet_of(text: str) -> str:
        for line in text.splitlines():
            s = line.strip()
            if not s or s.startswith(("#", "---", "id:", "title:", "chapter:", "tokens:",
                                      "keywords:", "pages:", "pdf_pages:", "<!--")):
                continue
            if pat.search(s):
                return s[:140]
        return ""

    print("== 手册 ==")
    for s in m.get("manual", {}).get("sections", []):
        path = KB / s["path"]
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if pat.search(s["title"]) or pat.search(text):
            if s["id"] in seen:
                continue
            seen.add(s["id"])
            hits += 1
            if hits > limit:
                continue
            snippet = snippet_of(text)
            print(f"{s['id']:<8} {s['title']}  ({s['path']})")
            if snippet:
                print(f"        … {snippet}")
    if hits > limit:
        print(f"  … 另有 {hits - limit} 个手册节命中（用更精确的关键词）")

    print("\n== 赛题 ==")
    exam_hits = 0
    for s in m.get("exam", {}).get("sets", []):
        d = KB / s["dir"]
        for fname, label in (("tasks.md", "tasks"), ("README.md", "README"), ("vlan-plan.md", "vlan")):
            p = d / fname
            if not p.exists():
                continue
            text = p.read_text(encoding="utf-8")
            if not pat.search(text):
                continue
            exam_hits += 1
            if exam_hits > limit:
                continue
            snip = snippet_of(text)
            print(f"set{s['set']:02d} {label:<6} {snip}")
    if exam_hits > limit:
        print(f"  … 另有 {exam_hits - limit} 处赛题命中")

    print("\n== pattern ==")
    phits = 0
    for p in _pattern_files():
        text = p.read_text(encoding="utf-8")
        if not pat.search(text):
            continue
        phits += 1
        if phits > limit:
            continue
        fm = _pattern_fm(p)
        snip = snippet_of(text)
        print(f"{fm.get('id', p.stem):<26} {fm.get('device', ''):<4} {fm.get('status', ''):<13} {snip}")
    if phits > limit:
        print(f"  … 另有 {phits - limit} 个 pattern 命中")

    total = hits + exam_hits + phits
    print(f"\n命中：手册 {hits} 节，赛题 {exam_hits} 处，pattern {phits} 个。", file=sys.stderr)
    return 0 if total else 2


def cmd_show(args) -> int:
    m = load_manifest()
    sec = next((s for s in m.get("manual", {}).get("sections", [])
                if s["id"] == args.section_id), None)
    if not sec:
        eprint(f"没有手册节 {args.section_id}")
        return 1
    path = KB / sec["path"]
    print(path.read_text(encoding="utf-8"), end="")
    print(f"\n[≈{sec['tokens']} tokens（字符数×0.7 估算）]")
    return 0


def cmd_syntax(args) -> int:
    if args.chapter is None:
        path = MANUAL_DIR / "syntax" / "all-commands.txt"
    else:
        path = MANUAL_DIR / "syntax" / f"ch{int(args.chapter):02d}.txt"
    if not path.exists():
        eprint(f"没有语法索引 {path}")
        return 1
    print(path.read_text(encoding="utf-8"), end="")
    return 0


# ---------------------------------------------------------------------------
# 赛题（P2 实现）
# ---------------------------------------------------------------------------

def _docx_libs():
    try:
        from docx import Document
        from docx.oxml.ns import qn
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError as exc:  # pragma: no cover - build-time only
        raise SystemExit(
            "构建赛题需要 python-docx（仅构建期依赖）：\n"
            "  .venv/bin/python -m pip install python-docx\n"
            f"原始错误：{exc}"
        )
    return Document, qn, Table, Paragraph


def _iter_docx_blocks(doc):
    """按文档顺序产出 (kind, obj, text, style, rIds)。"""
    _, qn, Table, Paragraph = _docx_libs()
    for child in doc.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            par = Paragraph(child, doc)
            text = par.text.replace("\xa0", " ").strip()
            rids = [b.get(qn("r:embed")) for b in child.findall(".//" + qn("a:blip"))]
            yield "p", par, text, (par.style.name if par.style is not None else ""), rids
        elif tag == "tbl":
            yield "tbl", Table(child, doc), "", "", []


def _docx_table_rows(tbl) -> list[list[str]]:
    rows: list[list[str]] = []
    for row in tbl.rows:
        vals = []
        for cell in row.cells:
            vals.append(cell.text.replace("\xa0", " ").replace("\r", "").strip())
        rows.append(vals)
    # 设备名称列向下填充（合并单元格延续）；其余列保持原样，避免把真实空格填错
    for i in range(1, len(rows)):
        if rows[i] and not rows[i][0] and rows[i - 1] and rows[i - 1][0]:
            rows[i][0] = rows[i - 1][0]
    return rows


def _md_cell(value: str) -> str:
    s = value.replace("|", "\\|").strip()
    s = re.sub(r"\s*\n\s*", "<br>", s)
    return s


def _render_table(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    norm = [[_md_cell(c) for c in r] + [""] * (width - len(r)) for r in rows]
    # 整行合并的标题行（模块二/三的表格标题）渲染为粗体行
    if len(norm) > 1 and len(set(norm[0])) == 1 and norm[0][0] and width > 1:
        out = [f"**{norm[0][0]}**", ""]
        body = norm[1:]
    else:
        out = []
        body = norm
    if not body:
        return "\n".join(out)
    out.append("| " + " | ".join(body[0]) + " |")
    out.append("|" + "|".join(["---"] * width) + "|")
    for r in body[1:]:
        out.append("| " + " | ".join(r) + " |")
    return "\n".join(out)


def _classify_table(rows: list[list[str]]) -> str:
    if not rows:
        return "other"
    head = re.sub(r"\s+", "", " ".join(rows[0])).upper()
    if "设备名称" in head and "IP地址" in head:
        return "ip"
    if "业务" in head and "IPV6" in head:
        return "ipv6"
    if "题号" in head and "网络需求" in head:
        return "task_overview"
    if "竞赛阶段" in head:
        return "discard"
    return "other"


def _extract_topology_image(doc, blocks) -> tuple[str, bytes, tuple[int, int], str] | None:
    """找到“网络拓扑图”标题后的第一张图；返回 (rId, blob, (w,h), partname)。"""
    try:
        from PIL import Image
    except ImportError:  # pragma: no cover
        Image = None
    topo_idx = None
    for i, b in enumerate(blocks):
        if b[0] == "p" and ("网络拓扑图" in b[2] or "网络拓扑结构图" in b[2]):
            topo_idx = i
            break
    candidates = []
    for i, b in enumerate(blocks):
        if b[0] != "p" or not b[4]:
            continue
        for rid in b[4]:
            try:
                part = doc.part.related_parts[rid]
            except KeyError:
                continue
            blob = part.blob
            size = (0, 0)
            if Image is not None:
                try:
                    with Image.open(io.BytesIO(blob)) as im:
                        size = im.size
                except Exception:
                    pass
            candidates.append((i, rid, blob, size, str(part.partname)))
    if not candidates:
        return None
    if topo_idx is not None:
        after = [c for c in candidates if c[0] >= topo_idx]
        if after:
            i, rid, blob, size, part = after[0]
            return rid, blob, size, part
    # 回退：面积最大的图片（排除反复使用的封面小图）
    i, rid, blob, size, part = max(candidates, key=lambda c: c[3][0] * c[3][1])
    return rid, blob, size, part


def _company_background(blocks) -> str:
    topo = next((i for i, b in enumerate(blocks)
                 if b[0] == "p" and "网络拓扑图" in b[2]), len(blocks))
    env = next((i for i, b in enumerate(blocks[:topo])
                if b[0] == "p" and b[2].strip() == "赛项环境设置"), 0)
    parts = []
    for b in blocks[env + 1:topo]:
        if b[0] == "p" and len(b[2]) >= 60 and not b[3].startswith("Heading"):
            parts.append(b[2])
    return "\n\n".join(parts)


def _task_region(blocks):
    def find(pat, start=0):
        for i in range(start, len(blocks)):
            if blocks[i][0] == "p" and re.match(pat, blocks[i][2]):
                return i
        return None

    i1 = find(r"^任务\s*1\s*[：:]")
    if i1 is None:
        return None
    i2 = find(r"^任务\s*2\s*[：:]", i1 + 1)
    if i2 is None:
        return None
    end = find(r"^(全国职业院校技能大赛|模块\s*二|模块\s*2)\s*$", i2 + 1)
    if end is None:
        end = len(blocks)
    return i1, i2, end


def _extract_tasks(blocks):
    region = _task_region(blocks)
    if not region:
        return [], []
    i1, i2, end = region
    task1_rows: list[list[str]] = []
    for b in blocks[i1 + 1:i2]:
        if b[0] == "tbl":
            rows = _docx_table_rows(b[1])
            if _classify_table(rows) == "task_overview":
                task1_rows = rows
                break
    tasks = []
    for row in task1_rows[1:]:
        if len(row) < 2 or not row[1].strip():
            continue
        tasks.append({"orig": row[0].strip(), "text": row[1].strip(), "group": "task1"})
    for b in blocks[i2 + 1:end]:
        if b[0] == "p" and b[2] and not b[3].startswith("Heading"):
            tasks.append({"orig": "", "text": b[2], "group": "task2"})
    # 题号 = “任务号-题号”：任务 1 为表格条目 1-x，任务 2 为段落顺序 2-x
    n1 = n2 = 0
    for t in tasks:
        if t["group"] == "task1":
            n1 += 1
            t["id"] = f"1-{n1}"
        else:
            n2 += 1
            t["id"] = f"2-{n2}"
    return tasks, [blocks[i1][2], blocks[i2][2]]


def _extract_vlan(tasks: list[dict]) -> list[dict]:
    by_id: dict[int, dict] = {}
    for t in tasks:
        for m in re.finditer(r"(?:VLAN|Vlan|vlan)\s*([0-9]{1,4}(?:\s*[,，、]\s*[0-9]{1,4})*)", t["text"]):
            for raw_vid in re.split(r"[,，、]", m.group(1)):
                vid = int(raw_vid.strip())
                if vid < 1 or vid > 4094:
                    continue
                rec = by_id.setdefault(vid, {"id": vid, "count": 0, "tasks": [], "sentences": []})
                rec["count"] += 1
                if t["id"] not in rec["tasks"]:
                    rec["tasks"].append(t["id"])
                if len(rec["sentences"]) < 3:
                    sent = re.split(r"(?<=[。；;])", t["text"])
                    for s in sent:
                        if re.search(rf"(?:VLAN|Vlan|vlan)\s*{vid}(?!\d)", s):
                            rec["sentences"].append(s.strip())
                            break
    return [by_id[k] for k in sorted(by_id)]


def _extract_ipv6(text: str) -> list[str]:
    normalized = text.replace("：", ":")
    pat = re.compile(r"(?<![0-9A-Za-z:])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}(?:/\d{1,3})?(?![0-9A-Fa-f:])")
    out = []
    for m in pat.finditer(normalized):
        s = m.group(0).strip(":")
        if s.count(":") >= 2 and len(s) >= 5 and s not in out:
            out.append(s)
    return out


def _preserved_block(readme_text: str, name: str, default: str) -> str:
    m = re.search(rf"<!-- {name}_START -->(.*?)<!-- {name}_END -->", readme_text, re.S)
    if m:
        return m.group(1).strip()
    return default


def _clean_iface(value: str) -> str:
    s = value.replace("\n", "/").replace("<br>", "/").strip()
    s = re.sub(r"/{2,}", "/", s)
    if not s or "Vlan name" in s or "需设定" in s:
        return "?"
    return s


def _normalize_peer(value: str, devices: list[str]) -> str:
    s = re.sub(r"\s+", " ", value.replace("<br>", " ")).strip()
    if not s:
        return ""
    # “AC<br>1/0/4” 这类把接口写进对端设备格的情况，取第一段
    first = re.split(r"\s+", s)[0]
    if first in devices:
        return first
    token = re.match(r"^([A-Za-z]+)", first)
    if token:
        t = token.group(1)
        for d in devices:
            if t == d or t in d:
                return d
    for d in devices:
        if first in d:
            return d
    return first


def _adjacency_markdown(ip_rows: list[list[str]]) -> str:
    if len(ip_rows) < 2:
        return "> IP 规划表为空，无法反推邻接关系。"
    devices: list[str] = []
    for row in ip_rows[1:]:
        name = re.sub(r"\s+", " ", row[0].replace("<br>", " ")).strip() if row and row[0] else ""
        if name and name not in devices:
            devices.append(name)
    edges: dict[tuple, dict] = {}
    endpoint_addr: dict[tuple[str, str], list[str]] = {}
    for row in ip_rows[1:]:
        if len(row) < 5:
            continue
        dev_a = re.sub(r"\s+", " ", row[0].replace("<br>", " ")).strip()
        if_a, addr_a = _clean_iface(row[1]), row[2].strip()
        peer_raw = row[3].strip()
        dev_b = _normalize_peer(peer_raw, devices)
        if not dev_a or not dev_b or dev_b in ("L2tp", "VPN地址池", "需设定", "SSL"):
            continue
        if_a = if_a.replace("/", "/")
        if_b = _clean_iface(row[4])
        if addr_a:
            endpoint_addr.setdefault((dev_a, if_a), []).append(addr_a.replace("\n", " / "))
        key = tuple(sorted([(dev_a, if_a), (dev_b, if_b)]))
        rec = edges.setdefault(key, {"a": (dev_a, if_a), "b": (dev_b, if_b), "addrs": []})
        if addr_a:
            rec["addrs"].append(addr_a.replace("\n", " / "))
    lines = [
        "> 由 `ip-plan.md` 的“设备名称 / 接口 / IP地址 / 对端设备 / 接口”反推；",
        "> 同一对端点的多行地址已合并；接口 `?` 表示原表为空或原格写的是 VLAN 名称。**待与拓扑图核对**。",
        "> 注意：图上的平行线数量通常少于表中的逻辑链路数（表按 VLAN/子接口逐条列），"
        "不要把每一行都当成一条独立物理线；两者冲突时以拓扑图为准。",
        "",
        "| 设备 A | 接口 A | 设备 B | 接口 B | A 侧地址 | B 侧地址 |",
        "|---|---|---|---|---|---|",
    ]
    device_edges = set()
    for rec in edges.values():
        (da, ia), (db, ib) = rec["a"], rec["b"]
        addrs = list(dict.fromkeys(rec["addrs"]))
        addr_b = endpoint_addr.get((db, ib), [])
        shown_b = addrs[0] if len(addrs) == 1 else ("<br>".join(addrs) if addrs else "")
        lines.append(f"| {da} | {ia} | {db} | {ib} | {shown_b} | {addr_b[0] if addr_b else ''} |")
        device_edges.add(tuple(sorted((da, db))))
    lines += ["", "```mermaid", "graph LR"]
    node_ids = {}
    for i, d in enumerate(devices):
        node_ids[d] = f"n{i}"
        lines.append(f'  n{i}["{d}"]')
    for a, b in sorted(device_edges):
        if a == b:
            continue
        if a not in node_ids:
            node_ids[a] = f"x{len(node_ids)}"
            lines.append(f'  {node_ids[a]}["{a}"]')
        if b not in node_ids:
            node_ids[b] = f"x{len(node_ids)}"
            lines.append(f'  {node_ids[b]}["{b}"]')
        lines.append(f"  {node_ids[a]} --- {node_ids[b]}")
    lines += ["```", ""]
    return "\n".join(lines)


def build_exam() -> dict:
    Document, qn, Table, Paragraph = _docx_libs()
    if not EXAM_SRC.exists():
        raise SystemExit(f"缺少赛题目录: {EXAM_SRC}")
    SETS_DIR.mkdir(parents=True, exist_ok=True)
    PATTERNS_DIR.mkdir(parents=True, exist_ok=True)
    sets_meta: list[dict] = []
    docx_files = sorted(EXAM_SRC.glob("GZ032 信息安全管理与评估赛题第*套.docx"),
                        key=lambda p: int(re.search(r"第(\d+)套", p.name).group(1)))
    for src in docx_files:
        num = int(re.search(r"第(\d+)套", src.name).group(1))
        set_name = f"set{num:02d}"
        set_dir = SETS_DIR / set_name
        assets = set_dir / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        doc = Document(str(src))
        blocks = list(_iter_docx_blocks(doc))
        tables = []
        for b in blocks:
            if b[0] == "tbl":
                rows = _docx_table_rows(b[1])
                tables.append({"rows": rows, "kind": _classify_table(rows)})
        ip_rows = next((t["rows"] for t in tables if t["kind"] == "ip"), [])
        ipv6_rows = next((t["rows"] for t in tables if t["kind"] == "ipv6"), [])
        tasks, task_headings = _extract_tasks(blocks)
        background = _company_background(blocks)

        # 导出拓扑图（按“网络拓扑图”标题邻近关系，不按文件名硬编码）
        topo = _extract_topology_image(doc, blocks)
        topo_meta = {}
        if topo:
            rid, blob, size, part = topo
            (assets / "topology.png").write_bytes(blob)
            topo_meta = {"part": part, "width": size[0], "height": size[1],
                         "sha256": hashlib.sha256(blob).hexdigest()}
        else:
            eprint(f"  [警告] {set_name} 未找到拓扑图")

        # tasks.md
        task_lines = [
            "---",
            f"set: {num}",
            f"source: {src.name}",
            f"tasks: {len(tasks)}",
            f"task1: {sum(1 for t in tasks if t['group'] == 'task1')}",
            f"task2: {sum(1 for t in tasks if t['group'] == 'task2')}",
            "---",
            "",
            f"# {set_name} 任务清单（模块一）",
            "",
            f"> 原文范围：`{task_headings[0]}` 至模块二封面之前；模块二/三原文见 `raw.md`。",
            "> 编号规则：`1-x` 为任务 1 表格第 x 条（原文即题号 x，对应 `1-1`…`1-5`）；"
            "`2-x` 为任务 2 的第 x 条需求（原文未给题号，按出现顺序编号）。",
            "> 所有条目均为原文转录，未改写、未合并、未删减。",
            "",
            f"## {task_headings[0]}",
            "",
        ]
        task2_header_done = False
        for t in tasks:
            if t["group"] == "task2" and not task2_header_done:
                task_lines += [f"## {task_headings[1]}", ""]
                task2_header_done = True
            orig = f"原题号 {t['orig']}" if t["orig"] else "原文无题号"
            task_lines += [f"### {t['id']} ｜ {orig}", "", t["text"], ""]
        write_text(set_dir / "tasks.md", "\n".join(task_lines))

        # ip-plan.md
        ip_md = _render_table(ip_rows)
        write_text(set_dir / "ip-plan.md", "\n".join([
            "---",
            f"set: {num}",
            f"rows: {max(0, len(ip_rows) - 1)}",
            "---",
            "",
            f"# {set_name} IP 地址规划表",
            "",
            "> 原表转录；设备名称列的空单元格已按上一行向下填充。"
            "`<br>` 表示原单元格内换行。",
            "",
            ip_md,
            "",
        ]))

        # ipv6-plan.md
        if ipv6_rows:
            ipv6_md = _render_table(ipv6_rows)
            ipv6_body = [
                "> 原表转录；单元格内换行以 `<br>` 表示。",
                "",
                ipv6_md,
            ]
            if any("：" in cell for row in ipv6_rows for cell in row):
                ipv6_body += ["", "> 注：原表 IPv6 地址中出现全角冒号（`：`），已原样保留，"
                                  "配置前请人工核对是否为 `:`。"]
            ipv6_count = max(0, len(ipv6_rows) - 1)
        else:
            found: list[tuple[str, str]] = []
            for row in ip_rows:
                for cell in row:
                    for addr in _extract_ipv6(cell):
                        found.append(("IP 规划表", addr))
            for t in tasks:
                for addr in _extract_ipv6(t["text"]):
                    found.append((t["id"], addr))
            uniq = []
            seen = set()
            for srcname, addr in found:
                if addr in seen:
                    continue
                seen.add(addr)
                uniq.append((srcname, addr))
            ipv6_body = [
                "> 本套 docx **没有独立的“业务 / IPV6地址”表**。以下 IPv6 地址由 IP 规划表与任务原文自动抽取，"
                "仅作索引，未推断归属，使用前请核对。",
                "",
                "| 来源 | IPv6 地址/前缀 |",
                "|---|---|",
            ]
            ipv6_body += [f"| {s} | `{a}` |" for s, a in uniq]
            ipv6_count = len(uniq)
        write_text(set_dir / "ipv6-plan.md", "\n".join([
            "---",
            f"set: {num}",
            f"rows: {ipv6_count}",
            "---",
            "",
            f"# {set_name} IPv6 规划",
            "",
        ] + ipv6_body + [""]))

        # vlan-plan.md
        vlans = _extract_vlan(tasks)
        vlan_lines = [
            "---",
            f"set: {num}",
            f"vlans: {len(vlans)}",
            "---",
            "",
            f"# {set_name} VLAN 归属（自动抽取，未推断）",
            "",
            "> 仅从任务原文抽取 VLAN 号与包含该号的句子；名称/端口归属若原文未明说，不在这里猜测。"
            "需要精确归属时回查 `tasks.md` 对应 T 编号。",
            "",
            "| VLAN | 原文提及次数 | 涉及任务 | 原文摘录 |",
            "|---|---|---|---|",
        ]
        for v in vlans:
            excerpt = " / ".join(v["sentences"]).replace("|", "\\|")
            vlan_lines.append(f"| {v['id']} | {v['count']} | {', '.join(v['tasks'])} | {excerpt} |")
        vlan_lines += ["", "## 名称/端口相关原句（未抽取值）", ""]
        name_sents = []
        port_sents = []
        for t in tasks:
            for s in re.split(r"(?<=[。；;])", t["text"]):
                if re.search(r"(?:VLAN|Vlan|vlan)\s*\d+[^。；]{0,30}(?:名称|命名)", s):
                    name_sents.append(f"- {t['id']}：{s.strip()}")
                if re.search(r"(?:VLAN|Vlan|vlan)\s*\d+[^。；]{0,30}端口|端口[^。；]{0,30}(?:VLAN|vlan)\s*\d+", s):
                    port_sents.append(f"- {t['id']}：{s.strip()}")
        vlan_lines += (name_sents or ["- （原文未出现 VLAN 名称语句）"]) + [""]
        vlan_lines += ["### 端口归属相关原句", ""] + (port_sents or ["- （原文未出现 VLAN 端口归属语句）"]) + [""]
        write_text(set_dir / "vlan-plan.md", "\n".join(vlan_lines))

        # raw.md：全文，含模块二/三
        raw_parts = [
            "---",
            f"set: {num}",
            f"source: {src.name}",
            f"sha256: {sha256_file(src)}",
            "---",
            "",
            f"# {set_name} 赛题原文（全文）",
            "",
            "> 按 docx 文档顺序转录，包含模块二/模块三；表格以 Markdown 还原，"
            "合并标题行以粗体行表示。原文中的图片以注释占位（拓扑图见 `assets/topology.png`）。",
            "",
        ]
        topo_part = topo_meta.get("part") if topo_meta else None
        for b in blocks:
            if b[0] == "tbl":
                rows = _docx_table_rows(b[1])
                raw_parts += [_render_table(rows), ""]
            else:
                text, style, rids = b[2], b[3], b[4]
                if text:
                    if style in ("Title", "Heading 1"):
                        raw_parts += [f"# {text}", ""]
                    elif style == "Heading 2":
                        raw_parts += [f"## {text}", ""]
                    elif style == "Heading 3":
                        raw_parts += [f"### {text}", ""]
                    else:
                        raw_parts += [text, ""]
                for rid in rids:
                    if topo_part and doc.part.related_parts[rid].partname == topo_part:
                        raw_parts += ["![网络拓扑图](assets/topology.png)", ""]
                    else:
                        raw_parts += [f"<!-- 图片：{doc.part.related_parts[rid].partname} -->", ""]
        write_text(set_dir / "raw.md", "\n".join(raw_parts))

        # README.md（保留 P3 写入的拓扑摘要/邻接块）
        old_readme = (set_dir / "README.md").read_text(encoding="utf-8") \
            if (set_dir / "README.md").exists() else ""
        summary_default = (
            "> 待 P3 用视觉模型按 `docs/kb-spec/TOPOLOGY_VISION_PROMPT.md` 生成；"
            "图片为权威来源。"
        )
        adjacency_default = _adjacency_markdown(ip_rows)
        summary = _preserved_block(old_readme, "TOPOLOGY_SUMMARY", summary_default)
        # 邻接表是 IP 规划表的确定性派生，每次重建都覆盖；视觉摘要则保留人工写入内容
        adjacency = adjacency_default

        devices: list[tuple[str, str, str]] = []
        seen_dev = set()
        for row in ip_rows[1:]:
            if not row or not row[0] or row[0] in seen_dev:
                continue
            seen_dev.add(row[0])
            iface = row[1] if len(row) > 1 else ""
            addr = row[2] if len(row) > 2 else ""
            devices.append((row[0], iface, addr))
        role_map = [
            (r"WAF", "WEB 应用防火墙"),
            (r"FW|防火墙", "防火墙"),
            (r"WAF|WEB", "WEB 服务器"),
            (r"AC", "无线控制器"),
            (r"BC", "出口设备（按命名推断，待核对）"),
            (r"SW", "交换机"),
            (r"AP", "无线 AP"),
        ]

        def role_of(name: str) -> str:
            for pat, role in role_map:
                if re.search(pat, name):
                    return role
            return "待核对"

        readme = [
            "---",
            f"set: {num}",
            f"source: {src.name}",
            f"sha256: {sha256_file(src)}",
            f"tasks: {len(tasks)}",
            f"ip_rows: {max(0, len(ip_rows) - 1)}",
            f"tables: {len(tables)}",
            f"images: {sum(1 for b in blocks if b[0] == 'p' and b[4])}",
            "---",
            "",
            f"# {set_name} 赛题知识库",
            "",
            f"本套为“{src.stem}”，模块一网络平台搭建与设备安全防护。"
            "回答本套问题前先读本文件与 `ip-plan.md`，不要套用其他套的地址。",
            "",
            "## 公司背景（原文）",
            "",
            background if background else
            "> 原文未提供公司背景段落：本套在“赛项环境设置”之后直接进入“网络拓扑图”。",
            "",
            "## 设备与角色（来自 IP 规划表）",
            "",
            "| 设备 | 首条接口 | 首条 IP/网段 | 角色（按命名推断，待核对） |",
            "|---|---|---|---|",
        ]
        for name, iface, addr in devices:
            readme.append(f"| {_md_cell(name)} | {_md_cell(iface)} | {_md_cell(addr)} | {role_of(name)} |")
        readme += [
            "",
            "## 拓扑",
            "",
            "![拓扑](assets/topology.png)",
            "",
            "<!-- TOPOLOGY_SUMMARY_START -->",
            summary,
            "<!-- TOPOLOGY_SUMMARY_END -->",
            "",
            "## 邻接关系（表格反推，待与拓扑图核对）",
            "",
            "<!-- ADJACENCY_START -->",
            adjacency,
            "<!-- ADJACENCY_END -->",
            "",
            "## 任务概览",
            "",
            f"- 模块一任务条数：{len(tasks)}（任务 1：{sum(1 for t in tasks if t['group'] == 'task1')} 条；"
            f"任务 2：{sum(1 for t in tasks if t['group'] == 'task2')} 条）",
            f"- IP 规划表：{max(0, len(ip_rows) - 1)} 行；表 {len(tables)} 张；图片引用 "
            f"{sum(1 for b in blocks if b[0] == 'p' and b[4])} 处",
            f"- VLAN 自动抽取：{len(vlans)} 个号（详见 `vlan-plan.md`）",
            f"- IPv6：{'独立表 ' + str(max(0, len(ipv6_rows) - 1)) + ' 行' if ipv6_rows else '无独立表，自动抽取 ' + str(ipv6_count) + ' 条'}",
            "",
            "## 阅读顺序",
            "",
            "1. 本文件：公司背景、设备、拓扑摘要；",
            "2. `tasks.md`：模块一任务原文（题号 `1-1`…，即“任务号-题号”）；",
            "3. `ip-plan.md` / `ipv6-plan.md` / `vlan-plan.md`：地址与 VLAN；",
            "4. `raw.md`：需要查模块二/三或原文上下文时再读。",
            "",
            f"> 溯源标识示例：`{set_name}#2-1`、`manual 6.13.2`。",
            "",
        ]
        write_text(set_dir / "README.md", "\n".join(readme))

        file_hashes = {}
        for name in ("README.md", "ip-plan.md", "ipv6-plan.md", "vlan-plan.md",
                     "tasks.md", "raw.md", "assets/topology.png"):
            p = set_dir / name
            if p.exists():
                file_hashes[name] = sha256_file(p)
        sets_meta.append({
            "set": num, "dir": str(set_dir.relative_to(KB)),
            "source": str(src.relative_to(ROOT)), "sha256": sha256_file(src),
            "tables": len(tables), "discarded_tables": sum(1 for t in tables if t["kind"] == "discard"),
            "ip_tables": sum(1 for t in tables if t["kind"] == "ip"),
            "ip_rows": max(0, len(ip_rows) - 1),
            "ipv6_rows": max(0, len(ipv6_rows) - 1),
            "images": sum(1 for b in blocks if b[0] == "p" and b[4]),
            "tasks": len(tasks),
            "task1": sum(1 for t in tasks if t["group"] == "task1"),
            "task2": sum(1 for t in tasks if t["group"] == "task2"),
            "vlan_ids": [v["id"] for v in vlans],
            "topology": topo_meta,
            "files": file_hashes,
        })
        print(f"  {set_name}: 表 {len(tables)} / 图 {sum(1 for b in blocks if b[0] == 'p' and b[4])} / "
              f"任务 {len(tasks)} / IP {max(0, len(ip_rows) - 1)} 行", file=sys.stderr)

    # exam/INDEX.md
    idx = [
        "# 赛题知识库索引（10 套）",
        "",
        "> 每套自包含；回答某套问题时默认整包加载。先读 `setNN/README.md`，"
        "再按需读 `tasks.md` / `ip-plan.md`。",
        "",
        "| 套 | 任务 | 任务1 | 任务2 | IP 行 | 表 | 图 | 拓扑图 | 入口 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in sets_meta:
        idx.append(
            f"| {s['set']:02d} | {s['tasks']} | {s['task1']} | {s['task2']} | {s['ip_rows']} | "
            f"{s['tables']} | {s['images']} | {s['topology'].get('width', '?')}×"
            f"{s['topology'].get('height', '?')} | [set{s['set']:02d}](sets/set{s['set']:02d}/README.md) |"
        )
    idx += [
        "",
        "## 说明",
        "",
        "- 每套 6 个文本文件 + `assets/topology.png`；",
        "- 任务条数为 docx 原文逐段计数：任务 1 表格 5 条 + 任务 2 段落 50–52 条；",
        "- 拓扑摘要由视觉模型生成（已人工核对），邻接表由 IP 规划表反推并标注待核对；",
        "- pattern 与覆盖矩阵见 `patterns/` 与 `coverage.md`；",
        "- 赛项规程摘要见 `rules-2026.md`；答案脚本见 `answers/`。",
        "",
    ]
    write_text(EXAM_INDEX, "\n".join(idx))

    manifest = load_manifest()
    manifest["schema"] = 1
    manifest["generated_at"] = now_iso()
    manifest.setdefault("sources", {})
    manifest["sources"]["exam"] = {
        "dir": str(EXAM_SRC.relative_to(ROOT)),
        "docx": [{"name": p.name, "sha256": sha256_file(p)} for p in docx_files],
    }
    pattern_meta = []
    for p in _pattern_files():
        fm = _pattern_fm(p)
        pattern_meta.append({
            "id": fm.get("id", p.stem),
            "device": fm.get("device", ""),
            "status": fm.get("status", ""),
            "manual": fm.get("manual", ""),
            "path": str(p.relative_to(KB)),
            "sets": fm.get("sets", []),
        })
    manifest["exam"] = {
        "sets": sets_meta,
        "patterns": pattern_meta,
        "coverage": str((EXAM_DIR / "coverage.md").relative_to(KB)),
        "mapping": str((EXAM_DIR / "mapping.md").relative_to(KB)),
        "index": str(EXAM_INDEX.relative_to(KB)),
    }
    write_text(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    return manifest


def _load_set(number: int) -> dict | None:
    m = load_manifest()
    return next((s for s in m.get("exam", {}).get("sets", []) if s["set"] == number), None)


def cmd_set(args) -> int:
    s = _load_set(args.number)
    if not s:
        eprint(f"没有第 {args.number} 套（构建后才有）")
        return 1
    d = KB / s["dir"]
    for name in ("README.md", "ip-plan.md", "ipv6-plan.md", "vlan-plan.md", "tasks.md"):
        p = d / name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        if name == "tasks.md":
            # set 视图只列任务编号与首行，避免整包过大
            text = "\n".join(line for line in text.splitlines()
                             if line.startswith(("#", "### ", ">", "---", "set:", "tasks:", "task1:", "task2:")))
        print(f"\n===== {name} =====\n")
        print(text.strip())
    return 0


def _resolve_task_id(text: str, raw: str) -> str | None:
    """把用户输入解析成 tasks.md 的题号：`2-25` 为“任务2第25题”，`T30`/`30` 为旧顺序号。"""
    raw = raw.strip()
    m = re.fullmatch(r"[Tt]?(\d+)-(\d+)", raw)
    if m:
        return f"{int(m.group(1))}-{int(m.group(2))}"
    m = re.fullmatch(r"[Tt]?0*(\d+)", raw)
    if m:
        ids = re.findall(r"^### (\d+-\d+) ", text, re.M)
        n = int(m.group(1))
        if 1 <= n <= len(ids):
            return ids[n - 1]
    return None


def cmd_task(args) -> int:
    s = _load_set(args.set_number)
    if not s:
        eprint(f"没有第 {args.set_number} 套")
        return 1
    d = KB / s["dir"]
    text = (d / "tasks.md").read_text(encoding="utf-8")
    tid = _resolve_task_id(text, str(args.task_number))
    if not tid:
        eprint(f"无效题号：{args.task_number}；用法 `task <套号> <任务号-题号>`，如 `task 3 2-1`")
        return 1
    m = re.search(rf"^### {tid} ｜ .*?\n\n(.*?)(?=\n#{{2,3}} |\Z)", text, re.S | re.M)
    if not m:
        eprint(f"{s['dir']} 中没有 {tid}")
        return 1
    if not args.no_context:
        print(f"===== set{args.set_number:02d} 上下文 =====")
        readme = (d / "README.md").read_text(encoding="utf-8")
        print("\n## 公司背景")
        bg = re.search(r"## 公司背景（原文）\n\n(.*?)\n\n## ", readme, re.S)
        if bg:
            print(bg.group(1).strip()[:2500])
        sm = re.search(r"<!-- TOPOLOGY_SUMMARY_START -->(.*?)<!-- TOPOLOGY_SUMMARY_END -->",
                       readme, re.S)
        if sm:
            print("\n## 拓扑摘要（视觉模型生成，待核对；接口以 ip-plan 为准）")
            summary_text = sm.group(1).strip()
            summary_text = re.sub(r"^###? 拓扑摘要（视觉模型生成，待人工核对）\n+", "", summary_text)
            print(summary_text[:2200])
        ip = (d / "ip-plan.md")
        if ip.exists():
            rows = [ln for ln in ip.read_text(encoding="utf-8").splitlines()
                    if ln.startswith("|") and not re.match(r"^\|[-|]+\|$", ln)]
            print("\n## IP 规划（前 26 行；完整表见 ip-plan.md）")
            print("\n".join(rows[:26]))
        print(f"\n===== {tid} 原文 =====")
    print(m.group(1).strip())
    print(f"\n[来源：{s['dir']}/tasks.md#{tid}]")
    return 0


# ---------------------------------------------------------------------------
# 校验
# ---------------------------------------------------------------------------

def cmd_check(_args) -> int:
    failures: list[str] = []
    notes: list[str] = []
    m = load_manifest()
    if not m:
        failures.append("manifest.json 不存在或为空")
    manual = m.get("manual", {})
    if manual:
        src = m.get("sources", {}).get("manual", {})
        if not MANUAL_PDF.exists():
            failures.append("手册源文件不存在")
        elif src.get("sha256") and sha256_file(MANUAL_PDF) != src["sha256"]:
            failures.append("手册源文件 sha256 与 manifest 不一致")
        ids = [s["id"] for s in manual.get("sections", [])]
        if len(ids) != len(set(ids)):
            failures.append("手册节 id 重复")
        for s in manual.get("sections", []):
            p = KB / s["path"]
            if not p.exists():
                failures.append(f"缺少节文件 {s['path']}")
                continue
            text = p.read_text(encoding="utf-8")
            if not text.strip():
                failures.append(f"空节 {s['id']}")
            if f"id: {s['id']}" not in text:
                failures.append(f"front matter id 不匹配 {s['id']}")
            if not s.get("pdf_pages"):
                failures.append(f"{s['id']} 缺 pdf_pages")
        for c in manual.get("chapters", []):
            if not (KB / c["dir"] / "_chapter.md").exists():
                failures.append(f"缺少章导读 {c['dir']}")
        if not MANUAL_INDEX.exists():
            failures.append("缺少 manual/INDEX.md")
    exam = m.get("exam", {})
    exam_src = m.get("sources", {}).get("exam", {})
    for item in exam_src.get("docx", []):
        p = EXAM_SRC / item["name"]
        if not p.exists():
            failures.append(f"缺少赛题源文件 {item['name']}")
        elif item.get("sha256") and sha256_file(p) != item["sha256"]:
            failures.append(f"赛题源文件 hash 不一致 {item['name']}")
    for s in exam.get("sets", []):
        for name in ("README.md", "ip-plan.md", "ipv6-plan.md", "vlan-plan.md",
                     "tasks.md", "raw.md"):
            p = KB / s["dir"] / name
            if not p.exists():
                failures.append(f"{s['dir']} 缺 {name}")
        topo = KB / s["dir"] / "assets" / "topology.png"
        if not topo.exists():
            failures.append(f"{s['dir']} 缺 assets/topology.png")
        elif s.get("topology", {}).get("sha256") and \
                sha256_file(topo) != s["topology"]["sha256"]:
            failures.append(f"{s['dir']} topology.png hash 不一致")
        tasks_md = KB / s["dir"] / "tasks.md"
        if tasks_md.exists():
            got = len(re.findall(r"^### \d+-\d+ ", tasks_md.read_text(encoding="utf-8"), re.M))
            if got != s.get("tasks"):
                failures.append(f"{s['dir']} tasks.md 条数 {got} != manifest {s.get('tasks')}")
        readme = KB / s["dir"] / "README.md"
        if readme.exists():
            rt = readme.read_text(encoding="utf-8")
            for needle in ("![拓扑](assets/topology.png)",
                           "<!-- TOPOLOGY_SUMMARY_START -->",
                           "拓扑摘要（视觉模型生成",
                           "<!-- ADJACENCY_START -->", "graph LR"):
                if needle not in rt:
                    failures.append(f"{s['dir']}/README.md 缺 {needle}")

    # pattern 校验
    pats = _pattern_files()
    if len(pats) < 10:
        failures.append(f"pattern 文件过少：{len(pats)}")
    rule_names = {p.name for p in (ROOT / "rules").glob("*.json")}
    test_names = {p.name for p in (ROOT / "tests").glob("test_*.py")}
    handler_src = (ROOT / "cs6200" / "handlers.py").read_text(encoding="utf-8") \
        if (ROOT / "cs6200" / "handlers.py").exists() else ""
    manual_ids = {s["id"] for s in manual.get("sections", [])}
    for p in pats:
        fm = _pattern_fm(p)
        if fm.get("id") != p.stem:
            failures.append(f"{p.name}: front matter id 不匹配")
        if fm.get("status") not in ("implemented", "partial", "missing", "out-of-scope"):
            failures.append(f"{p.name}: 非法 status {fm.get('status')}")
        mid = fm.get("manual")
        if mid not in ("—", "", None) and mid not in manual_ids:
            failures.append(f"{p.name}: manual {mid} 不存在")
        for r in fm.get("rules", []):
            if r not in rule_names:
                failures.append(f"{p.name}: 规则文件 {r} 不存在")
        for h in fm.get("handlers", []):
            fn = h.split(":", 1)[-1]
            if f"def {fn}(" not in handler_src:
                failures.append(f"{p.name}: handler {fn} 不存在")
        for t in fm.get("tests", []):
            if t not in test_names:
                failures.append(f"{p.name}: 测试 {t} 不存在")
        for ref in fm.get("sets", []):
            mm = re.match(r"set(\d+)#(\d+-\d+)$", ref)
            if not mm:
                failures.append(f"{p.name}: 非法 set 引用 {ref}")
                continue
            n, tid = int(mm.group(1)), mm.group(2)
            tf = KB / "exam" / "sets" / f"set{n:02d}" / "tasks.md"
            if not tf.exists() or f"### {tid} " not in tf.read_text(encoding="utf-8"):
                failures.append(f"{p.name}: {ref} 在 tasks.md 中不存在")
    coverage = EXAM_DIR / "coverage.md"
    if not coverage.exists():
        failures.append("缺 exam/coverage.md")
    else:
        rows = len(re.findall(r"^\| \[`", coverage.read_text(encoding="utf-8"), re.M))
        if rows != len(pats):
            failures.append(f"coverage.md 行数 {rows} != pattern 数 {len(pats)}")
    for f in (EXAM_DIR / "mapping.md", EXAM_DIR / "rules-2026.md",
              EXAM_INDEX, KB / "INDEX.md", KB / "README.md", KB / "rules-overview.md",
              KB / "BUILD_REPORT.md",
              ROOT / "AGENTS.md"):
        if not f.exists():
            failures.append(f"缺 {f.relative_to(ROOT)}")
    answer_dir = EXAM_DIR / "answers"
    for name in ("qos-task6.md", "redirect-task7.md"):
        a = answer_dir / name
        if not a.exists():
            failures.append(f"缺 exam/answers/{name}")
        elif "模拟器不识别" not in a.read_text(encoding="utf-8"):
            failures.append(f"exam/answers/{name} 缺“模拟器不识别 !”说明")
    rules_over = KB / "rules-overview.md"
    expected_rule_total = (load_manifest().get("rules") or {}).get("rules")
    if rules_over.exists() and expected_rule_total:
        if str(expected_rule_total) not in rules_over.read_text(encoding="utf-8"):
            notes.append(
                f"rules-overview.md 未出现 {expected_rule_total} 条统计（可能规则已变更，请重新 build）"
            )

    # 链接检查（只查导航/pattern/answer，避免遍历 600+ 文章）
    link_files = [KB / "INDEX.md", MANUAL_INDEX, EXAM_INDEX, coverage,
                  EXAM_DIR / "mapping.md", EXAM_DIR / "rules-2026.md",
                  KB / "README.md", ROOT / "AGENTS.md"]
    link_files += pats
    link_files += sorted(answer_dir.glob("*.md")) if answer_dir.exists() else []
    link_re = re.compile(r"\]\(([^)\s]+)\)")
    checked = 0
    for f in link_files:
        if not f.exists():
            continue
        text = f.read_text(encoding="utf-8")
        for target in link_re.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            resolved = (f.parent / target).resolve()
            checked += 1
            if not resolved.exists():
                failures.append(f"{f.relative_to(ROOT)} 链接不可达：{target}")

    if failures:
        print(f"CHECK FAILED（{len(failures)} 项）")
        for f in failures[:50]:
            print("  ✗", f)
        if len(failures) > 50:
            print(f"  … 另有 {len(failures) - 50} 项")
        return 1
    print("CHECK PASSED")
    print(f"  手册：{len(manual.get('chapters', []))} 章 / "
          f"{len(manual.get('sections', []))} 个三级节；源 hash 一致")
    print(f"  赛题：{len(exam.get('sets', []))} 套；"
          f"pattern {len(pats)} 个；链接检查 {checked} 条")
    for n in notes:
        print(f"  ! {n}")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CS6200 知识库构建与检索工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_build = sub.add_parser("build", help="构建知识库")
    p_build.add_argument("--manual", action="store_true")
    p_build.add_argument("--exam", action="store_true")
    p_build.add_argument("--all", action="store_true")
    p_build.set_defaults(func=cmd_build)

    sub.add_parser("stats", help="统计").set_defaults(func=cmd_stats)

    p_toc = sub.add_parser("toc", help="目录")
    p_toc.add_argument("target", nargs="?", default=None)
    p_toc.set_defaults(func=cmd_toc)

    p_find = sub.add_parser("find", help="全文检索")
    p_find.add_argument("query")
    p_find.add_argument("--limit", type=int, default=15)
    p_find.set_defaults(func=cmd_find)

    p_show = sub.add_parser("show", help="显示单个手册节")
    p_show.add_argument("section_id")
    p_show.set_defaults(func=cmd_show)

    p_set = sub.add_parser("set", help="显示某套赛题上下文")
    p_set.add_argument("number", type=int)
    p_set.set_defaults(func=cmd_set)

    p_task = sub.add_parser("task", help="显示某套某题")
    p_task.add_argument("set_number", type=int)
    p_task.add_argument("task_number", help="任务号-题号，如 2-25")
    p_task.add_argument("--no-context", action="store_true")
    p_task.set_defaults(func=cmd_task)

    p_syn = sub.add_parser("syntax", help="语法索引")
    p_syn.add_argument("chapter", nargs="?", type=int)
    p_syn.set_defaults(func=cmd_syntax)

    sub.add_parser("check", help="校验").set_defaults(func=cmd_check)

    args = parser.parse_args(argv)
    return args.func(args)


def cmd_build(args) -> int:
    do_manual = args.manual or args.all or not (args.manual or args.exam or args.all)
    do_exam = args.exam or args.all or not (args.manual or args.exam or args.all)
    if do_manual:
        print("构建手册…", file=sys.stderr)
        m = build_manual()
        print(f"  手册：{len(m['manual']['chapters'])} 章 / "
              f"{len(m['manual']['sections'])} 个三级节", file=sys.stderr)
    if do_exam:
        print("构建赛题…", file=sys.stderr)
        m = build_exam()
        print(f"  赛题：{len(m.get('exam', {}).get('sets', []))} 套", file=sys.stderr)
    rs = build_rules_overview()
    m = load_manifest()
    m["rules"] = rs
    write_text(MANIFEST, json.dumps(m, ensure_ascii=False, indent=2) + "\n")
    print(f"  规则总览：{rs['files']} 文件 / {rs['rules']} 条 / {rs['unique_syntax']} 唯一语法",
          file=sys.stderr)
    print("完成。", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
