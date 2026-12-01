# v1.1.0 - Representative Raw Header Evidence

This release adds original RPC response bodies and standalone extraction for two
previously published proposer-analysis windows. The manuscript and all 28
v1.0.0 aggregate data files are unchanged.

- Header coverage: **41,320,001-41,340,001**, inclusive.
- Analysis windows: interval-ending heights **41,320,002-41,330,001** and
  **41,330,002-41,340,001** (20,000 distinct intervals).
- Original evidence: **1,001 RPC responses**, **11 unchanged gzip chunks**,
  original collection manifests and per-response SHA-256 fingerprints.
- Reproduction: required-field/coverage/hash-link checks, exact nanosecond
  differences, proposer classification, modal thresholds, statistics and bins.
- Verification: **1,196 consecutive intervals** and **244 histogram cells**
  reconcile with the existing published aggregates; all 20,000 reconstructed
  interval rows also match the original local per-interval exports.
- Tests: **23 offline tests**, passed on Python 3.12.14 and 3.14.5. No third-party
  Python packages are required for raw extraction or tests.
- An optional bounded collector is provided. It was tested with mocked responses,
  not used for live re-acquisition during this release.

Start with `docs/RAW_SUBSET.md`. Run from a clean checkout:

```sh
python3 scripts/verify.py
python3 -m unittest discover -s tests -v
python3 scripts/reproduce_raw_subset.py --out outputs/raw_subset
```

The two windows are illustrative selected examples, not a random validation
cohort. Signature verification, scheduler replay and a full-archive round audit
are not supplied. The separate **75 slow cases / 150 reference observations**,
their original rich-field responses, and missing-field/lag validation remain
outstanding. No round or gas values are inferred from absent data.

Data and documentation: CC BY 4.0. Project-authored code and tests: MIT.
The v1.0.0 aggregate release remains available unchanged.
