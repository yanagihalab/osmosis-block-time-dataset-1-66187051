# Acquisition and Coverage Notes

**v1.2.0 update:** evidence and tested extraction are available for **all 63**
completed proposer windows (2,610,065 acquired headers / 2,610,000 intervals).
33 windows have original `/blockchain` responses; 30 have original-header
projections, not full original RPC bodies. See [ALL_WINDOWS.md](ALL_WINDOWS.md)
for files, commands and limitations.

**v1.3.0 update:** the separate 75-case / 150-reference rich-field file is now
published with a strict extraction and alignment audit. See
[DELAY_CASE_AUDIT.md](DELAY_CASE_AUDIT.md). Its original selection ledger and
full before-window metadata remain pending.

## What This Release Can Reproduce

The v1.0.0 component reproduces plotted aggregate distributions, frozen window-summary
comparisons and numerical table companions. It preserves source fingerprints and
window boundaries but does not enable independent repetition of every raw-data
analysis in the manuscript. The publication package is deliberately separate from
private machine paths, credentials, large archive databases and manuscript drafts.

## Obtaining Additional Raw Evidence

Use an Osmosis archive node with verified historical coverage through height
66,187,051. Public RPC availability and historical retention are not guaranteed.
Do not assume a successful latest-height query demonstrates historical coverage.

1. Query `/status` and record chain ID, earliest/latest heights and timestamps.
2. Retrieve block headers at the required heights using `/block?height=H`, or a
   verified bounded `/blockchain?minHeight=A&maxHeight=B` response. Check every
   returned height for duplicates, omissions, chain identity and timestamp format.
3. Store header time and proposer address. Calculate adjacent differences using
   integer nanoseconds. Do not silently round timestamps through floating-point
   Unix epoch seconds.
4. For an interval-ending range [a,b], obtain headers [a-1,b]. A successor at b+1
   may also be required to establish complete run boundaries. Refer to
   `data/proposer/analysis_windows.tsv` for the original acquisition/context plan.
   Preserve right-boundary censoring where the successor was not retrieved.
5. At required heights, obtain `/validators` with all pages and verify the reported
   height and total. Counts do not determine identities, voting powers or jail state.
6. Commit/round/participation investigations require height-aligned `/commit` and
   execution results. A block's `last_commit` is for its predecessor; do not join its
   round or signatures to the containing block as if they were same-height data.
7. Staking parameters at old heights may require the legacy parameter-subspace
   query rather than the current staking query. Empty/default-looking responses
   must not be interpreted as a configured limit of zero.

RPC responses and API details vary across historical software. This document is
an acquisition checklist, not a tested universal downloader or a promise that a
particular public endpoint still serves this archive. Limit concurrency, retry
bounded failures, keep response checksums, and report gaps explicitly.

## Do Not Re-extract Existing Windows Accidentally

The 63 targeted windows are fully analysed in this aggregate release. Their
interval-ending ranges are pairwise disjoint. Acquisition ranges may overlap at
contextual endpoints; those context headers are not additional analysed intervals.
The inventory describes the original retrieval plan; the v1.2.0 asset manifest
maps every window to its downloadable evidence. Reuse these assets instead of
querying the same headers again. For additional ranges, reuse an existing verified
header at a shared endpoint.

## Evidence Not Included

- The full raw archive and the 66,187,051-row block-time source.
- Full original RPC bodies for the 30 header-projection windows. All 2,610,000
  targeted intervals can nevertheless be reconstructed from the released headers.
- Original selection/pairing and full-window metadata for the detailed 75-case
  study; its received raw commit/round/signature/gas responses are now published.
- Raw historical MaxValidators state-query responses and the conference-range
  reproduction panel.
- A full history of validator membership, bonded/jail state or voting powers.

The compact active-count regime table covers every height but cannot reconstruct
all individual block timestamps or any validator identity. The MaxValidators
history reconstructs settings between reported boundary checks; it is not proof
that no unobserved intermediate setting change occurred.
