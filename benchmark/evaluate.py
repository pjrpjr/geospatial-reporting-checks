"""Evaluate the deterministic audit on OGIB-120 and write results.json / results.md."""
from __future__ import annotations
import json, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import audit_record, tamper_types


def load(path: Path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def main(datadir: str = "data", outdir: str | None = None) -> None:
    d = Path(datadir); out = Path(outdir) if outdir else d
    cases = load(d / "cases.jsonl"); labels = {l["id"]: l for l in load(d / "labels.jsonl")}
    tp = defaultdict(int); fp = defaultdict(int); fn = defaultdict(int)
    exact = 0; n = 0; rows = []
    for c in cases:
        lab = labels[c["id"]]; n += 1
        findings = audit_record(c["record"], c["reference"])
        pred = set(tamper_types(findings))
        truth = set() if not lab["is_tampered"] else {lab["tamper_type"]}
        if pred == truth:
            exact += 1
        for t in pred & truth: tp[t] += 1
        for t in pred - truth: fp[t] += 1
        for t in truth - pred: fn[t] += 1
        rows.append({"id": c["id"], "truth": sorted(truth), "pred": sorted(pred),
                     "findings": [f["code"] for f in findings]})
    types = sorted({l["tamper_type"] for l in labels.values() if l["is_tampered"]})
    per = {}
    for t in types:
        p = tp[t] / (tp[t] + fp[t]) if tp[t] + fp[t] else 0.0
        r = tp[t] / (tp[t] + fn[t]) if tp[t] + fn[t] else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        per[t] = {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f1, 3),
                  "tp": tp[t], "fp": fp[t], "fn": fn[t]}
    controls = [r for r in rows if not r["truth"]]
    clean_ok = sum(1 for r in controls if not r["pred"])
    micro_tp = sum(tp.values()); micro_fp = sum(fp.values()); micro_fn = sum(fn.values())
    micro_p = micro_tp / (micro_tp + micro_fp) if micro_tp + micro_fp else 0.0
    micro_r = micro_tp / (micro_tp + micro_fn) if micro_tp + micro_fn else 0.0
    micro_f1 = 2 * micro_p * micro_r / (micro_p + micro_r) if micro_p + micro_r else 0.0
    result = {"benchmark": "OGIB-120", "cases": n, "tampered_cases": sum(1 for l in labels.values() if l["is_tampered"]),
              "control_cases": len(controls), "case_exact_match": exact, "case_exact_match_rate": round(exact / n, 3),
              "controls_clean_rate": round(clean_ok / len(controls), 3) if controls else None,
              "micro_precision": round(micro_p, 3), "micro_recall": round(micro_r, 3), "micro_f1": round(micro_f1, 3),
              "per_type": per}
    (out / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# OGIB-120 evaluation", "", f"Cases: {n} (tampered {result['tampered_cases']}, controls {len(controls)})", "",
             f"- Exact case match: {exact}/{n} = {result['case_exact_match_rate']:.1%}",
             f"- Controls with no false alarms: {clean_ok}/{len(controls)} = {result['controls_clean_rate']:.1%}",
             f"- Micro precision {micro_p:.3f}, recall {micro_r:.3f}, F1 {micro_f1:.3f}", "",
             "| Tamper type | Precision | Recall | F1 | TP | FP | FN |", "|---|---:|---:|---:|---:|---:|---:|"]
    for t in types:
        v = per[t]; lines.append(f"| {t} | {v['precision']:.2f} | {v['recall']:.2f} | {v['f1']:.2f} | {v['tp']} | {v['fp']} | {v['fn']} |")
    (out / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1)[:1500])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data", sys.argv[2] if len(sys.argv) > 2 else None)
