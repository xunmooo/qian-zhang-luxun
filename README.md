# 账本与道理：张爱玲、鲁迅笔下「钱」的使用与叙事情境比较

CHI3242 期末专题「账本与道理」的语料处理、统计与绘图代码，以及复现步骤。

## 1. 数据

| 语料 | 规模 | 是否随仓库提供 | 取得方式 |
|---|---|---|---|
| 张爱玲全集 | 125.2 万字，四卷 | 不提供全文（仍在版权期） | 从 <https://github.com/mcjkurz/qhchina-data/tree/main/corpora/全集> 下载 `张爱玲全集.txt`，存为 `data/raw/张爱玲全集.txt` |
| 鲁迅全集 | 312.9 万字，3,556 篇 | 提供（公有领域） | 原始文件 `data/raw/luxun.json` 从 <https://github.com/sun510001/luxun_dataset> 下载；处理后为 `data/processed/luxun.jsonl` |

没有张爱玲全文也能核对结果：`outputs/tables/` 保存了全部统计表，`qian_tokens.csv` 保存每个词例的篇名、位置、前后各 20 字窗口和三类编码（张爱玲一侧只发布前后各 20 字的窗口）。

词表在 `data/lexicon/qian_lexicon.json`：「钱」词族 12 词、人称词、数目式、议论词、需排除的姓氏用法、窗口长度。

## 2. 环境

- Python 3.12
- `pip install -r requirements.txt`

## 3. 复现步骤

按顺序运行，每一步的输出都是下一步的输入：

```bash
python3 scripts/01_build_corpus.py   # 读原始语料，分文体、分段，写 data/processed/*.jsonl
python3 scripts/02_stats.py          # 抽取词族、排除姓氏、窗口编码、四格统计、2×2 检验、BH 校正、120 例复核样本
python3 scripts/03_figures.py        # 图 1–3
python3 scripts/04_qhchina.py        # 课堂方法：qhchina.compare_corpora 逐词比较（Fisher 精确检验＋BH）
python3 scripts/05_robustness.py     # 10/20/30 字窗口敏感性、按篇聚类 bootstrap、交互比、引号计数、输入哈希与环境版本
python3 scripts/06_quotes_share.py   # 词例落在成对引号内的比例
```

`01` 需要两部原始语料；`02`–`07` 只依赖 `01` 的输出和词表，其中 `04`、`05`、`06` 会直接读取 `01` 可用的原始鲁迅文件；`06` 的 bootstrap 为 1,000 次，约需数分钟。

## 4. 输出文件

| 文件 | 内容 |
|---|---|
|---|---|---|
| `outputs/tables/qian_cells.csv` | 四格用例数、密度、三类语境比例 |
| `outputs/tables/qian_tests.csv` | 四组 OR、95% CI、G²、q 值 |
| `outputs/tables/qian_tokens.csv` | 逐词例明细（篇名、位置、窗口、编码） |
| `outputs/tables/qian_lexicon.csv` | 各词在四格中的计数 |
| `outputs/tables/qian_units.csv` | 各体裁单元的密度与议论比例 |
| `outputs/tables/qian_audit120_filled.csv` | 120 例人工复核结果 |
| `outputs/tables/qhchina_*.csv` | qhchina 逐词比较结果 |
| `outputs/tables/qian_window_sensitivity.csv` | 10/20/30 字窗口下的 OR |
| `outputs/tables/qian_cluster_bootstrap.csv` | 按篇聚类的 bootstrap 区间 |
| `outputs/tables/qian_interaction.csv` | 作者×文体交互比 |
| `outputs/tables/qian_quotes.csv` | 两部语料的成对引号计数 |
| `outputs/tables/qian_quote_share.csv` | 词例在引号内的比例 |
| `outputs/tables/qian_run_env.txt` | 输入文件 sha256 与软件版本 |
| `outputs/figures/fig1–3.png` | 三幅图 |

## 5. 判定规则

- 「钱」词族：钱、钞票、洋钱、铜钱、工钱、价钱、本钱、金钱、薪水、房租（核心）；嫁妆、聘礼（扩展）。同一位置长词优先，不重复计数。
- 姓氏排除：「钱」后接玄同、稻孙等人名，或前接「赵」时，不计入。
- 窗口：目标词前后各 20 个汉字。
- 语境三类：人称词（谁的钱）、数目式（多少钱）、议论词（钱是什么）。三类可同时命中，分别计算比例。
- 检验：每格建「议论窗／非议论窗」2×2 列联表，报告 OR、Woolf 95% 置信区间、G²，四组比较做 BH 校正。

## 6. 核对用数字

按上述步骤运行后，四格用例数应为：张爱玲议论体 110、叙事体 1,144；鲁迅议论体 546、叙事体 1,001，合计 2,801。若数字不同，先检查张爱玲文本的分卷与分段方式是否与 `01_build_corpus.py` 的设定一致。
