# Acquisition and Coverage Notes

**v1.1.0 update:** original `/blockchain` responses and tested extraction are now
available for two representative proposer windows (20,001 headers / 20,000
intervals). See [RAW_SUBSET.md](RAW_SUBSET.md) for the exact public files, commands
and remaining limitations. The 75-case rich-field records are still not included.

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
The inventory describes the original retrieval plan, not downloadable raw assets.
If obtaining raw data, reuse an existing verified header at a shared endpoint.

## Evidence Not Included

- The full raw archive and the 66,187,051-row block-time source.
- Individual timestamp/proposer rows for all 2,610,000 targeted intervals. v1.1.0
  makes 20,000 of those intervals independently extractable from original RPCs.
- Raw commit, round, signatures and gas results for the detailed 75-case study.
- Raw historical MaxValidators state-query responses and the conference-range
  reproduction panel.
- A full history of validator membership, bonded/jail state or voting powers.

The compact active-count regime table covers every height but cannot reconstruct
all individual block timestamps or any validator identity. The MaxValidators
history reconstructs settings between reported boundary checks; it is not proof
that no unobserved intermediate setting change occurred.
