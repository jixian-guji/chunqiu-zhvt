#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""诊断 + 修复：目录页码改由成品 PDF 实测回查（不再信 \zhnum{page}）

背景：\nian 里 \zhnum{page} 在 flowfram 装框时展开，page counter 与实际
落页偶尔差 1（22/255 条），目录必须按成品书口页码重建。

做法：
  1. 每行目录从 .aux 提取的年题（去掉补齐用全角空格与 \hspace）
  2. 在 quanben_v6d_body.pdf 的文字层里找该年题首次出现的页
  3. 取该页书口页码（中文数字）作为目录页码，替换行末
  4. 写回 quanben_v6d_mulu_rows.tex（原件备份 .bak_pagecounter）
"""
import collections
import difflib
import os
import re
import shutil
import pymupdf as fitz

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
ROWS = "quanben_v6d_mulu_rows.tex"
BODY = "quanben_v6d_body.pdf"
BAK = ROWS + ".bak_pagecounter"
# 若已有原始 counter 口径备份，一律从它重算，避免二次修正叠加
SRC = BAK if os.path.exists(BAK) else ROWS

# ---------- 0. 文字层 3 字差异查清 ----------
OLD = "春秋左传_经传分层_全本_小篆题头_685页_书口空间v4.5.pdf"
def body_text(doc, lo, hi):
    out = []
    for pno in range(lo, hi):
        pg = doc[pno]
        M = pg.rotation_matrix
        sp = []
        for bl in pg.get_text("dict")["blocks"]:
            for ln in bl.get("lines", []):
                for s in ln["spans"]:
                    r = fitz.Rect(s["bbox"])
                    a, b = r.tl * M, r.br * M
                    x, y = (a.x + b.x) / 2, (a.y + b.y) / 2
                    if 520 < x < 568:
                        continue
                    sp.append((x, y, s["text"]))
        sp.sort(key=lambda z: (-round(z[0] / 20), z[1]))
        out.append("".join(z[2] for z in sp))
    return "".join(out)

b = fitz.open(BODY)
o = fitz.open(OLD)
nt, ot = body_text(b, 1, b.page_count), body_text(o, 0, o.page_count)
print("文字层 diff opcodes:")
sm = difflib.SequenceMatcher(None, nt, ot, autojunk=False)
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != "equal":
        print(f"  {tag}: new[{i1}:{i2}]={nt[i1:i2]!r} old[{j1}:{j2}]={ot[j1:j2]!r}"
              f" | 上下文 {nt[max(0,i1-12):i2+12]!r}")
print("  字符多重集相同:", collections.Counter(nt) == collections.Counter(ot))
if collections.Counter(nt) != collections.Counter(ot):
    print("  多出:", collections.Counter(nt) - collections.Counter(ot))
    print("  缺少:", collections.Counter(ot) - collections.Counter(nt))

# ---------- 1. 建立 页 -> 书口页码 / 正文文字 索引 ----------
page_label, page_flat = {}, {}
for pno in range(b.page_count):
    pg = b[pno]
    M = pg.rotation_matrix
    sk, flat = [], []
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for s in ln["spans"]:
                r = fitz.Rect(s["bbox"])
                a, bb = r.tl * M, r.br * M
                x, y = (a.x + bb.x) / 2, (a.y + bb.y) / 2
                if 520 < x < 568:
                    if y > 560:
                        sk.append((y, s["text"]))
                else:
                    flat.append(s["text"])
    page_label[pno] = "".join(t for _, t in sorted(sk))
    page_flat[pno] = "".join(flat)

# ---------- 2. 逐条回查 ----------
rows = [x.strip() for x in open(SRC, encoding="utf-8").read().splitlines() if x.strip()]
# ★ 中文数字页码含「零」（一百零一 / 二百零三 …），字符类必须带上，
#   否则 20 条会被误判成类目行、漏掉页码回查。
CN = "〇零一二三四五六七八九十百"
PAT = re.compile(r"^(.*\\hspace\s*\{1\.5em\})([" + CN + r"]+)\s*$")
out, changed, nogap, nohit = [], 0, 0, []
for r in rows:
    m = PAT.match(r)
    if not m:                       # 类目行（无页码）原样保留
        out.append(r)
        continue
    prefix, oldlab = m.group(1), m.group(2)
    # 年题 = prefix 去掉 \par / \hspace{...} / 全角空格
    yr = re.sub(r"\\hspace\s*\{[^}]*\}", "", prefix)
    yr = yr.replace(r"\par", "").replace("　", "").strip()
    hits = [p for p, txt in page_flat.items() if yr in txt]
    if not hits:
        nohit.append(yr)
        out.append(r)
        continue
    p = min(hits)
    newlab = page_label[p]
    if not newlab:
        nogap += 1
        out.append(r)
        continue
    if newlab != oldlab:
        changed += 1
    out.append(prefix + newlab)

print(f"\n目录行 {len(rows)} | 年条 {sum(1 for r in rows if PAT.match(r))} "
      f"| 页码修正 {changed} 条 | 找不到年题 {len(nohit)} {nohit[:5]} "
      f"| 书口页码缺失 {nogap}")

if not os.path.exists(BAK):
    shutil.copy(ROWS, BAK)
open(ROWS, "w", encoding="utf-8").write("\n".join(out) + "\n")
print("已写回", ROWS, "（原 counter 口径备份 .bak_pagecounter）")

# ---------- 3. 题头「经 / 传」数量（解释旧版文字层少 3 个「传」） ----------
def mark_count(doc, lo, hi):
    c = collections.Counter()
    for pno in range(lo, hi):
        for bl in doc[pno].get_text("dict")["blocks"]:
            for ln in bl.get("lines", []):
                for s in ln["spans"]:
                    if "FZxiaozhuanti" in s["font"] or "Mark" in s["font"]:
                        c[s["text"]] += 1
    return c
new_mark = mark_count(b, 1, b.page_count)
old_mark = mark_count(o, 0, o.page_count)
print("题头小篆字 新：", dict(new_mark), "| 旧：", dict(old_mark))
print("首 4 行:", out[:4])
print("末 3 行:", out[-3:])
