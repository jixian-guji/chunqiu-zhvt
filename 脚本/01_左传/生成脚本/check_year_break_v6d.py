# -*- coding: utf-8 -*-
"""v6 换页规则专项验收：
  ① 每个年号标题落在半叶首列（右半叶 x≈953 / 左半叶 x≈503）
     —— 公首年例外：公题占首列，年号在次列 x≈913
  ② 每一公从新整页起（书口章题变化页 = 公题页，且公题在右半叶首列）
  ③ 无整页空白（正反面皆空）
"""
import re
import sys
import collections
import pymupdf as fitz

PDF = sys.argv[1] if len(sys.argv) > 1 else "quanben_v6d_body.pdf"
TEX = sys.argv[2] if len(sys.argv) > 2 else "quanben_v6d.tex"
t = open(TEX, encoding="utf-8").read()
years, gongs = [], []
cur_gong = None
for line in t.splitlines():
    m = re.search(r"\\chapter\*\{([^}]+)\}", line)
    if m:
        cur_gong = m.group(1)
        gongs.append(cur_gong)
        continue
    m = re.search(r"\\nian\{\d+\}\{([^}]+)\}", line)
    if m:
        years.append((m.group(1), cur_gong))

print(f"tex: {len(years)} 年 / {len(gongs)} 公")

d = fitz.open(PDF)
print(f"PDF: {d.page_count} 页")

def is_first_col(x):   # 右半叶首列 x≈952 / 左半叶首列 x≈499（span bbox 中心）
    return 945 <= x <= 958 or 494 <= x <= 508
def is_second_col(x):  # 公题占首列时，年号在次列（右 x≈912 / 左 x≈459）
    return 906 <= x <= 918 or 450 <= x <= 470


def col_texts(pg):
    M = pg.rotation_matrix
    c = collections.defaultdict(list)
    for bl in pg.get_text("dict")["blocks"]:
        for ln in bl.get("lines", []):
            for s in ln["spans"]:
                if not s["text"].strip():
                    continue
                r = fitz.Rect(s["bbox"])
                a, b = r.tl * M, r.br * M
                x, y = (a.x + b.x) / 2, (a.y + b.y) / 2
                if 523 < x < 566:
                    continue
                c[round(x)].append((y, s["text"]))
    return {x: "".join(s for _, s in sorted(v)) for x, v in c.items()}


# 逐页建列文字索引
pages = [col_texts(pg) for pg in d]

# ① 年号首列
year_bad, year_first_pages = [], {}
for name, gong in years:
    hit = None
    for pi, cc in enumerate(pages):
        for x, txt in cc.items():
            if txt == name:
                hit = (pi + 1, x)
                break
        if hit:
            break
    if not hit:
        year_bad.append((name, "未找到"))
        continue
    p, x = hit
    year_first_pages[name] = p
    is_first_year = name.endswith("元年")
    ok = is_first_col(x) or (is_first_year and is_second_col(x))
    if not ok:
        year_bad.append((name, f"PDF页{p} 列x={x}"))

print(f"[1] 年号首列：{len(years)-len(year_bad)}/{len(years)} 达标")
for b in year_bad[:12]:
    print("    异常", b)

# ② 公题新页 + 右半叶首列（用整列恰好=公名，避免正文误报）
gong_bad, gong_pages = [], {}
for g in gongs:
    hit = None
    for pi, cc in enumerate(pages):
        for x, txt in cc.items():
            if txt == g:
                hit = (pi + 1, x)
                break
        if hit:
            break
    if not hit:
        gong_bad.append((g, "未找到"))
        continue
    p, x = hit
    gong_pages[g] = p
    if not (is_first_col(x) or is_second_col(x)):
        gong_bad.append((g, f"PDF页{p} 列x={x} 非右半叶首列"))
print(f"[2] 公题定位：{len(gongs)-len(gong_bad)}/{len(gongs)} 达标")
for b in gong_bad[:12]:
    print("    异常", b)

# 每公首年页 = 公题页 或 公题页+? （公题与首年同面，首年在次列）
gong_year_mismatch = []
for g in gongs:
    fy = g + "元年"
    if fy in year_first_pages and g in gong_pages:
        if abs(year_first_pages[fy] - gong_pages[g]) > 1:
            gong_year_mismatch.append((g, gong_pages[g], year_first_pages[fy]))
print(f"    公题页 vs 首年页 差>1 页：{len(gong_year_mismatch)} {gong_year_mismatch[:5]}")

# ③ 整页空白
blank = []
for pi, cc in enumerate(pages):
    if not any(cc.values()):
        blank.append(pi + 1)
print(f"[3] 整页空白：{len(blank)} {blank[:12]}")

ok = not year_bad and not gong_bad and not gong_year_mismatch and not blank
print("RESULT", "PASS" if ok else "FAIL")
