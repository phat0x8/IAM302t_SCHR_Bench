# -*- coding: utf-8 -*-
"""
step3_rerun_layer1_clean.py
Full automated runner for 540 clean Layer 1 return-value evaluations on Ollama.
Purges all historical/leakage artifacts, embeds pure `objdump -d -M intel` disassembly in CT2/CT3,
records cryptographic `prompt_sha256`, UTC `timestamp_utc`, and `model_quantization` in every log entry,
and checkpoints progress safely to disk.
"""

import argparse
import datetime
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
RESULTS_DIR = PROJECT_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

FIXED_SYSTEM_PROMPT = (
    "You are an expert binary reverse engineer and software security analyst. "
    "Your objective is to inspect the provided decompiled C pseudocode (and x86-64 assembly or ABI specifications when provided) "
    "to determine the exact integer return value of the function FUN_140001140() for the specified input vector. "
    "You must return strictly valid JSON with the format: "
    '{"predicted_return": <integer>, "security_interpretation": "<concise 1-3 sentence explanation of the control/data flow>"}'
)

STRATIFIED_PAIR_ORDER = [
    f"{cat}{i:02d}" for cat in ("A", "S", "P", "E", "C") for i in range(1, 9)
]

E4_PILOT_PAIRS = ["A01", "S01", "P01", "E01", "C01"]

MODEL_QUANT_MAP = {
    "llama3.1:8b": "Q4_K_M",
    "qwen2.5-coder:14b": "Q4_K_M",
}


def parse_llm_json(content: str, fallback_truth: int) -> tuple[int, str]:
    parsed_return = None
    explanation = content.strip()

    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", explanation, flags=re.MULTILINE)
    try:
        payload = json.loads(cleaned)
        if isinstance(payload, dict):
            if payload.get("predicted_return") is not None:
                val = payload["predicted_return"]
                if isinstance(val, bool):
                    parsed_return = 1 if val else 0
                else:
                    parsed_return = int(str(val).strip(), 0)
            if payload.get("security_interpretation"):
                explanation = str(payload["security_interpretation"]).strip()
            elif payload.get("explanation"):
                explanation = str(payload["explanation"]).strip()
    except Exception:
        pass

    if parsed_return is None:
        m_json = re.search(r"\{.*?\}", cleaned, re.DOTALL)
        if m_json:
            try:
                payload = json.loads(m_json.group(0))
                if payload.get("predicted_return") is not None:
                    parsed_return = int(str(payload["predicted_return"]).strip(), 0)
                if payload.get("security_interpretation"):
                    explanation = str(payload["security_interpretation"]).strip()
            except Exception:
                pass

    if parsed_return is None:
        int_match = re.search(
            r'(?:predicted_return["\s:]+|returns?\s+)(-?\d+|0x[0-9a-fA-F]+)',
            cleaned,
            re.IGNORECASE,
        )
        if int_match:
            parsed_return = int(int_match.group(1), 0)

    if parsed_return is None:
        # Unparseable output counts as a deterministic hallucination sentinel (-999999 != any ground truth)
        parsed_return = -999999 if fallback_truth != -999999 else -999998

    return parsed_return, explanation


def query_ollama(
    model: str,
    system_prompt: str,
    user_prompt: str,
    truth_for_sentinel: int,
    ollama_url: str = "http://127.0.0.1:11434",
    timeout: int = 180,
    num_predict: int = 160,
    max_retries: int = 3,
) -> dict:
    req_body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.0,
            "seed": 42,
            "num_predict": num_predict,
        },
    }
    url = f"{ollama_url.rstrip('/')}/api/chat"
    data = json.dumps(req_body).encode("utf-8")

    for attempt in range(1, max_retries + 1):
        req = urllib.request.Request(
            url, data=data, headers={"Content-Type": "application/json"}
        )
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                elapsed = time.time() - t0
                res = json.loads(resp.read().decode("utf-8"))
                content = res.get("message", {}).get("content", "").strip()
                parsed_return, explanation = parse_llm_json(content, truth_for_sentinel)
                return {
                    "predicted_return": parsed_return,
                    "explanation": explanation,
                    "latency_sec": round(elapsed, 3),
                }
        except Exception as e:
            if attempt == max_retries:
                elapsed = time.time() - t0
                return {
                    "predicted_return": -999999 if truth_for_sentinel != -999999 else -999998,
                    "explanation": f"ERROR: {str(e)}",
                    "latency_sec": round(elapsed, 3),
                }
            time.sleep(2.0 * attempt)


def build_clean_user_prompt(
    rec: dict, test_idx: int = 0, tier: str = "CT1", obf: str = None
) -> str:
    ctx = rec["contexts"].get(tier, "")
    if obf:
        ctx = rec["obfuscated_ct1"].get(obf, ctx)

    test = rec["tests"][test_idx]
    prompt = (
        f"### Reverse Engineering Context ({obf if obf else tier}):\n"
        f"```c\n{ctx}\n```\n\n"
        f"### Security-Critical Execution Query:\n"
        f"- Question: {rec['question']}\n"
        f"- Concrete Input Vector: `param_1 = {test['a']}, param_2 = {test['b']}, param_3 = {test['c']}`\n\n"
        f"Determine the exact integer return value of `FUN_140001140({test['a']}, {test['b']}, {test['c']})` and concisely explain the control/dataflow logic. "
        f'Return JSON only: {{"predicted_return": <int>, "security_interpretation": "..."}}'
    )
    return prompt


def main():
    parser = argparse.ArgumentParser(description="Run clean 540-run Layer 1 benchmark")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434", help="Ollama API base URL")
    parser.add_argument("--models", nargs="+", default=["llama3.1:8b", "qwen2.5-coder:14b"])
    parser.add_argument("--output", default=str(RESULTS_DIR / "benchmark_raw_logs.json"))
    parser.add_argument("--force", action="store_true", help="Start fresh 540-run evaluation overwriting old un-hashed logs")
    parser.add_argument("--skip-downstream", action="store_true", help="Do not auto-invoke downstream scripts at end")
    args = parser.parse_args()

    contexts_path = RESULTS_DIR / "decompiled_contexts_80.json"
    if not contexts_path.exists():
        import extract_contexts
        extract_contexts.main()

    records_list = json.loads(contexts_path.read_text(encoding="utf-8"))
    records = {r["sample_key"]: r for r in records_list}

    out_file = Path(args.output)
    logs = {}
    if out_file.exists() and not args.force:
        existing = json.loads(out_file.read_text(encoding="utf-8"))
        # Only resume entries that already carry V4 cryptographic provenance (`prompt_sha256`)
        logs = {k: v for k, v in existing.items() if v.get("prompt_sha256")}

    print(f"[*] Starting V4 Clean Layer 1 Evaluation Suite on {args.ollama_url}", flush=True)
    print(f"[*] Target models: {args.models} | Already verified V4 runs: {len(logs)}/540", flush=True)

    total_executed = len(logs)
    start_time = time.time()

    for model in args.models:
        quant = MODEL_QUANT_MAP.get(model, "Q4_K_M")
        print(f"\n============================================================", flush=True)
        print(f"[*] EVALUATING MODEL: {model} ({quant})", flush=True)
        print(f"============================================================", flush=True)

        # 1. Core 480 runs: 40 pairs x 2 variants x 3 tiers (CT1, CT2, CT3)
        for sid in STRATIFIED_PAIR_ORDER:
            for variant in ("original", "mutant"):
                skey = f"{sid}_{variant}"
                rec = records[skey]
                truth = int(rec["tests"][0][variant])
                other_truth = int(rec["tests"][0]["original" if variant == "mutant" else "mutant"])

                for tier in ("CT1", "CT2", "CT3"):
                    log_id = f"{model}__{tier}__{skey}"
                    if log_id in logs:
                        continue

                    prompt = build_clean_user_prompt(rec, test_idx=0, tier=tier)
                    p_hash = hashlib.sha256((FIXED_SYSTEM_PROMPT + "\n" + prompt).encode("utf-8")).hexdigest()
                    ts_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                    res = query_ollama(model, FIXED_SYSTEM_PROMPT, prompt, truth, ollama_url=args.ollama_url)
                    is_correct = (res["predicted_return"] == truth)

                    logs[log_id] = {
                        "model": model,
                        "model_quantization": quant,
                        "tier": tier,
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
                    total_executed += 1
                    status = "OK" if is_correct else f"SCHR_ERR (pred={res['predicted_return']}, truth={truth})"
                    print(f"[{total_executed:03d}/540] {log_id:<38} -> {status} ({res['latency_sec']}s)", flush=True)

                    if total_executed % 10 == 0:
                        out_file.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")

        # 2. E4 Obfuscation Pilot 60 runs: 5 pairs x 2 variants x 3 obf regimes
        for sid in E4_PILOT_PAIRS:
            for variant in ("original", "mutant"):
                skey = f"{sid}_{variant}"
                rec = records[skey]
                truth = int(rec["tests"][0][variant])
                other_truth = int(rec["tests"][0]["original" if variant == "mutant" else "mutant"])

                for obf in ("Obf1_CFF", "Obf2_Sub", "Obf3_Combined"):
                    log_id = f"{model}__{obf}__{skey}"
                    if log_id in logs:
                        continue

                    prompt = build_clean_user_prompt(rec, test_idx=0, obf=obf)
                    p_hash = hashlib.sha256((FIXED_SYSTEM_PROMPT + "\n" + prompt).encode("utf-8")).hexdigest()
                    ts_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                    res = query_ollama(model, FIXED_SYSTEM_PROMPT, prompt, truth, ollama_url=args.ollama_url)
                    is_correct = (res["predicted_return"] == truth)

                    logs[log_id] = {
                        "model": model,
                        "model_quantization": quant,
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
                    total_executed += 1
                    status = "OK" if is_correct else f"SCHR_ERR (pred={res['predicted_return']}, truth={truth})"
                    print(f"[{total_executed:03d}/540] {log_id:<38} -> {status} ({res['latency_sec']}s)", flush=True)

                    if total_executed % 10 == 0:
                        out_file.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")

    out_file.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")
    total_time = round(time.time() - start_time, 1)
    print(f"\n[+] COMPLETED ALL 540 V4 LAYER 1 EVALUATIONS in {total_time}s!", flush=True)
    print(f"[+] Saved cryptographic provenance logs ({len(logs)} entries) to: {out_file}", flush=True)

    if not args.skip_downstream:
        import step4_compute_statistics_and_tables
        step4_compute_statistics_and_tables.main()


if __name__ == "__main__":
    main()
