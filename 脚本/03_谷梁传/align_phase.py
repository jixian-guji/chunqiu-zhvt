#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋左传》全本·相位统一校准器（成品层，源 tex 不动）。

问题定位
--------
版框界行、书口字在所有页位置恒定；只有 flow frame 内的内容（经文、传文、
句读圆圈、反白题头框＋白字）按「列」跳离散档位（0 / +3.6 / +10.5 / +15pt），
最大约 15pt，已压到界行。根因是 flowfram 按 frame 高度切分文字流时，每个
切分块顶部 glue 随行盒组合变化。已试并否决的源层手段：撤 \\vskip、\\kern、
\\splittopskip/\\topskip 归零、\\lineskiplimit 网格、每年补偿残差、\\framebreak、
强制 baselineskip 网格（probe_phase6/7/8，三者在 25 页试点上档位完全不变）。

校准原理
--------
每页内容流里，所有定位指令的「第 6 个数」Y 直接就是显示横坐标：
  /Rotate 90，rotation_matrix = Matrix(0,1,-1,0,1088.5,0)，PDF y 轴向上
  => display x = Y_pdf = 1016.504 + Y_local（外层 cm 的 f = 1016.504）。
两类指令：
  * ``BT /Fn <size> Tf 0 1 -1 0 X Y Tm[...]TJ ET``   —— 文字
  * ``1 0 0 1 X Y cm``                                —— TikZ 绘图（句读圆圈 / 题头框）
    TikZ 的 cm 成对出现（正向 Y<0、反向 Y>0 且互为相反数），成对改仍能精确抵消，
    但首块整体平移 -off，故框／圈与文字同步回格心。

按列求 span 离格心中位数 off（空列用同侧最近列填充），把每条定位指令的 Y
改成 Y - off；书口列与最后一个 BT 之后（shipout/foreground 版框绘图）一律不动。
不新增 q/Q、不插入 cm，只改数字，最稳。

用法: python align_phase.py <in.pdf> <out.pdf> [--dry]
"""
import re
import sys
import statistics
import pymupdf as fitz
from diag import lines_of

C = 1016.504                    # display x = C + Y_local
RE_CM = re.compile(r"(1 0 0 1 [-\d.]+ )([-\d.]+)( cm)")
RE_TM = re.compile(r"(0 1 -1 0 [-\d.]+ )([-\d.]+)( Tm)")

src, dst = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv
doc = fitz.open(src)


def col_offsets(pg, L):
    """每列文字 span 离格心中位数；空列用同侧最近列填充；书口列强制 0。"""
    M = pg.rotation_matrix
    cc = [(L[i] + L[i + 1]) / 2 for i in range(len(L) - 1)]
    mid = len(L) // 2
    buckets = [[] for _ in cc]
    whites = [[] for _ in cc]
    white_pts = []
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for sp in l["spans"]:
                r = fitz.Rect(sp["bbox"])
                p, q = r.tl * M, r.br * M
                x = (p.x + q.x) / 2
                i = min(range(len(cc)), key=lambda k: abs(cc[k] - x))
                if abs(x - cc[i]) <= 20 and abs(x - cc[mid]) >= 25:
                    buckets[i].append(x - cc[i])
                    if sp["color"] == 0xffffff:      # 反白题头小篆白字
                        whites[i].append(x - cc[i])
                        white_pts.append((x, x - cc[i]))
    raw = [statistics.median(v) if len(v) >= 3 else None for v in buckets]
    off = []
    for i, v in enumerate(raw):
        if i == mid:
            off.append(0.0)
        elif whites[i]:
            # 题头独占列常只有 1~2 个白字，正文样本不足；以白字实测 off 为准，
            # 使棕框与白字（两者定位 Y 相同）同步归位。
            off.append(statistics.median(whites[i]))
        elif v is not None:
            off.append(v)
        else:
            # 同侧（同半叶）最近的有值列，不跨书口
            cand = [k for k in range(len(cc))
                    if raw[k] is not None and k != mid
                    and (k < mid) == (i < mid)]
            off.append(raw[min(cand, key=lambda k: abs(k - i))] if cand else 0.0)
    return cc, mid, off, white_pts


def delta_at(x, cc, mid, off):
    i = min(range(len(cc)), key=lambda k: abs(cc[k] - x))
    if i == mid or abs(cc[i] - x) > 22:
        return 0.0
    if abs(x - cc[mid]) < 25:            # 书口带
        return 0.0
    return off[i]


stats = []
for pno in range(doc.page_count):
    pg = doc[pno]
    xref = pg.get_contents()[0]
    s = doc.xref_stream(xref).decode("latin-1")
    L = lines_of(pg)
    if len(L) < 3:
        continue
    last_bt = s.rfind("BT")
    cc, mid, off, white_pts = col_offsets(pg, L)

    # 第一遍：所有负 Y（定位正向）-> 该改多少
    shifts = {}
    for m in list(RE_CM.finditer(s)) + list(RE_TM.finditer(s)):
        y = float(m.group(2))
        if y >= 0:
            continue
        d = 0.0 if m.start() > last_bt else delta_at(C + y, cc, mid, off)
        if abs(d) >= 0.8:
            shifts[round(y, 3)] = d

    # 第二遍：反白题头专用。\jmark[-20pt]{传} 的 TikZ yshift 会让白字 Tm /
    # 棕框 cm 的 Y 与白字墨迹中心相差约 19.4pt，落在列查找的 22pt 容差之外，
    # 导致部分题头漏修。这里按白字 span 的实测 off 直接认领 ±22pt 内的定位 Y，
    # 框与白字因此始终同步归位（题头独占一列，不会误伤相邻正文列）。
    for wx, woff in white_pts:
        if abs(woff) < 0.8:
            continue
        for m in list(RE_CM.finditer(s)) + list(RE_TM.finditer(s)):
            y = float(m.group(2))
            if y >= 0 or m.start() > last_bt:
                continue
            if abs((C + y) - wx) <= 22:
                shifts[round(y, 3)] = woff

    if not DRY:
        def repl(m):
            y = float(m.group(2))
            key = round(y, 3)
            if y < 0:
                d = shifts.get(key, 0.0)
                ny = y - d
            else:
                # 反向 cm：与原正向 cm 互为相反数，成对改以保持抵消
                d = shifts.get(round(-y, 3), 0.0)
                ny = y + d
            if abs(ny - y) < 1e-9:
                return m.group(0)
            return f"{m.group(1)}{ny:.3f}{m.group(3)}"
        s2 = RE_TM.sub(repl, s)
        s2 = RE_CM.sub(repl, s2)
        doc.update_stream(xref, s2.encode("latin-1"))
    stats.append((pno + 1, len(shifts),
                  max((abs(v) for v in shifts.values()), default=0.0)))

if not DRY:
    doc.save(dst, garbage=4, deflate=True)
doc.close()

tot = sum(x[1] for x in stats)
mx = max(x[2] for x in stats)
print(f"页数 {len(stats)} | 需修正的定位坐标 {tot:,} 个 | 单列最大偏移 {mx:.1f}pt")
print("前 12 页 (页, 改动的 Y 值数, 该页最大|off|):")
for r in stats[:12]:
    print(f"  {r[0]:>3} | {r[1]:>4} | {r[2]:.1f}")
print("[dry run] 未写出文件" if DRY else f"已写出 {dst}")
