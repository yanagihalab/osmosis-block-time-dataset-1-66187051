# Reproducing the manuscript baseline (v1.0.0)

[日本語](#日本語) · [Release page](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.0.0) · [Tagged source](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/tree/v1.0.0) · [Citation](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/blob/v1.0.0/CITATION.cff)

The manuscript cites **v1.0.0**, released 1 October 2026, commit
`2df5e3ecd7c5601942693205c3d639987bb67ff1`. Use this version for its four
baseline figures and eight numeric table companions. The numbering below
belongs to that snapshot. Later supplements are not required.

## Choose a starting point

- **View only:** [Figures and tables ZIP](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0/reproduced-figures-and-tables-v1.0.0.zip).
  Open `figures/all_63_proposer_windows.pdf` for the complete atlas. Its
  `_pages.tsv` index associates each page with a window ID and height range.
- **Reproduce:** [Dataset and code ZIP](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0/osmosis-block-time-dataset-1-66187051-v1.0.0.zip).
  The [inventory](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/blob/v1.0.0/metadata/datasets.tsv) lists the 28 input
  tables, row counts and checksums. See the [field definitions](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/blob/v1.0.0/docs/DATA_DICTIONARY.md).
- **Check both downloads:** [CHECKSUMS.sha256](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0/CHECKSUMS.sha256).
  The checksums cover the two named ZIPs, not GitHub's automatic source archives.

## Verify and reproduce

Start in an empty directory on macOS or Linux. The first three downloads can
also be made using the links above. Stop on checksum failure. On Linux,
`sha256sum -c` can replace `shasum -a 256 -c`.

```sh
base=https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0
curl -fLO "$base/CHECKSUMS.sha256"
curl -fLO "$base/osmosis-block-time-dataset-1-66187051-v1.0.0.zip"
curl -fLO "$base/reproduced-figures-and-tables-v1.0.0.zip"
shasum -a 256 -c CHECKSUMS.sha256
```

Extract the packages separately. The following steps require Python 3.10+
but no third-party packages, node credentials or network requests.

```sh
unzip -q osmosis-block-time-dataset-1-66187051-v1.0.0.zip
unzip -q reproduced-figures-and-tables-v1.0.0.zip -d reference
cd osmosis-block-time-dataset-1-66187051
python3 scripts/verify.py
python3 scripts/reproduce_tables.py
diff -r ../reference/tables outputs/tables
```

Look for `"status": "PASS"`, `"data_files": 28`, `"archive_intervals": 66187050`
and `"targeted_distinct_intervals": 2610000`. A successful `diff` prints
nothing. The flag `"raw_data_reanalysis": false` is expected: the verifier
checks aggregates and their denominators, not raw consensus messages.

To draw the figures, continue in the dataset directory. Installing dependencies
requires package access. Rendering runs offline.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 scripts/reproduce_figures.py --all-windows
diff ../reference/figures/all_63_proposer_windows_pages.tsv outputs/figures/all_63_proposer_windows_pages.tsv
diff ../reference/figures/figure3_selected_proposer_atlas_pages.tsv outputs/figures/figure3_selected_proposer_atlas_pages.tsv
```

The reference rendering used Python 3.14.5, NumPy 2.5.3 and Matplotlib 3.11.2
(see `reference/provenance.json`). Different fonts and library versions can
change image bytes. Compare the page indexes and numeric tables first.

## Locate a result

Paths are relative to the extracted dataset. Generated files are under
`outputs/figures/` and `outputs/tables/`. The reference ZIP uses the same
filenames under `reference/figures/` and `reference/tables/`.

| October baseline | Inputs under `data/` | Generated output |
|---|---|---|
| Table 1 | `history/` | `table1_timeout_stages.tsv` |
| Figure 1, Tables 2–3 | `archive/`, `history/`, `proposer/family_results.tsv` | `figure1_multiscale.pdf`, `table2_analysis_units.tsv`, `table3_multiscale_summary.tsv` |
| Figure 2, Tables 4–5 | `validators/` | `figure2_validator_timeline.pdf`, `table4_reported_setting_boundaries.tsv`, `table5_transition_window_metrics.tsv` |
| Figure 3, Tables 6–7 | `proposer/` | `figure3_selected_proposer_atlas.pdf` (8 pages), `table6_proposer_families.tsv`, `table7_illustrative_120_validator_windows.tsv` |
| Figure 4, Table 8 | `timeout/` | `figure4_timeout_comparison.pdf` (2 examples), `table8_filtered_timeout_comparison.tsv` (11 comparisons) |

**Coverage:** 66,187,051 block heights give 66,187,050 adjacent intervals.
The 63 targeted windows cover 2,610,000 intervals and 47,987 equal-proposer
pairs. These windows are not a full-history sample. v1.0.0 does not provide
per-block rounds, scheduler replay, or later sensitivity and address-level
analyses. The [v1.2.0 window evidence](ALL_WINDOWS.md) and
[v1.3.0 selected-case audit](DELAY_CASE_AUDIT.md) answer separate questions.

## 日本語

原稿の引用版は **[v1.0.0（2026年10月1日）](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.0.0)** です。
再現にはこの版の配布物を使い、版番号とコミットを記録してください。

1. **図表の閲覧**：[図表ZIP](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0/reproduced-figures-and-tables-v1.0.0.zip)を展開します。
   全63窓は `figures/all_63_proposer_windows.pdf`、図3の抜粋は
   `figures/figure3_selected_proposer_atlas.pdf`、表1〜8の数値は `tables/` にあります。
2. **数値の検証**：[データ・コードZIP](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0/osmosis-block-time-dataset-1-66187051-v1.0.0.zip)と
   [チェックサム](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0/CHECKSUMS.sha256)も同じ場所に置き、
   [検証手順](#verify-and-reproduce)の `shasum` から順に実行します。
   2つのZIPが `OK`、検証が `PASS`、表の `diff` が無出力なら配布版と一致します。
3. **図の再生成**：同じ手順の仮想環境作成以降を実行します。図表番号は初版に対応します。
   実行環境により画像のバイト列は変わり得るため、表の数値とページ索引を照合してください。

全期間のブロック間隔は66,187,050件です。一方、初版のProposer集計は選定した63窓の
2,610,000区間で、同一Proposerの隣接ペアは47,987件です。初版の集計表や後続の
225件の監査資料から、全期間のConsensus Round遷移を推定することはできません。
