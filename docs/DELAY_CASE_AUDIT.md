# Audit of 75 Slow Cases and 150 Reference Intervals (v1.3.0)

This supplement publishes the complete received `rpc_details.jsonl`, not a
representative subset of its cases. It preserves all **794 original responses**
and supplies a strict extractor, field-presence audit, height-alignment checks
and reconciliation of 13 previously reported numerical claims. No manuscript
or Overleaf file was changed. The separate [all-63-window release](ALL_WINDOWS.md)
remains available; its header evidence does not provide round/gas coverage for
all 2,610,000 intervals.

## Evidence and Provenance

| Item | Coverage |
|---|---|
| Chain | `osmosis-1` |
| Original before-transition block window | 29,694,616-29,794,615 inclusive |
| Active-count transition used by the original study | 29,794,616; 150 to 120 |
| Received `/block` responses | 344 distinct heights; both endpoints of all 225 intervals |
| Received `/commit` responses | 225 interval-ending heights |
| Received `/block_results` responses | The same 225 interval-ending heights |
| Selected interval-ending heights | 29,743,073-29,748,999, sparse rather than continuous |
| Slow cases / references recovered from durations | 75 with duration >=10 s / 150 with duration <5 s |
| Uncompressed JSONL | 60,657,726 bytes |
| Release gzip | 20,914,837 bytes |

The immutable asset is
[`delay75_rpc_details.jsonl.gz`](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/download/v1.3.0/delay75_rpc_details.jsonl.gz).
Its SHA-256 is
`60cd5d3fda7454feac2f09c7635d35b2c4ef54e18b231070c0e50f0adc579288`.
The original uncompressed SHA-256 is
`20feb53388af3a93baf496d138f75825ece7858d0a5a01753eaf25c5a2b6f200`.
See [the manifest](../raw/delay_cases/manifest.json).

Compression is lossless: decompression reproduces the received JSONL bytes,
including each original `raw_response_utf8` string. No response was synthesized
from an aggregate or re-queried for this release. The wrapper records method,
height, success/error state, HTTP status, request attempts/duration, body length
and body SHA-256. **Original collection time and node binary version were not
recorded**; the packaging date must not be used as their substitute.

All 794 envelopes report success and HTTP 200; their body lengths and stored
SHA-256 values match. There are no duplicate method/height keys. The extractor
also verifies chain, height, adjacent block IDs and signed-header equality.
These are consistency checks, not cryptographic verification of signatures or
an independently recomputed block hash.

## Reproduce Offline

From a checkout of tag `v1.3.0`, using Python 3.10 or later:

```sh
python3 scripts/verify.py
python3 -m unittest discover -s tests -v
python3 scripts/audit_delay_cases.py download --assets outputs/delay75_assets
python3 scripts/audit_delay_cases.py reproduce \
  --raw outputs/delay75_assets/delay75_rpc_details.jsonl.gz \
  --out outputs/delay75_reproduction
```

Only `download` needs network access. No SSH, RPC, GPU, third-party Python
packages or manuscript files are required. Use a new output directory; an
existing directory is not overwritten. The expected status is
`PASS_WITH_SCOPE_LIMITATIONS`, not a claim that original selection has been
fully reproduced. Tests cover both valid zeros and missing/invalid values,
height mismatches, hash errors, duplicate records and empty-block execution
results. The release was tested with Python 3.12 and 3.14.

The published audit tables are in [`audit/delay_cases/`](../audit/delay_cases/).
Compare their hashes with `output_sha256` in
[`metadata/delay_cases_validation.json`](../metadata/delay_cases_validation.json).
That validation file also records the exact extractor hashes. The 28 original
aggregate files and their historical metadata remain unchanged.

## Interval and Height Alignment

For the interval ending at height `h`, define `delta_h = t_h - t_(h-1)` and
`C_h = 1[p_h = p_(h-1)]`. Timestamps are parsed as integer nanoseconds before
subtraction. No floating-point epoch-time subtraction is used.

| Export | Source and meaning |
|---|---|
| `current_round` | `/commit?height=h`, commit's own height checked as `h` |
| `predecessor_round` | `/block?height=h` -> `last_commit`, own height checked as `h-1` |
| `current_*_slots` | Signature flags in commit `h` |
| `predecessor_*_slots` | Signature flags in commit `h-1` |
| `current_gas_*` | Transaction execution results at `h` |
| `predecessor_gas_*` | Results at `h-1`, only where that response was actually collected |

The version-pinned CometBFT
[block/commit specification](https://github.com/cometbft/cometbft/blob/v0.38.17/spec/core/data_structures.md)
identifies LastCommit as the previous block's commit, and the
[BFT-time specification](https://github.com/cometbft/cometbft/blob/v0.38.17/spec/consensus/bft-time.md)
relates a header timestamp to the previous commit's weighted vote timestamps.
These references explain why lags must be explicit; they do not establish which
binary collected this dataset or make a header interval a direct stopwatch of
consensus execution. Both alignments are retained, not silently relabelled.

Where both encodings are present, **124 entire embedded/direct commit objects**,
including signatures, match exactly at the same commit height. Of these,
**106** supply an additional direct-commit cross-check for the 225 target
intervals; 18 belong to contextual blocks. The other targets still have an
embedded predecessor commit, but not a separately queried predecessor commit.

## Main Audit Results

| Metric | Slow cases (75) | References (150) |
|---|---:|---:|
| Median interval [s] | 11.174020074 | 1.443657681 |
| Consecutive proposer | 74 | 4 |
| Positive round at `h` | 74 | 28 |
| Positive round at `h-1` | 74 | 4 |
| Median transaction count at `h` | 13 | 3 |
| Median absent signature slots at `h` | 46 | 45 |
| Available gas results at `h` | 75 | 150 |
| Available gas results at `h-1` | 21 | 85 |

For these **225 selected intervals**, `C_h` and the indicator of a positive
predecessor round agree in every row. This is a sample-level observation, not a
protocol identity, diagnostic validation across all 63 windows, or proof of
causation. Same-height and predecessor-height rounds answer different questions:
the 28 reference positives at `h` must not be described as 28 positives at `h-1`.

Grouping sorted slow heights into a new episode whenever the gap exceeds 100
blocks produces **12 episodes**; the largest contains **57 cases** at
29,743,114-29,743,736. Cases are therefore temporally clustered rather than 75
independent replications. The 150 references were duration-selected by the
original study, not a random population control group.

All **13 transcribed claims** in
[`reported_claims.json`](../raw/delay_cases/reported_claims.json) match the new
extraction, with rounding applied only where specified. This covers case/control
counts, medians, consecutive counts, same-height positive-round count and episode
counts. It does **not** certify every sentence or workload percentile in the
manuscript, nor reconstruct the original case-to-control pairing.

## Missing Fields, Zeros and Participation

- Every inspected round field is present and valid: **344 embedded + 225 direct
  observations**. These overlap in commit height and must not be counted as 569
  independent consensus events. Round zero is a valid observation.
- All **1,752 transaction-result records** have explicit `gas_wanted`, `gas_used`
  and `code` values. No absent/null/invalid gas field was converted to zero.
- **17 `txs_results: null` responses** correspond to blocks independently verified
  to contain zero transactions. Only these explicitly empty blocks have empty-sum
  gas totals of zero. A missing result container is not handled the same way.
- Predecessor execution results are **not collected for 119/225 intervals**
  (54 slow, 65 reference). Their gas cells stay empty with state
  `QUERY_NOT_COLLECTED`. Availability is unequal, so available-only workload
  comparisons are not treated as full-cohort estimates.
- Signature flags are read explicitly: 1 absent, 2 committed, 3 nil. Missing
  flags are not inferred from an address. Slot counts are not voting-power
  percentages, a complete record of messages exchanged, or proof of jailing.
  This release does not provide validator voting powers or verify signatures
  cryptographically.

The parser distinguishes `PRESENT_ZERO`, `PRESENT_NONZERO`, `ABSENT`, `NULL`,
`INVALID` and `QUERY_NOT_COLLECTED`. Failed RPC envelopes are rejected with
`QUERY_FAILED`; malformed/contradictory inputs stop extraction rather than
producing a successful partial audit. Field exceptions and per-response ledgers
are published, including legitimate null empty-block containers.

## Output Dictionary

| File in `audit/delay_cases/` | Unit / purpose |
|---|---|
| `response_index.tsv` | 794 original records, line numbers and response hashes |
| `intervals.tsv` | 225 intervals; exact duration, endpoint proposers, explicit lags, participation/workload and source hashes |
| `group_summary.tsv` | Two groups; counts, medians and available/missing denominators |
| `round_proposer_crosstab.tsv` | Group x lag x round x consecutive indicator |
| `episodes.tsv` | 12 clusters using the documented 100-block gap rule |
| `commit_crosschecks.tsv` | 124 embedded/direct full-object comparisons |
| `field_presence_by_response.tsv` | Method, query height, response hash, field, state and occurrence count |
| `field_presence_summary.tsv` | Pooled field-state counts, including overlapping commit observations |
| `field_exceptions.tsv` | Null/absent/invalid/uncollected observations; transaction/signature index where relevant |
| `reported_claims_reconciliation.tsv` | The 13 explicit claims and recomputed values |

All TSVs use header rows. Heights are inclusive integers; `Z` timestamps are UTC;
`delta_ns` is exact; gas is protocol gas, not seconds. Empty numeric cells mean
unavailable, never zero. In the field ledger, `query_height` is the response's
height; a block's `last_commit.*` fields belong to the preceding commit height.
Use the explicit height columns in `intervals.tsv` for joins. Recover individual
transaction/signature fields from the indexed original response body.

## Selection Reproduction Still Pending

The original design used the 99,999 internal intervals in the 100,000-block
before window. The received sparse RPC file can reconstruct all received cases
and references, but cannot prove that they exhaust the qualifying population.
It also cannot recover which reference was assigned to which slow case.

The following original companion files have not yet been received or published:

- `validator_150_to_120_pre100k_case_controls.tsv`: original selection/pairing ledger.
- `validator_150_to_120_pre100k_block_meta.tsv.gz`: full 100,000-block metadata.

When available, check contiguous unique heights and endpoint identities, derive
all 99,999 durations, reproduce the >=10 s case set, and compare the exact
case/control IDs and before/after assignments. The historical selector searches
each slow case in height order, before then after, at distances 11-10,000 blocks,
requires duration <5 s, excludes heights within 10 blocks of any slow case,
and does not reuse controls. These rules describe the old implementation; their
full-window application has **not** been verified by this RPC-only release.
The full-window transaction/size percentiles likewise remain pending.

## Privacy, Licensing and Interpretation

Public-chain transactions, proposer/signer addresses and signatures are retained
as evidence. Automated screening checked 794 response bodies and 3,130 decoded
transactions for private-path, credential and endpoint markers without a hit.
This is a bounded screen, not proof that arbitrary blockchain text can contain
no personal data. No private manuscript, review document, account credential or
server path is included in this supplement. Source-node identity is not inferred.

Data and documentation: CC BY 4.0; project-authored code: MIT. This release adds
an audit trail, not an outcome-independent cohort or a causal estimate. The
63-window header release and the 225-interval rich-field audit have different
coverage and must not be conflated.
