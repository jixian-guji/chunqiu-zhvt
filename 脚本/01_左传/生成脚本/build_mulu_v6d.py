#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋左传》卷首总目 · 独立目录册（照《史记总目》做法）

版式 100% 复用全本 v5 的导言（版框 / 界行 / 书口 v2 / 朱印 / 字体），
目录条目来自 quanben_v6d_mulu_rows.tex（全本第二遍 .aux 提取，页码已展开）。

★ 史记三条老坑，一律绕开：
  ① 不用 \@starttoc：它会先 \@input 再 \openout 截断同名文件，
     第二遍编译时目录已被清空。改手写 mulu_contents.tex 后 \input。
  ② 母本导言本身已含 \begin{document}（若从成品 tex 截取需只取之前部分）；
     本脚本从 quanben_v6d.tex 导言截到 \begin{document} 之前，自己写一次。
  ③ 间隔按最长字段重算：年题补到 8 字位 + \hspace{1.5em} + 页码 ≤ 5 字，
     合计 3.5 + 8 + 1.5 + 5 = 18 字位（每列 21 字），天头 3.5 / 地脚 3。

目录册书口：朱印 → 鱼尾 →「春秋左传　目錄」→「目一 / 目二 …」，
与正文页码体系分离；正文书口页码 = 封面算第 1 页的页序，不因插入目录而变。
"""
import os
import re
import subprocess
import sys

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
PY = sys.executable
JOB = "mulu_v6d"
SRC_TEX = "quanben_v6d.tex"
ROWS = "quanben_v6d_mulu_rows.tex"
OUT = JOB + ".tex"
CONTENTS = "mulu_v6d_contents.tex"

base = open(SRC_TEX, encoding="utf-8").read()
head = base[:base.index(r"\begin{document}")]
assert head.count(r"\begin{document}") == 0

# 目录册书口页码独立编号：目一、目二 …（不与正文页码混淆）
old_pn = r"\quad \zhnum { page }"
assert head.count(old_pn) == 1, "页码框内容未匹配"
head = head.replace(old_pn, r"\quad 目\zhnum { page }", 1)

rows = [x for x in open(ROWS, encoding="utf-8").read().splitlines() if x.strip()]
print(f"目录条目 {len(rows)} 条（12 公类目 + 255 年）")

# 末页题记（史记总目同款收尾）
lines = rows + [r"\par\hspace{3.5em}凡十二公　二百五十五年"]
open(CONTENTS, "w", encoding="utf-8").write("\n".join(lines) + "\n")

inject = r"""
% ===== 卷首总目（独立成册，不写回 .toc）=====
\ExplSyntaxOn
\tl_set:Nn \l__zhvt_chapter_title_tl { 目錄 }
\ExplSyntaxOff
\RenewDocumentCommand \tableofcontents { }
  {
    春秋左傳目錄
    \input { mulu_v6d_contents.tex }
  }
"""

tail = r"""
\begin{document}
\gridall
\tableofcontents
\end{document}
"""
open(OUT, "w", encoding="utf-8").write(head + inject + tail)
print(f"已生成 {OUT}｜begin{{document}} 次数 "
      f"{(head + inject + tail).count(r'\begin{document}')}")

CMD = ["xelatex", "-interaction=nonstopmode", "-halt-on-error",
       f"-jobname={JOB}", OUT]
for i in (1, 2):
    r = subprocess.run(CMD, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    print(f"  第 {i} 遍编译 code={r.returncode}", flush=True)
    if r.returncode:
        print(open(JOB + ".log", encoding="utf-8", errors="replace").read()[-4000:])
        sys.exit(1)
print("完成：", JOB + ".pdf")
