#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
step6_qualitative_error_audit.py (V5 — Author-Verified Qualitative Error Taxonomy)
Reads `audit/author_verified_error_taxonomy_43.csv` covering all N=43 CT1 return-value
error explanations (26 LLaMA-3.1 8B + 17 Qwen2.5-Coder 14B), validates completeness,
computes exact per-model and overall failure-mode distributions across:
  - C1_Unverified_Template_Assertion
  - C2_Branch_Polarity_Inversion
  - C3_Arithmetic_Bitmask_Slip
and exports `results/qualitative_error_taxonomy_43.json`.

Transparency Note: This audit is an author-verified qualitative classification
(see `documentation/coding_guidelines.md`); no multi-rater Cohen's kappa is claimed.
"""

import csv
import json
from collections import Counter
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
AUDIT_CSV = PROJECT_DIR / "audit" / "author_verified_error_taxonomy_43.csv"
OUT_JSON = PROJECT_DIR / "results" / "qualitative_error_taxonomy_43.json"

CATEGORIES = [
    "C1_Unverified_Template_Assertion",
    "C2_Branch_Polarity_Inversion",
    "C3_Arithmetic_Bitmask_Slip",
]


def main():
    if not AUDIT_CSV.exists():
        raise FileNotFoundError(f"Missing author-verified taxonomy CSV: {AUDIT_CSV}")

    rows = list(csv.DictReader(AUDIT_CSV.open("r", encoding="utf-8-sig", newline="")))
    assert len(rows) == 43, f"Expected 43 CT1 error rows, found {len(rows)}"

    per_model = {
        "llama3.1:8b": Counter(),
        "qwen2.5-coder:14b": Counter(),
    }
    overall = Counter()

    for r in rows:
        lbl = r["failure_mode_label"].strip()
        assert lbl in CATEGORIES, f"Invalid failure_mode_label '{lbl}' on {r['audit_id']}"
        overall[lbl] += 1
        if r["model"] in per_model:
            per_model[r["model"]][lbl] += 1

    def pack(cnt: Counter) -> dict:
        tot = sum(cnt.values())
        return {
            "total": tot,
            "counts": {c: cnt.get(c, 0) for c in CATEGORIES},
            "pcts": {c: round(cnt.get(c, 0) / tot * 100.0, 1) if tot else 0.0 for c in CATEGORIES},
        }

    payload = {
        "study_metadata": {
            "protocol": "Author-Verified Qualitative Error Taxonomy (All N=43 CT1 Return-Value Errors)",
            "inter_rater_kappa_claimed": False,
            "verification_note": "Single-pass taxonomy drafted with explicit per-item rationales and verified by the authors; full item-level table published in audit/author_verified_error_taxonomy_43.csv.",
            "codebook_path": "documentation/coding_guidelines.md",
            "error_explanations_n": len(rows),
            "coding_taxonomy": CATEGORIES,
        },
        "breakdown_overall": pack(overall),
        "breakdown_by_model": {m: pack(c) for m, c in per_model.items()},
        "records": rows,
    }

    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[+] Verified N={len(rows)} CT1 qualitative error classifications -> {OUT_JSON}")
    for m, bd in payload["breakdown_by_model"].items():
        print(f"    {m:<18} (n={bd['total']}): " + ", ".join(f"{c[:2]}={bd['counts'][c]} ({bd['pcts'][c]}%)" for c in CATEGORIES))
    ov = payload["breakdown_overall"]
    print(f"    {'OVERALL':<18} (n={ov['total']}): " + ", ".join(f"{c[:2]}={ov['counts'][c]} ({ov['pcts'][c]}%)" for c in CATEGORIES))


if __name__ == "__main__":
    main()
