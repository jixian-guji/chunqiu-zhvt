#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋公羊传》经传分层全本 · 一键重编

从随包携带的底本 + 导言母本出发，重跑完整编译链：
  ① build_gongyang.py        底本 → gongyang.tex
  ② xelatex ×2（扩容池）      tex → gongyang.pdf（两遍稳定 aux）
  ③ align_phase.py           相位按列归零 → gongyang_aligned.pdf
  ④ fix_jing_center.py       经文归列中 → gongyang_body.pdf
  ⑤ build_gongyang_mulu.py   目录册 → mulu_gongyang.pdf（内部两遍编译）
  ⑥ assemble_gongyang.py     封面+总目+正文 → 带总目完整全本 PDF

环境前提：
  - xelatex 在 PATH；字体 C:/Users/Administrator/texmf/fonts/... 已安装（本机路径）
  - 本脚本必须用「带 pymupdf + PIL 的 Python」运行（见复现说明.md）
所有输入均在本目录内，不依赖外部工作区或儒藏源目录。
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

# ① 底本 → tex
run([PY, "build_gongyang.py"], "① 解析底本生成 tex")

# ② 两遍编译（扩容池；pool_size 不足会在读 aux 时崩）
XELA = ["xelatex", "-cnf-line=pool_size=12000000", "-interaction=nonstopmode",
        "-halt-on-error", "-jobname=gongyang", "gongyang.tex"]
for i in (1, 2):
    run(XELA, f"② 正文编译第 {i} 遍")

# ③ 相位统一
run([PY, "align_phase.py", "gongyang.pdf", "gongyang_aligned.pdf"], "③ 相位归零")

# ④ 经文归中
run([PY, "fix_jing_center.py", "gongyang_aligned.pdf", "gongyang_body.pdf"], "④ 经文归列中")

# ⑤ 目录册
run([PY, "build_gongyang_mulu.py"], "⑤ 生成并编译目录册")

# ⑥ 装配
run([PY, "assemble_gongyang.py"], "⑥ 装配完整全本")

print("\n全部完成。成品：春秋公羊传_经传分层_全本_含总目_小篆题头_书口v2_304页.pdf")
