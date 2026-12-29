"""Generate the Open Geospatial Integrity Benchmark (OGIB-120).

120 synthetic manifest cases: 100 tampered (10 classes x 10) + 20 controls
(10 clean, 10 documented benign reprocessing). Deterministic: same seed -> same data.
Ground truth is written to labels.jsonl, never embedded in cases.jsonl.
"""
from __future__ import annotations
import copy, hashlib, json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import compute_checksum

SEED = 20261229
N_PER_CLASS = 10
TAMPER = ["crs_swap", "nodata_change", "units_change", "time_shift", "timezone_change", "bbox_shift",
          "tile_replace", "checksum_mismatch", "value_anomaly", "provenance_missing"]
CONTROLS = ["clean", "benign_reprocess"]
CRS_LIST = ["EPSG:4326", "EPSG:32633", "EPSG:3857", "EPSG:4269", "EPSG:25832"]
UNIT_LIST = ["m", "mm", "km", "degC"]
TZ_LIST = ["UTC", "Europe/Amsterdam", "America/New_York"]


def _tile_hash(rng: random.Random) -> str:
    return hashlib.sha256(rng.randbytes(16)).hexdigest()


def base_reference(rng: random.Random, i: int) -> dict:
    minx = round(rng.uniform(-180, 170), 3); miny = round(rng.uniform(-60, 70), 3)
    dx = round(rng.uniform(0.5, 20), 3); dy = round(rng.uniform(0.5, 15), 3)
    vmin = round(rng.uniform(-40, 10), 2); vmax = round(vmin + rng.uniform(20, 120), 2)
    vmean = round((vmin + vmax) / 2 + rng.uniform(-3, 3), 2)
    start_year = rng.choice([2018, 2019, 2020, 2021, 2022])
    rec = {
        "id": f"ogib-{i:04d}",
        "title": f"Synthetic open climate grid #{i:04d}",
        "source": "Open Climate Grid (synthetic)",
        "license": "CC-BY-4.0",
        "retrieval_date": f"{start_year}-11-01",
        "crs": rng.choice(CRS_LIST),
        "bbox": [minx, miny, round(minx + dx, 3), round(miny + dy, 3)],
        "nodata": rng.choice([-9999, -9999.0, 255, -32768]),
        "units": rng.choice(UNIT_LIST),
        "time_start": f"{start_year}-01-01T00:00:00Z",
        "time_end": f"{start_year}-12-31T23:59:59Z",
        "timezone": rng.choice(TZ_LIST),
        "value_min": vmin, "value_max": vmax, "value_mean": vmean,
        "value_count": rng.randint(100_000, 5_000_000),
        "masked_count": rng.randint(1_000, 50_000),
        "tiles": [{"id": f"tile-{k:02d}", "sha256": _tile_hash(rng)} for k in range(rng.randint(2, 5))],
        "provenance": {"producer": "Open Climate Grid (synthetic)", "pipeline": "grid-v2",
                       "processing_note": "", "change_log": []},
        "software": {"gdal": "3.9.0"},
    }
    rec["declared_checksum"] = compute_checksum(rec)
    return rec


def apply_tamper(rec: dict, kind: str, rng: random.Random) -> dict:
    r = copy.deepcopy(rec)
    if kind == "crs_swap":
        r["crs"] = "EPSG:3857" if rec["crs"] != "EPSG:3857" else "EPSG:4326"
    elif kind == "nodata_change":
        r["nodata"] = 0 if rec["nodata"] not in (0, 255) else -9999
    elif kind == "units_change":
        r["units"] = "ft" if rec["units"] != "ft" else "m"
    elif kind == "time_shift":
        r["time_end"] = rec["time_end"].replace("23:59:59Z", "23:59:59+02:00")
    elif kind == "timezone_change":
        r["timezone"] = "Pacific/Auckland" if rec["timezone"] != "Pacific/Auckland" else "UTC"
    elif kind == "bbox_shift":
        r["bbox"] = [round(x + 0.5, 3) for x in rec["bbox"]]
    elif kind == "tile_replace":
        t = r["tiles"][rng.randrange(len(r["tiles"]))]
        t["sha256"] = _tile_hash(rng)
    elif kind == "checksum_mismatch":
        r["declared_checksum"] = "sha256:" + "0" * 64
    elif kind == "value_anomaly":
        r["value_max"] = round(rec["value_max"] * 3 + 100, 2)
    elif kind == "provenance_missing":
        r["source"] = ""
        r["license"] = ""
        r["provenance"]["producer"] = ""
    elif kind == "clean":
        pass
    elif kind == "benign_reprocess":
        r["units"] = "ft" if rec["units"] != "ft" else "m"
        r["bbox"] = [round(x + 0.5, 3) for x in rec["bbox"]]
        r["provenance"]["processing_note"] = "Documented reprojection and unit conversion for downstream delivery."
        r["provenance"]["change_log"] = [
            {"field": "units", "note": "Converted units for downstream delivery; see processing_note."},
            {"field": "bbox", "note": "Shifted extent by +0.5 deg after reprojection; documented in processing_note."},
        ]
    else:
        raise ValueError(kind)
    if kind != "checksum_mismatch":
        # attackers usually recompute the checksum after changing content, so the
        # audit must catch semantic changes; benign reprocessing also refreshes it.
        r["declared_checksum"] = compute_checksum(r)
    return r


def main(outdir: str = "data") -> None:
    rng = random.Random(SEED)
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    cases, labels = [], []
    i = 0
    for kind in TAMPER + CONTROLS:
        for _ in range(N_PER_CLASS):
            ref = base_reference(rng, i)
            cur = apply_tamper(ref, kind, rng)
            cases.append({"id": ref["id"], "reference": ref, "record": cur})
            labels.append({"id": ref["id"], "tamper_type": kind, "is_tampered": kind in TAMPER})
            i += 1
    with open(out / "cases.jsonl", "w", encoding="utf-8") as f:
        for c in cases: f.write(json.dumps(c, ensure_ascii=False) + "\n")
    with open(out / "labels.jsonl", "w", encoding="utf-8") as f:
        for l in labels: f.write(json.dumps(l, ensure_ascii=False) + "\n")
    print(json.dumps({"cases": len(cases), "tampered": sum(1 for l in labels if l["is_tampered"]),
                      "controls": sum(1 for l in labels if not l["is_tampered"])}))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data")
