#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋公羊传》带总目完整全本装配

gongyang_body.pdf（两遍编译 + 相位统一 + 经文归中，291 页）
  -> 合并：封面(1) + 总目册(13) + 正文(291-1=290)
  -> 语义化交付 PDF + 预览图

正文书口页码保持封面起算的页序；目录册书口自带「目一 / 目二…」独立编号。
"""
import os
import pymupdf as fitz
from PIL import Image, ImageDraw

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
BODY = "gongyang_body.pdf"
MULU = "mulu_gongyang.pdf"
O = "_预览_全本"
os.makedirs(O, exist_ok=True)

body = fitz.open(BODY)
mulu = fitz.open(MULU)
n_body, n_mulu = body.page_count, mulu.page_count
N = 1 + n_mulu + n_body - 1
print(f"[合并] 封面 1 + 总目 {n_mulu} + 正文 {n_body - 1} = {N} 页")

full = fitz.open()
full.insert_pdf(body, from_page=0, to_page=0)     # 封面
full.insert_pdf(mulu)                              # 总目
full.insert_pdf(body, from_page=1)                 # 正文
assert full.page_count == N

DST = f"春秋公羊传_经传分层_全本_含总目_小篆题头_书口v2_{N}页.pdf"
full.save(DST, garbage=4, deflate=True)
print(f"[交付] {DST} | {N} 页 | {os.path.getsize(DST):,} 字节")

# ---- 预览 ----
BODY_FIRST = 2 + n_mulu          # 正文首页的 1-based 页序
sel = sorted(set(x for x in [1, 2, 3, n_mulu + 1, BODY_FIRST, BODY_FIRST + 1,
                             min(N, 30), min(N, 120), N] if 1 <= x <= N))
print("预览页:", sel)
for n in sel:
    full[n - 1].get_pixmap(dpi=105, alpha=False).save(f"{O}/第{n}页.png")

# 六页总览
six = [1, 2, BODY_FIRST, min(N, 30), min(N, 120), N]
ims = []
for n in six:
    f = f"{O}/_t{n}.png"
    full[n - 1].get_pixmap(dpi=62, alpha=False).save(f)
    ims.append((n, Image.open(f)))
w, h = ims[0][1].size
c = Image.new("RGB", (w * 3 + 40, (h + 26) * 2 + 20), "white")
d = ImageDraw.Draw(c)
for i, (n, im) in enumerate(ims):
    x = (i % 3) * (w + 10) + 10
    y = (i // 3) * (h + 26) + 10
    d.text((x + 4, y + 4), f"p{n}", fill="black")
    c.paste(im, (x, y + 22))
c.save(f"{O}/六页总览.png")
print("  ", f"{O}/六页总览.png", c.size)
body.close(); mulu.close(); full.close()
