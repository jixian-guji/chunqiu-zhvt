#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋公羊传》卷首总目 · 独立目录册

复用经传分层全本技能（zhvt-jingchuan-quanben）的导言版式：
版框 / 界行 / 书口 v2 / 朱印 / 字体全部继承自 gongyang.tex。

三条老坑照技能规避：
  ① 不用 \@starttoc（会截断同名文件）——手写 contents.tex 后 \input。
  ② 导言截到 \begin{document} 之前，自己写一次。
  ③ 年题补齐到 8 字位 + \hspace{1.5em} + 页码 ≤ 4 字（二百九十一），
     合计 3.5 + 8 + 1.5 + 4 = 17 字位 ≤ 21，天头地脚留白充足。

★ 页码从成品正文 gongyang_body.pdf 回查（\zhnum{page} 在 flowfram 中展开偏早，不可信）。
  书口页码：封面算第 1 页（一），正文首页（二）……与左传口径一致。
  目录册书口独立编号：目一 / 目二 …
"""
import os
import re
import subprocess
import sys
import pymupdf as fitz

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
PY = sys.executable
SRC_TEX = "gongyang.tex"
BODY = "gongyang_body.pdf"
JOB = "mulu_gongyang"
CONTENTS = "mulu_gongyang_contents.tex"
OUT = JOB + ".tex"

# ---------- 1. 提取章题/年题（正文出现顺序）----------
tex = open(SRC_TEX, encoding="utf-8").read()
seq = []
for chap, nian in re.findall(
        r'\\chapter\*\{([^}]*)\}|\\nian\{8\}\{([^}]*)\}', tex):
    if chap:
        seq.append(("chap", chap))
    if nian:
        seq.append(("nian", nian))
n_chap = sum(1 for k, _ in seq if k == "chap")
n_year = sum(1 for k, _ in seq if k == "nian")
print(f"章题 {n_chap} 公 | 年题 {n_year} 年")

def cn_num(n):
    d = "零一二三四五六七八九"
    if n < 10:
        return d[n]
    if n < 20:
        return "十" + (d[n % 10] if n % 10 else "")
    return d[n // 10] + "十" + (d[n % 10] if n % 10 else "")

# 每公年数
gong_years = {}
cur = None
for k, v in seq:
    if k == "chap":
        cur = v
        gong_years[cur] = 0
    elif k == "nian" and cur:
        gong_years[cur] += 1

# ---------- 2. 从成品正文回查书口页码 ----------
b = fitz.open(BODY)

def flat(pg):
    M = pg.rotation_matrix
    out = []
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for s in ln["spans"]:
                r = fitz.Rect(s["bbox"])
                a, bb = r.tl * M, r.br * M
                x = (a.x + bb.x) / 2
                if not (520 < x < 568):
                    out.append(s["text"])
    return "".join(out)

def shukou_label(pg):
    M = pg.rotation_matrix
    sk = []
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for s in ln["spans"]:
                r = fitz.Rect(s["bbox"])
                a, bb = r.tl * M, r.br * M
                x, y = (a.x + bb.x) / 2, (a.y + bb.y) / 2
                if 520 < x < 568 and y > 560:
                    sk.append((y, s["text"]))
    return "".join(t for _, t in sorted(sk))

page_flat = {p: flat(b[p]) for p in range(b.page_count)}
page_label = {p: shukou_label(b[p]) for p in range(b.page_count)}
b.close()

rows = []
nohit = []
nogap = 0
for k, v in seq:
    if k == "chap":
        rows.append(r"\par \hspace  {3.5em}" + v + "　凡" + cn_num(gong_years[v]) + "年")
        continue
    hits = [p for p, txt in page_flat.items() if v in txt]
    if not hits:
        nohit.append(v)
        continue
    p = min(hits)
    lab = page_label[p]
    if not lab:
        nogap += 1
        continue
    pad = "　" * max(0, 8 - len(v))          # 年题补齐到 8 字位
    rows.append(r"\par \hspace  {3.5em}" + v + pad + r"\hspace  {1.5em}" + lab)

print(f"目录行 {len(rows)} | 未命中年题 {len(nohit)} {nohit[:5]} | 书口页码缺失 {nogap}")

# 末页题记
rows.append(r"\par\hspace{3.5em}凡十二公　二百四十一年")
open(CONTENTS, "w", encoding="utf-8").write("\n".join(rows) + "\n")
print("已写", CONTENTS)

# ---------- 3. 生成目录册 tex ----------
head = tex[:tex.index(r"\begin{document}")]
old_pn = r"\quad \zhnum { page }"
assert head.count(old_pn) == 1, f"页码框未唯一匹配: {head.count(old_pn)}"
head = head.replace(old_pn, r"\quad 目\zhnum { page }", 1)

inject = r"""
% ===== 卷首总目（独立成册，不写回 .toc）=====
\ExplSyntaxOn
\tl_set:Nn \l__zhvt_chapter_title_tl { 目錄 }
\ExplSyntaxOff
\RenewDocumentCommand \tableofcontents { }
  {
    春秋公羊傳目錄
    \input { mulu_gongyang_contents.tex }
  }
"""
tail = r"""
\begin{document}
\gridall
\tableofcontents
\end{document}
"""
open(OUT, "w", encoding="utf-8").write(head + inject + tail)
print(f"已生成 {OUT} | begin{{document}} 次数 "
      f"{(head + inject + tail).count(r'\begin{document}')}")

# ---------- 4. 编译目录册两遍 ----------
CMD = ["xelatex", "-interaction=nonstopmode", "-halt-on-error",
       f"-jobname={JOB}", OUT]
for i in (1, 2):
    r = subprocess.run(CMD, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    print(f"  第 {i} 遍编译 code={r.returncode}", flush=True)
    if r.returncode:
        print(open(JOB + ".log", encoding="utf-8", errors="replace").read()[-4000:])
        sys.exit(1)
print("完成：", JOB + ".pdf")
