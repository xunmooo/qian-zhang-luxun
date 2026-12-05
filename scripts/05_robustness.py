#!/usr/bin/env python3
"""穩健性與可複現性檢驗：
1. 10／20／30 字窗口敏感性；
2. 以「篇／段」為聚類單位的 bootstrap 置信區間（詞例非獨立）；
3. 以聚類 bootstrap 檢驗作者×文體交互作用（文體效應之比）；
4. 引號成對數統計（對話比例的依據）；
5. 輸入檔案 sha256 與運行環境版本。
輸出：outputs/tables/qian_window_sensitivity.csv、qian_cluster_bootstrap.csv、
      qian_quotes.csv、qian_run_env.txt
"""
import csv
import hashlib
import json
import platform
import random
import re
import sys
from collections import defaultdict
from importlib import import_module
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "tables"
sys.path.insert(0, str(ROOT / "scripts"))
st = import_module("02_stats")


def rows_by_cell(recs):
    return {(a, g): [x for x in recs if x["author"] == a and x["genre"] == g]
            for a in ("张爱玲", "鲁迅") for g in ("议论", "叙事")}


def orv(a, b, c, d):
    return (a * d) / (b * c)


def table(x1, x0):
    """x1, x0：兩個詞例列表；回傳 a,b,c,d（議論窗／非議論窗）。"""
    a = sum(x["议论"] for x in x1); b = len(x1) - a
    c = sum(x["议论"] for x in x0); d = len(x0) - c
    return a, b, c, d


COMPARISONS = [
    ("张爱玲：议论体 vs 叙事体", ("张爱玲", "议论"), ("张爱玲", "叙事")),
    ("鲁迅：议论体 vs 叙事体", ("鲁迅", "议论"), ("鲁迅", "叙事")),
    ("议论体：张爱玲 vs 鲁迅", ("张爱玲", "议论"), ("鲁迅", "议论")),
    ("叙事体：张爱玲 vs 鲁迅", ("张爱玲", "叙事"), ("鲁迅", "叙事")),
]


def all_recs(window=None):
    rows = st.load("zhang") + st.load("luxun")
    recs = []
    for r in rows:
        text = r["text"]
        for s, e, form in st.tokens(text):
            flags, _ = st.classify(text, s, e, window)
            recs.append({"author": r["author"], "genre": r["genre"], "pid": r["pid"],
                         "议论": int(flags["议论"]), "form": form})
    return recs


def window_sensitivity():
    out = []
    for w in (10, 20, 30):
        cells = rows_by_cell(all_recs(w))
        for name, k1, k0 in COMPARISONS:
            a, b, c, d = table(cells[k1], cells[k0])
            lo, hi = st.or_ci(a, b, c, d)[1:]
            out.append({"窗口": w, "比较": name, "OR": round(orv(a, b, c, d), 2),
                        "CI_low": round(lo, 2), "CI_high": round(hi, 2)})
    pd.DataFrame(out).to_csv(OUT / "qian_window_sensitivity.csv", index=False, encoding="utf-8-sig")
    return pd.DataFrame(out)


def cluster_bootstrap(recs, reps=1000, seed=20261204):
    rng = random.Random(seed)
    cells = rows_by_cell(recs)
    out = []
    for name, k1, k0 in COMPARISONS:
        def clusters(xs):
            g = defaultdict(list)
            for x in xs:
                g[x["pid"]].append(x)
            return list(g.values())
        c1, c0 = clusters(cells[k1]), clusters(cells[k0])
        point = orv(*table(cells[k1], cells[k0]))
        vals = []
        for _ in range(reps):
            s1 = [x for cl in rng.choices(c1, k=len(c1)) for x in cl]
            s0 = [x for cl in rng.choices(c0, k=len(c0)) for x in cl]
            a, b, c, d = table(s1, s0)
            if 0 in (a, b, c, d):
                continue
            vals.append(orv(a, b, c, d))
        out.append({"比较": name, "OR": round(point, 2),
                    "boot_low": round(float(np.percentile(vals, 2.5)), 2),
                    "boot_high": round(float(np.percentile(vals, 97.5)), 2),
                    "聚类数_格1": len(c1), "聚类数_格2": len(c0), "reps": len(vals)})
    df = pd.DataFrame(out)
    df.to_csv(OUT / "qian_cluster_bootstrap.csv", index=False, encoding="utf-8-sig")
    return df


def interaction_bootstrap(recs, reps=1000, seed=20261204):
    """作者×文體交互：以聚類 bootstrap 檢驗「張的文體 OR」與「魯的文體 OR」之比。
    """
    rng = random.Random(seed)
    cells = rows_by_cell(recs)
    def clusters(xs):
        g = defaultdict(list)
        for x in xs:
            g[x["pid"]].append(x)
        return list(g.values())
    cl = {k: clusters(v) for k, v in cells.items()}
    def resample(k):
        return [x for c in rng.choices(cl[k], k=len(cl[k])) for x in c]
    vals = []
    for _ in range(reps):
        zo, zn = resample(("张爱玲", "议论")), resample(("张爱玲", "叙事"))
        lo, ln = resample(("鲁迅", "议论")), resample(("鲁迅", "叙事"))
        a, b, c, d = table(zo, zn); o1 = orv(a, b, c, d) if 0 not in (a, b, c, d) else None
        a, b, c, d = table(lo, ln); o2 = orv(a, b, c, d) if 0 not in (a, b, c, d) else None
        if o1 and o2:
            vals.append(o1 / o2)
    rows = [{"交互项": "文体效应(张)/文体效应(鲁)", "比值": round(orv(*table(cells[("张爱玲", "议论")], cells[("张爱玲", "叙事")])) / orv(*table(cells[("鲁迅", "议论")], cells[("鲁迅", "叙事")])), 2),
             "boot_low": round(float(np.percentile(vals, 2.5)), 2),
             "boot_high": round(float(np.percentile(vals, 97.5)), 2), "reps": len(vals)}]
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "qian_interaction.csv", index=False, encoding="utf-8-sig")
    return df


def quote_balance():
    out = []
    zp = ROOT / "data/raw/张爱玲全集.txt"
    if zp.exists():
        t = zp.read_text(encoding="utf-8", errors="ignore")
        out.append({"语料": "张爱玲全集", "左引号“": t.count("“"), "右引号”": t.count("”"),
                    "「": t.count("「"), "」": t.count("」"), "不成对(约)": abs(t.count("“") - t.count("”"))})
    s = json.dumps(json.load(open(ROOT / "data/raw/luxun.json", encoding="utf-8")), ensure_ascii=False)
    out.append({"语料": "鲁迅语料", "左引号“": s.count("“"), "右引号”": s.count("”"),
                "「": s.count("「"), "」": s.count("」"), "不成对(约)": abs(s.count("“") - s.count("”"))})
    pd.DataFrame(out).to_csv(OUT / "qian_quotes.csv", index=False, encoding="utf-8-sig")
    return pd.DataFrame(out)


def run_env():
    lines = [f"python {platform.python_version()}"]
    for mod in ("pandas", "numpy", "statsmodels", "jieba", "qhchina"):
        try:
            m = import_module(mod)
            lines.append(f"{mod} {getattr(m, '__version__', '?')}")
        except Exception:
            lines.append(f"{mod} (not installed)")
    for f in ("data/raw/张爱玲全集.txt", "data/raw/luxun.json",
              "data/processed/zhang.jsonl", "data/processed/luxun.jsonl",
              "data/lexicon/qian_lexicon.json"):
        p = ROOT / f
        if p.exists():
            lines.append(f"sha256 {hashlib.sha256(p.read_bytes()).hexdigest()}  {f}")
    (OUT / "qian_run_env.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


if __name__ == "__main__":
    ws = window_sensitivity()
    print(ws.pivot(index="比较", columns="窗口", values="OR"))
    recs = all_recs(20)
    print(cluster_bootstrap(recs).to_string(index=False))
    print(interaction_bootstrap(recs).to_string(index=False))
    print(quote_balance().to_string(index=False))
    print("\n".join(run_env()))
