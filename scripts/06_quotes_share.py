#!/usr/bin/env python3
"""「錢」詞例落在引號內的比例（按文體）。只用成對引號（“…”與「…」）的正則切分；不成對的引號不計入。"""
import csv, json, re, bisect, importlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
b1 = importlib.import_module("01_build_corpus")
L = json.loads((ROOT / "data/lexicon/qian_lexicon.json").read_text(encoding="utf-8"))
after = L["exclude_after"]["names"]; before = L["exclude_before"]["names"]
forms = sorted({w for k in ("core", "extended") for w in (L[k]["words"] if isinstance(L[k], dict) else L[k])}, key=len, reverse=True)

def scan(raw, genre, acc, sur):
    spans = sorted((m.start(), m.end()) for m in re.finditer("“[^”]*”|「[^」]*」", raw))
    pos = [a for a, _ in spans]
    def inq(p):
        i = bisect.bisect_right(pos, p) - 1
        return i >= 0 and spans[i][0] <= p < spans[i][1]
    occ, out = set(), []
    for f in forms:
        for m in re.finditer(re.escape(f), raw):
            if f == "钱" and (any(raw.startswith(n, m.end()) for n in after) or raw[max(0, m.start()-1):m.start()] in before):
                sur[genre] = sur.get(genre, 0) + 1; continue
            sp = set(range(m.start(), m.end()))
            if sp & occ: continue
            occ |= sp
            out.append(inq(m.start()))
    a = acc.setdefault(genre, [0, 0]); a[0] += len(out); a[1] += sum(out)

acc, sur = {}, {}
t = (ROOT / "data/raw/张爱玲全集.txt").read_text(encoding="utf-8")
lines = [l.strip() for l in t.split("\n")]
idx = [i for i, l in enumerate(lines) if l.startswith("第") and "卷" in l and len(l) < 25]
for k in range(len(idx)):
    s, e = idx[k], (idx[k+1] if k+1 < len(idx) else len(lines))
    scan("\n".join(lines[s:e]), f"张爱玲·{'议论' if k == 0 else '叙事'}", acc, sur)
for i, item in enumerate(json.loads((ROOT / "data/raw/luxun.json").read_text(encoding="utf-8"))):
    kind, _ = b1.kind_of(item, i)
    g = "叙事" if kind in b1.NARR_KINDS else "议论" if kind in b1.ARGUE_KINDS else "其他"
    scan(b1.flat(item), f"鲁迅·{kind}", acc, sur)
rows = [{"语料格": k, "词例": n, "引号内": q, "引号内%": round(100*q/n, 1)} for k, (n, q) in sorted(acc.items()) if n]
rows.append({"语料格": "（姓氏排除）", "词例": sum(sur.values()), "引号内": "", "引号内%": json.dumps(sur, ensure_ascii=False)})
with (ROOT / "outputs/tables/qian_quote_share.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
