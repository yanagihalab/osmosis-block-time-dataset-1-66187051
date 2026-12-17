# Osmosis Block-Time Dataset, Heights 1-66,187,051

Research data and reproduction code for `osmosis-1`, from 18 June 2021 to
13 July 2026 (UTC). The archive ends at **height 66,187,051**.
[日本語概要](#日本語概要) · [初版の再現手順](docs/RELEASE_v1.0.0.md#日本語)

## Reproduce the cited dataset

The manuscript cites **[v1.0.0, 1 October 2026](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.0.0)**.
For that baseline, use the two named ZIP files below. No archive node, RPC
endpoint or GPU is needed. The 28 aggregate tables are unchanged on this branch.

| I want to… | Use |
|---|---|
| Inspect the four figures, the 63-window atlas or eight table companions | [Rendered figures and tables (ZIP)](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0/reproduced-figures-and-tables-v1.0.0.zip) |
| Reproduce the baseline from its 28 TSVs | [Data and code (ZIP)](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0/osmosis-block-time-dataset-1-66187051-v1.0.0.zip) · [Checksums](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.0.0/CHECKSUMS.sha256) · [Step-by-step guide](docs/RELEASE_v1.0.0.md) |
| Locate a source table or check a denominator | [File inventory](metadata/datasets.tsv) · [Data dictionary](docs/DATA_DICTIONARY.md) · [Definitions](#definitions-and-denominators) |
| Cite the exact version used in the manuscript | [v1.0.0 citation](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/blob/v1.0.0/CITATION.cff) |

The figures and table numbers refer to the October 2026 snapshot of *Multi-Scale
Analysis of Block-Time Variability and Validator-Count Transitions in Osmosis*.
The baseline summarizes **66,187,050 adjacent intervals**. The proposer analysis
covers **2,610,000 intervals in 63 selected windows**, not every block in the
archive. These aggregates cannot reconstruct a full-history consensus-round matrix.

## Later evidence releases

| Release | Added evidence | Reproduction guide |
|---|---|---|
| [v1.1.0](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.1.0) | Two example windows, now a regression fixture | [Raw subset](docs/RAW_SUBSET.md) |
| [v1.2.0](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.2.0) | All 63 targeted windows: original RPC responses for 33, header projections for 30 | [All windows](docs/ALL_WINDOWS.md) |
| [v1.3.0](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.3.0) | 794 RPC responses for 75 slow cases and 150 references | [Delay-case audit](docs/DELAY_CASE_AUDIT.md) |

### 75 Slow Cases and 150 References

All 13 [reported numerical checks](metadata/delay_cases_validation.json) match
the extraction. Among the 150 references, 28 have a positive round at `h` but
only four at `h-1`. These heights answer different questions; see the
[alignment and field definitions](docs/DELAY_CASE_AUDIT.md). The original
selection ledger and complete before-window metadata remain pending.

```sh
python3 scripts/audit_delay_cases.py download --assets outputs/delay75_assets
python3 scripts/audit_delay_cases.py reproduce \
  --raw outputs/delay75_assets/delay75_rpc_details.jsonl.gz \
  --out outputs/delay75_reproduction
```

No RPC re-query is performed. Original selection/pairing and full-window
workload percentiles are not yet independently reproduced.

## All 63 Windows

See [the all-window guide](docs/ALL_WINDOWS.md) for provenance, downloads,
extraction, boundary handling and validation. Large inputs are release assets,
not nested ZIPs or files embedded in the source checkout.

| Evidence | Windows | Intervals | Acquired headers |
|---|---:|---:|---:|
| Unchanged original header RPC responses | 33 | 2,310,000 | 2,310,052 |
| Header projections; original RPC bodies unavailable in this release | 30 | 300,000 | 300,013 |
| Total | **63** | **2,610,000** | **2,610,065** |

All 43 acquisition ranges are covered. This is the complete **targeted** sample,
not every proposer in the 66-million-block archive or a randomly selected cohort.
This header component does not contain commit rounds or gas records. The
separate v1.3.0 audit supplies rich fields for 225 selected intervals, not all
63 windows.

```sh
python3 scripts/verify.py
python3 -m unittest discover -s tests -v
python3 scripts/all_windows.py download --assets outputs/all63_assets
python3 scripts/all_windows.py reproduce --assets outputs/all63_assets --out outputs/all63_reproduction
```

These commands use only the Python standard library. The test suite also checks
the 28 cited input tables and regenerates all eight numeric companions against
the [v1.0.0 reference hashes](metadata/v1.0.0_table_checksums.sha256) in a
temporary directory. Downloading the v1.2.0 evidence requires network
access; extraction runs offline. Use a new reproduction output directory.
Expected results: **2,610,000 intervals, 47,987 consecutive intervals and 7,686
exactly matched histogram cells**. See [the audit](metadata/all_windows_validation.json)
and [the per-window evidence index](metadata/all_windows_evidence.tsv).
The older [two-window v1.1.0 fixture](docs/RAW_SUBSET.md) remains for regression
testing; it is no longer the publication scope.

## Start Here

- [What is independently reproducible?](#reproducibility-boundary)
- [Download and verify](#download)
- [Regenerate figures and table companions](#reproduce-figures-and-tables)
- [Find inputs, outputs and field definitions](#data-and-manuscript-map)
- [Check analysis units and denominators](#definitions-and-denominators)
- [Understand raw-data requirements and outstanding evidence](#raw-data-and-scope-limitations)
- [Report a reproduction problem](#troubleshooting-and-reporting)

## Reproducibility Boundary

| Task | Possible from this release alone? | Evidence available |
|---|---|---|
| Verify file integrity and aggregate arithmetic | Yes | `SHA256SUMS`, inventory and offline verifier |
| Redraw the released figures and export table companions | Yes | Published summary rows and histogram counts |
| Check window coverage, group totals and reported conditional rates | Yes, at aggregate level | Height bounds, denominators and contingency tables |
| Re-extract timestamps, estimate quantiles/modes, or classify individual proposer pairs | Yes for all 63 targeted windows, not the full archive | Original RPCs for 33 windows; original-header projections for 30; tested extractor |
| Audit the 75 slow intervals and 150 references' rich-field joins | Yes, for received fields | Original RPCs, explicit current/predecessor lags, missingness and reconciliation tables in v1.3.0 |
| Reproduce the 75-case study's original selection and control pairing | Not yet | Original selection ledger and full 100,000-block metadata remain pending |
| Replay the proposer scheduler or infer validator membership/jail history | No | Counts alone do not supply identities, powers, priorities or historical state |

A successful `verify.py` run establishes checksums and consistency **within the
published aggregates**. `all_windows.py reproduce` additionally checks extraction
and classification for all 63 windows. `audit_delay_cases.py reproduce` checks the
separate 225-interval rich-field sample. None authenticates consensus signatures
or establishes a causal interpretation. There is no end-to-end full-archive
downloader; the all-window download command retrieves the published existing
inputs, not fresh RPC responses.
See [acquisition notes](docs/ACQUISITION.md).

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

For the cited baseline, follow the [v1.0.0 guide](docs/RELEASE_v1.0.0.md).
For the later audit scripts and offline tests, clone the current branch:

```sh
git clone https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051.git
cd osmosis-block-time-dataset-1-66187051
python3 scripts/verify.py
```

`verify.py` uses only the Python standard library and does not contact an RPC or
download anything. It checks checksums, coverage, window overlap, denominators,
histogram totals, family aggregates, and population-variance consistency.

Expected output includes `"status": "PASS"`, `"data_files": 28`,
`"targeted_windows": 63`, `"targeted_distinct_intervals": 2610000`, and
`"raw_data_reanalysis": false` (this is the unchanged aggregate verifier; run the
separate all-window extractor above for input-level checks). A failed check exits with an error; do not ignore it
or regenerate checksums to conceal a mismatch.

For the exact v1.3.0 audit checkout, add `--branch v1.3.0 --depth 1` to
`git clone`. Record `git rev-parse HEAD` alongside the version and use the
`SHA256SUMS` from the **same checkout**. The default branch can include later
documentation and tests. See [CITATION.cff](CITATION.cff) for the audit citation.

## Reproduce Figures and Tables

Python 3.10 or later is required. Plotting uses NumPy and Matplotlib; table export
uses only the standard library. No GPU, archive node, SSH access, RPC credentials,
or manuscript/LaTeX installation is needed for these commands. Dependency
installation requires package access; verification and plotting then run offline.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 scripts/verify.py
python3 scripts/reproduce_tables.py
python3 scripts/reproduce_figures.py --all-windows
```

Run these commands from the repository root. Outputs go to `outputs/`; rerunning
replaces files with the same generated names, not the input TSVs. Without
`--all-windows`, only the main figure products are generated. Use
`python3 scripts/reproduce_figures.py --out /path/to/new/figures` to choose a
different figure destination; table export has no output-directory option.

| Generated product | Contents |
|---|---|
| `outputs/tables/table1_*.tsv` through `table8_*.tsv` | Eight numeric table companions |
| `outputs/figures/figure1_multiscale.pdf` and `.png` | Multi-scale timing statistics and selected event markers |
| `outputs/figures/figure2_validator_timeline.pdf` and `.png` | Active counts and reconstructed MaxValidators |
| `outputs/figures/figure3_selected_proposer_atlas.pdf` | Eight selected windows, one per page |
| `outputs/figures/figure3_01.png` through `figure3_08.png` | Individual selected-window panels at 300 dpi |
| `outputs/figures/figure4_timeout_comparison.pdf` and `.png` | Two illustrative release-aligned comparisons: v14.0.0 and v21.1.4 |
| `outputs/figures/all_63_proposer_windows.pdf` | Optional complete 63-page proposer atlas |
| `outputs/figures/*_pages.tsv` | Atlas page-to-window/height lookup tables |

The frozen manuscript arranges the eight Figure 3 panels in two 2x2 groups; the
reproduction script exports individual pages. It does not typeset the manuscript.
All 11 timeout pairs have published bins, but the Figure 4 renderer displays only
the two listed examples. The all-window atlas is PDF-only, not 63 additional PNGs.
Font rendering and PDF metadata can vary with software versions; data and numeric
values are fixed by checksums, not by a byte-for-byte PDF equivalence claim.

[`requirements.txt`](requirements.txt) specifies compatible ranges, not a locked
environment. The original recorded versions and check scope are in
[`metadata/validation.json`](metadata/validation.json). The documentation update
was also checked with Python 3.12.14, NumPy 2.3.5 and Matplotlib 3.11.2. Record your
environment when reporting a reproduction:

```sh
python3 --version
python3 -m pip show numpy matplotlib
python3 -m pip freeze
git rev-parse HEAD
```

## Data and Manuscript Map

| Data directory | Contents | Manuscript use |
|---|---|---|
| [`data/archive`](data/archive) | Daily summaries; 7,348 multi-scale window summaries | Figure 1; Tables 2-3 |
| [`data/validators`](data/validators) | 137 contiguous active-count regimes; seven reconstructed setting regimes; symmetric comparisons | Figure 2; Tables 4-5 |
| [`data/proposer`](data/proposer) | 63 window summaries, two families, conditional counts, run summaries, histograms and selected panels | Figure 3; Tables 6-7 |
| [`data/timeout`](data/timeout) | 11 filtered before-after pairs, bins, modal rates, exclusions and width sensitivity | Figure 4; Table 8 |
| [`data/history`](data/history) | Release/code evidence, URLs, configuration stages, candidate on-chain changes | Table 1; Figure 1(e) |
| [`raw/representative_headers`](raw/representative_headers) | Original header RPC bodies, chunk manifests and response hashes | Two Figure 3 windows; v1.1.0 supplement |
| [v1.2.0 release assets](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.2.0) | All 63 windows' inputs; 31 downloadable assets | Complete targeted sample; see `metadata/all_windows_manifest.json` |
| [`audit/delay_cases`](audit/delay_cases) and [v1.3.0 asset](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.3.0) | Original rich RPCs, 225 interval records and field/alignment ledgers | Separate 75-case audit; not original selection reproduction |

The aggregate file inventory, row counts, sizes, original/public hashes and manuscript
roles are in [`metadata/datasets.tsv`](metadata/datasets.tsv). Fields and
denominators are explained in [the data dictionary](docs/DATA_DICTIONARY.md).
Raw-file provenance is separate in
[`raw/representative_headers/manifest.json`](raw/representative_headers/manifest.json).
`metadata/snapshot.json` and `metadata/validation.json` remain historical v1.0.0
records; the new raw audit does not overwrite them.
`scripts/reproduce_tables.py` exports numeric companion TSVs rather than the
typeset manuscript tables; it omits explanatory prose and citations from tables.

Useful entry points within the 28 public data files:

| File | Rows | Unit / key |
|---|---:|---|
| [`daily_intervals.tsv`](data/archive/daily_intervals.tsv) | 1,849 | Observed UTC date; count, mean (`avg`), p95 and maximum in seconds |
| [`multiscale_windows.tsv`](data/archive/multiscale_windows.tsv) | 7,348 | `(window_blocks, window_index)`; height bounds and timing summaries |
| [`active_count_regimes.tsv`](data/validators/active_count_regimes.tsv) | 137 | Contiguous block-height range with one measured count |
| [`maxvalidators_reconstructed_regimes.tsv`](data/validators/maxvalidators_reconstructed_regimes.tsv) | 7 | Reconstructed setting range; not a membership list |
| [`analysis_windows.tsv`](data/proposer/analysis_windows.tsv) | 63 | Analysis/acquisition bounds and original selection metadata |
| [`window_summary.tsv`](data/proposer/window_summary.tsv) | 63 | `window_id`; group counts and whole-window statistics |
| [`family_results.tsv`](data/proposer/family_results.tsv) | 2 | Pooled counts for `modal_10k` and `timeout_100k` |
| [`histogram_bins.tsv`](data/proposer/histogram_bins.tsv) | 7,686 | Window, proposer class, bin; includes overflow counts |
| [`transition_window_metrics.tsv`](data/validators/transition_window_metrics.tsv) | 12 | Two transitions x three widths x two sides |
| [`window_statistics.tsv`](data/timeout/window_statistics.tsv) | 22 | Eleven events x before/after; filtered retained counts |

TSVs use UTF-8, a header row and tab delimiters. Heights are integers; timestamps
ending in `Z` are UTC. Duration units are seconds unless a field explicitly ends
in `_ns`; variance is in seconds squared and percentages are in [0,100]. Empty
cells are not zeros. Join proposer files by window ID, not display order; use
`selected_windows.tsv` or an atlas page index to interpret figure panels. Consult
the data dictionary for fields whose height conventions differ between families.

## Definitions and Denominators

### Timing, thresholds and conditional probabilities

Let `t_h` be the header timestamp and `p_h` the proposer address at height `h`:

```text
interval ending at h:     delta_h = (t_h_ns - t_(h-1)_ns) / 1,000,000,000
consecutive indicator:    C_h = 1 if p_h == p_(h-1), otherwise 0
modal threshold in W:     q_W = 2 * estimated_mode_W
long-interval indicator:  L_h = 1 if delta_h >= q_W, otherwise 0
modal-relative rate [%]:  100 * sum(L_h) / n_W
consecutive rate [%]:     100 * sum(C_h) / n_W
long given consecutive:   100 * sum(C_h * L_h) / sum(C_h)
consecutive given long:   100 * sum(C_h * L_h) / sum(L_h)
```

The last two percentages answer different questions. A zero conditioning
denominator is undefined, not an observed 0%. Each family's conditional rate is
computed from **summed counts**, not an unweighted average of window percentages.
Each interval retains its own window's threshold when pooling.

The mode is estimated from all retained durations with bins `[k*b,(k+1)*b)`,
`b = 0.25 s` and origin zero. The lowest-time bin wins a tie; its centre is the
estimate. This is not the maximum frequency, median, mean, or a fitted density's
mode. Exact threshold equality is included. Changing bin width or origin can
change both rates and rankings; the baseline aggregate does not establish
robustness to those changes. Binned counts with an open-ended tail cannot recover
arbitrary new thresholds, exact ECDFs, or raw-data sensitivity analyses.

p95 and p99 denote the 95th and 99th percentiles of durations, not averages of the
slowest 5% or 1%. The main-analysis quantile convention is linear interpolation:
for sorted values `x[0]...x[n-1]`, set `r=(n-1)*p`, `j=floor(r)`, and interpolate
`x[j] + (r-j)*(x[j+1]-x[j])`; at an integer rank use `x[j]`. Population variance
uses `sum((x-mean)^2)/n`, and SD is its square root. Transition statistics are
published rounded to six decimals. The redraw/export scripts read these stored
statistics; they cannot re-estimate them from raw timestamps.

### Blocks, intervals, boundaries and sample versions

| Analysis | Inclusion rule | Denominator |
|---|---|---|
| Full retained archive | Intervals ending at heights 2 through 66,187,051 | 66,187,050 |
| Archive multi-scale windows | Non-overlapping **interval** ranges; first 10k window ends at 2..10,001 | Nominal 10k/100k/1M intervals; final partial window retained |
| Timing-selected proposer family | 41 disjoint windows; incoming contextual header supplies the first interval | 41 x 10,000 = 410,000 intervals |
| Release-publication proposer family | 22 disjoint windows; interruption retained | 22 x 100,000 = 2,200,000 intervals |
| Validator transition at H | Before blocks `[H-w,H-1]`, after `[H,H+w-1]`; crossing interval ending at H excluded | `w-1` internal intervals on each side |
| Filtered timeout comparison | 100,000 blocks on each side, with the separately documented exclusion | 99,999 per side, except v12 after: 99,998 |

All height ranges are inclusive. For interval-ending heights `[a,b]`, retrieve
headers `[a-1,b]`; the number of intervals is `b-a+1`, not the header count.
Context headers are not extra analysis observations. At each archive scale,
counts sum to 66,187,050; partial tails contain 7,050, 87,050 and 187,050 intervals
at the 10k, 100k and 1M scales, respectively. These are overlapping views of one
archive, not independent replications. Block/interval-weighted summaries also
differ from equal-calendar-day summaries when block production speeds change.

The released proposer aggregates use the completed **63-window** sample, not the
earlier 48-window working sample. Their consecutive counts sum to **47,987**.
The manuscript's separate proposer-specific eligibility analysis reports
**47,986 / 2,609,934**: it drops 63 incoming window edges and three additional
active-count-crossing edges, removing one consecutive pair. These are different
estimands, not a rounding discrepancy. The address-level eligibility records are
**not bundled here**; the 47,986 result cannot be independently recomputed from
these aggregates. Do not replace the released 47,987 histogram total with it.

Runs are maximal observed segments of the same proposer, not counts of equal
pairs: a run of length `k` contains `k-1` internal consecutive pairs. Complete-run
statistics exclude boundary-censored segments. Do not concatenate separate
windows, even when their height ranges are adjacent.

## Selection, Filtering and Interpretation

- The 41 timing-selected windows and 22 release-publication windows use different
  selection rules. They are not a random sample or a network-wide prevalence
  estimate. The eight displayed windows are illustrative, outcome-informed choices.
- A block interval is a difference between adjacent block-header timestamps,
  not a directly measured consensus execution, network, or transaction-finality
  duration. Proposer equality alone does not identify a failed consensus round.
- Proposer histograms are absolute counts on a logarithmic y-axis, not conditional
  probabilities. Group sizes are unequal. Their 0-15 s display hides the
  `[15,infinity)` overflow bin, but that bin remains in the totals. Zero bins are
  omitted without adding pseudocounts. Group-normalized comparisons need their own
  denominators; an exact ECDF requires the raw intervals.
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

The single-interruption exclusion is recorded in
[`excluded_intervals.tsv`](data/timeout/excluded_intervals.tsv). Its two rows
refer to the **same** interval under different window widths, not two distinct
halts. Archive-wide summaries retain interruptions; they are not a halt-filtered
baseline. Nor does the release contain an episode-excluded transition estimate,
placebo distribution, or block-bootstrap confidence interval. These require
additional raw-data analysis.

Code/release evidence in `history/` must also be distinguished from settings
actually used by a mainnet validator. Release publication, an on-chain upgrade
height, a queried staking parameter boundary, and an effective active-set change
are different events. The release's marker table is a selected source history,
not a complete deployment log or proof of local timeout configuration.

## Raw Data and Scope Limitations

Raw archive databases, the 66-million-row timestamp file, per-interval proposer
rows, raw commit/round/gas evidence for the detailed 75-case slow-episode study,
and original state-query response JSON are **not included in v1.0.0**. Consequently,
the aggregate checks cannot independently repeat extraction, mode estimation from
raw timestamps, or the rich-field case-study joins. See
[acquisition and coverage notes](docs/ACQUISITION.md) before obtaining additional
data. No unavailable data are presented as downloadable release assets.

**v1.2.0 addition:** timestamp differences, modal estimates and pair classifications
can now be recomputed for all 63 targeted windows, with original-RPC versus
header-projection provenance identified per window.

**v1.3.0 addition:** all received rich-field responses for 75 slow cases and 150
references, strict extraction and reconciliation are now public. Original
selection/pairing and full-window workload percentiles still require additional
source files. The rest of this section describes the broader audit contract.

### Extraction and audit contract for additional raw data

The intended evidence path is `RPC responses -> validated headers/state -> aligned
interval records -> window statistics/bins -> figures/tables`. v1.0.0 supplies the
last two stages; v1.2.0 supplies the input-header-to-summary stages for all
63 windows, and v1.3.0 supplies the selected-case rich-field audit. Neither is
full-archive raw-data extraction. For a new raw-data audit:

1. Fix the chain, height range, node/application versions, query method and
   collection time. Record the snapshot endpoints and response checksums; retain
   raw responses separately from parsed rows. A `/status` response alone does not
   prove complete historical coverage.
2. Check every requested height for omissions, duplicates and chain identity.
   Retain timestamp precision and adjacent block/hash relationships. Parse times
   as integer nanoseconds before subtraction; do not derive subsecond differences
   from floating-point Unix epoch timestamps. Report invalid/missing observations
   rather than filling them with zero.
3. Retrieve both endpoint proposers and the required boundary context. Record
   which intervals are retained, excluded or censored and why. Do not merge
   disjoint acquisitions into a run or count shared context twice.
4. For `delta_h = t_h - t_(h-1)`, retain commit records with their **own** height.
   To test the preceding-height round hypothesis, use `/commit?height=h-1`, or
   the `last_commit` in the full block at height `h`; verify its height is `h-1`.
   Do not label `/commit?height=h` as the preceding round. A compact header or
   `last_commit_hash` alone does not supply the round or signatures.
5. For workload/gas fields, retain the execution-result height and transaction
   linkage. Specify each tested lag explicitly rather than applying one implicit
   same-height join to round, timestamps and workload. Report availability for
   slow and reference observations separately.
6. Audit field states separately: **present zero, present nonzero, absent, null,
   invalid, and query failure**. Zero is a possible real round/gas value, not a
   missing-value substitute. The new `delay_rpc.py` parser implements these
   distinctions; it is not the unchanged historical analysis parser.
7. A scheduler or membership analysis needs the height-matched validator set,
   voting powers, relevant proposer-priority state, rounds and applicable software
   rules. Retrieve all validator pages and audit state-query schema changes.
   The active-count regime table cannot supply those missing inputs.
8. Release the extraction code, a field-presence/alignment audit, input hashes,
   exclusion ledger and raw-to-aggregate reconciliation together. Redrawing a
   histogram or passing checksums is not a substitute for this validation.

Header extraction is demonstrated for all 63 windows; missing-field handling and
lag alignment are audited for the separate 225-interval rich-field sample. This
is **not a claim that every check above is complete**: original collection time
and binary version were not recorded for the rich-field file, selection
companions remain pending, and signatures are not cryptographically verified.
Treat the selected-case association as exploratory, not a validated diagnostic.

### Outstanding reproducibility material

| Required material or analysis | Public release status |
|---|---|
| All 63 targeted proposer windows, including contextual headers and extractor | Included; original RPCs for 33, header projections for 30; [guide](docs/ALL_WINDOWS.md) |
| Raw 75-case evidence and 150 references, with presence/lag audit | Included in v1.3.0; [guide](docs/DELAY_CASE_AUDIT.md) |
| Original 75-case selection ledger and full before-window metadata | Pending; selection/pairing and workload percentile reproduction remain incomplete |
| Historical setting-query responses backing reconstructed boundaries | Hashes/provenance only; response bodies not included |
| Per-proposer eligibility records and six-setting modal-sensitivity outputs | Not included; baseline aggregates cannot reproduce these analyses |
| Full-archive proposer/round reanalysis | Not included in v1.0.0 through v1.3.0; the 225 selected intervals are not a full-history estimate |

Future full-archive reanalysis should use the same bounded archive and report
coverage, failures and selection rules independently of observed delays. The
existing 63 selected windows remain a selected sample; they are not relabelled as
an unbiased validation cohort. Any new block-window convention, raw subset or
recomputed result needs separate provenance and versioning. This documentation
update does not promote local prototypes to released results.

In the aggregate packaging, local filesystem paths, machine identifiers, connection details, manuscript
drafts, review notes, and vendor LaTeX templates are excluded. Collection-batch
identifiers have been replaced by stable neutral aliases. Numerical values and
window boundaries were not recomputed or altered during packaging. Newlines are
normalized to LF; original hashes in the inventory refer to the private source
copies before this public normalization. The v1.3.0 RPC asset instead preserves
the received JSONL bytes and response bodies unchanged through lossless gzip.

## Troubleshooting and Reporting

- **Checksum mismatch:** verify an untouched copy of the same tag/commit. Opening
  and resaving a TSV in spreadsheet software can change bytes, types or precision.
  Keep derived edits outside `data/` and do not mix a new README with an old
  checksum manifest.
- **Missing NumPy/Matplotlib:** activate the virtual environment and install
  `requirements.txt` with the same Python interpreter used to run the scripts.
  The plotting script selects the non-interactive `Agg` backend; no display server
  is needed. If the font cache is not writable, set `MPLCONFIGDIR` to a writable
  directory before plotting.
- **Unexpected count or percentage:** check whether the row counts blocks or
  intervals, whether it includes the incoming edge, whether it is filtered, and
  whether the denominator is all intervals, consecutive intervals, or long
  intervals. Consult the definitions above before pooling families.
- **Figure number or layout differs from a later manuscript:** use the frozen
  snapshot mapping and the generated page-index TSVs, not the current manuscript's
  figure order. The rendering scripts do not regenerate an entire paper PDF.

Please open a [repository issue](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/issues)
with the dataset version and commit, OS/Python/library versions, exact command,
affected file/window IDs, expected versus observed output, and verification error.
Do not post passwords, tokens, private endpoints, or confidential review material.
Please distinguish an aggregate reproduction issue from a request for raw evidence.

## Licenses and Attribution

- Data in `data/`, `raw/` and `audit/`, release data assets, and metadata/documentation: **CC BY 4.0**, see
  [LICENSE-DATA](LICENSE-DATA).
- Project-authored code in `scripts/` and `tests/`: **MIT**, see [LICENSE-CODE](LICENSE-CODE).
- Linked Osmosis, Cosmos SDK, CometBFT, forum and third-party materials retain
  their respective rights. Full third-party source archives and articles are not
  redistributed here. Dependencies retain their own licenses.

Attribute this dataset to Takaaki Yanagihara, cite the version actually used (1.3.0
for this rich-field audit, 1.2.0 for all-window evidence, 1.0.0 for the original aggregates) and its repository
URL, and identify any modifications you make. No DOI or publication acceptance is
claimed for this dataset or manuscript.

## 日本語概要

原稿の引用先は **[v1.0.0（2026年10月1日）](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.0.0)** です。
[初版の再現手順](docs/RELEASE_v1.0.0.md#日本語)から、集計データ28点と図表を検証できます。
対象はOsmosisの高さ **1〜66,187,051** で、終端より後のブロックは含みません。

- 全期間の窓別統計、日別統計、Validator数の時系列、設定上限の再構成を収録。
- 全期間のブロック間隔は **66,187,050区間**、Proposer分析は選定した **63窓・2,610,000区間** です。
- 全期間の同一ProposerペアのRound遷移表は、v1.0.0〜v1.3.0の公開資料だけでは再現できません。
- 2026年10月1日版の図1〜4と表1〜8の数値資料をローカルで再生成できます。
- 長時間停止を除外する暫定比較と、停止を含むProposer分析は別データです。
- 公開日は実適用日ではありません。相関を設定変更の因果効果とは解釈しません。
- 初版は集計データの公開です。生のアーカイブDB、全ブロックの行単位データ、
  75事例の詳細なcommit・round・gasデータは含みません。
- 検証スクリプトのPASSは、公開集計の整合性の確認です。元データの抽出、
  欠損値処理、commitの高さ対応まで独立に検証できたことを意味しません。
- v1.1.0では既存図の比較2窓について生RPC応答1,001件と抽出手順を追加しました。
  20,001ヘッダーから20,000区間を再計算でき、連続担当1,196件と全244ビンが一致します。
  この2窓版は履歴・回帰テスト用として維持しています。
- v1.2.0では全63窓の取得データと抽出手順を公開しました。33窓は元RPC、30窓は
  元ヘッダーの投影データです。全窓公開は、無作為抽出や全期間検証を意味しません。
- v1.3.0では75遅延事例・150対照の生RPC応答794件と監査を公開しました。
  13項目の報告値が一致し、roundの高さ対応と欠損処理を明示しています。
  元の選出表と10万ブロック分のメタデータは未受領のため、選出・対応付けの完全再現は未完了です。

検証: `python3 scripts/verify.py`。
再描画: `python3 scripts/reproduce_figures.py --all-windows`。
データはCC BY 4.0、コードはMITで利用できます。
