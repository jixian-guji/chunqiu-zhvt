#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋左传》全本 v5 交付打包

quanben_v6d.pdf（XeLaTeX 两遍）
  -> align_phase.py          逐页按列归零相位（版框 / 界行 / 书口不动）
  -> fix_jing_center.py      经文单独归列中（传文 / 书口 / 印章 / 题头不碰）
  -> 合并：封面(1) + 总目册(N) + 正文(2..末)
  -> 语义化交付 PDF + 预览图

正文书口页码仍是封面起算的页序；目录册书口自带「目一 / 目二…」独立编号。
"""
import os
import subprocess
import sys
import pymupdf as fitz
from PIL import Image, ImageDraw

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
PY = sys.executable
RAW = "quanben_v6d.pdf"
ALIGNED = "quanben_v6d_aligned.pdf"
BODY = "quanben_v6d_body.pdf"
MULU = "mulu_v6d.pdf"
O = "_截图/全本v6d"
os.makedirs(O, exist_ok=True)

REUSE = "--reuse" in sys.argv and os.path.exists(BODY)
if REUSE:
    print("[1/4] 相位统一校准（--reuse：沿用已有成品）")
    print("[2/4] 经文归列中（--reuse：沿用已有成品）")
else:
    print("[1/4] 相位统一校准")
    subprocess.run([PY, "align_phase.py", RAW, ALIGNED], check=True)
    print("[2/4] 经文归列中")
    subprocess.run([PY, "fix_jing_center.py", ALIGNED, BODY], check=True)

body = fitz.open(BODY)
mulu = fitz.open(MULU)
n_body, n_mulu = body.page_count, mulu.page_count
print(f"[3/4] 合并：封面 1 + 总目 {n_mulu} + 正文 {n_body - 1} = {1 + n_mulu + n_body - 1} 页")

full = fitz.open()
full.insert_pdf(body, from_page=0, to_page=0)     # 封面
full.insert_pdf(mulu)                              # 总目
full.insert_pdf(body, from_page=1)                 # 正文
N = full.page_count
assert N == 1 + n_mulu + n_body - 1

DST = f"春秋左传_经传分层_全本_含总目_小篆题头_书口v2_{N}页.pdf"
full.save(DST, garbage=4, deflate=True)
print(f"[交付] {DST} | {N} 页 | {os.path.getsize(DST):,} 字节")

# ---- 预览 ----
print("[4/4] 渲染预览图")
BODY_FIRST = 2 + n_mulu          # 正文首页的 1-based 页序
sel = [1, 2, 3, n_mulu, BODY_FIRST, BODY_FIRST + 1,
       min(N, 30), min(N, 120), N]
sel = sorted(set(x for x in sel if 1 <= x <= N))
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
f = f"{O}/全本v6d_六页总览.png"
c.save(f)
print("  ", f, c.size)


def shukou_crop(doc, pno, tag):
    f = f"{O}/_sk_{tag}.png"
    doc[pno].get_pixmap(dpi=200, alpha=False).save(f)
    im = Image.open(f)
    s = 200 / 72
    return im.crop((int(505 * s), int(150 * s), int(585 * s), int(650 * s)))


A = shukou_crop(full, 1, "mulu")       # 目录首页（PDF 第 2 页）
B = shukou_crop(full, 1 + n_mulu, "body")  # 正文首页
cc = Image.new("RGB", (A.width * 2 + 36, A.height + 34), "white")
dd = ImageDraw.Draw(cc)
dd.text((8, 8), "MULU  shukou", fill="black")
dd.text((A.width + 28, 8), "BODY  shukou", fill="black")
cc.paste(A, (0, 28))
cc.paste(B, (A.width + 36, 28))
g = f"{O}/全本v6d_目录与正文_书口对照.png"
cc.save(g)
print("  ", g, cc.size)

# 目录首页整页特写（放大到 150dpi）
full[1].get_pixmap(dpi=150, alpha=False).save(f"{O}/全本v6d_目录首页.png")
print("  完成")
body.close()
mulu.close()
full.close()
