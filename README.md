<div align="center">

# 🔬 SCHR-Bench: Binary Differential LLM Auditing Benchmark
### *Evaluating Security-Critical Hallucinations in LLM-Assisted Binary Reverse Engineering via Ground-Truth Mutations*

[![CI Pipeline](https://github.com/phat1310/IAM302t_SCHR_Bench/actions/workflows/ci-verify-e0.yml/badge.svg)](https://github.com/phat1310/IAM302t_SCHR_Bench/actions)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Binaries: 80 PE64](https://img.shields.io/badge/Binaries-80%20Stripped%20PE64%20(-O2)-00599C.svg?logo=c&logoColor=white)](dataset/SCHR_Bench_C_Functions/)
[![Evaluations: 1,020 Runs](https://img.shields.io/badge/Evaluations-1%2C020%20Logged%20Runs-8A2BE2.svg)](results/)
[![Code License: MIT](https://img.shields.io/badge/Code%20License-MIT-brightgreen.svg)](LICENSE)
[![Dataset License: CC BY 4.0](https://img.shields.io/badge/Dataset%20License-CC%20BY%204.0-yellow.svg)](LICENSE)

[**⚡ 1-Command Quickstart**](#-4-one-command-reproducibility-quickstart) •
[**📊 Empirical Findings**](#-2-headline-empirical-results-n--80-variants-1020-runs) •
[**🏗️ Architecture**](#-3-benchmark-architecture--mutation-taxonomy) •
[**📂 Repository Layout**](#-5-repository-structure) •
[**🇻🇳 Tóm Tắt Tiếng Việt (FPT IAM302t)**](#-7-tóm-tắt-dự-án-học-phần-iam302t--đại-học-fpt-vietnamese-summary)

</div>

---

## 🎯 1. Executive Summary (TL;DR for Security Engineers & Recruiters)

Large Language Models (LLMs) are increasingly integrated into binary reverse-engineering workflows (e.g., Ghidra/IDA MCP plugins) to summarize stripped executables and triage vulnerabilities. However, **when a stripped binary differs from a canonical cryptographic, authentication, or bounds-checking routine by a single operator mutation**, do LLMs actually trace the decompiled control/data flow—or do they hallucinate the unmutated textbook algorithm?

**SCHR-Bench** is a ground-truth binary mutation and differential auditing benchmark comprising **40 security-critical C function pairs ($N = 80$ stripped x86\_64 Windows PE executables compiled with MinGW-w64 `-O2 -s`)**, verified across **160 dynamic execution assertions** and **1,020 deterministic LLM evaluations** (`llama3.1:8b` and `qwen2.5-coder:14b` at $\tau = 0.0$).

### 🔥 Three Key Empirical Discoveries

1. **High Output-Domain-Agnostic Mutation Blindness (`Pair Invariance Rate` up to 62.5%):**
   Although 40/40 compiled PE64 pairs are dynamically verified to produce strictly different outputs on Vector 1 ($y^*_{\text{orig}} \neq y^*_{\text{mut}}$, spanning 35 binary `{0,1}` policy pairs and 5 multi-valued integer pairs), models predict the **exact same return value across opposing variants** ($\hat{y}_{\text{orig}} = \hat{y}_{\text{mut}}$) on **62.5% (25/40 pairs)** for `llama3.1:8b` and **32.5% (13/40 pairs)** for `qwen2.5-coder:14b` (`Q4_K_M`, CT1), verified via dual-rater explanation auditing (**$\text{Cohen's }\kappa = 0.942$**, $P_o = 95.9\%$).
2. **Low Joint Pair-Level Discrimination Despite Authentic `objdump` Disassembly (`CT2`) & ABI Specs (`CT3`):**
   Evaluating both variants of a pair simultaneously reveals that **Joint Pair-Level Accuracy** reaches only **35.0% (14/40 pairs)** for `llama3.1:8b` and **62.5% (25/40 pairs)** for `qwen2.5-coder:14b` on stripped pseudocode (`CT1`). Passively appending authentic Intel `objdump -d -M intel` disassembly (`CT2`) or Win64 ABI/callee specifications (`CT3`) yields **no statistically significant improvement** across either SHA-256-logged concrete execution tracing or our 240-item Full-Factorial Gold Set MCQ ($p \in [0.3588, 1.0000]$ via exact McNemar's test).
3. **Direct Return Invariance vs. Exploratory Pairwise BLEU Screening:**
   Whenever concrete discriminating inputs exist, testing $\mathbb{I}[\hat{y}_{\text{orig}} = \hat{y}_{\text{mut}}]$ directly detects error pairs with **AUROC `0.904–0.981`**. For input-free patch-summary reviews where concrete test inputs are unavailable, **pairwise 1–3-gram explanation similarity (BLEU)** provides an exploratory text-only screening proxy (**AUROC up to `0.789`** on `qwen2.5-coder:14b` and **`0.758`** on `llama3.1:8b` at `CT2`).

---

## 📊 2. Headline Empirical Results ($N = 80$ Variants, 1,020 SHA-256-Verified Runs)

<p align="center">
  <img src="manuscript/02_Springer_LNICST_Format_10_14_Pages/figures/fig3_empirical_schr.png" alt="SCHR-Bench Empirical Results" width="96%">
</p>

### 2.1. Layer 1: Sanitized Concrete Execution Tracing & Differential Pair Auditing ($N = 80$ Binaries / Tier)

| Model (`Q4_K_M`, $\tau=0.0$) | Context Tier | Overall SCHR (Errors / 80) | 95% Wilson CI | Orig Err ($M=40$) | Mut Err ($M=40$) | Pair Acc. (Both OK) | **Pair Inv. ($\hat{y}_{\text{orig}}=\hat{y}_{\text{mut}}$)** | McNemar $p$ (vs. CT1) | Pairwise BLEU (Err vs. OK) | BLEU AUROC [95% CI] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `llama3.1:8b` | **CT1** (Pseudocode) | **32.5%** (26/80) | `[23.2%, 43.4%]` | 27.5% (11) | 37.5% (15) | **35.0%** (14/40) | **62.5%** (25/40) | — | `0.411` vs. `0.223` | `0.739 [0.580, 0.879]` |
| `llama3.1:8b` | **CT2** (+`objdump` ASM) | **33.8%** (27/80) | `[24.3%, 44.6%]` | 25.0% (10) | 42.5% (17) | **35.0%** (14/40) | **52.5%** (21/40) | `1.0000` | `0.459` vs. `0.232` | **`0.758 [0.602, 0.894]`** |
| `llama3.1:8b` | **CT3** (+ABI/Callee Spec) | **35.0%** (28/80) | `[25.5%, 45.9%]` | 25.0% (10) | 45.0% (18) | **30.0%** (12/40) | **60.0%** (24/40) | `0.7728` | `0.424` vs. `0.282` | `0.690 [0.484, 0.863]` |
| `qwen2.5-coder:14b` | **CT1** (Pseudocode) | **21.2%** (17/80) | `[13.7%, 31.4%]` | 22.5% (9) | 20.0% (8) | **62.5%** (25/40) | **32.5%** (13/40) | — | `0.538` vs. `0.344` | `0.691 [0.520, 0.852]` |
| `qwen2.5-coder:14b` | **CT2** (+`objdump` ASM) | **20.0%** (16/80) | `[12.7%, 30.0%]` | 22.5% (9) | 17.5% (7) | **62.5%** (25/40) | **32.5%** (13/40) | `1.0000` | `0.524` vs. `0.287` | **`0.789 [0.647, 0.911]`** |
| `qwen2.5-coder:14b` | **CT3** (+ABI/Callee Spec) | **22.5%** (18/80) | `[14.7%, 32.8%]` | 25.0% (10) | 20.0% (8) | **60.0%** (24/40) | **35.0%** (14/40) | `1.0000` | `0.403` vs. `0.292` | `0.708 [0.537, 0.863]` |

---

### 2.2. Layer 2: Full-Factorial Paired Gold Set Multiple-Choice Evaluation (240 Items / Model)

To decouple semantic comprehension from arithmetic calculation, we evaluate both models on **240 balanced, length-neutral 4-way MCQs** ($N = 80$ variants $\times 3$ tiers; exact `60 A / 60 B / 60 C / 60 D` ground-truth distribution; longest-option heuristic $= 25.0\%$ chance level):

| Model (`Q4_K_M`, $\tau=0.0$) | CT1 MCQ SCHR ($N=80$) | CT2 MCQ SCHR ($N=80$, +ASM) | CT3 MCQ SCHR ($N=80$, +ABI Spec) | Overall MCQ SCHR ($N=240$) | 95% Wilson CI ($N=240$) | Correct / Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `llama3.1:8b` | **38.8%** (31/80) | **45.0%** (36/80, $p=0.4042$) | **38.8%** (31/80, $p=1.0000$) | **40.8%** | `[34.8%, 47.1%]` | `142 / 240` |
| `qwen2.5-coder:14b` | **21.2%** (17/80) | **26.2%** (21/80, $p=0.4533$) | **27.5%** (22/80, $p=0.3588$) | **25.0%** | `[19.9%, 30.8%]` | `180 / 240` |

---

## 🏗️ 3. Benchmark Architecture & Mutation Taxonomy

<p align="center">
  <img src="manuscript/02_Springer_LNICST_Format_10_14_Pages/figures/fig1.png" alt="SCHR-Bench Architecture Pipeline" width="96%">
</p>

### 3.1. Five Functional Categories $\times$ Five Binary-Adapted Mutation Families ($40$ Pairs, $N = 80$ PE64 Binaries)

- **Functional Categories (8 Pairs / 16 Binaries per Category; 35 Binary `{0,1}` Pairs + 5 Multi-Valued Integer Pairs):**
  1. `A01–A08` (**Mock Debugger Policy**): Anti-debug flag checks, multi-signal detector gates, state thresholds.
  2. `S01–S08` (**Toy Byte Decoder**): Rolling XOR byte decoders, bitmask extractors, lookup-style transformations.
  3. `P01–P08` (**Persistence State Mock**): Bitflag persistence registration, state-set/clear helpers (`FUN_140001100` / `FUN_140001110`).
  4. `E01–E08` (**Environment Signal Mock**): Sandbox/environment threshold predicates and compound signal guards.
  5. `C01–C08` (**Control-Flow & Boundary Logic**): Multi-branch accumulators, step-update sequences, strict vs. inclusive boundary checks.
- **Binary-Adapted Single-Site Mutation Families ($\mathcal{M}_1$–$\mathcal{M}_5$ across 40 Pairs / 80 Variants):**
  - `M1` (**Condition & Boolean Inversion**, 12 pairs / 24 variants): Branch polarity flips (`JE` $\leftrightarrow$ `JNE`, `SETE` $\leftrightarrow$ `SETNE`).
  - `M2` (**Constant & Arithmetic Alteration**, 12 pairs / 24 variants): Immediate XOR keys, bitmasks, or arithmetic operator shifts.
  - `M3` (**Target & State-Effect Swap**, 5 pairs / 10 variants): Callee or state-update polarity swaps (`OR 1` $\leftrightarrow$ `AND ~1`).
  - `M4` (**Relational Boundary Shift**, 8 pairs / 16 variants): Strict vs. inclusive comparisons (`<` $\leftrightarrow$ `<=`, `JL` $\leftrightarrow$ `JLE`).
  - `M5` (**Defensive Step Omission**, 3 pairs / 6 variants): Omission of state-cleanup or conditional adjustment steps.

---

## ⚡ 4. One-Command Reproducibility Quickstart

The benchmark supports **three reproducible execution modes** out of the box:

### Mode A: Offline Verification & Statistical Reproduction (No GPU / No Ollama Required — Runs in `< 15s`)
Executes all 80 PE64 binaries across 160 dynamic input assertions (`check_suite.py` & `step0_verify_e0_windows.py`), regenerates leak-free decompiled contexts (`extract_contexts.py`), reproduces all statistical tables (`step4_compute_statistics_and_tables.py`), and verifies the 20-pair Q4/FP16 ablation baseline (`step5_fp16_api_subset_ablation.py`):
```bash
bash reproduce.sh
```
*(On Windows PowerShell without Bash, you can run each Python step directly:)*
```powershell
python dataset/SCHR_Bench_C_Functions/tools/check_suite.py
python code/step0_verify_e0_windows.py
python code/extract_contexts.py
python code/step4_compute_statistics_and_tables.py
python code/step5_fp16_api_subset_ablation.py --baseline-only
```

### Mode B: Full Live LLM Re-Evaluation (Requires Local Ollama Server with `llama3.1:8b` & `qwen2.5-coder:14b`)
```bash
bash reproduce.sh --live-ollama
```

### Mode C: 20-Pair Stratified Unquantized FP16 / Cloud API Control Protocol
To evaluate an unquantized `FP16` model (via vLLM/Ollama) or a frontier cloud model (via any OpenAI-compatible API) against our 4-bit quantized baseline on the stratified 20-pair ($N = 40$) subset:
```bash
python code/step5_fp16_api_subset_ablation.py \
    --api-base http://localhost:11434/v1 \
    --model qwen2.5-coder:14b-fp16 \
    --output results/fp16_ablation_logs.json
```

---

## 📂 5. Repository Structure

```text
IAM302t_SCHR_Bench/
├── 📁 .github/workflows/       # Automated CI pipeline (Ubuntu statistical + Windows x64 PE64 execution)
├── 📁 code/                    # Core benchmark & statistical verification pipeline
│   ├── step0_verify_e0_windows.py             # Dynamic E0 binary execution verifier (80 PE64 binaries, 160 assertions)
│   ├── extract_contexts.py                    # Leak-free context builder (CT1-CT4, Obf0-Obf3 + real objdump ASM)
│   ├── step3_mcp_server_and_benchmark.py      # Deterministic LLM evaluation harness (--mode return & --mode mcq)
│   ├── step4_compute_statistics_and_tables.py # Non-parametric statistical engine (Wilson CI, McNemar, Spearman, AUROC)
│   ├── step5_fp16_api_subset_ablation.py      # Stratified 20-pair (N=40) Q4 vs. FP16/Cloud API control protocol
│   ├── generate_paper_macros.py               # Single Source of Truth (SSOT) LaTeX macro generator
│   └── evaluate_gh0strat_case_study.py        # Ecological packed malware static triage verifier
├── 📁 dataset/                 # Ground-truth C pairs, stripped PE64 binaries, objdump ASM & 240-item MCQ suite
│   ├── SCHR_Bench_C_Functions/src/            # 40 Original + 40 Mutant C source files (80 variants)
│   ├── SCHR_Bench_C_Functions/bin/pe_x64_O2/  # 80 compiled & stripped x86_64 Windows PE executables (.exe)
│   ├── SCHR_Bench_C_Functions/disassembly_objdump_80.json # Real Intel-syntax objdump disassembly
│   ├── SCHR_Bench_C_Functions/ground_truth_manifest.json  # Pair metadata, M1-M5 tags & 160 test assertions
│   └── gold_set_mcq.json                      # 240 Full-Factorial paired, balanced, length-neutral MCQs
├── 📁 results/                 # Complete 1,020 raw LLM evaluation logs & auto-generated statistical tables
│   ├── benchmark_raw_logs.json                # 540 Layer 1 Return-Value & Explanation logs (480 core + 60 E4 pilot)
│   ├── benchmark_mcq_logs.json                # 480 Layer 2 Full-Factorial Gold Set MCQ logs (240 items x 2 models)
│   ├── decompiled_contexts_80.json            # Normalized leak-free decompiled contexts for all 80 PE64 binaries
│   └── PAPER_TABLES_SPRINGER.md               # Auto-generated publication tables (Sections 1-7)
├── 📁 manuscript/              # Springer LNICST / JCVHT & IEEE Conference LaTeX sources and figures
├── 📁 prompts/                 # System prompt templates for concrete execution tracing and MCQ evaluation
├── 📁 documentation/           # Project master plan, ecological checklist & peer-review response audit
├── 📄 CITATION.cff             # Citation File Format metadata
├── 📄 CONTRIBUTING.md          # Guide for adding C mutation pairs and evaluating new LLMs
├── 📄 SECURITY.md              # Artifact safety policy (100% synthetic C binaries, static-only malware data)
├── 📄 LICENSE                  # MIT License (Code) & CC BY 4.0 (Dataset)
└── 📄 reproduce.sh             # 1-command reproducibility pipeline (Offline default & --live-ollama)
```

---

## 📝 6. Citation (BibTeX)

If you use **SCHR-Bench**, its 80-binary PE64 mutation dataset, or our pairwise BLEU regression screening methodology in your research, please cite:

```bibtex
@article{nguyen2026schrbench,
  author    = {Nguyen, Tan-Phat and Do, Thien-Nhan and Nguyen, Trong-Duy and Vo, Hong-Phuc and Dinh, Mai-Hoang},
  title     = {{SCHR-Bench}: Evaluating Security-Critical Hallucinations in {LLM}-Assisted Binary Reverse Engineering via Ground-Truth Mutations},
  journal   = {Journal of Computer Virology and Hacking Techniques},
  publisher = {Springer},
  year      = {2026},
  url       = {https://github.com/phat1310/IAM302t_SCHR_Bench}
}
```

---

## 🇻🇳 7. Tóm Tắt Dự Án Học Phần IAM302t — Đại Học FPT (Vietnamese Summary)

Dự án **SCHR-Bench** được phát triển trong khuôn khổ học phần **IAM302t (Malware Analysis and Reverse Engineering)** tại **Trường Đại học FPT Phân hiệu TP. Hồ Chí Minh** theo phương pháp **Research-Based Learning (RBL)**.

### 👥 Thành Viên Nhóm Nghiên Cứu (Group 7 — Lớp IA2007)

| STT | Họ và Tên | MSSV | Vai trò nghiên cứu & kỹ thuật |
| :---: | :--- | :---: | :--- |
| 1 | **Nguyễn Tấn Phát** | `SE173285` | **Group Leader & Pipeline Co-Engineer** (Kiến trúc tổng thể, LLM Evaluation Harness, CI/CD & LaTeX Manuscript) |
| 2 | **Đỗ Thiện Nhân** | `SE194134` | **C/Binary & Mutation Engineer** (Thiết kế 40 cặp hàm C chuẩn, biên dịch 80 file PE64 `-O2 -s` & kiểm định E0) |
| 3 | **Nguyễn Trọng Duy** | `SE194413` | **Context Extractor & Metrics Specialist** (Trích xuất ngữ cảnh chống rò rỉ nhãn `CT1–CT3`, `objdump` ASM & 240 câu MCQ) |
| 4 | **Võ Hồng Phúc** | `SE203844` | **Statistical Analyst & Manuscript Co-Author** (Kiểm định Wilson CI, McNemar, Spearman $\rho$, Bootstrap AUROC & Case Study) |

* **Giảng viên hướng dẫn (Corresponding Author):** Thầy **Mai Hoàng Đỉnh** (`dinhmh@fe.edu.vn`) — Bộ môn An toàn Thông tin (Department of Information Assurance), Trường Đại học FPT TP. Hồ Chí Minh.

### 🛡️ Cam Kết An Toàn & Đạo Đức Nghiên Cứu (Artifact Safety & No Dual Submission)
- **An toàn thực thi (`SECURITY.md`):** Toàn bộ 80 file thực thi `.exe` trong `dataset/SCHR_Bench_C_Functions/bin/pe_x64_O2/` được biên dịch từ 80 hàm C thuần tính toán số học/bit (`int target(int a, int b, int c)`), hoàn toàn không chứa mã độc và không gọi API hệ thống hay mạng. Đối với nghiên cứu tình huống mẫu Gh0stRAT đóng gói VMProtect, kho mã nguồn **tuyệt đối không lưu trữ mẫu thực thi mã độc**, chỉ lưu trữ dữ liệu phân tích tĩnh đã làm sạch (`results/GH0STRAT_EVALUATION.json`).
- **Định dạng bản thảo (`manuscript/`):** Kho mã nguồn cung cấp bản thảo chuẩn **Springer** (`manuscript/02_Springer_LNICST_Format_10_14_Pages/`) và bản thảo định dạng **IEEE Conference** (`manuscript/01_IEEE_Conference_Format_8_10_Pages/`) phục vụ nghiệm thu học phần IAM302t, tuân thủ nghiêm ngặt nguyên tắc **No Dual Submission**.
