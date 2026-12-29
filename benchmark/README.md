# OGIB-120 — Open Geospatial Integrity Benchmark (manifest level)

A reproducible benchmark of **120 synthetic geospatial dataset manifests** for testing integrity audits:
100 tampered cases (10 tamper classes × 10) and 20 controls (10 clean + 10 documented benign reprocessing).

> Scope: this benchmark operates on **dataset manifests** (CRS, nodata, units, extent, time, tile hashes, value statistics, provenance, declared checksum). It does not contain raster pixels and does not measure pixel-level steganography or satellite-image forensics. A perfect score here means the deterministic audit catches every documented manifest-level change and produces no false alarms on clean/documented cases — it is a unit benchmark, not a field study.

## Files
- `audit.py` — deterministic audit engine (`audit_record(record, reference) -> findings`).
- `generate.py` — deterministic generator (seed `20261229`) for `data/cases.jsonl` + `data/labels.jsonl`.
- `evaluate.py` — runs the audit and writes `data/results.json` and `data/results.md`.
- `data/` — generated benchmark and results.

## Tamper classes
`crs_swap`, `nodata_change`, `units_change`, `time_shift`, `timezone_change`, `bbox_shift`, `tile_replace`, `checksum_mismatch`, `value_anomaly`, `provenance_missing`; controls: `clean`, `benign_reprocess`.

## Run
```bash
cd benchmark
python3 generate.py data
python3 evaluate.py data
```

## Result (seed 20261229)
- Cases: 120 (tampered 100, controls 20)
- Exact case match: **120/120 (100%)**
- Controls with no false alarms: **20/20 (100%)**
- Micro precision / recall / F1: **1.000 / 1.000 / 1.000**

The full per-class table is in `data/results.md`.

## Notes
- Tampered cases refresh the declared checksum after the change, so the audit must catch semantic differences rather than relying on a stale hash. One class (`checksum_mismatch`) keeps a stale hash.
- Benign reprocessing changes units and extent but documents both in `provenance.change_log`; the audit emits `DOCUMENTED_CHANGE` (info) and no high/medium findings.
- Limitations: synthetic distributions, small tile sets, no real raster payloads, no adversarial evasion beyond the listed classes. A public field pilot is the next step.
