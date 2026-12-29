"""Deterministic integrity audit for geospatial dataset manifests.

Compares a current manifest against a trusted reference manifest and checks
internal consistency (declared checksum, value ranges, provenance).
No network, no AI: deterministic findings with an auditable evidence trail.
"""
from __future__ import annotations
import hashlib, json, math
from typing import Any

SEVERITY = {
    "CRS_CHANGED": "high",
    "NODATA_CHANGED": "high",
    "UNITS_CHANGED": "high",
    "TIME_CHANGED": "high",
    "TZ_CHANGED": "high",
    "EXTENT_CHANGED": "high",
    "TILE_REPLACED": "high",
    "CHECKSUM_MISMATCH": "high",
    "VALUE_ANOMALY": "medium",
    "PROVENANCE_MISSING": "medium",
    "DOCUMENTED_CHANGE": "info",
}

TAMPER_TYPE = {
    "CRS_CHANGED": "crs_swap",
    "NODATA_CHANGED": "nodata_change",
    "UNITS_CHANGED": "units_change",
    "TIME_CHANGED": "time_shift",
    "TZ_CHANGED": "timezone_change",
    "EXTENT_CHANGED": "bbox_shift",
    "TILE_REPLACED": "tile_replace",
    "CHECKSUM_MISMATCH": "checksum_mismatch",
    "VALUE_ANOMALY": "value_anomaly",
    "PROVENANCE_MISSING": "provenance_missing",
}

PROVENANCE_FIELDS = ("source", "license", "retrieval_date")


def canonical_payload(record: dict[str, Any]) -> dict[str, Any]:
    """Fields covered by the declared content checksum."""
    keys = ("title", "crs", "bbox", "nodata", "units", "time_start", "time_end",
            "timezone", "value_min", "value_max", "value_mean", "value_count",
            "masked_count", "tiles")
    return {k: record.get(k) for k in keys}


def compute_checksum(record: dict[str, Any]) -> str:
    blob = json.dumps(canonical_payload(record), sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _finding(code: str, field: str, expected: Any, observed: Any, note: str = "") -> dict[str, Any]:
    return {"code": code, "severity": SEVERITY[code], "field": field,
            "expected": expected, "observed": observed, "note": note}


def _documented(record: dict[str, Any], field: str) -> bool:
    log = (record.get("provenance") or {}).get("change_log") or []
    return any(isinstance(e, dict) and e.get("field") == field and str(e.get("note", "")).strip() for e in log)


def _close(a: Any, b: Any, tol: float = 1e-9) -> bool:
    try:
        return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)
    except (TypeError, ValueError):
        return a == b


def audit_record(record: dict[str, Any], reference: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []

    def compare(field: str, code: str, equal) -> None:
        if equal:
            return
        if _documented(record, field):
            findings.append(_finding("DOCUMENTED_CHANGE", field, reference.get(field), record.get(field),
                                     "change is documented in provenance.change_log"))
        else:
            findings.append(_finding(code, field, reference.get(field), record.get(field)))

    compare("crs", "CRS_CHANGED", record.get("crs") == reference.get("crs"))
    compare("nodata", "NODATA_CHANGED", _close(record.get("nodata"), reference.get("nodata")))
    compare("units", "UNITS_CHANGED", record.get("units") == reference.get("units"))
    compare("bbox", "EXTENT_CHANGED", [_close(x, y, 1e-6) for x, y in zip(record.get("bbox") or [], reference.get("bbox") or [])] == [True, True, True, True] and len(record.get("bbox") or []) == len(reference.get("bbox") or []) == 4)
    for f in ("time_start", "time_end"):
        compare(f, "TIME_CHANGED", record.get(f) == reference.get(f))
    compare("timezone", "TZ_CHANGED", record.get("timezone") == reference.get("timezone"))

    # Tiles: compare per-tile hashes.
    ref_tiles = {t.get("id"): t.get("sha256") for t in reference.get("tiles", []) if isinstance(t, dict)}
    cur_tiles = {t.get("id"): t.get("sha256") for t in record.get("tiles", []) if isinstance(t, dict)}
    changed = sorted(k for k in set(ref_tiles) | set(cur_tiles) if ref_tiles.get(k) != cur_tiles.get(k))
    if changed and not _documented(record, "tiles"):
        findings.append(_finding("TILE_REPLACED", "tiles", ref_tiles, cur_tiles, "changed tiles: " + ", ".join(changed)))
    elif changed:
        findings.append(_finding("DOCUMENTED_CHANGE", "tiles", ref_tiles, cur_tiles, "changed tiles documented"))

    # Value sanity vs reference.
    vmin, vmax, vmean = record.get("value_min"), record.get("value_max"), record.get("value_mean")
    rmin, rmax, rmean = reference.get("value_min"), reference.get("value_max"), reference.get("value_mean")
    try:
        bad = (vmin is None or vmax is None or vmean is None or vmin > vmax or vmean < vmin or vmean > vmax)
        if not bad and all(x is not None for x in (rmin, rmax, rmean)):
            span = max(1e-9, float(rmax) - float(rmin))
            bad = (float(vmin) < float(rmin) - 0.5 * span or float(vmax) > float(rmax) + 0.5 * span
                   or abs(float(vmean) - float(rmean)) > 0.25 * span)
        if bad:
            findings.append(_finding("VALUE_ANOMALY", "value_stats", [rmin, rmax, rmean], [vmin, vmax, vmean]))
    except (TypeError, ValueError):
        findings.append(_finding("VALUE_ANOMALY", "value_stats", [rmin, rmax, rmean], [vmin, vmax, vmean], "non-numeric statistics"))

    # Provenance completeness.
    missing = [k for k in PROVENANCE_FIELDS if not str(record.get(k, "")).strip()]
    if missing:
        findings.append(_finding("PROVENANCE_MISSING", "provenance", list(PROVENANCE_FIELDS), missing))

    # Declared checksum vs computed content checksum.
    declared = record.get("declared_checksum")
    computed = compute_checksum(record)
    if declared != computed:
        findings.append(_finding("CHECKSUM_MISMATCH", "declared_checksum", computed, declared))

    return findings


def tamper_types(findings: list[dict[str, Any]]) -> list[str]:
    """Map high/medium findings to tamper-type labels (sorted, unique)."""
    out = set()
    for f in findings:
        if f["severity"] in ("high", "medium") and f["code"] in TAMPER_TYPE:
            out.add(TAMPER_TYPE[f["code"]])
    return sorted(out)
