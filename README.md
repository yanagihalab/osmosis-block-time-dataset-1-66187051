# Osmosis Block-Time Dataset, Heights 1-66,187,051

Derived research data for **Multi-Scale Analysis of Block-Time Variability and
Validator-Count Transitions in Osmosis**, manuscript revision of 1 October 2026.

**Version 1.0.0 is an aggregate-data release, not an archive-node dump.** It
supports reproduction of the current four figures and numeric companions to the
eight tables. It does not contain every raw block header, proposer interval,
transaction, commit, or historical state-query response used by the wider study.

## Fixed Coverage

| Property | Value |
|---|---|
| Chain | `osmosis-1` |
| Inclusive retained block heights | **1-66,187,051** |
| First header time | `2021-06-18T17:00:00Z` |
| Last header time | `2026-07-13T00:57:55.761686683Z` |
| Adjacent intervals represented by archive summaries | 66,187,050 |
| Non-overlapping windows at 10k / 100k / 1M interval scales | 6,619 / 662 / 67 |
| Targeted proposer windows | 63 complete windows |
| Distinct targeted intervals | 2,610,000 |
| Targeted data freeze | 30 September 2026 |

The endpoint is the snapshot boundary, **not the current mainnet height**.
Targeted windows cover discrete periods, not a continuous 2.61-million-block range.
Window scales overlap each other; the 66,187,050 archive intervals must not be
counted three times as independent observations.

## Download

Use the [versioned release](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.0.0)
or clone this repository. See [CITATION.cff](CITATION.cff) for attribution.

```sh
git clone https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051.git
cd osmosis-block-time-dataset-1-66187051
python3 scripts/verify.py
```

`verify.py` uses only the Python standard library and does not contact an RPC or
download anything. It checks checksums, coverage, window overlap, denominators,
histogram totals, family aggregates, and population-variance consistency.

## Reproduce Figures and Tables

Python 3.10 or later is required. Plotting uses NumPy and Matplotlib; table export
uses only the standard library.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 scripts/verify.py
python3 scripts/reproduce_tables.py
python3 scripts/reproduce_figures.py --all-windows
```

Outputs go to `outputs/`. Figures are PDF and 300-dpi PNG. Figure 3 is an eight-page
atlas, one selected window per page; the paper places these panels in two 2x2
groups. `--all-windows` additionally creates the complete 63-page proposer atlas.
Font rendering and PDF metadata can vary with software versions; data and numeric
values are fixed by checksums, not by a byte-for-byte PDF equivalence claim.

## Data and Manuscript Map

| Data directory | Contents | Manuscript use |
|---|---|---|
| [`data/archive`](data/archive) | Daily summaries; 7,348 multi-scale window summaries | Figure 1; Tables 2-3 |
| [`data/validators`](data/validators) | 137 contiguous active-count regimes; seven reconstructed setting regimes; symmetric comparisons | Figure 2; Tables 4-5 |
| [`data/proposer`](data/proposer) | 63 window summaries, two families, conditional counts, run summaries, histograms and selected panels | Figure 3; Tables 6-7 |
| [`data/timeout`](data/timeout) | 11 filtered before-after pairs, bins, modal rates, exclusions and width sensitivity | Figure 4; Table 8 |
| [`data/history`](data/history) | Release/code evidence, URLs, configuration stages, candidate on-chain changes | Table 1; Figure 1(e) |

The full file inventory, row counts, sizes, original/public hashes and manuscript
roles are in [`metadata/datasets.tsv`](metadata/datasets.tsv). Fields and
denominators are explained in [the data dictionary](docs/DATA_DICTIONARY.md).
`scripts/reproduce_tables.py` exports numeric companion TSVs rather than the
typeset manuscript tables; it omits explanatory prose and citations from tables.

## Essential Interpretation Rules

- A block interval is a difference between adjacent block-header timestamps,
  not a directly measured network or consensus execution duration.
- Archive-wide windows contain **intervals**. A 10,000-interval window uses
  10,001 timestamps. The legacy `window_blocks` field in the archive summary is
  an interval-count width; it must not be interpreted as a block count.
- The mode estimate is the centre of the most populated 0.25-second bin, anchored
  at zero, over all retained durations. Ties use the lowest-time bin. Long means
  interval **greater than or equal to twice this centre**, not twice the median.
- Consecutive proposer means equal proposers at the two endpoint heights. Legacy
  column names containing `same` encode this same adjacency definition. A run is
  a different unit; boundary-censored runs are not complete-run observations.
- The 41 timing-selected windows and 22 release-publication windows use different
  selection rules. They are not a random sample or a network-wide prevalence
  estimate. The eight displayed windows are illustrative, outcome-informed choices.
- `data/proposer` retains all 100,000 intervals per release side, including the
  interruption ending at 6,287,088. `data/timeout` instead uses 100,000 **blocks**
  per side, 99,999 internal intervals, and excludes that interruption in the v12
  after window (99,998 retained intervals). Do not substitute these datasets.
- Both release-aligned designs leave a 48-hour buffer on each side of a release
  publication timestamp. Publication is **not verified mainnet activation**.
- Active-validator counts are measured; MaxValidators is reconstructed from six
  reported adjacent-height setting boundaries, not an every-height parameter scan.
- Values in `history/` are a frozen, selected-source audit, not a guarantee that
  every historical configuration or every validator's local setting was observed.
- These comparisons establish descriptive associations, not isolated causal
  effects of validator counts, proposer repetition, or timeout settings.

## Raw Data and Scope Limitations

Raw archive databases, the 66-million-row timestamp file, per-interval proposer
rows, raw commit/round/gas evidence for the detailed 75-case slow-episode study,
and original state-query response JSON are **not included in v1.0.0**. Consequently,
the aggregate checks cannot independently repeat extraction, mode estimation from
raw timestamps, or the rich-field case-study joins. See
[acquisition and coverage notes](docs/ACQUISITION.md) before obtaining additional
data. No unavailable data are presented as downloadable release assets.

Local filesystem paths, machine identifiers, connection details, manuscript
drafts, review notes, and vendor LaTeX templates are excluded. Collection-batch
identifiers have been replaced by stable neutral aliases. Numerical values and
window boundaries were not recomputed or altered during packaging. Newlines are
normalized to LF; original hashes in the inventory refer to the private source
copies before this public normalization.

## Licenses and Attribution

- Data in `data/` and metadata/documentation: **CC BY 4.0**, see
  [LICENSE-DATA](LICENSE-DATA).
- Project-authored code in `scripts/`: **MIT**, see [LICENSE-CODE](LICENSE-CODE).
- Linked Osmosis, Cosmos SDK, CometBFT, forum and third-party materials retain
  their respective rights. Full third-party source archives and articles are not
  redistributed here. Dependencies retain their own licenses.

Attribute this dataset to Takaaki Yanagihara, cite version 1.0.0 and its repository
URL, and identify any modifications you make. No DOI or publication acceptance is
claimed for this dataset or manuscript.

## 日本語概要

このリポジトリは、Osmosisの高さ **1〜66,187,051** を対象とした原稿の
集計データと再描画コードを公開するものです。終端以降のメインネットは含みません。

- 全期間の窓別統計、日別統計、Validator数の時系列、設定上限の再構成を収録。
- Proposer分析は **全63窓・2,610,000区間**。古い48窓版は使用していません。
- 現在の図1〜4と表1〜8の数値資料をローカルで再生成できます。
- 長時間停止を除外する暫定比較と、停止を含むProposer分析は別データです。
- 公開日は実適用日ではありません。相関を設定変更の因果効果とは解釈しません。
- 初版は集計データの公開です。生のアーカイブDB、全ブロックの行単位データ、
  75事例の詳細なcommit・round・gasデータは含みません。

検証: `python3 scripts/verify.py`。
再描画: `python3 scripts/reproduce_figures.py --all-windows`。
データはCC BY 4.0、コードはMITで利用できます。
