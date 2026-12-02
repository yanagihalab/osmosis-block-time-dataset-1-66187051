# v1.3.0 - Raw RPC Audit of 75 Slow Cases and 150 References

Publishes all 794 received original responses: 344 blocks, 225 commits and 225
execution-result responses. The single 20.9 MB gzip asset is lossless; original
body hashes, strict extraction code, tests and ten audit tables are included.
No manuscript or Overleaf files were changed.

## Verified

- 75 intervals >=10 s and 150 selected references <5 s.
- All 13 explicitly transcribed numerical claims match the extraction.
- 124 embedded/direct commit objects agree exactly, including signatures.
- Explicit height alignment: reference positives are 28/150 for round at `h`,
  but 4/150 for round at `h-1`; slow-case positives are 74/75 for both.
- Missing values are not zero-filled. All round fields and per-transaction gas
  fields are present; 17 null execution-result containers are confirmed empty
  blocks, while 119 predecessor execution responses were not collected.
- 56 unit tests pass on Python 3.12 and 3.14.

## Reproduce and Scope

See [the audit guide](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/blob/v1.3.0/docs/DELAY_CASE_AUDIT.md)
for download, extraction, field definitions and reconciliation commands.

The original case/control selection ledger and complete before-window metadata
remain unavailable in this release. Full selection/pairing and window-wide
workload percentiles are therefore **not yet reproduced**. This audit is of
225 selected intervals, not a round/gas audit of all 63 windows, a signature
verification, scheduler replay or causal analysis.

The [v1.2.0 all-window assets](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/releases/tag/v1.2.0)
remain pinned and available; they are not duplicated here. The original 28
aggregate files are unchanged. Data: CC BY 4.0. Code: MIT.
