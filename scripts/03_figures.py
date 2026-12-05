#!/usr/bin/env python3
"""生成三幅图：议论比例（含 95% CI）、每万字密度、三类语境占比。"""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"
OUT = ROOT / "outputs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

for cand in ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
             "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"):
    if Path(cand).exists():
        font_manager.fontManager.addfont(cand)
plt.rcParams["font.family"] = ["Noto Serif CJK SC", "Noto Serif CJK TC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

C_ZHANG, C_LU = "#8c5a3c", "#3d5a80"


def wilson(k, n, z=1.96):
    if n == 0:
        return 0, 0
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0, center - half) * 100, min(1, center + half) * 100


def read(name):
    return list(csv.DictReader((TAB / name).open(encoding="utf-8-sig")))


def fig1():
    cells = read("qian_cells.csv")
    tests = {t["比较"]: t for t in read("qian_tests.csv")}
    labels, vals, err_lo, err_hi, colors = [], [], [], [], []
    for r in cells:
        k = int(round(float(r["议论%"]) / 100 * int(r["用例数"])))
        n = int(r["用例数"])
        lo, hi = wilson(k, n)
        labels.append(f"{r['作者']}·{r['文体']}")
        vals.append(float(r["议论%"]))
        err_lo.append(max(0, float(r["议论%"]) - lo))
        err_hi.append(max(0, hi - float(r["议论%"])))
        colors.append(C_ZHANG if r["作者"] == "张爱玲" else C_LU)
    fig, ax = plt.subplots(figsize=(6.4, 3.0), dpi=300)
    ax.bar(range(len(vals)), vals, color=colors, width=.58,
           yerr=[err_lo, err_hi], capsize=4, error_kw={"lw": .9, "ecolor": "#333"})
    for i, v in enumerate(vals):
        ax.text(i, v + err_hi[i] + 2.0, f"{v:.1f}%", ha="center", fontsize=9)
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels(labels, fontsize=9.5)
    ax.set_ylabel("「钱」窗口中出现议论词的比例（%）", fontsize=9.5)
    ax.set_ylim(0, max(vals) + max(err_hi) + 7)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    
    fig.tight_layout()
    fig.savefig(OUT / "fig1_argument_share.png")
    print("fig1 ok")
    print({k: (v["OR"], v["CI_low"], v["CI_high"]) for k, v in tests.items()})


def fig2():
    units = read("qian_units.csv")
    units = [u for u in units if int(u["用例数"]) >= 20]
    units.sort(key=lambda u: float(u["每万字"]))
    fig, ax = plt.subplots(figsize=(6.4, 3.7), dpi=300)
    ys = range(len(units))
    ax.barh(list(ys), [float(u["每万字"]) for u in units],
            color=[C_ZHANG if u["作者"] == "张爱玲" else C_LU for u in units], height=.6)
    ax.set_yticks(list(ys))
    ax.set_yticklabels([u["单元"].replace("张爱玲·", "张·").replace("鲁迅·", "鲁·") for u in units], fontsize=9)
    ax.set_xlabel("「钱」词族每万字出现次数", fontsize=9.5)
    for i, u in enumerate(units):
        ax.text(float(u["每万字"]) + .15, i, f"{u['每万字']}", va="center", fontsize=8.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    
    fig.tight_layout()
    fig.savefig(OUT / "fig2_density_units.png")
    print("fig2 ok")


def fig3():
    cells = read("qian_cells.csv")
    fig, ax = plt.subplots(figsize=(6.6, 3.4), dpi=300)
    groups = ["人称", "数目", "议论"]
    colors = ["#7f8c8d", "#c9a227", "#8c5a3c"]
    width = .24
    for j, (g, c) in enumerate(zip(groups, colors)):
        xs = [i + (j - 1) * width for i in range(len(cells))]
        ax.bar(xs, [float(r[f"{g}%"]) for r in cells], width=width * .92, color=c, label=g)
    ax.set_xticks(range(len(cells)))
    ax.set_xticklabels([f"{r['作者']}·{r['文体']}" for r in cells], fontsize=9.5)
    ax.set_ylabel("窗口命中比例（%，可重叠）", fontsize=9.5)
    ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper right")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    
    fig.tight_layout()
    fig.savefig(OUT / "fig3_context_mix.png")
    print("fig3 ok")


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
