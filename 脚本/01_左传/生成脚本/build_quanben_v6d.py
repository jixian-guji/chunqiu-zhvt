#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""《春秋左传》全本 v6 · 五件套（年换半叶 + 公换整页）+ 目录数据

四件套（均为 20 页样张已验收口径）：
  ① 口径 1：build_jingchuan_v4.py 传文段后不写空行（已固化）
  ② 封面：\maketitle，与《史记·五帝本纪》标题叶同构
  ③ 书口 v2：书名 + 章题合并到鱼尾之下，title 框放 7×33.8mm 朱印
     （shukou title chars=4 / page number chars=7，title_down=0pt
       chapter_down=0pt，seal_up=9.1pt）
  ④ 经文归中：成品层 fix_jing_center.py（在本脚本之后跑）

目录数据（本脚本新增，不影响版面）：
  · \nian 行内挂 \mulurow，把「年题 + 当前页中文页码」写进独立目录流 .cqmulu
  · \chapter* 行内挂 \mulurowcat，写十二公类目行
  · 用独立扩展名 cqmulu，避开 \@starttoc{toc} 第二遍清空 .toc 的史记老坑
  · 第二遍编译产物 quanben_v6d.cqmulu 即 267 条目录，build_mulu.py 消费

编译必须扩容池：xelatex -cnf-line="pool_size=12000000"（510 枚 TikZ 题头）
"""
import os
import re
import shutil
import subprocess
import sys

W = os.path.dirname(os.path.abspath(__file__))
os.chdir(W)
PY = sys.executable
JOB = "quanben_v6d"
BASE = JOB + "_base.tex"
OUT = JOB + ".tex"

# 与 20 页样张终稿完全一致
PILOT = "--pilot" in sys.argv
YEARS = 12 if PILOT else 255
if PILOT:
    JOB += "_pilot"
    BASE = JOB + "_base.tex"
    OUT = JOB + ".tex"
TITLE_DOWN = "0pt"
CHAPTER_DOWN = "0pt"
SEAL_UP = "9.1pt"

SEAL_SRC = (r"C:/Users/Administrator/WorkBuddy/2026-09-26-14-58-21/"
            r"_移动前备份_20261114_113749/史记定稿/yshs.png")
if not os.path.exists(SEAL_SRC):
    SEAL_SRC = r"C:/Users/Administrator/WorkBuddy/2026-09-26-14-58-21/史记/yshs.png"
assert os.path.exists(SEAL_SRC), "找不到 yshs.png"
shutil.copy2(SEAL_SRC, "yshs.png")

# ---- 1. 基础 tex（口径 1 已固化） ----
subprocess.run([PY, "build_jingchuan_v4.py", "--years", str(YEARS),
                "--out", BASE], check=True)
t = open(BASE, encoding="utf-8").read()

# ---- 2. 书口空间配额：title 6→4，省 2 字给 chapter（合并列 7 字位） ----
SET = "  line chars = 21,"
assert SET in t
t = t.replace(SET, SET + "\n  shukou title chars = 4,"
              "\n  shukou page number chars = 7,", 1)

# ---- 3. title / chapter 列内位移旋钮（样张终稿 0pt / 0pt） ----
t = re.sub(r"\\dim_set:Nn \\l__cq_title_down_dim \{[^}]*\}",
           lambda m: "\\dim_set:Nn \\l__cq_title_down_dim { " + TITLE_DOWN + " }",
           t, count=1)
t = re.sub(r"\\dim_set:Nn \\l__cq_chapter_down_dim \{[^}]*\}",
           lambda m: "\\dim_set:Nn \\l__cq_chapter_down_dim { " + CHAPTER_DOWN + " }",
           t, count=1)

# ---- 4. 书口三段内容覆写（照《史记·十二本纪》） ----
SHUKOU = r"""\ExplSyntaxOn
\cs_set_protected:Nn \__zhvt_set_shukou_content: {
  % ① 鱼尾之上：title 框留空书名，嵌《史记》同款朱印（7mm × 33.8mm）
  \setstaticcontents * { title } {
    \vbox_to_ht:nn { \l__zhvt_baseline_skip_dim } {
      \vskip @@SEALUP@@
      \hbox_to_wd:nn { \l__zhvt_shukou_title_height_dim } {
        \hfil
        \rotatebox [ origin = c ] { 90 } {
          \includegraphics [ width = 7mm , height = 33.8mm ] { yshs.png }
        }
        \hfil
      }
    }
  }
  % ② 鱼尾之下：书名 + 章题合并为同一列
  \setdynamiccontents * { chapter } {
    \shukoufont \fontsize { 21.6 } { \l__zhvt_baseline_skip_dim } \selectfont
    \hbox to \l__zhvt_shukou_chapter_title_height_dim {
      \l__zhvt_title_str \quad
      { \fontsize { 23.4 } { \l__zhvt_baseline_skip_dim } \selectfont
        \l__zhvt_chapter_title_tl }
      \hfil
    }
  }
  % ③ 页码：v4.5 原样
  \setdynamiccontents * { page~number } {
    \shukoufont \fontsize { 21.6 } { \l__zhvt_baseline_skip_dim } \selectfont
    \quad \zhnum { page }
  }
}
\ExplSyntaxOff
""".replace("@@SEALUP@@", SEAL_UP)
t, n = re.subn(
    r"\\ExplSyntaxOn\n\\cs_set_protected:Nn \\__zhvt_set_shukou_content: \{.*?\n\}\n\\ExplSyntaxOff",
    lambda m: SHUKOU.rstrip("\n"), t, count=1, flags=re.S)
assert n == 1, "书口覆写段落未匹配"

# ---- 5. 全本适配：\chapter 用 \newpage（消除分卷空白筒子页）+ 卦爻字符类 ----
CH_REDEF = r"""\ExplSyntaxOn
\RenewDocumentCommand \chapter { s o m o } {%
    \int_compare:nNnTF { \value{thisframe} } = { 2 }      { \typeout{XXP-back-2newpage p=\thepage}\newpage\newpage }      { \clearpage }
    \tl_set:Nn \l_tmpa_tl { #3 }
    \IfValueTF { #2 }
      { \tl_set:Nn \l__zhvt_chapter_title_tl { #2 } }
      { \tl_set_eq:NN \l__zhvt_chapter_title_tl \l_tmpa_tl }
    \IfBooleanF { #1 }
      {
        \refstepcounter { chapter }
        \tl_put_right:Nn \l_tmpa_tl { 第\zhnum { chapter } }
        \tl_if_blank:nTF { #2 } { }
          { \tl_put_right:Nn \l__zhvt_chapter_title_tl { 第\zhnum { chapter } } }
      }
    \tl_set:Nn \l_tmpb_tl {%
        \par \hspace { \int_use:N \l__zhvt_chapter_indent_int em}
        \l_tmpa_tl
    }%
    \addtocontents { toc } { \l_tmpb_tl }%
    \skip_horizontal:n
      { \l__zhvt_font_size_dim * \l__zhvt_chapter_indent_int }
    \l_tmpa_tl
    \IfNoValueF { #4 } { \jiazhu { #4 } }
    \par
    \thispagestyle { empty }
}
\ExplSyntaxOff
"""
ROMAN = r'\xeCJKDeclareCharClass{CJK}{"2170->"217F}'
DOC = r"\begin{document}"
assert DOC in t
t = t.replace(DOC, CH_REDEF + "\n" + ROMAN + "\n" + DOC, 1)

# ---- 5b. 年换半叶：每个年题前插入 \newpage，公首年除外（由 \clearpage 负责） ----
lines = t.splitlines(keepends=True)
out_lines = []
seen_year_in_gong = False
n_yearbreak = 0
for line in lines:
    if r"\chapter*" in line:
        seen_year_in_gong = False
    if re.search(r"\\nian\{\d+\}\{", line):
        if seen_year_in_gong:
            indent = re.match(r"\s*", line).group(0)
            out_lines.append(indent + r"\newpage" + "\n")
            n_yearbreak += 1
        seen_year_in_gong = True
    out_lines.append(line)
t = "".join(out_lines)
print(f"年换半叶插入 \\newpage 共 {n_yearbreak} 处（年数 - 公首年数）")
assert n_yearbreak == (10 if PILOT else 243), f"年换叶数量异常 {n_yearbreak}"

t = t.replace(r"\usepackage{tikz}",
              r"\usepackage{tikz}" + "\n" + r"\usepackage{graphicx}", 1)

# ---- 6. 目录数据：\nian / \chapter* 行内写独立 cqmulu 流 ----
#   ★ \mulurow 必须挂在 \nian 的同一 TeX 行内：\addtocontents 是 \write whatsit，
#     独立成行会在竖排列里多出水平 material（史记 \label 铁律同理）。
NIAN_OLD = r"""\newcommand{\nian}[2]{%
  \par\noindent\hspace*{#1em}\zhvph #2\par
}"""
NIAN_NEW = r"""\ExplSyntaxOn
% 目录年条：名称补到 8 字位（全角空格），后接 1.5em 间隔与中文页码
\NewDocumentCommand { \mulurow } { m }
  {
    \tl_set:Nx \l_tmpa_tl { \zhnum { page } }
    \tl_set:Nn \l_tmpb_tl { #1 }
    \int_step_inline:nn { 8 - \str_count:n { #1 } }
      { \tl_put_right:Nn \l_tmpb_tl { 　 } }
    \addtocontents { cqmulu }
      { \par \hspace { 3.5em } \l_tmpb_tl \hspace { 1.5em } \l_tmpa_tl }
  }
% 目录类目：十二公分隔行，不带页码
\NewDocumentCommand { \mulurowcat } { m }
  { \addtocontents { cqmulu } { \par \hspace { 3.5em } #1 } }
\ExplSyntaxOff

\newcommand{\nian}[2]{%
  \par\noindent\hspace*{#1em}\zhvph #2\mulurow{#2}\par
}"""
assert NIAN_OLD in t, "\nian 定义未匹配"
t = t.replace(NIAN_OLD, NIAN_NEW, 1)

GONG_YEARS = [("隐公", 11), ("桓公", 18), ("庄公", 32), ("闵公", 2),
              ("僖公", 33), ("文公", 18), ("宣公", 18), ("成公", 18),
              ("襄公", 31), ("昭公", 32), ("定公", 15), ("哀公", 27)]
CND = "〇一二三四五六七八九"


def cn_num(n):
    if n < 10:
        return CND[n]
    if n < 20:
        return "十" + (CND[n % 10] if n % 10 else "")
    return CND[n // 10] + "十" + (CND[n % 10] if n % 10 else "")


GY = dict(GONG_YEARS)
cat_count = [0]


def add_cat(m):
    g = m.group(1)
    assert g in GY, f"未知公名 {g}"
    cat_count[0] += 1
    return (rf"\chapter*{{{g}}}\mulurowcat{{{g}　凡{cn_num(GY[g])}年}}")


t, ncat = re.subn(r"\\chapter\*\{([^}]+)\}", add_cat, t)
assert ncat == (2 if PILOT else 12), f"章题数异常 {ncat}"

# ---- 7. 封面 ----
t = t.replace(DOC, DOC + "\n" + r"\maketitle", 1)

# ---- 8. PUA 等价映射（底本一字不动） ----
for k, v in {"\ue16e": "槩", "\ue859": "鰌"}.items():
    if k in t:
        print(f"[PUA] {ord(k):#x} -> {v}  共 {t.count(k)} 处")
        t = t.replace(k, v)

open(OUT, "w", encoding="utf-8").write(t)
print(f"已生成 {OUT}｜{YEARS} 年｜十二公 {ncat}｜目录流 cqmulu｜"
      f"title_down={TITLE_DOWN} chapter_down={CHAPTER_DOWN} seal_up={SEAL_UP}")

# ---- 9. 两遍编译（扩容池） ----
CMD = ["xelatex", "-cnf-line=pool_size=12000000",
       "-interaction=nonstopmode", "-halt-on-error",
       f"-jobname={JOB}", OUT]
for i in (1, 2):
    r = subprocess.run(CMD, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    print(f"  第 {i} 遍编译 code={r.returncode}", flush=True)
    if r.returncode:
        print(open(JOB + ".log", encoding="utf-8", errors="replace").read()[-4000:])
        sys.exit(1)

# ---- 10. 目录数据落盘 ----
#   \addtocontents 会把 \@writefile{cqmulu}{...} 写进 .aux；自定义扩展名没有
#   tf@cqmulu 写流，LaTeX 不会自动开 .cqmulu（也不会 \@input 回排正文，正合我意）。
#   直接从第二遍 .aux 提取即可，页码已是展开后的中文数字。
AUX = JOB + ".aux"
assert os.path.exists(AUX), "aux 未生成"
pat = re.compile(r"^\\@writefile\{cqmulu\}\{(.*)\}\s*$")
rows = []
for line in open(AUX, encoding="utf-8"):
    m = pat.match(line.rstrip("\n"))
    if m:
        rows.append(m.group(1))
print(f"目录数据 {AUX}：{len(rows)} 行（预期 {YEARS + ncat}）")
assert len(rows) == YEARS + ncat, "目录条数不符"
open(JOB + "_mulu_rows.tex", "w", encoding="utf-8").write("\n".join(rows) + "\n")
print("  首 3 行:", rows[:3])
print("  末 3 行:", rows[-3:])
print("完成：", JOB + ".pdf")
