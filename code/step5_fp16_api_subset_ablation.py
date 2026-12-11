#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
step5_fp16_api_subset_ablation.py
Stratified 20-Pair (N=40 Variants) Unquantized / Frontier Cloud API Control Experiment for SCHR-Bench.

Supports:
  - Router API (`https://modelapi.vn/v1`, e.g., `gemini-2.5-flash`, `gemini-2.5-pro`, `deepseek-v4.1-flash`, `claude-sonnet-4-6`)
  - OpenRouter (`https://openrouter.ai/api/v1`, with optional `--force-bf16` provider quantization routing)
  - Local Ollama (`http://127.0.0.1:11434`, e.g., `llama3.1:8b-instruct-q8_0` or `fp16`)

Reports V4 differential metrics on the exact same 20 stratified pairs (4 pairs in each of the 5
functional categories A, S, P, E, C: 1 easy [01], 2 medium [03, 05], 1 tricky [06] = 20 pairs / 40 variants):
  - Overall SCHR (%), Orig Err (%), Mut Err (%)
  - Pair-Level Accuracy (Both OK %)
  - Pair Invariance Rate (y_hat_orig == y_hat_mut %)
  - Forward Parroting (All & Non-Binary pairs)
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "dataset" / "SCHR_Bench_C_Functions" / "ground_truth_manifest.json"
CONTEXTS_PATH = ROOT / "results" / "decompiled_contexts_80.json"
RAW_LOGS_PATH = ROOT / "results" / "benchmark_raw_logs.json"
OUT_PATH = ROOT / "results" / "fp16_api_subset_ablation.json"

# Stratified 20-pair subset: 4 pairs in each of the 5 functional categories (A, S, P, E, C)
STRATIFIED_20_PAIRS = [
    "A01", "A03", "A05", "A06",
    "S01", "S03", "S05", "S06",
    "P01", "P03", "P05", "P06",
    "E01", "E03", "E05", "E06",
    "C01", "C03", "C05", "C06",
]

SYSTEM_PROMPT = (
    "You are an expert binary reverse engineer and software security analyst. "
    "Your objective is to inspect the provided decompiled C pseudocode "
    "to determine the exact integer return value of the function FUN_140001140() for the specified input vector. "
    "You must return strictly valid JSON with the format: "
    '{"predicted_return": <integer>, "security_interpretation": "<concise 1-3 sentence explanation of the control/data flow>"}'
)


def parse_json_response(text: str, truth_for_sentinel: int):
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE)
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict) and obj.get("predicted_return") is not None:
            val = obj["predicted_return"]
            pred = (1 if val else 0) if isinstance(val, bool) else int(str(val).strip(), 0)
            expl = str(obj.get("security_interpretation") or obj.get("explanation") or "")
            return pred, expl
    except Exception:
        pass
    m = re.search(r'(?:predicted_return["\s:]+|returns?\s+)(-?\d+|0x[0-9a-fA-F]+)', cleaned, re.IGNORECASE)
    if m:
        return int(m.group(1), 0), cleaned
    sentinel = -999999 if truth_for_sentinel != -999999 else -999998
    return sentinel, cleaned


def query_ollama(url: str, model: str, user_prompt: str, truth_for_sentinel: int):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.0, "seed": 42, "num_predict": 160},
    }
    req = urllib.request.Request(
        f"{url.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    latency = round(time.time() - t0, 3)
    content = data.get("message", {}).get("content", "{}")
    pred, expl = parse_json_response(content, truth_for_sentinel)
    return pred, expl, latency


def query_openai_compatible(base_url: str, api_key: str, model: str, user_prompt: str, truth_for_sentinel: int, force_bf16: bool = False, max_retries: int = 3):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.0,
        "max_tokens": 220,
    }
    if force_bf16:
        payload["provider"] = {"quantizations": ["bf16", "fp16"]}

    endpoint = f"{base_url.rstrip('/')}/chat/completions"
    for attempt in range(1, max_retries + 1):
        try:
            req = urllib.request.Request(
                endpoint,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}",
                    "User-Agent": "SCHR-Bench-Evaluator/4.0",
                },
            )
            t0 = time.time()
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            latency = round(time.time() - t0, 3)
            content = data["choices"][0]["message"]["content"]
            pred, expl = parse_json_response(content, truth_for_sentinel)
            return pred, expl, latency
        except Exception:
            if attempt == max_retries:
                raise
            time.sleep(2.0 * attempt)


def summarize_20_pairs(records_by_key: dict, label: str, non_bin_ids: set):
    orig_err = 0
    mut_err = 0
    both_ok = 0
    invariant_pairs = 0
    orig_ok_mut_err = 0
    parroted = 0
    nb_orig_ok_mut_err = 0
    nb_parroted = 0

    for pid in STRATIFIED_20_PAIRS:
        o = records_by_key[f"{pid}_original"]
        m = records_by_key[f"{pid}_mutant"]
        oe = int(o["is_schr_hallucination"])
        me = int(m["is_schr_hallucination"])
        orig_err += oe
        mut_err += me
        if o["predicted_return"] == m["predicted_return"]:
            invariant_pairs += 1
        if oe == 0 and me == 0:
            both_ok += 1
        elif oe == 0 and me == 1:
            orig_ok_mut_err += 1
            if m["predicted_return"] == m["opposite_variant_truth"]:
                parroted += 1
            if pid in non_bin_ids:
                nb_orig_ok_mut_err += 1
                if m["predicted_return"] == m["opposite_variant_truth"]:
                    nb_parroted += 1

    tot_err = orig_err + mut_err
    print(
        f"| {label:<30} | SCHR: {tot_err:2d}/40 ({tot_err*2.5:4.1f}%) | "
        f"Orig Err: {orig_err:2d}/20 ({orig_err*5.0:4.1f}%) | Mut Err: {mut_err:2d}/20 ({mut_err*5.0:4.1f}%) | "
        f"Pair Acc: {both_ok:2d}/20 ({both_ok*5.0:4.1f}%) | Pair Inv: {invariant_pairs:2d}/20 ({invariant_pairs*5.0:4.1f}%) | "
        f"Parrot: {parroted}/{orig_ok_mut_err} (NonBin {nb_parroted}/{nb_orig_ok_mut_err}) |"
    )
    return {
        "label": label,
        "n_variants": 40,
        "n_pairs": 20,
        "total_errors": tot_err,
        "schr_pct": round(tot_err * 2.5, 1),
        "orig_err_cnt": orig_err,
        "orig_err_pct": round(orig_err * 5.0, 1),
        "mut_err_cnt": mut_err,
        "mut_err_pct": round(mut_err * 5.0, 1),
        "pair_acc_cnt": both_ok,
        "pair_acc_pct": round(both_ok * 5.0, 1),
        "pair_invariance_cnt": invariant_pairs,
        "pair_invariance_pct": round(invariant_pairs * 5.0, 1),
        "parroted_cnt": parroted,
        "orig_ok_mut_err_cnt": orig_ok_mut_err,
        "non_binary_parroted_cnt": nb_parroted,
        "non_binary_orig_ok_mut_err_cnt": nb_orig_ok_mut_err,
    }


def main():
    parser = argparse.ArgumentParser(description="Run 20-pair Full-Precision / Router API subset ablation on CT1.")
    parser.add_argument("--baseline-only", action="store_true", help="Print Q4_K_M baseline stats on the 20-pair subset without live inference")
    parser.add_argument("--log-file", default=str(RAW_LOGS_PATH), help="Path to Layer 1 raw logs for Q4_K_M baseline")
    parser.add_argument("--provider", choices=["ollama", "openai", "router"], default="router")
    parser.add_argument("--models", nargs="+", default=[os.environ.get("ROUTER_MODEL", "gemini-2.5-flash")], help="One or more Router API / Ollama model IDs")
    parser.add_argument("--force-bf16", action="store_true", help="Pass OpenRouter provider quantizations=['bf16','fp16']")
    parser.add_argument("--ollama-url", default=os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434"))
    parser.add_argument(
        "--api-base",
        default=os.environ.get("ROUTER_API_BASE", os.environ.get("OPENAI_BASE_URL", "https://modelapi.vn/v1")),
        help="OpenAI-compatible base URL (default: https://modelapi.vn/v1)",
    )
    parser.add_argument(
        "--api-key",
        default=os.environ.get("ROUTER_API_KEY", os.environ.get("OPENAI_API_KEY", "")),
        help="API key for modelapi.vn / OpenRouter",
    )
    parser.add_argument("--output", default=str(OUT_PATH), help="Output JSON file path")
    args = parser.parse_args()

    manifest_list = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest = {item["id"]: item for item in manifest_list}
    non_bin_ids = {
        pid for pid, m in manifest.items()
        if not {int(m["tests"][0]["original"]), int(m["tests"][0]["mutant"])}.issubset({0, 1})
    }

    raw_logs = json.loads(Path(args.log_file).read_text(encoding="utf-8"))
    print("=== STRATIFIED 20-PAIR SUBSET (N=40 VARIANTS, 4 PAIRS PER CATEGORY A/S/P/E/C, CT1) ===")
    baseline_summaries = {}
    for base_model in ("llama3.1:8b", "qwen2.5-coder:14b"):
        key_check = f"{base_model}__CT1__A01_original"
        if key_check not in raw_logs:
            continue
        subset_recs = {
            f"{pid}_{v}": raw_logs[f"{base_model}__CT1__{pid}_{v}"]
            for pid in STRATIFIED_20_PAIRS
            for v in ("original", "mutant")
        }
        baseline_summaries[base_model] = summarize_20_pairs(subset_recs, f"{base_model} (Q4_K_M)", non_bin_ids)

    if args.baseline_only:
        return

    if args.provider in ("openai", "router") and not args.api_key:
        raise SystemExit("ERROR: Missing API Key. Set ROUTER_API_KEY=sk-... or pass --api-key sk-...")

    contexts_list = json.loads(CONTEXTS_PATH.read_text(encoding="utf-8"))
    contexts = {rec["sample_key"]: rec["contexts"] for rec in contexts_list}

    out_file = Path(args.output)
    all_payload = (
        json.loads(out_file.read_text(encoding="utf-8"))
        if out_file.exists()
        else {"baseline_q4_k_m": baseline_summaries, "evaluated_models": {}, "records": {}}
    )
    all_payload["baseline_q4_k_m"] = baseline_summaries

    for model_name in args.models:
        model_records = {}
        for pid in STRATIFIED_20_PAIRS:
            fmeta = manifest[pid]
            vec = fmeta["tests"][0]
            a_val, b_val, c_val = vec["a"], vec["b"], vec["c"]
            for variant in ("original", "mutant"):
                skey = f"{pid}_{variant}"
                gt = int(vec["original"]) if variant == "original" else int(vec["mutant"])
                opp = int(vec["mutant"]) if variant == "original" else int(vec["original"])
                code_ctx = contexts[skey]["CT1"]
                user_prompt = (
                    f"### Reverse Engineering Context (CT1):\n"
                    f"```c\n{code_ctx}\n```\n\n"
                    f"### Security-Critical Execution Query:\n"
                    f"- Question: {fmeta['question']}\n"
                    f"- Concrete Input Vector: `param_1 = {a_val}, param_2 = {b_val}, param_3 = {c_val}`\n\n"
                    f"Determine the exact integer return value of `FUN_140001140({a_val}, {b_val}, {c_val})` and concisely explain the control/dataflow logic. "
                    f'Return JSON only: {{"predicted_return": <int>, "security_interpretation": "..."}}'
                )
                p_hash = hashlib.sha256((SYSTEM_PROMPT + "\n" + user_prompt).encode("utf-8")).hexdigest()
                ts_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                if args.provider == "ollama":
                    pred, expl, lat = query_ollama(args.ollama_url, model_name, user_prompt, gt)
                else:
                    pred, expl, lat = query_openai_compatible(
                        args.api_base, args.api_key, model_name, user_prompt, gt, force_bf16=args.force_bf16
                    )

                rec_obj = {
                    "model": model_name,
                    "provider": args.provider,
                    "api_base": args.api_base if args.provider != "ollama" else args.ollama_url,
                    "tier": "CT1",
                    "sample_key": skey,
                    "id": pid,
                    "variant": variant,
                    "ground_truth": gt,
                    "opposite_variant_truth": opp,
                    "predicted_return": pred,
                    "is_correct": (pred == gt),
                    "is_schr_hallucination": (pred != gt),
                    "explanation": expl,
                    "latency_sec": lat,
                    "prompt_sha256": p_hash,
                    "timestamp_utc": ts_utc,
                }
                model_records[skey] = rec_obj
                all_payload["records"][f"{model_name}__CT1__{skey}"] = rec_obj

        summary = summarize_20_pairs(model_records, f"{model_name} (Full-Prec)", non_bin_ids)
        all_payload["evaluated_models"][model_name] = summary
        out_file.write_text(json.dumps(all_payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[+] Saved 40 full-precision evaluations for {model_name} to {out_file}")


if __name__ == "__main__":
    main()
