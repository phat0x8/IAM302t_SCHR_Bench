# -*- coding: utf-8 -*-
"""
plot_figure1_architecture.py
Generates publication-grade 300-DPI Figure 1 (`fig1.png` and `fig1.eps`) for SCHR-Bench V4.
Strictly aligned 100% with the V4 manuscript:
  - Zero stale claims (no 'NSA Ghidra 11.3.2 Headless Engine', no 'CT4', no 'BLEU-4', no 'OLLVM', no 'VMProtect v3.6+')
  - Exact pipeline:
      * Ground-Truth Suite & E0 Dynamic Oracle: 40 C Pairs (N=80 Stripped PE64 -O2 -s Binaries, 160 Assertions)
        + 30 Compiled Obfuscated PE64 Pilot Binaries (Obf1-Obf3, 60 Assertions)
      * Sanitized Static Context Tiers: CT1 (Normalized Stripped Pseudocode), CT2 (+objdump -d -M intel ASM),
        CT3 (+Win64 ABI Register & Callee Specs)
      * Deterministic LLM Inference: Tier 1 Local GPU Server (Ollama Q4_K_M: LLaMA-3.1 8B, Qwen2.5-Coder 14B; tau=0.0, seed=42)
        + Stratified 20-Pair Full-Precision / Frontier API Control Protocol
      * Dual-Layer Scoring & V4 Differential Metrics: Layer 1 (540 Return-Value & Explanation runs) +
        Layer 2 (480 Paired Gold Set MCQ runs) -> SCHR (%), Pair Acc., Pair Invariance Rate (y_orig == y_mut),
        Exploratory 1-3g Pairwise BLEU, McNemar, Dual-Rater Cohen's kappa
      * Optional Isolated Qualitative Grounding: Lightly Obfuscated Gh0stRAT PE32 Outer Stub (Static Ghidra 11.2, 2 Subroutines)
"""

import os
os.environ["MPLCONFIGDIR"] = os.path.join(os.environ.get("TEMP", "C:/Temp"), "mpl_cache")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pathlib import Path


def draw_box(ax, x, y, w, h, title, lines, edge_color, fill_color, title_color=None, fontsize=8.7, title_size=9.8, linestyle="-"):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.018",
        linewidth=1.6,
        edgecolor=edge_color,
        facecolor=fill_color,
        linestyle=linestyle,
        zorder=2,
    )
    ax.add_patch(box)
    tc = title_color or edge_color
    ax.text(
        x + w / 2, y + h - 0.032,
        title,
        ha="center", va="top",
        fontsize=title_size, fontweight="bold", color=tc, zorder=3,
    )
    body = "\n".join(lines)
    ax.text(
        x + w / 2, y + (h - 0.045) / 2,
        body,
        ha="center", va="center",
        fontsize=fontsize, color="#1e293b", linespacing=1.38, zorder=3,
    )


def draw_arrow(ax, x1, y1, x2, y2, color="#334155", label="", label_offset=(0, 0.016)):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=7,head_width=4.5",
        linewidth=1.6,
        color=color,
        zorder=4,
    )
    ax.add_patch(arr)
    if label:
        mx, my = (x1 + x2) / 2 + label_offset[0], (y1 + y2) / 2 + label_offset[1]
        ax.text(mx, my, label, ha="center", va="center", fontsize=8.0, fontweight="bold", color=color, zorder=5)


def main():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "figure.dpi": 300,
    })

    fig, ax = plt.subplots(figsize=(13.6, 7.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Main Title
    ax.text(
        0.5, 0.968,
        "SCHR-Bench: Differential Binary Mutation & Dual-Layer LLM Hallucination Evaluation Pipeline",
        ha="center", va="center", fontsize=13.2, fontweight="bold", color="#0f172a",
    )

    # Top-Left Container: Tier 1 Inference Engine
    t1_outer = FancyBboxPatch(
        (0.02, 0.54), 0.61, 0.38,
        boxstyle="round,pad=0.01,rounding_size=0.02",
        linewidth=2.0, edgecolor="#1d4ed8", facecolor="#eff6ff", zorder=1,
    )
    ax.add_patch(t1_outer)
    ax.text(
        0.325, 0.902,
        "Tier 1: Deterministic LLM Inference Engine (WSL2 GPU+CPU Server & Q8_0 Quantization Control)",
        ha="center", va="top", fontsize=10.2, fontweight="bold", color="#1e3a8a", zorder=3,
    )

    draw_box(
        ax, 0.038, 0.565, 0.270, 0.295,
        "Local Open-Weight Serving (RTX 3060 6GB)",
        [
            "• Ollama REST API (127.0.0.1:11434)",
            "• Greedy Decoding: tau = 0.0, seed = 42",
            "• LLaMA-3.1 8B (Q4_K_M + Q8_0 CT1 Control)",
            "• Qwen2.5-Coder 14B (Q4_K_M, CPU Offload)",
            "• Provenance: SHA-256 Prompt Hash + UTC",
        ],
        edge_color="#2563eb", fill_color="#ffffff", title_color="#1d4ed8", fontsize=8.2, title_size=9.1,
    )

    draw_box(
        ax, 0.342, 0.565, 0.270, 0.295,
        "Dual-Layer Query Protocol (1,100 Runs)",
        [
            "• Layer 1 (540 Core+E4 + 80 Q8_0 Runs):",
            "  JSON {predicted_return, explanation}",
            "  (480 CT1-CT3 + 60 E4 Obf + 80 Q8_0 CT1)",
            "• Layer 2 (480 Runs): 240 Paired 4-Option",
            "  Length-Neutral Gold Set MCQs (CT1-CT3)",
            "• Frontier API Harness (provided, not run)",
        ],
        edge_color="#2563eb", fill_color="#ffffff", title_color="#1d4ed8", fontsize=8.1, title_size=9.1,
    )

    # Top-Right Container: Optional Qualitative Malware Grounding (Dashed to emphasize qualitative scope)
    t3_outer = FancyBboxPatch(
        (0.655, 0.54), 0.325, 0.38,
        boxstyle="round,pad=0.01,rounding_size=0.02",
        linewidth=1.8, edgecolor="#b45309", facecolor="#fffbeb", linestyle="--", zorder=1,
    )
    ax.add_patch(t3_outer)
    ax.text(
        0.8175, 0.902,
        "Optional Qualitative Grounding (Isolated VM)",
        ha="center", va="top", fontsize=10.2, fontweight="bold", color="#92400e", zorder=3,
    )

    draw_box(
        ax, 0.673, 0.565, 0.289, 0.295,
        "Static Malware Subroutine Triage (Sec. 6)",
        [
            "• Archived Gh0stRAT PE32 Outer Stub",
            "  (Lightly Obfuscated Loader & Run Key)",
            "• Static Inspection Only (NSA Ghidra 11.2,",
            "  DIE & PE-bear; Zero Malware Execution)",
            "• Maps Real Loader XOR Loop (CS01) &",
            "  Registry Run Stub (CS02) -> Cat. S, C, P",
        ],
        edge_color="#d97706", fill_color="#ffffff", title_color="#92400e", fontsize=8.2, title_size=9.1,
    )

    # Bottom Container: Tier 2 Compilation, Sanitized Contexts & V4 Statistical Engine
    t2_outer = FancyBboxPatch(
        (0.02, 0.04), 0.96, 0.41,
        boxstyle="round,pad=0.01,rounding_size=0.02",
        linewidth=2.0, edgecolor="#047857", facecolor="#ecfdf5", zorder=1,
    )
    ax.add_patch(t2_outer)
    ax.text(
        0.50, 0.432,
        "Tier 2: PE64 Compilation, Leak-Free Context Construction & Non-Parametric Statistical Engine",
        ha="center", va="top", fontsize=10.6, fontweight="bold", color="#065f46", zorder=3,
    )

    draw_box(
        ax, 0.038, 0.068, 0.288, 0.315,
        "1. Ground-Truth C Suite & E0 Oracle",
        [
            "• 40 C Pairs (N = 80 Variants): Categories",
            "  A, S, P, E, C x Families M1-M5",
            "• Output Domain: 35 Binary {0,1} Pairs",
            "  + 5 Multi-Valued Integer Pairs",
            "• MinGW-w64 (-O2 -s) -> 80 Stripped PE64",
            "  (160/160 E0 Assertions; 100% Vec1 Diff)",
            "• +30 Compiled Obf1-Obf3 PE64 (60/60 Pass)",
        ],
        edge_color="#059669", fill_color="#ffffff", title_color="#065f46", fontsize=8.1, title_size=9.2,
    )

    draw_box(
        ax, 0.356, 0.068, 0.288, 0.315,
        "2. Sanitized Static Context Tiers",
        [
            "• CT1 (Stripped Pseudocode): Anonymizes",
            "  FUN_140001140(param_1, param_2, param_3)",
            "• CT2 (+Real Disassembly): Appends authentic",
            "  PE64 `objdump -d -M intel` (-O2 -s) ASM",
            "• CT3 (+ABI & Callee Specs): Appends Win64",
            "  ECX/EDX/R8D map, hex table & callee defs",
            "• Strictly 0 Target-Label or Category Leaks",
        ],
        edge_color="#059669", fill_color="#ffffff", title_color="#065f46", fontsize=8.1, title_size=9.2,
    )

    draw_box(
        ax, 0.674, 0.068, 0.288, 0.315,
        "3. Differential & Non-Parametric Scoring",
        [
            "• SCHR (%) [95% Wilson CI] (Orig vs. Mut)",
            "• Pair-Level Accuracy (Both Variants Correct)",
            "• PIR vs. Independence Baseline + Fisher Exact p",
            "• Exploratory 1-3g Pairwise BLEU & AUROC",
            "• Paired McNemar & 95% Delta CI (CT1 vs CT2/3)",
            "• Author-Verified Error Taxonomy (N = 43)",
            "• Cryptographic SHA-256 Zero-Leak Verifier",
        ],
        edge_color="#059669", fill_color="#ffffff", title_color="#065f46", fontsize=8.0, title_size=9.2,
    )

    # Arrows inside Tier 2
    draw_arrow(ax, 0.328, 0.225, 0.354, 0.225, color="#047857")
    draw_arrow(ax, 0.646, 0.225, 0.672, 0.225, color="#047857")

    # Vertical Arrows between Tier 2 and Tier 1 / Qualitative Box
    draw_arrow(
        ax, 0.30, 0.454, 0.30, 0.536,
        color="#1d4ed8",
        label="Sanitized Prompts (CT1-CT3, Obf1-3)",
        label_offset=(-0.135, 0.0),
    )
    draw_arrow(
        ax, 0.36, 0.536, 0.36, 0.454,
        color="#1d4ed8",
        label="JSON & MCQ Outputs",
        label_offset=(0.095, 0.0),
    )

    draw_arrow(
        ax, 0.77, 0.536, 0.77, 0.454,
        color="#b45309",
        label="Motivates Cat. S, C, P",
        label_offset=(0.095, 0.0),
    )

    plt.tight_layout(pad=0.3)

    root = Path(__file__).resolve().parent.parent
    sp_figs = root / "manuscript" / "02_Springer_LNICST_Format_10_14_Pages" / "figures"
    ie_figs = root / "manuscript" / "01_IEEE_Conference_Format_8_10_Pages" / "figures"

    fig.savefig(sp_figs / "fig1.png", dpi=300, bbox_inches="tight")
    fig.savefig(sp_figs / "fig1.eps", format="eps", bbox_inches="tight")
    fig.savefig(ie_figs / "fig1.png", dpi=300, bbox_inches="tight")
    print(f"[+] Successfully generated V4 Figure 1 (PNG + EPS, 300 DPI) at {sp_figs / 'fig1.png'}")


if __name__ == "__main__":
    main()
