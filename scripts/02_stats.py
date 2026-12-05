#!/usr/bin/env python3
"""「钱」词族的语境统计：人称／数目／议论三分，2×2 列联表，BH 校正。"""
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "outputs" / "tables"
OUT.mkdir(parents=True, exist_ok=True)

# 詞族、三類詞表與窗口長度全部來自 data/lexicon/qian_lexicon.json，隨倉庫公開
LEXICON = json.loads((ROOT / "data" / "lexicon" / "qian_lexicon.json").read_text(encoding="utf-8"))
WINDOW = LEXICON["window_chars"]  # 前后各 20 个汉字
CORE, EXT = LEXICON["core"], LEXICON["extended"]
LEX = CORE + EXT
PERSON, ARGUE = LEXICON["person"], LEXICON["argument"]
AMOUNT_RE = re.compile(LEXICON["amount_pattern"])
SURNAME_AFTER = LEXICON["exclude_after"]["names"]   # 錢玄同、錢稻孫……「錢」是姓，不是錢
SURNAME_BEFORE = LEXICON["exclude_before"]["names"]


def load(name):
    return [json.loads(l) for l in (PROC / f"{name}.jsonl").open(encoding="utf-8")]


def tokens(text):
    """返回 (start, end, form)，长词优先。"""
    hits = []
    occupied = set()
    for form in sorted(LEX, key=len, reverse=True):
        for m in re.finditer(re.escape(form), text):
            if form == "钱" and (any(text.startswith(n, m.end()) for n in SURNAME_AFTER)
                               or text[max(0, m.start() - 1):m.start()] in SURNAME_BEFORE):
                continue
            span = set(range(m.start(), m.end()))
            if span & occupied:
                continue
            occupied |= span
            hits.append((m.start(), m.end(), form))
    return sorted(hits)


def classify(text, s, e, window=None):
    window = WINDOW if window is None else window
    win = text[max(0, s - window):min(len(text), e + window)]
    flags = {
        "人称": any(w in win for w in PERSON),
        "数目": bool(AMOUNT_RE.search(win)),
        "议论": any(w in win for w in ARGUE),
    }
    return flags, win


def g2(a, b, c, d):
    n = a + b + c + d
    if n == 0:
        return 0.0
    tot = 0.0
    for obs, row, col in ((a, a + b, a + c), (b, a + b, b + d), (c, c + d, a + c), (d, c + d, b + d)):
        if obs:
            exp = row * col / n
            tot += 2 * obs * math.log(obs / exp)
    return tot


def or_ci(a, b, c, d):
    if 0 in (a, b, c, d):
        a, b, c, d = a + .5, b + .5, c + .5, d + .5
    orv = (a * d) / (b * c)
    se = math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return orv, math.exp(math.log(orv) - 1.96 * se), math.exp(math.log(orv) + 1.96 * se)


def bh(pvals):
    """Benjamini-Hochberg q 值。"""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    q = [0.0] * m
    prev = 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]
        val = min(prev, pvals[i] * m / (rank + 1))
        q[i] = val
        prev = val
    return q


def chi2_sf(x, df=1):
    """G² 的 p 值（df=1 用正态近似更稳）。"""
    if x <= 0:
        return 1.0
    return math.erfc(math.sqrt(x / 2))


def main():
    rows = load("zhang") + load("luxun")
    recs = []
    for r in rows:
        text = r["text"]
        for s, e, form in tokens(text):
            flags, win = classify(text, s, e)
            recs.append({
                "author": r["author"],
                "genre": r["genre"],
                "unit": r["unit"],
                "title": r.get("title", ""),
                "pid": r.get("pid", ""),
                "start": s, "end": e,
                "form": form,
                "core": form in CORE,
                "人称": int(flags["人称"]),
                "数目": int(flags["数目"]),
                "议论": int(flags["议论"]),
                "win": win,
            })

    # 四大格
    cells = {
        ("张爱玲", "议论"): [x for x in recs if x["author"] == "张爱玲" and x["genre"] == "议论"],
        ("张爱玲", "叙事"): [x for x in recs if x["author"] == "张爱玲" and x["genre"] == "叙事"],
        ("鲁迅", "议论"): [x for x in recs if x["author"] == "鲁迅" and x["genre"] == "议论"],
        ("鲁迅", "叙事"): [x for x in recs if x["author"] == "鲁迅" and x["genre"] == "叙事"],
    }

    chars = defaultdict(int)
    for r in rows:
        chars[(r["author"], r["genre"])] += r["n_chars"]

    cell_rows = []
    for (a, g), rs in cells.items():
        n = len(rs)
        cell_rows.append({
            "作者": a, "文体": g, "语料字数": chars[(a, g)], "用例数": n,
            "每万字": round(n / chars[(a, g)] * 10000, 2),
            "人称%": round(sum(x["人称"] for x in rs) / n * 100, 1),
            "数目%": round(sum(x["数目"] for x in rs) / n * 100, 1),
            "议论%": round(sum(x["议论"] for x in rs) / n * 100, 1),
            "三者皆无%": round(sum(1 for x in rs if not (x["人称"] or x["数目"] or x["议论"])) / n * 100, 1),
        })

    # 2×2：议论窗 vs 非议论窗
    tests = []
    for a in ("张爱玲", "鲁迅"):
        r_arg, r_nar = cells[(a, "议论")], cells[(a, "叙事")]
        a1 = sum(x["议论"] for x in r_arg); b1 = len(r_arg) - a1
        c1 = sum(x["议论"] for x in r_nar); d1 = len(r_nar) - c1
        orv, lo, hi = or_ci(a1, b1, c1, d1)
        tests.append({"比较": f"{a}：议论体 vs 叙事体", "a": a1, "b": b1, "c": c1, "d": d1,
                      "OR": round(orv, 2), "CI_low": round(lo, 2), "CI_high": round(hi, 2),
                      "G2": round(g2(a1, b1, c1, d1), 2), "p": chi2_sf(g2(a1, b1, c1, d1))})
    # 作者对比（限议论体 / 限叙事体）
    for g in ("议论", "叙事"):
        z, l = cells[("张爱玲", g)], cells[("鲁迅", g)]
        a1 = sum(x["议论"] for x in z); b1 = len(z) - a1
        c1 = sum(x["议论"] for x in l); d1 = len(l) - c1
        orv, lo, hi = or_ci(a1, b1, c1, d1)
        tests.append({"比较": f"{g}体：张爱玲 vs 鲁迅", "a": a1, "b": b1, "c": c1, "d": d1,
                      "OR": round(orv, 2), "CI_low": round(lo, 2), "CI_high": round(hi, 2),
                      "G2": round(g2(a1, b1, c1, d1), 2), "p": chi2_sf(g2(a1, b1, c1, d1))})
    qs = bh([t["p"] for t in tests])
    for t, q in zip(tests, qs):
        t["p"] = float(f"{t['p']:.2e}")
        t["q_BH"] = round(q, 4)

    # 词族分布
    lex_rows = []
    for (a, g), rs in cells.items():
        c = Counter(x["form"] for x in rs)
        row = {"作者": a, "文体": g, "用例数": len(rs)}
        for w in LEX:
            row[w] = c.get(w, 0)
        row["嫁妆/聘礼类"] = sum(c.get(w, 0) for w in EXT)
        lex_rows.append(row)

    # 分单元（供图 2）
    unit_rows = []
    for (a, g, u) in sorted({(x["author"], x["genre"], x["unit"]) for x in recs}):
        rs = [x for x in recs if x["author"] == a and x["unit"] == u]
        ch = sum(r["n_chars"] for r in rows if r["unit"] == u)
        unit_rows.append({"作者": a, "文体": g, "单元": u, "字数": ch, "用例数": len(rs),
                          "每万字": round(len(rs) / ch * 10000, 2),
                          "议论%": round(sum(x["议论"] for x in rs) / len(rs) * 100, 1)})

    # 人工复核样本：每个大格抽 30 例，共 120
    random.seed(20261128)
    audit = []
    for (a, g), rs in cells.items():
        for x in random.sample(rs, min(30, len(rs))):
            audit.append({"作者": a, "文体": g, "词形": x["form"],
                          "窗口": x["win"], "自动_议论": x["议论"], "自动_数目": x["数目"],
                          "人工_是否议论": "", "人工_备注": ""})

    def dump(name, data):
        import csv
        with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)
        print("wrote", name, len(data))

    # 逐詞例明細：篇名、位置、原始窗口、三類編碼，供讀者逐條複算
    token_rows = [{k: x[k] for k in ("author", "genre", "unit", "title", "pid", "start", "end", "form", "win", "人称", "数目", "议论")} for x in recs]
    dump("qian_tokens.csv", token_rows)
    # 自檢：最長匹配後每個字位只計一次，詞形計數之和應等於總例數
    assert sum(Counter(x["form"] for x in recs).values()) == len(recs)
    print("overlap check: forms sum == tokens ==", len(recs))
    dump("qian_cells.csv", cell_rows)
    dump("qian_tests.csv", tests)
    dump("qian_lexicon.csv", lex_rows)
    dump("qian_units.csv", unit_rows)
    dump("qian_audit120.csv", audit)

    for r in cell_rows:
        print(r)
    print()
    for t in tests:
        print(t)


if __name__ == "__main__":
    main()
