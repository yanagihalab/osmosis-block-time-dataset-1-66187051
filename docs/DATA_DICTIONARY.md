# Data Dictionary

This dictionary describes the unchanged v1.0.0 aggregate tables. For the all-63
window evidence types, extraction schema and per-interval outputs, see
[ALL_WINDOWS.md](ALL_WINDOWS.md). The earlier two-window envelope specification
remains in [RAW_SUBSET.md](RAW_SUBSET.md). The separate rich-field audit is
documented in [DELAY_CASE_AUDIT.md](DELAY_CASE_AUDIT.md).

All tabular files are UTF-8 TSV with one header row. Empty cells indicate not
applicable, unavailable or unverified values, **not zero**. Timestamps explicitly
ending in `Z` are UTC; fractional digits in exported timestamps are retained.
Height endpoints are inclusive unless a bin edge explicitly says `exclusive`.

## Common Fields

| Field or pattern | Meaning |
|---|---|
| `window_id`, `source_window_id` | Stable analysis-window identifier, not a claim about sequence rank |
| `family=modal_10k` | Timing-selected 10,000-interval windows, including lower-rate comparisons |
| `family=timeout_100k` | Release-publication 100,000-interval proposer windows |
| `interval_start_height`, `interval_end_height` | First/last interval-ending height; incoming timestamp at start minus one is required |
| `start_height`, `end_height` | Interval-ending heights for archive summaries; block endpoints for regimes and filtered timeout windows |
| `start_time`, `end_time` and `_utc` forms | Header times of the stated endpoints; not observer arrival times |
| `window_blocks` in `archive/` | Legacy name for nominal number of intervals, not blocks |
| `window_blocks` in transition metrics | Blocks per side; internal interval denominator is this value minus one |
| `window_blocks_each_side` | Number of blocks in the filtered timeout sample before exclusions |
| `interval_count` | Actual valid retained interval denominator for this row |
| `mean_seconds`, `median_seconds`, `p50_seconds` | Mean and median durations in seconds; p50 is the median |
| `p90_seconds`, `p95_seconds`, `p99_seconds` | Quantiles of durations, not averages of the slowest tail |
| `stddev_population_seconds` | Population SD with divisor n (ddof=0) |
| `variance_seconds_squared` | Population variance in seconds squared |
| `cv`, `coefficient_of_variation` | Population SD divided by mean; dimensionless |
| `min_seconds`, `max_seconds` | Minimum/maximum retained interval |
| `over_10_seconds_pct`, `ge10_percent`, `at_least_10s_count` | Legacy fixed-threshold measures using >=10 seconds; not the modal-relative measure |
| `at_least_60s_count` | Number of durations >=60 seconds |
| `over_2x_local_mean_*` | Legacy local-mean measure; distinct from the modal measure |
| `mode_seconds` | Centre of the highest-count 0.25-second bin across retained durations |
| `mode_bin_left_seconds`, `mode_bin_right_seconds_exclusive` | Modal-bin bounds [left,right) |
| `mode_bin_count`, `mode_tied_bin_count` | Count of observations in the selected bin; number of bins tied at the maximum |
| `threshold_ns`, `threshold_seconds` | Twice the modal-bin centre, in nanoseconds or seconds |
| `ge2mode_count`, `ge2mode_percent` | Count satisfying interval >= threshold; 100 times count / interval_count |
| `active_validator_counts` | Semicolon-separated measured counts encountered; multiple values mean a mixed window |
| `active_validator_count` | A single count where applicable; inspect the plural field for mixed regimes |
| `max_validators` | Reconstructed configured staking upper limit, not measured active count |
| `source`, `dataset_id` | Neutralized collection batch identifiers; original host labels are not published |

`mode_seconds` is a histogram-based estimator, not a fitted distributional mode.
It uses all durations, including those beyond the display range. Quantiles in the
main analysis use linear interpolation; published transition metrics are rounded
to six decimals, matching the table source.

## Proposer Counts and Conditional Denominators

`same_proposer_pairs` / `same_count` are **consecutive-proposer intervals**, meaning
`proposer[h] == proposer[h-1]`. `different_count` is their complement. Histograms
contain absolute counts; Figure 3 uses a log y-axis. There is no normalization of
the 100,000-interval windows to 10,000 intervals.

In `family_results.tsv` and contingency tables:

- `same_long`: consecutive and interval >= twice its whole-window modal-bin centre.
- `same_short`: consecutive and below that threshold.
- `different_long`, `different_short`: analogous complementary counts.
- `same_pct`: 100 * consecutive / all intervals.
- `ge2mode_pct`: 100 * long / all intervals.
- `long_given_same_pct`: 100 * same_long / all consecutive intervals.
- `same_given_long_pct`: 100 * same_long / all long intervals.
- Window-level `same_proposer_and_ge2mode_count`, `ge2mode_given_same_pct`, and
  `ge2mode_given_different_pct` use the corresponding window's denominator.

`observed_runs` includes observed segments at boundaries. `censored_runs` and
`boundary_censored_runs` flag runs whose true extent is not fully observed.
`complete_runs` includes singleton runs; `repeated_complete_runs` requires length
at least two. `pct_complete_repeated_runs` uses only complete repeated runs;
`pct_all_complete_runs` uses all complete runs. `right_context_present` records
whether a successor block was available to classify the right run boundary.
Never join separate windows into a continuous run.

`proposer/histogram_bins.tsv` uses 60 finite bins [0,0.25), ..., [14.75,15)
and one `overflow=1` bin [15,infinity). Its empty upper edge is intentional.
The tail is retained in totals but not drawn on a 0-15-second axis. Zero-count
bins are omitted on log plots, without pseudocounts. `histogram_manifest.tsv`
provides group sizes; `selected_windows.tsv` maps manuscript panels to full IDs.

## Filtered Timeout Comparison

`timeout/` is separate from the unfiltered release-family proposer analysis.
The primary window width is 100,000 blocks per side. Windows contain 99,999
internal adjacent intervals, except the v12 after sample (99,998). The 21,782.246435024-
second interval ending at height 6,287,088 is excluded only in this sensitivity
analysis. No timestamp difference bridging the excluded observation is introduced.

`candidate_interval_count`, `excluded_interval_count`, `excluded_interval_end_heights`,
`excluded_intervals_json`, and `retained_interval_sum_seconds` document filtering.
`largest_interval_variance_share_pct` is the largest retained interval's squared
deviation contribution divided by the sum of squared deviations. `stddev_change_pct`
is 100*(SD_after/SD_before-1); variance changes are not the same percentage.
Fields beginning `before_` and `after_` carry that side's metric. Fields beginning
`other_` identify known overlapping events; they are not exhaustive confounder data.

Histogram bins are [0,0.25), ..., [9.75,10), and [10,infinity), with `inf` in the
last upper-edge field. `percentage_of_all_side_intervals` includes that tail in its
denominator. `mode_exceedance.tsv` uses the full retained sample, not visible bins.
`block_count_sensitivity.tsv` includes additional block widths and must not be
pooled with the primary 100,000-block comparison.

## Historical Evidence

`release_published_utc` / `release_time_utc` / marker `time_utc` identify a release's
publication, not deployment. `mainnet_activation_status=NOT_VERIFIED` and empty
activation-height fields are explicit missing evidence. `scope` and
`application_policy` distinguish fresh-configuration defaults from other overrides.
`source_*_url`, `release_url`, and `commit_sha` retain traceable public provenance.
Timeout and related timing durations are in seconds.

`onchain_consensus_candidates.tsv` checks previously identified candidates only.
Its `coverage` field must not be interpreted as an exhaustive every-height search.
`before_sha256`, `after_sha256`, and `header_sha256` identify the original responses;
the raw responses themselves are not bundled in this release.

## Integrity Metadata

`metadata/datasets.tsv` gives the public file checksum, original-source checksum,
row count, size, omitted columns, and intended figure/table use. An original checksum
need not match the public checksum after LF normalization or removal of local paths.
`SHA256SUMS` covers committed release files except itself. Neither checksums nor
successful aggregate checks prove the correctness of the original extraction.

## Rich-Field Audit Supplement

The separate v1.3.0 tables in `audit/delay_cases/` use explicit current-height and
predecessor-height fields, with unavailable cells left empty. Their schema and
missingness definitions are in [DELAY_CASE_AUDIT.md](DELAY_CASE_AUDIT.md#output-dictionary).
They do not change the 28 aggregate datasets documented above.
