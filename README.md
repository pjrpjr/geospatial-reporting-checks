# Geospatial Minimum Reporting Checks

A tiny browser-only checklist for geospatial pipelines, maintained by Elena M. Voss (FastMesh Research Collective).

## What it does
- 8 minimum reporting checks: CRS declaration, CRS definition, transformation, nodata sentinel, masked counts, temporal alignment, units, software versions/commit.
- Generates a plain-text reporting record; copies to clipboard.
- No network calls, no uploads, no trackers.

## Run locally
Open `index.html` in a browser, or:
```bash
python3 -m http.server 8080
# http://127.0.0.1:8080/
```

## Test
```bash
node --test tests/checks.test.mjs
```

## License
MIT © 2026 FastMesh Research Collective

## Benchmark
- [`benchmark/`](benchmark/README.md) — OGIB-120: 120 synthetic manifest-level tamper cases with ground truth and a deterministic audit (`audit.py`). Run `python3 benchmark/evaluate.py benchmark/data`.
