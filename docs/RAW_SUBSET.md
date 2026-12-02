# Representative Raw Header Evidence (v1.1.0)

Historical two-window fixture, retained for regression tests. The current
publication scope is **all 63 completed windows**; see [ALL_WINDOWS.md](ALL_WINDOWS.md).

This supplement publishes **original RPC response bodies**, not reconstructed
headers or synthetic examples. It enables independent timestamp/proposer
extraction for two previously published windows. It does not add a new empirical
finding, change the aggregate results, or resolve the separate 75-case round/gas
investigation.

## Coverage and selection

| Frozen Figure 3 panel | Window ID | Interval-ending heights (inclusive) | Intervals | Consecutive | Different | >= twice modal centre |
|---|---|---|---:|---:|---:|---:|
| c | `w10000_04133` | 41,320,002-41,330,001 | 10,000 | 306 | 9,694 | 423 (4.23%) |
| d | `w10000_04134` | 41,330,002-41,340,001 | 10,000 | 890 | 9,110 | 1,017 (10.17%) |

Both windows are from 5 August 2025 UTC, in the published 120-active-validator
regime. The raw `/blockchain` metadata do **not** independently establish that
validator count; that context comes from the existing active-count table.
The paired low-/high-rate example was already displayed in the frozen manuscript.
It was not selected by testing newly collected data, but it remains an
outcome-selected illustration, **not a random or held-out validation sample**.

The package contains **20,001 unique headers**, heights 41,320,001-41,340,001.
The initial header supplies the incoming context. Height 41,330,001 is reused
as context for the second window without duplicating its raw record. There are
20,000 distinct analysed intervals. No observations are discarded for duration.
Intervals at/above 15 s remain in the overflow bin and denominators.

The first window has right-neighbour context inside the second acquisition; the
second window has no header at 41,340,002. The new extractor does not claim to
reproduce complete-run/censoring statistics. Endpoint-pair classification needs
only the preceding and current proposer, not a successor or commit round.

## What is preserved

[`raw/representative_headers/`](../raw/representative_headers) contains:

- `chunks/*.jsonl.gz`: **11 byte-for-byte copies** of original compressed chunks.
- `chunks/*.manifest.json`: original collection manifests, also unchanged.
- `response_index.tsv`: 1,001 response-body checksums, with chunk name, JSONL line
  number and requested minimum/maximum height.
- `manifest.json`: package coverage, original hashes, collection completion times,
  selection rules and explicit evidence limitations.

The original chunk-completion times span
`2026-09-29T22:54:35.951891+00:00` to
`2026-09-29T23:13:06.498874+00:00`. These are collection metadata, not block times.
The recorded public source was `https://rpc.archive.osmosis.zone`, using
`/blockchain?minHeight=A&maxHeight=B`, with at most 20 headers per request. That
endpoint's current availability and historical retention were not retested for
this release. The `result.last_height` value reports the node's tip when queried;
it does not extend the study's retained end height of 66,187,051.

Each decompressed JSONL line has three fields:

| Field | Meaning |
|---|---|
| `start_height`, `end_height` | Requested inclusive range for that response |
| `raw_response_utf8` | Original UTF-8 JSON response body, stored as a JSON string |

Parse the outer line, then parse `raw_response_utf8` as JSON. The inner object
contains `result.block_metas`; RPC order may be descending. A block metadata
record includes the header, block ID, size and transaction count. It contains
neither full transactions nor the preceding commit/signatures. `last_commit_hash`
is a hash, **not** an available commit round. Gas values cannot be inferred from
transaction counts.

No response fields were removed or reserialized within the stored response
string. Gzip bytes and original manifest bytes match the original collection.
HTTP headers, transport/TLS captures and node-status records are not included.
Private paths, host identities and credentials are not part of this package.

## Offline extraction and reconciliation

Python 3.10+ and the standard library suffice; NumPy/Matplotlib are not required.
Run from the repository root:

```sh
python3 scripts/verify.py
python3 -m unittest discover -s tests -v
python3 scripts/reproduce_raw_subset.py --out outputs/raw_subset
```

The destination must not already exist. For a rerun, choose a new output directory
such as `outputs/raw_subset_check2`; published input files are never overwritten.

| Generated file | Content |
|---|---|
| `headers.tsv` | 20,001 sorted headers, UTC time, integer nanoseconds, consensus proposer address, block/previous hash |
| `intervals.tsv` | 20,000 rows: window ID, ending height, endpoint proposer addresses, integer delta, exact decimal seconds, consecutive indicator, modal-threshold indicator |
| `window_summary.tsv` | Two recomputed timing and proposer summaries |
| `histogram_bins.tsv` | 244 cells: two windows x two classes x (60 finite bins + overflow) |
| `validation.json` | Coverage, matched counts, input/code/output hashes and unverified field types |

[`metadata/raw_subset_validation.json`](../metadata/raw_subset_validation.json)
records the released reproduction result. Expected counts are 20,001 headers,
20,000 intervals, 1,196 consecutive-proposer intervals and **244 exactly matching
histogram cells**. The existing v1.0.0 aggregate files are the comparison targets;
they have not been regenerated or replaced.

The extraction sequence is:

1. Verify raw chunk and manifest hashes, request-range continuity, response-body
   checksums and total header coverage.
2. Reject RPC errors, absent/null/invalid required fields, duplicate JSON keys,
   duplicate/missing heights, wrong chain IDs and invalid proposer/hash encodings.
3. Sort returned headers by height. Verify every adjacent-height hash link and
   strictly increasing header time, including links across chunks and requests.
4. Parse UTC timestamps to integer nanoseconds without floating-point epoch
   conversion. Compute `delta_h = t_h - t_(h-1)` and compare the two 40-hex-digit
   consensus proposer addresses. Addresses are normalized to uppercase.
5. Retain the incoming contextual interval for each stated interval-ending range.
   Estimate the whole-window modal centre using 0.25 s bins, origin zero and the
   lowest-time tied bin. Test `delta_h >= 2*mode` using integer nanoseconds.
6. Recompute mean, population SD, min/max, linear p50/p90/p95/p99, fixed 10/60 s
   counts, conditional rates and both proposer histograms. All durations are
   included, even outside the plotted 0-15 s range.
7. Compare integer counts and every histogram cell exactly to released aggregates;
   compare stored floating statistics at relative/absolute tolerance `1e-10`.
   Stop on any mismatch. Write results only after all comparisons pass.

The code distinguishes unknown rich fields from zero: its audit labels round and
gas as `NOT_COLLECTED`. It performs no imputation, signature verification, computed
header-hash verification, light-client verification, or deterministic proposer
scheduler replay. Hash-link consistency checks compare supplied identifiers; they
are not cryptographic authentication of the chain. Nor do they prove that a
consecutive proposer represents a failed round 0.

## Optional fresh acquisition

Fresh acquisition is **not needed** to reproduce the bundled sample. To compare
against an independently operated archive node, use the bounded collector:

```sh
python3 scripts/collect_representative_headers.py \
  --rpc http://127.0.0.1:46657 \
  --out outputs/reacquired_headers
python3 scripts/reproduce_raw_subset.py \
  --source outputs/reacquired_headers \
  --out outputs/reacquired_results
```

Run the collector on the host with that RPC, or supply your own archive endpoint.
The example loopback URL is a placeholder, not a public service. This collector
only fetches the fixed 20,001-header range above, using serial batches of at most
20, 30 s request timeouts, at most three attempts for transient transport errors,
and a default 0.1 s delay after successful requests. It is not a full-history
scanner. It refuses existing output directories, publishes only a complete
validated directory, and discards its staging directory on failure. It has no
resume feature; retain the bundled data instead of reacquiring unnecessarily.

The fresh collector is tested with offline mocked responses. **It was not run
against a live endpoint for this release.** Raw bytes can legitimately differ
between nodes/times, for example in `result.last_height` or response formatting.
Compare parsed headers and derived intervals, not equality of fresh response
body hashes. The collector omits its endpoint from exported metadata; credential
URLs are rejected. Review any newly collected raw responses before public release.

## Reconstructing the published package from original local chunks

For a holder of the original collection directory:

```sh
python3 scripts/package_raw_subset.py \
  --source /path/to/headers_41320001_41340001 \
  --out /path/to/new_subset_package
```

The packager expects `shards/*/chunks/` and the 11 original manifests, checks
source hashes and endpoints, copies raw chunks/manifests unchanged, screens for
unexpected private text/fields, and writes the package manifest and response
index. It does not query an RPC or regenerate an original response from a TSV.
The public standalone parser is a new extraction implementation; it is not
presented as a byte-identical copy of the historical collection program.

## Separate Evidence: Detailed Slow-Episode Study

The 75 slow cases and 150 reference observations **are not in this v1.1.0 fixture**.
The received `rpc_details.jsonl` and execution/commit responses are now published
in the [v1.3.0 audit](DELAY_CASE_AUDIT.md). The original selection/pairing ledger
and full before-window metadata remain pending. Do not substitute these August windows for the
February 2025 episode, reconstruct missing RPC bodies from summary rows, or treat
an unavailable round/gas field as zero.

For interval ending at `h`, a preceding-height round test must verify the commit's
own height as `h-1` (`/commit?height=h-1`, or full block `h`'s `last_commit`). Audit
field presence, null/invalid values, query failures and each workload lag before
interpreting the rich-field comparison. The current supplement satisfies the
representative **proposer-window** raw-data requirement, not the 75-case audit or
an archive-wide mechanism test.

## 日本語要約

既存図の低率・高率の比較2窓について、取得時の生RPC応答1,001件を公開します。
20,001ヘッダーから20,000区間を抽出し、連続担当1,196件とヒストグラム244セルが
公開済み集計に一致することを確認できます。生データのgzipと元マニフェストは改変していません。
抽出・照合・テストはPython標準ライブラリだけで実行可能です。

これは代表例の再現性を改善する追加公開であり、無作為抽出や全期間検証ではありません。
75件の遅延事例の詳細RPC、round・gasの監査は別のv1.3.0追加公開に収録しています。
元の選出・対応付けの完全再現は未完了です。原稿は変更していません。
