#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋左传》经文「居列中」成品层微调（口径：像素墨迹，不动源 tex）。

问题
----
align_phase.py 按「列」求所有文字 span 的 bbox 中位 off 来归零相位；但传文
样本量约为经文的 7 倍，中位被传文主导。结果是传文归零后，经文（GenRyuMin2TW-SB
27.2pt 黑字）残留系统性偏移：左半叶约 −0.3pt、右半叶 +0.3~+0.8pt，页首列
最明显（用户所见「经文落在首列时偏右、没居列正中间」）。

两类经文 BT 块
--------------
① 常规块：Tm 的 Y 直接落在某条界行格心 ±22pt 内 → 改 Tm 的第 6 个数。
② 跨列块：Tm 落在版框外（如年题「隱公元年」先定位 x≈953 再用 Td 平移
   −40.8pt 落到首列 912.6）。这类块不能按 Tm 归列，改为逐个 Td 按其
   **累加落点**所属列，用「本页该列实测残差」补偿 Td 的第一个数（tx）。
   块内第一个 TJ（无格心参照）保持不动。

①②都只动经文字（字体资源名 + Tf 字号 > 26），传文 / 书口 / 版框 / 印章 /
反白题头 / 句读圆圈一律不进入改写。不改 q/Q、不插 cm，文字层逐字不变。

用法: python fix_jing_center.py <in.pdf> <out.pdf> [--dry]
"""
import re
import sys
import statistics
import collections
import numpy as np
import pymupdf as fitz
from diag import lines_of

SRC, DST = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
C = 1016.504
DPI = 150
SC = DPI / 72.0
RE_BLOCK = re.compile(r"BT(.*?)ET", re.S)
RE_TM = re.compile(r"(0 1 -1 0 [-\d.]+ )([-\d.]+)( Tm)")
RE_TF = re.compile(r"/([A-Za-z0-9]+) ([\d.]+) Tf")
RE_TD = re.compile(r"([-\d.]+) ([-\d.]+) Td")

doc = fitz.open(SRC)


def is_jing_span(sp):
    return ("GenRyuMin2TW" in sp["font"] and sp["color"] == 0
            and sp["size"] > 26)


def page_cc(pg):
    L = lines_of(pg)
    if len(L) < 15:
        return None
    return [(L[i] + L[i + 1]) / 2 for i in range(len(L) - 1)], len(L) // 2


def ink_mask(pg):
    pix = pg.get_pixmap(dpi=DPI, alpha=False)
    a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
        pix.height, pix.width, pix.n)
    R, G, B = (a[:, :, i].astype(int) for i in range(3))
    black = (R < 110) & (G < 110) & (B < 110)
    brown = (R - G > 25) & (G - B > -5) & (R > 90) & (R < 190) & (G < 150)
    return black | brown


def nearest_col(cc, x):
    i = min(range(len(cc)), key=lambda k: abs(cc[k] - x))
    return i, abs(cc[i] - x)


# ---------- 第一遍：按列 / 按页统计经文墨迹残差 ----------
buckets = collections.defaultdict(list)          # 全局：列 -> [off]
pbuckets = collections.defaultdict(lambda: collections.defaultdict(list))
for pno in range(doc.page_count):
    pg = doc[pno]
    got = page_cc(pg)
    if not got:
        continue
    cc, _ = got
    M = pg.rotation_matrix
    ink = ink_mask(pg)
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for sp in ln["spans"]:
                if not is_jing_span(sp):
                    continue
                r = fitz.Rect(sp["bbox"])
                p, q = r.tl * M, r.br * M
                x0, x1 = min(p.x, q.x), max(p.x, q.x)
                y0, y1 = min(p.y, q.y), max(p.y, q.y)
                i, dist = nearest_col(cc, (x0 + x1) / 2)
                if i == 10 or dist > 20:
                    continue
                ax, ay = int(x0 * SC) + 1, int(y0 * SC) + 1
                bx, by = int(x1 * SC) - 1, int(y1 * SC) - 1
                if bx <= ax or by <= ay:
                    continue
                sub = ink[ay:by, ax:bx]
                if int(sub.sum()) < 4:
                    continue
                xx = np.arange(ax, bx)
                w = sub.sum(axis=0).astype(float)
                xc = float((xx * w).sum() / w.sum()) / SC
                d = xc - cc[i]
                if abs(d) < 20:
                    buckets[i].append(d)
                    pbuckets[pno][i].append(d)

ncol = max(buckets) + 1 if buckets else 20
mid = 10
half = {0: [v for k, vs in buckets.items() if k < mid for v in vs],
        1: [v for k, vs in buckets.items() if k > mid for v in vs]}
halfmed = {h: statistics.median(v) if v else 0.0 for h, v in half.items()}
comp = {}
for i in range(ncol):
    v = buckets.get(i, [])
    comp[i] = statistics.median(v) if len(v) >= 6 else halfmed[0 if i < mid else 1]
page_comp = {}
for pno, cols in pbuckets.items():
    page_comp[pno] = {i: (statistics.median(v) if len(v) >= 2 else comp.get(i, 0.0))
                      for i, v in cols.items()}

print(f"页数 {doc.page_count} | 经文样本 {sum(len(v) for v in buckets.values()):,} 个")
print(f"半叶稳健值: 左 {halfmed[0]:+.3f}pt  右 {halfmed[1]:+.3f}pt")
print("列补偿量(pt):", " ".join(f"{i}:{comp[i]:+.2f}" for i in range(ncol) if i != mid))

# ---------- 第二遍：只改经文 BT 块 ----------
n_tm = n_td = 0
col_tm = collections.Counter()
td_pages = collections.Counter()
for pno in range(doc.page_count):
    pg = doc[pno]
    got = page_cc(pg)
    if not got:
        continue
    cc, _ = got
    fonts = pg.get_fonts(full=True)
    jing_ref = next((f[4] for f in fonts if "GenRyuMin2TW" in f[3]), None)
    if not jing_ref:
        continue
    xrefs = pg.get_contents()
    if not xrefs:
        continue
    xref = xrefs[0]
    s = doc.xref_stream(xref).decode("latin-1")
    last_bt = s.rfind("BT")
    pc = page_comp.get(pno, {})

    def fix_block(m):
        global n_tm, n_td
        body = m.group(1)
        tf = RE_TF.search(body)
        if not tf or tf.group(1) != jing_ref or float(tf.group(2)) < 26:
            return m.group(0)
        if m.start() > last_bt:
            return m.group(0)
        tm = RE_TM.search(body)
        if not tm:
            return m.group(0)
        y = float(tm.group(2))
        dx = C + y
        i, dist = nearest_col(cc, dx)

        # ① 常规块：Tm 落在格心内 → 改 Tm Y
        if i != mid and dist <= 22:
            d = comp.get(i, 0.0)
            if abs(d) < 0.05:
                return m.group(0)
            n_tm += 1
            col_tm[i] += 1
            nb = body[:tm.start(2)] + f"{y - d:.3f}" + body[tm.end(2):]
            return "BT" + nb + "ET"

        # ② 跨列块：Tm 在版框外 → 逐个 Td 按累加落点列补偿 tx
        landing = dx
        out = []
        pos = 0
        for td in RE_TD.finditer(body):
            tx = float(td.group(1))
            landing += tx
            j, dj = nearest_col(cc, landing)
            d = pc.get(j, comp.get(j, 0.0)) if (j != mid and dj <= 22) else 0.0
            out.append(body[pos:td.start(1)])
            if abs(d) >= 0.05:
                out.append(f"{tx - d:.3f}")
                n_td += 1
                td_pages[pno + 1] += 1
            else:
                out.append(td.group(1))
            pos = td.end(1)
        out.append(body[pos:])
        return "BT" + "".join(out) + "ET"

    s2 = RE_BLOCK.sub(fix_block, s)
    if not DRY and s2 != s:
        doc.update_stream(xref, s2.encode("latin-1"))

print(f"\n① 改 Tm 的经文块 {n_tm:,} 个 | 涉及列 {len(col_tm)} 个")
print(f"② 改 Td 的跨列块内 Td {n_td} 处 | 涉及页 {dict(sorted(td_pages.items()))}")
if not DRY:
    doc.save(DST, garbage=4, deflate=True)
    print("已写出", DST)
else:
    print("[dry run] 未写出文件")
doc.close()
