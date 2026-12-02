# All 63 Completed Proposer Windows (v1.2.0)

This release expands input-level reproducibility from the two-window v1.1.0
fixture to **every completed targeted window**. It does not select another
representative subset, acquire new blocks, or modify the manuscript. The original
63-window aggregate tables are unchanged.

## Coverage and Evidence Types

| Public source | Acquisition ranges | Windows | Intervals | Unique acquired headers | Evidence |
|---|---:|---:|---:|---:|---|
| dataset_01 | 13 | 30 | 300,000 | 300,013 | Header projections |
| dataset_02 | 3 | 4 | 40,000 | 40,003 | Original header RPCs |
| dataset_03 | 3 | 3 | 30,000 | 30,003 | Original header RPCs |
| dataset_04 | 2 | 4 | 40,000 | 40,002 | Original header RPCs |
| dataset_05 | 22 | 22 | 2,200,000 | 2,200,044 | Original header RPCs |
| **Total** | **43** | **63** | **2,610,000** | **2,610,065** | Mixed, explicitly labelled |

The source IDs match [`analysis_windows.tsv`](../data/proposer/analysis_windows.tsv).
It lists every inclusive analysis and fetch range. The
[asset manifest](../metadata/all_windows_manifest.json) lists every release asset,
byte size, SHA-256 digest, source range and assigned window ID. The
[evidence index](../metadata/all_windows_evidence.tsv) identifies the evidence type
and validation result of each of the 63 windows. These targeted ranges are
disjoint in their analysed intervals; **they are not the full 1-66,187,051 archive**.
41 windows were timing-selected and 22 were release-publication-aligned. Full
coverage of this sample does not remove the original selection bias.

### Original RPCs for 33 windows

Thirty TAR assets contain unchanged gzip chunks and their original chunk
manifests. Each gzip line has `start_height`, `end_height` and
`raw_response_utf8`. The latter is the original `/blockchain` JSON response body,
not a response reconstructed from a CSV. Its `result.block_metas` records include
the header, block ID, block size and transaction count. Header timestamps, proposer
addresses, height, chain ID and predecessor hashes are used by the extractor.

The original chunk byte hashes, batch boundaries, header counts, first/last rows
and cross-chunk hash links are verified. TAR container metadata are normalized;
the enclosed gzip and chunk-manifest bytes are not rewritten. Source manifests
containing machine names or local paths are not distributed. Header metadata are
not full blocks with transactions, commits or execution results.

### Header projections for 30 windows

`all63_dataset_01_header_projection.jsonl.gz` contains 300,013 records across 13
ranges. Each has `type="header"`, integer `height`, `header`, `block_id`, and
`source_record_sha256`. Original header lines are retained **byte-for-byte**;
non-header metadata/validation wrapper lines containing local provenance paths
are omitted and the gzip stream is recompressed. The public manifest records this
transformation and the checksum of the original local projection file.

These are previously saved header projections, **not original full RPC response
bodies**. Original source-record hashes are retained for provenance but cannot be
independently revalidated without those original records. The extractor validates
the available headers, continuity within each range and public asset hashes. It
does not fabricate missing RPC bodies, transactions, rounds or gas fields.

## Download and Reproduce

Python 3.10+ and its standard library are sufficient. No GPU, archive-node access,
SSH credentials or analysis-library installation is needed. Use a checkout of
tag `v1.2.0` and run from its root:

```sh
python3 scripts/verify.py
python3 -m unittest discover -s tests -v
python3 scripts/all_windows.py download --assets outputs/all63_assets
python3 scripts/all_windows.py reproduce --assets outputs/all63_assets --out outputs/all63_reproduction
```

The download command fetches **31 release assets** from the version-pinned GitHub
release, checks their sizes and SHA-256 hashes, and reuses only verified existing
files. It does not contact an Osmosis RPC. An interrupted download can be rerun;
partial files never become final assets. A corrupted existing final file produces
an error instead of being silently overwritten.

The 31 assets require approximately 0.82 GiB; allow several GiB of free disk for
inputs, temporary extraction and per-interval outputs. Extraction thereafter runs
offline and processes one acquisition asset at a time. A new `--out` directory is
required for each run; incomplete work is not published as a successful result.

Expected final line:

```text
PASS: all 63 windows, 2,610,000 intervals, 47,987 consecutive intervals, 7,686 histogram cells
```

## Outputs and Extraction Rules

| Output under `--out` | Contents |
|---|---|
| `windows/<window_id>.headers.tsv.gz` | Header height, exact UTC time and integer nanoseconds, proposer, block/predecessor hashes, boundary role |
| `windows/<window_id>.intervals.tsv.gz` | One row per interval ending at h; duration, both endpoint proposers, consecutive and modal-threshold indicators |
| `window_summary.tsv` | Recomputed counts, quantiles, population SD, modal estimates and conditional rates for all 63 windows |
| `histogram_bins.tsv` | 7,686 exactly reconciled proposer-conditioned histogram cells |
| `evidence_by_window.tsv` | Window-to-asset provenance and reconciliation status |
| `validation.json` | Counts, source/code/output hashes and explicit limits of verification |

The extraction validates chain ID, required fields, duplicate/missing heights,
timestamp order and adjacent block-hash linkage. It parses timestamps as integer
nanoseconds **before subtraction**. For interval-ending heights `[a,b]`, headers
`[a-1,b]` provide `b-a+1` observations. A right-context header, where available,
does not create another analysed interval. The sum of per-window exported headers
is **2,610,105**, including shared context; distinct acquired headers are
**2,610,065**. Do not confuse either with the **2,610,000** analysed intervals.

For each window, `C_h = 1[p_h = p_(h-1)]`. Mode estimation uses all valid durations,
0.25-second bins, origin zero, the lowest bin on a tie, and that bin's centre.
The long-interval flag uses the inclusive threshold `delta_h >= 2 * mode_W`.
Quantiles use linear interpolation and SD uses the population denominator.
Histogram bins are left-closed/right-open; the `[15 s, infinity)` cell is retained.
No duration is dropped merely because it lies beyond a plotting limit.

The v12 after proposer window retains the interruption ending at 6,287,088, as in
the original proposer dataset. The separate filtered `data/timeout` analysis has
a different denominator/exclusion policy; this workflow does not substitute for
or overwrite it. Nor does it recalculate the separate A5 eligibility result
47,986/2,609,934. The baseline 63-window total remains 47,987/2,610,000.

Each recomputed window is reconciled against the frozen public summary: integer
counts and all histogram cells exactly, floating statistics within absolute and
relative tolerance `1e-10`. Failure aborts output publication. See the archived
[all-window audit](../metadata/all_windows_validation.json). The small legacy
two-window regression test is also retained; it is not the coverage of this release.

Before publication, all **2,610,000** regenerated interval records were also
compared exactly, field by field, with the earlier local analysis's TSV exports;
see [the cross-check](../metadata/all_windows_crosscheck.json). This verifies the
two extraction implementations agree on these inputs; it is not independent
on-chain authentication. `scripts/compare_interval_exports.py` records the
procedure and original TSV hashes. The original private analysis tree is needed
to repeat that maintainer-only cross-check; ordinary reproduction instead checks
the public aggregates and the recorded output hashes. The 37 offline tests pass
on Python 3.12.14 and 3.14.5.

## Packaging and Limitations

The maintainer packaging command, using the original completed-acquisition tree,
is included for transparency. It refuses existing destinations:

```sh
python3 scripts/all_windows.py package \
  --source /path/to/completed_analysis_20260930 \
  --assets /path/to/new_assets \
  --manifest /path/to/new_manifest.json
```

The packaging code screens original payloads and manifests, preserves chunk
bytes, removes only the projection's private wrappers, and checks the exact
63-window mapping. Normal users should use `download` followed by `reproduce`;
the packaging command needs the original local acquisition layout, not merely
the public aggregate tables.

This release does not verify cryptographic consensus signatures, replay the
proposer scheduler, provide validator membership/jail histories, or expose the
separate 75-case rich-field responses within these header assets. The latter are
now published in the [v1.3.0 case audit](DELAY_CASE_AUDIT.md), with different
coverage and explicit limits. `last_commit_hash` is **not a commit round**.
Counts cannot recover voting-power or proposer-priority state. Reproduction of
all targeted intervals demonstrates data/extraction consistency, not causal
effects or a new unbiased archive-wide estimate. No manuscript or Overleaf files
are changed by these scripts.

Data: CC BY 4.0; extraction code: MIT. See the repository licence files and
[`CITATION.cff`](../CITATION.cff), and record tag/commit and input hashes when reusing.
