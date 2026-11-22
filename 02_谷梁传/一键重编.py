#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋谷梁传》经传分层全本 · 一键重编

从随包携带的底本 + 导言母本出发，重跑完整编译链：
  ① build_guliang.py        底本 → guliang.tex
  ② xelatex ×2（扩容池）      tex → guliang.pdf
  ③ align_phase.py           相位按列归零 → guliang_aligned.pdf
  ④ fix_jing_center.py       经文归列中 → guliang_body.pdf
  ⑤ build_guliang_mulu.py    目录册 → mulu_guliang.pdf
  ⑥ assemble_guliang.py      封面+总目+正文 → 带总目完整全本 PDF

环境前提同公羊传（见复现说明.md）。所有输入均在本目录内。
"""
import os
import subprocess
import sys

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
PY = sys.executable

def run(cmd, desc):
    print(f"\n===== {desc} =====", flush=True)
    r = subprocess.run(cmd)
    if r.returncode:
        print(f"[失败] {desc} (code={r.returncode})")
        sys.exit(r.returncode)

run([PY, "build_guliang.py"], "① 解析底本生成 tex")

XELA = ["xelatex", "-cnf-line=pool_size=12000000", "-interaction=nonstopmode",
        "-halt-on-error", "-jobname=guliang", "guliang.tex"]
for i in (1, 2):
    run(XELA, f"② 正文编译第 {i} 遍")

run([PY, "align_phase.py", "guliang.pdf", "guliang_aligned.pdf"], "③ 相位归零")
run([PY, "fix_jing_center.py", "guliang_aligned.pdf", "guliang_body.pdf"], "④ 经文归列中")
run([PY, "build_guliang_mulu.py"], "⑤ 生成并编译目录册")
run([PY, "assemble_guliang.py"], "⑥ 装配完整全本")

print("\n全部完成。成品：春秋谷梁传_经传分层_全本_含总目_小篆题头_书口v2_308页.pdf")
