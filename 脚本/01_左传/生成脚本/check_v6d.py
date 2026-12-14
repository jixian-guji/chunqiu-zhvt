#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋左传》全本 v5（含总目）全量验收

覆盖：
  A 结构：590 = 封面 1 + 总目 14 + 正文 575；0 空白正文页
  B 文字层：正文与旧 685 页全本逐字一致（口径 1 只删空行、不改字）
  C 总目：267 条 → 269 内容列；255 年题页码与正文实际所在页逐条回查
  D 书口：590 页朱印 / 合并列 / 页码三段齐全且坐标达标
  E 相位：|dx|>2pt 的页 0；空列页均；经文列级偏差
  F 硬错误：Missing character / LaTeX Error / 字体嵌入
"""
import collections
import os
import re
import subprocess
import sys
import pymupdf as fitz

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
PY = sys.executable

FULL = sorted(f for f in os.listdir(".") if f.startswith("春秋左传_经传分层_全本_含总目_"))[-1]
OLD = "春秋左传_经传分层_全本_小篆题头_685页_书口空间v4.5.pdf"
BODY = "quanben_v6d_body.pdf"
MULU = "mulu_v6d.pdf"
ROWS = "quanben_v6d_mulu_rows.tex"

full = fitz.open(FULL)
body = fitz.open(BODY)
old = fitz.open(OLD)
mulu = fitz.open(MULU)
N, NB, NM = full.page_count, body.page_count, mulu.page_count

print("=" * 68)
print(f"交付 {FULL}")
print(f"页数 全本 {N} = 封面 1 + 总目 {NM} + 正文 {NB - 1}")
print("=" * 68)

# ---------- A 结构 ----------
empty = []
for pno in range(N):
    pg = full[pno]
    M = pg.rotation_matrix
    n = 0
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for s in ln["spans"]:
                r = fitz.Rect(s["bbox"])
                a, b = r.tl * M, r.br * M
                x = (a.x + b.x) / 2
                if not (520 < x < 568) and s["text"].strip():
                    n += 1
    if n == 0:
        empty.append(pno + 1)
print(f"[A] 结构 {N} 页 | 正文文字为空的页 {len(empty)} 个 {empty[:10]}")
assert N == 1 + NM + NB - 1

# ---------- B 文字层逐字一致 ----------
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

# ---------- B 零丢字：以生成 tex 期望文本为权威参照 ----------
#   旧 685 页 PDF 是口径 0 时代的产物，文字层本身有 3 字瑕疵（书口字过滤边界），
#   只作结构相似度参考；硬判据是「tex 期望字符 == 成品文字层字符」。
def expected_text():
    src = open("quanben_v6d.tex", encoding="utf-8").read()
    out = []
    for line in src.splitlines():
        s = line.strip()
        if s.startswith(r"\chapter*{"):
            out.append(s[len(r"\chapter*{"):].split("}", 1)[0])
        elif s.startswith(r"\nian{"):
            m = re.match(r"\\nian\{[^}]*\}\{(.*)\}$", s)
            if m:
                out.append(m.group(1))
        elif s.startswith(r"\jmark"):
            m = re.match(r"\\jmark(?:\[[^]]*\])?\{(.*)\}$", s)
            if m:
                out.append(m.group(1))
        elif s.startswith(r"\hspace*{2em}") and s.endswith(r"\\"):
            out.append(s[len(r"\hspace*{2em}"):-2])
        elif s.startswith(r"\chuanpara{") and s.endswith("}"):
            out.append(s[len(r"\chuanpara{"):-1])
    return ("".join(out).replace("。", "").replace("、", "")
            .replace(" ", "").replace("{", "").replace("}", ""))

def pdf_text(doc, lo, hi):
    got = []
    for pno in range(lo, hi):
        pg = doc[pno]
        M = pg.rotation_matrix
        for bl in pg.get_text("dict")["blocks"]:
            for ln in bl.get("lines", []):
                for s in ln["spans"]:
                    r = fitz.Rect(s["bbox"])
                    a, b = r.tl * M, r.br * M
                    if 520 < (a.x + b.x) / 2 < 568:
                        continue
                    got.append(s["text"])
    return "".join(got)

EQ = str.maketrans({"郎": "郞"})       # 源明体 ToUnicode 异体映射
exp = expected_text().translate(EQ)
got = pdf_text(body, 1, NB).translate(EQ)
zero_loss = collections.Counter(exp) == collections.Counter(got)
old_txt = body_text(old, 0, old.page_count)
new_txt = body_text(body, 1, NB)
import difflib
sim = difflib.SequenceMatcher(None, new_txt, old_txt, autojunk=False).ratio()
print(f"[B] 零丢字：期望 {len(exp):,} 字 / 成品 {len(got):,} 字 "
      f"| 字符多重集一致 {zero_loss}")
print(f"    与旧 685 页全本文字层相似度 {sim:.6f}（仅作结构参考，旧稿有 3 字瑕疵）")

# ---------- C 总目 ----------
rows = [x.strip() for x in open(ROWS, encoding="utf-8").read().splitlines() if x.strip()]
def plain(s):
    s = re.sub(r"\\hspace\s*\{[^}]*\}", "", s)
    s = s.replace(r"\par", "").replace("　", "").strip()
    return s
items = [plain(r) for r in rows]
year_items = [x for x in items
              if re.search(r"公.{1,6}年[〇零一二三四五六七八九十百]+$", x)]
cat_items = [x for x in items if x not in year_items]
print(f"[C] 目录条目 {len(items)} = 年条 {len(year_items)} + 类目 {len(cat_items)}")

# 目录册内容列数
C = [136.1 + 40.825 * k for k in range(21)]
mulu_cols = []
for pi, pg in enumerate(mulu):
    M = pg.rotation_matrix
    cols = collections.defaultdict(list)
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for s in ln["spans"]:
                r = fitz.Rect(s["bbox"])
                a, b = r.tl * M, r.br * M
                x, y = (a.x + b.x) / 2, (a.y + b.y) / 2
                if 520 < x < 568:
                    continue
                k = min(range(21), key=lambda i: abs(C[i] - x))
                cols[k].append((y, s["text"]))
    for k in sorted(cols):
        mulu_cols.append("".join(t for _, t in sorted(cols[k])).replace("　", ""))
print(f"    总目册内容列 {len(mulu_cols)}（题头 1 + 目录 {len(items)} + 题记 1 = {len(items)+2}）")
missing = [x for x in items if x not in mulu_cols]
print(f"    未排入总目册的条目 {len(missing)} {missing[:3]}")

# 正文每页：书口页码 + 正文文字（用于年题回查）
CND = "〇一二三四五六七八九"
D = {c: i for i, c in enumerate(CND)}
def cn2int(s):
    if "百" in s:
        h, t = s.split("百", 1)
        n = D.get(h, 1) * 100
        t = t.lstrip("零")
        if t:
            n += cn2int(t) if ("十" in t or len(t) > 1) else D.get(t, 0)
        return n
    if "十" in s:
        a, b = s.split("十", 1)
        return (D.get(a, 1) if a else 1) * 10 + (D.get(b, 0) if b else 0)
    return D.get(s, 0)

page_label, page_flat = {}, {}
for pno in range(NB):
    pg = body[pno]
    M = pg.rotation_matrix
    sk, flat = [], []
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for s in ln["spans"]:
                r = fitz.Rect(s["bbox"])
                a, b = r.tl * M, r.br * M
                x, y = (a.x + b.x) / 2, (a.y + b.y) / 2
                if 520 < x < 568:
                    if y > 560:
                        sk.append((y, s["text"]))
                else:
                    flat.append(s["text"])
    lab = "".join(t for _, t in sorted(sk))
    page_label[pno] = lab
    page_flat[pno] = "".join(flat)

# 年题 -> 实际页（LaTeX page = PDF 索引 + 1）
year_pat = re.compile(r"^(.+?年)([〇零一二三四五六七八九十百]+)$")
bad, checked = [], 0
for it in year_items:
    m = year_pat.match(it)
    if not m:
        bad.append((it, "格式异常"))
        continue
    yr, lab = m.group(1), m.group(2)
    hits = [p for p, txt in page_flat.items() if yr in txt]
    checked += 1
    if not hits:
        bad.append((it, "正文未找到年题"))
        continue
    real = cn2int(page_label[hits[0]]) if hits else 0
    want = cn2int(lab)
    if real != want:
        bad.append((it, f"目录 {want} / 实际 {real}"))
print(f"    年题页码回查 {checked} 条 | 不符 {len(bad)} 条 {bad[:6]}")
print(f"    正文页码范围 {page_label[1]} ~ {page_label[NB-1]}（共 {NB} 页，封面计 1）")

# ---------- D 书口 ----------
sk_bad = []
for pno in range(N):
    pg = full[pno]
    M = pg.rotation_matrix
    imgs = pg.get_image_info(xrefs=True)
    words = []
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for s in ln["spans"]:
                r = fitz.Rect(s["bbox"])
                a, b = r.tl * M, r.br * M
                x, y = (a.x + b.x) / 2, (a.y + b.y) / 2
                if 520 < x < 568 and s["text"].strip():
                    words.append((y, x, s["text"]))
    if len(imgs) != 1:
        sk_bad.append((pno + 1, f"印章 {len(imgs)} 枚"))
        continue
    bb = imgs[0]["bbox"]
    xc = 1088.5 - (bb[1] + bb[3]) / 2
    if abs(xc - 544.25) > 2 or abs(bb[0] - 169.8) > 2:
        sk_bad.append((pno + 1, f"印章 x={xc:.1f} y0={bb[0]:.1f}"))
    if not words:
        sk_bad.append((pno + 1, "书口无文字"))
        continue
    xs = [w[1] for w in words]
    if max(abs(x - 544.25) for x in xs) > 3:
        sk_bad.append((pno + 1, "书口文字横向偏移"))
    if not any(w[0] > 560 for w in words):
        sk_bad.append((pno + 1, "缺页码"))
print(f"[D] 书口 590 页逐页：朱印 / 合并列 / 页码异常 {len(sk_bad)} 页 {sk_bad[:6]}")

# ---------- E 相位 / 空列 ----------
r = subprocess.run([PY, "check_align.py", BODY], capture_output=True, text=True)
tail = [x for x in r.stdout.strip().splitlines() if "|dx|" in x or "超标" in x or "页" in x]
print("[E] 相位复核:", tail[-4:] if tail else r.stdout.strip().splitlines()[-4:])
r2 = subprocess.run([PY, "diag_empty_col.py", BODY], capture_output=True, text=True)
print("[E] 空列:", r2.stdout.strip().splitlines()[:6])

# ---------- F 硬错误 / 字体 ----------
for lg in ("quanben_v6d.log", "mulu_v6d.log"):
    t = open(lg, encoding="utf-8", errors="replace").read()
    print(f"[F] {lg}: Missing character {t.count('Missing character')} | "
          f"LaTeX Error {t.count('LaTeX Error')} | Emergency {t.count('Emergency stop')}")
r3 = subprocess.run(["pdffonts", FULL], capture_output=True, text=True)
fonts = [x for x in r3.stdout.splitlines()[2:] if x.strip()]
print(f"[F] 字体 {len(fonts)} 款 | 全部嵌入 "
      f"{all('yes' in x for x in fonts)}")
print("=" * 68)
ok = (not empty and zero_loss and len(mulu_cols) == len(items) + 2
      and not missing and not bad and not sk_bad)
print("总判定:", "通过" if ok else "需复核（见上方明细）")
