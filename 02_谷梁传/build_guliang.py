#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋谷梁传》经传分层试排生成器
底本：春秋谷梁传.txt（谷梁赤，[周]）
结构：12 公 → 年 → (经XN)经文 + (传)传文问答
版式：复用 zhvt-jingchuan-quanben 技能导言（经大字 / 传棕色小字仿宋 / 反白题头 / 书口钤印）
"""
import os, re, sys

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
SRC = os.path.join(W, "春秋谷梁传.txt")  # 自包含：底本随包携带
GONGS = ["隐公","桓公","庄公","闵公","僖公","文公","宣公","成公","襄公","昭公","定公","哀公"]
LIMIT_GONGS = int(sys.argv[1]) if len(sys.argv) > 1 else len(GONGS)  # 试排取前 N 公
OUT = "guliang.tex" if LIMIT_GONGS == len(GONGS) else f"guliang_{LIMIT_GONGS}gong.tex"

# ---------- 1. 解析底本 ----------
raw = open(SRC, encoding="utf-8-sig", errors="replace").read()
lines = [l.strip().replace("\u3000", "") for l in raw.splitlines()]

# 去掉书名、空行、开头 12 公年份目录区（形如「隐公（元年～十一年）」）
lines = [l for l in lines if l
         and not l.startswith("春秋谷梁传")
         and not re.match(r'^[' + ''.join(g[0] for g in GONGS) + r']公（元年～', l)]

CN = "零一二三四五六七八九十百"
YNUM = "元有" + CN   # 年号含「元年」「十有一年」
# 年题行：GONG（经NN）X年 —— 年题与首条经文同行
YEAR_RE = re.compile(r'^(' + '|'.join(GONGS) + r')（经([' + CN + r']+)[' + CN + r']*）([' + YNUM + r']+)年')
# 公章节行（另一种：公羊传X公）已在上面过滤为章题
# 经条编号： （经XN）
JING_ID = re.compile(r'（经([' + CN + r']+)([' + CN + r']+)）')
CHUAN = "（传）"

# 结构：gong -> [ {'year':年号,'items':[(kind,text)...]} ]
books = []
cur_gong = None
cur_year = None
for ln in lines:
    m = YEAR_RE.match(ln)
    if m:
        gong, _, year = m.group(1), m.group(2), m.group(3)
        if gong != cur_gong:
            cur_gong = gong
            books.append({"gong": gong, "years": []})
        cur_year = {"year": year, "items": []}
        books[-1]["years"].append(cur_year)
        # 去掉年题前缀，剩余部分继续按经条解析
        ln = ln[m.end():]
        if not ln:
            continue
    if cur_year is None:
        continue
    # 分割一行内的多个片段：(经XN)经文 (传)传文 混排
    # 用正则找所有 （经..） 或 （传） 的位置
    marks = []
    for mm in JING_ID.finditer(ln):
        marks.append((mm.start(), "jing", mm.end(), mm.group(0)))
    for mm in re.finditer(re.escape(CHUAN), ln):
        marks.append((mm.start(), "chuan", mm.end(), mm.group(0)))
    marks.sort()
    if not marks:
        # 无标记行：年初（首条经文，如「元年春，王正月。」）→ 作为经文首条
        # 否则为续行，接在上一条后面
        if cur_year["items"]:
            k, txt = cur_year["items"][-1]
            cur_year["items"][-1] = (k, txt + ln)
        else:
            cur_year["items"].append(("jing", ln))
        continue
    # 第一个标记之前的裸经文（如「春，公会戎于潜。」在（经二二）之前）
    if marks[0][0] > 0:
        prefix = ln[:marks[0][0]].strip()
        if prefix:
            if cur_year["items"]:
                k, txt = cur_year["items"][-1]
                cur_year["items"][-1] = (k, txt + prefix)
            else:
                cur_year["items"].append(("jing", prefix))
    for i, (st, kind, en, tag) in enumerate(marks):
        end = marks[i+1][0] if i+1 < len(marks) else len(ln)
        seg = ln[en:end].strip()
        if not seg:
            continue
        if kind == "jing":
            cur_year["items"].append(("jing", seg))
        else:
            cur_year["items"].append(("chuan", seg))

books = books[:LIMIT_GONGS]
n_years = sum(len(b["years"]) for b in books)
n_jing = sum(1 for b in books for y in b["years"] for k,_ in y["items"] if k=="jing")
n_chuan = sum(1 for b in books for y in b["years"] for k,_ in y["items"] if k=="chuan")
chuan_chars = sum(len(t) for b in books for y in b["years"] for k,t in y["items"] if k=="chuan")
jing_chars = sum(len(t) for b in books for y in b["years"] for k,t in y["items"] if k=="jing")
print(f"解析: {len(books)}公 / {n_years}年 / 经{n_jing}条({jing_chars}字) / 传{n_chuan}条({chuan_chars}字)")

# ---------- 2. 生成 tex（导言照抄左传成品） ----------
REF = os.path.join(W, "导言母本_quanben_v6d.tex")  # 自包含：导言模板随包携带
ref = open(REF, encoding="utf-8").read()
preamble = ref[:ref.index(r"\title{春秋左传}")]
preamble = preamble.replace("shukou title chars = 4,", "shukou title chars = 4,")  # noop safeguard
# 书名/作者/署名替换
preamble = preamble.replace("\\title{春秋左传}[春秋左傳]", "\\title{春秋谷梁传}[春秋谷梁傳]")
preamble = preamble.replace("\\author{春秋左氏传}", "\\author{谷梁传}")

body = []
body.append(preamble)
body.append(r"\title{春秋谷梁传}[春秋谷梁傳]")
body.append(r"\author{春秋谷梁傳}")
body.append(r"\maker{闲叟漫记·重制}")
body.append("")
# chapter 重定义（照抄，含公换页分支）
chap = ref[ref.index(r"\ExplSyntaxOn"+chr(10)+r"\RenewDocumentCommand \chapter"):ref.index(r"\begin{document}")]
body.append(chap)
body.append(r"\begin{document}")
body.append(r"\maketitle")

for gong in books:
    body.append(r"\chapter*{" + gong["gong"] + "}")
    body.append("")
    for yi, y in enumerate(gong["years"]):
        if yi > 0:
            body.append(r"\newpage")   # 每年换下一叶
        body.append(r"\nian{8}{" + gong["gong"] + y["year"] + "年}")
        body.append("")
        # 题头：经
        body.append(r"\vskip 20.4pt")
        body.append(r"\jmark{经}")
        body.append("")
        for k, txt in y["items"]:
            if k == "jing":
                # 经文：大字，每行一条；标点保留原样
                body.append(r"\hspace*{2em}" + txt + r"\\")
            else:
                pass
        body.append("")
        # 传文（若有）
        if any(k=="chuan" for k,_ in y["items"]):
            body.append(r"\jmark[-20pt]{传}")
            body.append(r"\vskip 20.4pt")
            for k, txt in y["items"]:
                if k == "chuan":
                    body.append(r"\chuanpara{" + txt + "}")
            body.append("")
body.append(r"\end{document}")

open(OUT, "w", encoding="utf-8").write("\n".join(body) + "\n")
print("已写出", OUT)
