# v1.2.0 - Evidence and Extraction for All 63 Windows

Expands the two-window v1.1.0 supplement to **all 63 completed targeted windows**,
without acquiring new blocks or changing the manuscript. All 28 aggregate data
files from v1.0.0 remain unchanged.

- 43 acquisition ranges; 2,610,065 unique acquired headers; 2,610,000 intervals.
- 33 windows: unchanged original header RPC responses and chunk manifests.
- 30 windows: original-header projections; full original RPC bodies are not
  available in this release. Private wrapper records are omitted, original header
  lines retained byte-for-byte, and gzip recompressed.
- 31 versioned, checksummed release assets; a per-window provenance index.
- Standard-library download, extraction and reconciliation for every window.
- Reproduces 47,987 consecutive intervals and exactly matches 7,686 histogram
  cells against the frozen public aggregates.
- All 2,610,000 interval records also match the earlier local exports field by
  field; 37 offline tests pass. Validation reports and original export hashes are
  included, without private machine paths.

Start with [the all-window guide](https://github.com/yanagihalab/osmosis-block-time-dataset-1-66187051/blob/v1.2.0/docs/ALL_WINDOWS.md).
The source ZIP alone does not contain the large inputs: the documented download
command fetches the 31 assets attached to this release and validates their hashes.

This is all **targeted** windows, not every proposer record in the full archive
and not a new random sample. It does not add commit rounds, gas evidence, the
separate 75-case field audit or cryptographic signature verification. The original
two-window fixture remains for regression tests, not as the current scope.
