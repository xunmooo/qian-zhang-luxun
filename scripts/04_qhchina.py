#!/usr/bin/env python3
"""課堂方法：用 qhchina.compare_corpora（Fisher 精確檢定＋BH 校正）比較詞彙分佈。
兩組比較：小說對小說（張愛玲 vs 魯迅）、議論體對議論體（張散文 vs 魯雜文）。
輸出 outputs/tables/qhchina_novel.csv、qhchina_essay.csv 與詞族摘要 qhchina_lexicon.csv。"""
import json
import re
from pathlib import Path

import pandas as pd
from qhchina import load_stopwords
from qhchina.analytics import compare_corpora
from qhchina.preprocessing import create_segmenter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "tables"
OUT.mkdir(parents=True, exist_ok=True)
from importlib import import_module
b1 = import_module("01_build_corpus")
LEX = ["钱", "钞票", "洋钱", "铜钱", "工钱", "价钱", "本钱", "金钱", "薪水", "房租", "嫁妆", "聘礼"]

segmenter = create_segmenter(backend="jieba", strategy="sentence")
stopwords = load_stopwords("zh")

zhang = ROOT / "data" / "raw" / "张爱玲全集.txt"
if not zhang.exists():
    raise SystemExit("找不到 data/raw/张爱玲全集.txt，请先运行 01_build_corpus.py 或按 README 取得语料")
raw = zhang.read_text(encoding="utf-8", errors="ignore")
vols = [m.start() for m in re.finditer(r"\n第[一二三四五六七八九十]+卷", raw)]
assert len(vols) == 4, vols
z_essay, z_novel = raw[vols[0]:vols[1]], raw[vols[1]:]

luxun = json.load(open(ROOT / "data" / "raw" / "luxun.json", encoding="utf-8"))
l_novel, l_essay = [], []
for idx, art in enumerate(luxun):
    kind, _ = b1.kind_of(art, idx)
    s = "".join(b1.flat(art))
    if kind == "小说":
        l_novel.append(s)
    elif kind in ("杂文", "论文"):
        l_essay.append(s)


def seg(texts):
    sents = []
    for t in texts:
        sents.extend(segmenter.segment(t))
    return sents


def run(name, a, b, min_count=5):
    res = compare_corpora(a, b, filters={"min_count": min_count, "max_adjusted_p": 0.05,
                                       "min_word_length": 1, "stopwords": stopwords},
                        correction="fdr_bh")
    res.to_csv(OUT / f"qhchina_{name}.csv", index=False, encoding="utf-8")
    print(name, "significant words:", len(res))
    sub = res[res["word"].isin(LEX)].sort_values("rel_ratio", ascending=False)
    print(sub[["word", "abs_freqA", "abs_freqB", "rel_ratio", "p_value", "adjusted_p_value"]].to_string(index=False))
    return sub


zn, ln = seg([z_novel]), seg(l_novel)
print("张小说 sentences", len(zn), "words", sum(len(s) for s in zn))
print("鲁小说 sentences", len(ln), "words", sum(len(s) for s in ln))
sub_n = run("novel", zn, ln)
# 課堂練習第 5 題：min_count 改為 (5, 0)，讓「只有張愛玲才用」的詞進來
sub_n0 = run("novel_min5_0", zn, ln, min_count=(5, 0))
ze, le = seg([z_essay]), seg(l_essay)
print("张散文 words", sum(len(s) for s in ze), "鲁杂文 words", sum(len(s) for s in le))
sub_e = run("essay", ze, le)
sub_e0 = run("essay_min5_0", ze, le, min_count=(5, 0))
pd.concat([sub_n.assign(pair="小说:张/鲁"), sub_e.assign(pair="议论体:张/鲁")]) \
  .to_csv(OUT / "qhchina_lexicon.csv", index=False, encoding="utf-8")
pd.concat([sub_n0.assign(pair="小说:张/鲁"), sub_e0.assign(pair="议论体:张/鲁")]) \
  .to_csv(OUT / "qhchina_lexicon_min5_0.csv", index=False, encoding="utf-8")
