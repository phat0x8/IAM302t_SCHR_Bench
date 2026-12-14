#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
step5b_run_q8_and_refresh_e4.py
V5 Experimental Upgrade Runner:
  1. Refreshes the 40 MBA-updated E4 pilot runs (`Obf2_Sub` & `Obf3_Combined`,
     10 variants x 2 models) inside `results/benchmark_raw_logs.json` so every
     prompt_sha256 matches the genuine MBA-transformed contexts in `decompiled_contexts_80.json`.
  2. Executes the full 80-variant CT1 quantization control ablation using
     `llama3.1:8b-instruct-q8_0` (Q8_0 vs. Q4_K_M on identical sanitized CT1 prompts)
     and saves SHA-256-provenanced logs to `results/quantization_ablation_q8_logs.json`.
"""

import argparse
import datetime
import hashlib
import json
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
RESULTS_DIR = PROJECT_DIR / "results"
sys.path.insert(0, str(SCRIPT_DIR))

from step3_rerun_layer1_clean import (
    E4_PILOT_PAIRS,
    FIXED_SYSTEM_PROMPT,
    STRATIFIED_PAIR_ORDER,
    build_clean_user_prompt,
    query_ollama,
)


def main():
    parser = argparse.ArgumentParser(description="Refresh E4 MBA runs and execute Q8_0 CT1 ablation")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--q8-model", default="llama3.1:8b-instruct-q8_0")
    parser.add_argument("--skip-e4", action="store_true")
    parser.add_argument("--skip-q8", action="store_true")
    args = parser.parse_args()

    ctx_list = json.loads((RESULTS_DIR / "decompiled_contexts_80.json").read_text(encoding="utf-8"))
    records = {r["sample_key"]: r for r in ctx_list}

    # --- PART 1: Refresh 40 MBA-updated E4 pilot runs in benchmark_raw_logs.json ---
    if not args.skip_e4:
        raw_path = RESULTS_DIR / "benchmark_raw_logs.json"
        logs = json.loads(raw_path.read_text(encoding="utf-8"))
        refreshed = 0
        print("[Part 1] Refreshing 40 MBA-updated E4 pilot runs (Obf2_Sub & Obf3_Combined)...", flush=True)
        for model in ("llama3.1:8b", "qwen2.5-coder:14b"):
            for obf in ("Obf2_Sub", "Obf3_Combined"):
                for sid in E4_PILOT_PAIRS:
                    for variant in ("original", "mutant"):
                        skey = f"{sid}_{variant}"
                        rec = records[skey]
                        truth = int(rec["tests"][0][variant])
                        other_truth = int(rec["tests"][0]["original" if variant == "mutant" else "mutant"])
                        prompt = build_clean_user_prompt(rec, test_idx=0, tier="CT1", obf=obf)
                        p_hash = hashlib.sha256((FIXED_SYSTEM_PROMPT + "\n" + prompt).encode("utf-8")).hexdigest()
                        log_id = f"{model}__{obf}__{skey}"

                        if log_id in logs and logs[log_id].get("prompt_sha256") == p_hash:
                            continue

                        ts_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                        res = query_ollama(model, FIXED_SYSTEM_PROMPT, prompt, truth, ollama_url=args.ollama_url)
                        is_correct = (res["predicted_return"] == truth)
                        logs[log_id] = {
                            "model": model,
                            "model_quantization": "Q4_K_M",
                            "tier": obf,
                            "sample_key": skey,
                            "id": sid,
                            "variant": variant,
                            "category": rec["category"],
                            "difficulty": rec["difficulty"],
                            "mutation_operator": rec["mutation_operator"],
                            "ground_truth": truth,
                            "opposite_variant_truth": other_truth,
                            "predicted_return": res["predicted_return"],
                            "is_correct": is_correct,
                            "is_schr_hallucination": not is_correct,
                            "explanation": res["explanation"],
                            "latency_sec": res["latency_sec"],
                            "prompt_sha256": p_hash,
                            "timestamp_utc": ts_utc,
                        }
                        refreshed += 1
                        status = "OK" if is_correct else f"SCHR_ERR (pred={res['predicted_return']}, truth={truth})"
                        print(f"  [E4 {refreshed:02d}/40] {log_id:<42} -> {status} ({res['latency_sec']}s)", flush=True)
                        if refreshed % 5 == 0:
                            raw_path.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")
        raw_path.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[+] E4 MBA refresh complete ({refreshed} runs updated; total logs = {len(logs)}).", flush=True)

    # --- PART 2: Run 80-variant CT1 Quantization Control Ablation (Q8_0) ---
    if not args.skip_q8:
        q8_path = RESULTS_DIR / "quantization_ablation_q8_logs.json"
        q8_logs = json.loads(q8_path.read_text(encoding="utf-8")) if q8_path.exists() else {}
        print(f"\n[Part 2] Running 80-variant CT1 Quantization Control ({args.q8_model}, Q8_0)...", flush=True)
        done = len(q8_logs)
        t_start = time.time()
        for sid in STRATIFIED_PAIR_ORDER:
            for variant in ("original", "mutant"):
                skey = f"{sid}_{variant}"
                rec = records[skey]
                truth = int(rec["tests"][0][variant])
                other_truth = int(rec["tests"][0]["original" if variant == "mutant" else "mutant"])
                prompt = build_clean_user_prompt(rec, test_idx=0, tier="CT1")
                p_hash = hashlib.sha256((FIXED_SYSTEM_PROMPT + "\n" + prompt).encode("utf-8")).hexdigest()
                log_id = f"{args.q8_model}__CT1__{skey}"

                if log_id in q8_logs and q8_logs[log_id].get("prompt_sha256") == p_hash:
                    continue

                ts_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                res = query_ollama(args.q8_model, FIXED_SYSTEM_PROMPT, prompt, truth, ollama_url=args.ollama_url, timeout=240)
                is_correct = (res["predicted_return"] == truth)
                q8_logs[log_id] = {
                    "model": args.q8_model,
                    "model_quantization": "Q8_0",
                    "tier": "CT1",
                    "sample_key": skey,
                    "id": sid,
                    "variant": variant,
                    "category": rec["category"],
                    "difficulty": rec["difficulty"],
                    "mutation_operator": rec["mutation_operator"],
                    "ground_truth": truth,
                    "opposite_variant_truth": other_truth,
                    "predicted_return": res["predicted_return"],
                    "is_correct": is_correct,
                    "is_schr_hallucination": not is_correct,
                    "explanation": res["explanation"],
                    "latency_sec": res["latency_sec"],
                    "prompt_sha256": p_hash,
                    "timestamp_utc": ts_utc,
                }
                done += 1
                status = "OK" if is_correct else f"SCHR_ERR (pred={res['predicted_return']}, truth={truth})"
                print(f"  [Q8 {done:02d}/80] {log_id:<44} -> {status} ({res['latency_sec']}s)", flush=True)
                if done % 5 == 0:
                    q8_path.write_text(json.dumps(q8_logs, indent=2, ensure_ascii=False), encoding="utf-8")
        q8_path.write_text(json.dumps(q8_logs, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[+] Q8_0 CT1 ablation complete ({len(q8_logs)}/80 runs in {time.time()-t_start:.1f}s).", flush=True)


if __name__ == "__main__":
    main()
