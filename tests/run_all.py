#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CS6200 模拟器 — 测试套件统一入口。

用法:
    python tests/run_all.py                    # 运行 tests/ 下全部测试
    python tests/run_all.py test_qos.py        # 只运行指定测试（也可写 test_qos）
    python tests/run_all.py -x                 # 首个失败即停止
    python tests/run_all.py -h                 # 显示帮助

每个测试脚本仍可单独运行，例如:
    python tests/test_redirect.py
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path
from typing import List

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TESTS_DIR.parent


def discover() -> List[Path]:
    """按文件名排序列出 tests/ 下的 test_*.py。"""
    return sorted(p for p in TESTS_DIR.glob("test_*.py") if p.is_file())


def select(tests: List[Path], names: List[str]) -> List[Path]:
    """按文件名或去掉 .py 的词干筛选测试；未知名称直接报错。"""
    if not names:
        return tests

    wanted = set()
    for name in names:
        stem = name[:-3] if name.endswith(".py") else name
        wanted.add(stem)

    selected = [t for t in tests if t.name in names or t.stem in wanted]
    missing = sorted(wanted - {t.stem for t in selected})
    if missing:
        print(f"[ERROR] 未找到测试: {', '.join(missing)}")
        print(f"        可用测试: {', '.join(t.stem for t in tests)}")
        raise SystemExit(2)
    return selected


def main(argv: List[str]) -> int:
    stop_on_failure = False
    names: List[str] = []
    for arg in argv:
        if arg in ("-h", "--help"):
            print(__doc__)
            return 0
        if arg in ("-x", "--exitfirst"):
            stop_on_failure = True
        elif arg.startswith("-"):
            print(f"[ERROR] 未知参数: {arg}")
            print(__doc__)
            return 2
        else:
            names.append(arg)

    tests = select(discover(), names)
    if not tests:
        print("[ERROR] tests/ 下没有可运行的 test_*.py")
        return 2

    print(f"CS6200 测试套件：共 {len(tests)} 个脚本，项目根 {PROJECT_ROOT}")
    started = time.time()
    results: List[tuple] = []

    for test in tests:
        print(f"\n{'=' * 78}\n▶ {test.name}\n{'=' * 78}", flush=True)
        t0 = time.time()
        proc = subprocess.run([sys.executable, str(test)], cwd=PROJECT_ROOT)
        elapsed = time.time() - t0
        results.append((test.name, proc.returncode, elapsed))
        if proc.returncode != 0 and stop_on_failure:
            print(f"\n[STOP] {test.name} 失败，已按 -x 停止。")
            break

    failed = [r for r in results if r[1] != 0]
    print(f"\n{'=' * 78}\n测试汇总\n{'=' * 78}")
    for name, code, elapsed in results:
        status = "PASS" if code == 0 else "FAIL"
        print(f"  {status}  {name:<28} {elapsed:7.1f}s")

    passed = len(results) - len(failed)
    total_time = time.time() - started
    print(f"\n  通过 {passed}/{len(results)}，失败 {len(failed)}，总用时 {total_time:.1f}s")
    if failed:
        print(f"  失败项: {', '.join(name for name, _, _ in failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
