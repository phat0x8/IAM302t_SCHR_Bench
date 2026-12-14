#!/usr/bin/env bash
# ==============================================================================
# SCHR-Bench: Two-Mode Reproducibility Script (Artifact Evaluation Standard)
# Mode A (Default): Offline E0 binary execution verification + statistical table reproduction
# Mode B (--live-ollama): Full live LLM benchmark execution via local Ollama server
# ==============================================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

MODE="offline"
if [ "${1:-}" = "--live-ollama" ]; then
    MODE="live"
fi

echo "========================================================================"
echo "  SCHR-Bench: Reproducibility Pipeline (Mode: $MODE)"
echo "  Artifact Package: SCHR-Bench V4 (EAI RAIDS 2027)"
echo "========================================================================"

echo ""
echo "[Step 1A/6] Running Standalone Binary Build & Assertion Suite (check_suite.py)..."
python3 dataset/SCHR_Bench_C_Functions/tools/check_suite.py

echo ""
echo "[Step 1B/6] Generating E0 Sanity Check Report & Table 1 (step0_verify_e0_windows.py)..."
python3 code/step0_verify_e0_windows.py

echo ""
echo "[Step 1C/6] Building & Verifying 30 Obfuscated PE64 Binaries (build_and_verify_obfuscated_pe64.py)..."
python3 code/build_and_verify_obfuscated_pe64.py

echo ""
echo "[Step 2/6] Generating Sanitized Disassembly Contexts (decompiled_contexts_80.json)..."
python3 code/extract_contexts.py

echo ""
echo "[Step 2B/7] Verifying Cryptographic SHA-256 Prompt Provenance & Zero Leaks (verify_prompt_integrity.py)..."
python3 code/verify_prompt_integrity.py

echo ""
echo "[Step 3/7] Reproducing V5 Statistical Tables (SCHR, PIR vs Independence, Fisher Exact, Paired CIs, Q8_0 Control)..."
python3 code/step4_compute_statistics_and_tables.py

echo ""
echo "[Step 4/7] Verifying Author-Verified CT1 Qualitative Error Taxonomy (step6_qualitative_error_audit.py, N=43)..."
python3 code/step6_qualitative_error_audit.py

echo ""
echo "[Step 5/6] Verifying 20-Pair Stratified Q4 vs. Frontier API Control Baseline..."
python3 code/step5_fp16_api_subset_ablation.py --baseline-only

echo ""
echo "[Step 6/6] Regenerating Dynamic SSOT LaTeX Macros (paper_macros.tex)..."
python3 code/generate_paper_macros.py --no-write-repo

if [ "$MODE" = "live" ]; then
    echo ""
    echo "[Live Mode] Executing Full Sanitized Layer 1 & Layer 2 LLM Benchmark Suite via Ollama..."
    python3 code/step3_rerun_layer1_clean.py
    python3 code/step3_mcp_server_and_benchmark.py --mode mcq
fi

echo ""
echo "========================================================================"
echo "  [OK] SCHR-Bench Reproducibility Pipeline Completed (Mode: $MODE)!"
echo "========================================================================"
