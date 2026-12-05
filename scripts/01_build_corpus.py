#!/usr/bin/env python3
"""建立两部语料：张爱玲全集（四卷）、鲁迅全集（含体裁字段）。

输出：
  data/processed/zhang.jsonl  fields: author, genre, unit, title, pid, text, n_chars（張愛玲按空行分段，魯迅按篇）
  data/processed/luxun.jsonl  同上
  data/processed/corpus_stats.json
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_ZHANG = Path(__file__).resolve().parents[1] / "data" / "raw" / "张爱玲全集.txt"
if not RAW_ZHANG.exists():
    raise SystemExit("找不到 data/raw/张爱玲全集.txt，请按 README 取得语料后放入该路径")
RAW_LUXUN = Path(__file__).resolve().parents[1] / "data" / "raw" / "luxun.json"

HAN = re.compile(r"[\u4e00-\u9fff]")


def han_only(s: str) -> str:
    return "".join(HAN.findall(s))


def build_zhang():
    t = RAW_ZHANG.read_text(encoding="utf-8")
    lines = [l.strip() for l in t.split("\n")]
    idx = [i for i, l in enumerate(lines) if l.startswith("第") and "卷" in l and len(l) < 25]
    names = ["散文", "中篇上", "中篇下", "长篇"]
    out = []
    for k in range(len(idx)):
        s, e = idx[k], (idx[k + 1] if k + 1 < len(idx) else len(lines))
        vol_name = names[k]
        genre = "议论" if vol_name == "散文" else "叙事"
        paras = [p for p in re.split(r"\n\s*\n", "\n".join(lines[s:e])) if han_only(p)]
        for j, p in enumerate(paras):
            text = han_only(p)
            out.append({
                "author": "张爱玲",
                "genre": genre,
                "unit": f"张爱玲·{vol_name}",
                "title": f"张爱玲·{vol_name}·段{j+1}",
                "pid": f"张爱玲·{vol_name}·段{j+1}",
                "text": text,
                "n_chars": len(text),
            })
    return out


def flat(x):
    if isinstance(x, str):
        return x
    if isinstance(x, (list, tuple)):
        return "".join(flat(i) for i in x)
    return ""


ARGUE_KINDS = {"杂文", "散文", "散文诗", "论文", "杂感"}      # 議論體
NARR_KINDS = {"小说", "日记", "书信"}                        # 敘事體
UNTAGGED_ZAWEN = 12  # 語料開頭 12 篇無編目的短文，均為《偽自由書》雜文（最藝術的國家、王道詩話……）


def kind_of(item, idx):
    """回傳 (kind, tagged)。有編目者取編目第 5 欄；無編目者：標題含「日記」歸日記，其餘前 12 篇為雜文。"""
    if isinstance(item, list) and len(item) >= 5 and str(item[0]).strip().isdigit():
        return item[4].strip(), True
    head = (item[0] if isinstance(item, list) else item).strip().split("\n")[0].strip()
    if "日记" in head:
        return "日记", False
    if idx < UNTAGGED_ZAWEN:
        return "杂文", False
    return "未分类", False


def build_luxun():
    d = json.loads(RAW_LUXUN.read_text(encoding="utf-8"))
    out = []
    for idx, item in enumerate(d):
        kind, tagged = kind_of(item, idx)
        if kind in NARR_KINDS:
            genre = "叙事"
        elif kind in ARGUE_KINDS:
            genre = "议论"
        else:
            genre = "其他"  # 小说史、史纲、诗歌、启事、未分类
        raw = flat(item)
        head = raw.strip().split("\n")[0].strip()
        title = re.sub(r"[\s\u3000]", "", head)[:60]
        body = han_only(raw.split("\n", 1)[-1] if "\n" in raw else raw)
        if len(body) < 8:
            continue
        out.append({
            "author": "鲁迅",
            "genre": genre,
            "unit": f"鲁迅·{kind}",
            "title": title,
            "pid": f"鲁迅·{len(out)+1:04d}·{title[:20]}",
            "text": body,
            "n_chars": len(body),
        })
    return out


def main():
    zhang = build_zhang()
    luxun = build_luxun()
    proc = ROOT / "data" / "processed"
    proc.mkdir(parents=True, exist_ok=True)
    for name, rows in (("zhang", zhang), ("luxun", luxun)):
        with (proc / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    stats = {"zhang": {}, "luxun": {}}
    for nm, rows in (("zhang", zhang), ("luxun", luxun)):
        by = {}
        for r in rows:
            k = (r["genre"], r["unit"])
            a = by.setdefault(k, {"docs": 0, "chars": 0})
            a["docs"] += 1
            a["chars"] += r["n_chars"]
        stats[nm] = {
            "docs": len(rows),
            "chars": sum(r["n_chars"] for r in rows),
            "by_unit": {f"{g}|{u}": v for (g, u), v in by.items()},
        }
    (proc / "corpus_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: {"docs": v["docs"], "chars": v["chars"]} for k, v in stats.items()}, ensure_ascii=False, indent=2))
    print("units:", {k: len(v["by_unit"]) for k, v in stats.items()})


if __name__ == "__main__":
    main()
