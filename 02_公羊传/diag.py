#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""分层诊断：每个文字 span 相对最近「列心」（相邻界行线中点）的显示 x 偏移。
竖排 /Rotate 90：display x = 1088.5 - storage y；storage y 来自 get_drawings 的长横线。
用法: python diag.py <pdf> [页码0基]
"""
import sys
import collections
import pymupdf as fitz


def lines_of(pg):
    ys = set()
    for d in pg.get_drawings():
        for it in d["items"]:
            if it[0] == "l" and abs(it[1].y - it[2].y) < 0.6 \
                    and abs(it[1].x - it[2].x) > 200:
                ys.add(round(it[1].y, 2))
    return sorted(1088.5 - y for y in ys)


def spans(pdf, page=0):
    doc = fitz.open(pdf)
    pg = doc[page]
    M = pg.rotation_matrix
    L = lines_of(pg)
    out = []
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                r = fitz.Rect(s["bbox"])
                p, q = r.tl * M, r.br * M
                cx, cy = (p.x + q.x) / 2, (p.y + q.y) / 2
                cc = min(((L[i] + L[i + 1]) / 2 for i in range(len(L) - 1)),
                         key=lambda z: abs(z - cx)) if len(L) > 1 else cx
                out.append(dict(x=round(cx, 1), y=round(cy, 1), off=round(cx - cc, 1),
                                font=s["font"].split("+")[-1], size=round(s["size"], 1),
                                col=hex(s["color"]), text=s["text"][:8]))
    return L, out


def classify(s):
    f, c = s["font"], s["col"]
    if c == "0xffffff":
        return "题头白字"
    if "FangSong" in f:
        return "传文"
    if "Min2TW-M" in f or ("M" in f and "SB" not in f and s["size"] < 22):
        return "章题夹注"
    if c != "0x0":
        return "书口"
    if s["x"] > 895:
        return "右端题名/年题"
    return "经文/其他黑字"


if __name__ == "__main__":
    L, S = spans(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    print(f"界行线 {len(L)} 条 | 间距 {L[1]-L[0]:.2f}pt | 范围 {L[0]:.1f}~{L[-1]:.1f}")
    G = collections.defaultdict(list)
    for s in S:
        G[classify(s)].append(s)
    for k in ["右端题名/年题", "章题夹注", "经文/其他黑字", "题头白字", "传文", "书口"]:
        if k not in G:
            continue
        v = G[k]
        offs = sorted(z["off"] for z in v)
        print(f"  {k:16s} n={len(v):4d} 中位偏移={offs[len(offs)//2]:+7.1f}pt "
              f"x={min(z['x'] for z in v):.1f}~{max(z['x'] for z in v):.1f}")
    print("\n  离群 span (|off|>8pt，按绝对偏移排前 20):")
    for s in sorted(S, key=lambda z: -abs(z["off"]))[:20]:
        print(f"    x={s['x']:7.1f} off={s['off']:+7.1f} "
              f"{s['font'][:20]:20s} {s['size']:5.1f} {s['col']:10s} {s['text']}")
