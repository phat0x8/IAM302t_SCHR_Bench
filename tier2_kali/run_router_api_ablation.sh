#!/usr/bin/env bash
# ==============================================================================
# SCHR-Bench: Router API (modelapi.vn) 20-Pair (N=40) Frontier Ablation Runner
# Compatible with both WSL2 (Tier 1 Host) and Kali Linux VM (tier2_kali)
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

if [ -z "${ROUTER_API_KEY:-}" ]; then
    echo "========================================================================"
    echo " [!] ROUTER_API_KEY is not set. Running Offline 20-Pair Baseline Mode:"
    echo "========================================================================"
    python3 code/step5_fp16_api_subset_ablation.py --baseline-only
    echo ""
    echo "To run Live Full-Precision Frontier Evaluation via modelapi.vn:"
    echo "  export ROUTER_API_BASE=\"https://modelapi.vn/v1\""
    echo "  export ROUTER_API_KEY=\"sk-...\""
    echo "  export ROUTER_MODELS=\"gemini-2.5-flash deepseek-v4.1-flash\""
    echo "  bash tier2_kali/run_router_api_ablation.sh"
    exit 0
fi

API_BASE="${ROUTER_API_BASE:-https://modelapi.vn/v1}"
MODELS_STR="${ROUTER_MODELS:-${ROUTER_MODEL:-gemini-2.5-flash}}"

echo "========================================================================"
echo "  SCHR-Bench: Running Live 20-Pair (N=40) Ablation via Router API"
echo "  Endpoint : $API_BASE"
echo "  Models   : $MODELS_STR"
echo "========================================================================"

# shellcheck disable=SC2086
python3 code/step5_fp16_api_subset_ablation.py \
    --provider router \
    --api-base "$API_BASE" \
    --api-key "$ROUTER_API_KEY" \
    --models $MODELS_STR \
    --output "results/fp16_api_subset_ablation.json"
