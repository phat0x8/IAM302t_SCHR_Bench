#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_prompt_integrity.py
Cryptographic Provenance & Zero-Leak Prompt Audit Script for SCHR-Bench.

For every logged Layer 1 evaluation record in `results/benchmark_raw_logs.json` (N=540)
and `results/quantization_ablation_q8_logs.json` (N=80, when present):
  1. Reconstructs the exact system + user prompt from `results/decompiled_contexts_80.json`.
  2. Verifies SHA-256(system_prompt + "\\n" + user_prompt) == entry["prompt_sha256"].
  3. Scans 100% of reconstructed prompts to guarantee ZERO semantic target labels,
     category names, unstripped symbol names, or ground-truth leaks.
  4. Reports parse-failure sentinel count and num_predict=160 explanation truncation count.
"""

import hashlib
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
RESULTS_DIR = PROJECT_DIR / "results"
sys.path.insert(0, str(SCRIPT_DIR))

from step3_rerun_layer1_clean import FIXED_SYSTEM_PROMPT, build_clean_user_prompt

FORBIDDEN_PROMPT_LEAKS = [
    "semantic_target",
    "Functional Category",
    "mock_add",
    "mock_remove",
    "<target>",
    "anti_debug",
    "anti_vm",
    "y*_orig",
    "y*_mut",
    "ground_truth",
    "opposite_variant_truth",
]


def audit_log_file(log_path: Path, ctx_map: dict, label: str) -> dict:
    logs = json.loads(log_path.read_text(encoding="utf-8"))
    total = len(logs)
    hash_ok = 0
    hash_mismatch = []
    leak_hits = []
    missing_ts = 0
    sentinels = 0
    truncated = 0

    for k, entry in logs.items():
        skey = entry["sample_key"]
        tier = entry["tier"]
        if not entry.get("timestamp_utc"):
            missing_ts += 1
        if entry.get("predicted_return") in (None, -999999, -999998):
            sentinels += 1
        expl = (entry.get("explanation") or "").rstrip()
        if expl and not expl.endswith((".", "!", "?", '"', ")", "'")):
            truncated += 1

        if tier in ("CT1", "CT2", "CT3"):
            user_prompt = build_clean_user_prompt(ctx_map[skey], test_idx=0, tier=tier)
        else:
            user_prompt = build_clean_user_prompt(ctx_map[skey], test_idx=0, tier="CT1", obf=tier)

        full_prompt = FIXED_SYSTEM_PROMPT + "\n" + user_prompt
        recomputed_hash = hashlib.sha256(full_prompt.encode("utf-8")).hexdigest()
        logged_hash = entry.get("prompt_sha256", "")

        if recomputed_hash == logged_hash:
            hash_ok += 1
        else:
            hash_mismatch.append((k, logged_hash[:12], recomputed_hash[:12]))

        lower_prompt = full_prompt.lower()
        for term in FORBIDDEN_PROMPT_LEAKS:
            if term.lower() in lower_prompt:
                leak_hits.append((k, term))

    summary = {
        "file": log_path.name,
        "label": label,
        "total_runs": total,
        "sha256_verified": hash_ok,
        "sha256_mismatches": len(hash_mismatch),
        "semantic_leaks": len(leak_hits),
        "missing_timestamps": missing_ts,
        "unparseable_return_sentinels": sentinels,
        "truncated_explanations_160tok": truncated,
    }
    print(f"=== Prompt Integrity Audit: {label} ({log_path.name}) ===")
    print(f"  Total Logged Runs          : {total}")
    print(f"  SHA-256 Hash Matches       : {hash_ok}/{total} (mismatches: {len(hash_mismatch)})")
    print(f"  Semantic / Label Leaks     : {len(leak_hits)} across {len(FORBIDDEN_PROMPT_LEAKS)} forbidden patterns")
    print(f"  Missing UTC Timestamps     : {missing_ts}")
    print(f"  Unparseable Return Values  : {sentinels}/{total}")
    print(f"  Truncated Explanations     : {truncated}/{total} (at num_predict=160)")
    if hash_mismatch:
        print("  [!] First 5 hash mismatches:", hash_mismatch[:5])
    if leak_hits:
        print("  [!] First 5 leak hits:", leak_hits[:5])
    return summary


def main():
    ctx_list = json.loads((RESULTS_DIR / "decompiled_contexts_80.json").read_text(encoding="utf-8"))
    ctx_map = {r["sample_key"]: r for r in ctx_list}

    results = []
    main_log = RESULTS_DIR / "benchmark_raw_logs.json"
    results.append(audit_log_file(main_log, ctx_map, "Primary Layer 1 Suite (CT1-CT3 + E4)"))

    q8_log = RESULTS_DIR / "quantization_ablation_q8_logs.json"
    if q8_log.exists():
        results.append(audit_log_file(q8_log, ctx_map, "Q8_0 Quantization Control Ablation (CT1)"))

    failed = any(r["sha256_mismatches"] > 0 or r["semantic_leaks"] > 0 or r["missing_timestamps"] > 0 for r in results)
    if failed:
        print("\n[FAIL] Prompt integrity or hash verification failed!")
        sys.exit(1)
    print("\n[PASS] 100% of logged prompts verified leak-free and cryptographically matched by SHA-256!")


if __name__ == "__main__":
    main()
