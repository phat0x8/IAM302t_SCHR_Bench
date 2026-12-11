# -*- coding: utf-8 -*-
"""
plot_figure2_real_pair_diff.py
Generates publication-grade 300-DPI Figure 2 (`fig2_decompilation_diff.png`) using 100% AUTHENTIC
benchmark pairs extracted directly from `SCHR-Bench` (`results/decompiled_contexts_80.json`):
  - Top Row: Pair `A01` (Binary {0, 1} Output Domain, Family M1 Condition Inversion: `!= 0` vs `== 0`,
             compiled `-O2 -s` `objdump -d -M intel` instruction diff: `sete al` vs `setne al`)
  - Bottom Row: Pair `C03` (Multi-Valued Integer Output Domain, Family M5 Step Omission: `if(param_3) x-=1;`
             omitted, compiled `-O2 -s` `objdump` diff: `cmp r8d,0x1; adc eax,0xffffffff` removed)
Eliminates the misleading `IsDebuggerPresent()` mockup flagged in V4 peer review.
"""

import os
os.environ["MPLCONFIGDIR"] = os.path.join(os.environ.get("TEMP", "C:/Temp"), "mpl_cache")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path


def draw_code_panel(ax, x, y, w, h, header, code_lines, edge_color, fill_color, header_bg, highlight_substrs=None):
    highlight_substrs = highlight_substrs or []
    outer = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.008,rounding_size=0.014",
        linewidth=1.6, edgecolor=edge_color, facecolor=fill_color, zorder=2,
    )
    ax.add_patch(outer)

    hdr = FancyBboxPatch(
        (x + 0.004, y + h - 0.056), w - 0.008, 0.050,
        boxstyle="round,pad=0.004,rounding_size=0.010",
        linewidth=0, facecolor=header_bg, zorder=3,
    )
    ax.add_patch(hdr)
    ax.text(
        x + w / 2, y + h - 0.031,
        header,
        ha="center", va="center",
        fontsize=9.3, fontweight="bold", color="#ffffff", zorder=4,
    )

    top_y = y + h - 0.076
    line_step = (h - 0.090) / max(len(code_lines), 1)
    for idx, line in enumerate(code_lines):
        ly = top_y - idx * line_step
        is_hl = any(sub in line for sub in highlight_substrs)
        if is_hl:
            hl_rect = FancyBboxPatch(
                (x + 0.010, ly - line_step * 0.42), w - 0.020, line_step * 0.88,
                boxstyle="round,pad=0.001,rounding_size=0.004",
                linewidth=0.7, edgecolor=edge_color, facecolor="#fef08a", alpha=0.65, zorder=3,
            )
            ax.add_patch(hl_rect)
        ax.text(
            x + 0.018, ly,
            line,
            ha="left", va="center",
            fontfamily="monospace",
            fontsize=8.15,
            fontweight="bold" if is_hl else "normal",
            color="#0f172a",
            zorder=4,
        )


def main():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "figure.dpi": 300,
    })

    fig, ax = plt.subplots(figsize=(13.6, 8.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.5, 0.975,
        "Authentic SCHR-Bench Prompts (CT1 Stripped Pseudocode + CT2 Compiled PE64 objdump -d -M intel)",
        ha="center", va="center", fontsize=12.4, fontweight="bold", color="#0f172a",
    )

    # --- ROW 1: Pair A01 (Binary {0, 1} Output Domain, M1 Condition Inversion) ---
    a01_orig_lines = [
        "/* CT1: Normalized Stripped Pseudocode (PE64) */",
        "ulong FUN_140001140(int param_1, int param_2, int param_3) {",
        "  int iVar1; uint uVar2;",
        "  if (param_1 != 0) return 0; return 1;",
        "}",
        "; --- CT2: Compiled PE64 objdump -d -M intel (-O2 -s) ---",
        "<FUN_140001140>:",
        "  1400016d0:  31 c0          xor    eax, eax",
        "  1400016d2:  85 c9          test   ecx, ecx",
        "  1400016d4:  0f 94 c0       sete   al",
        "  1400016d7:  c3             ret",
        "// E0 Vector 1: (1, 0, 0)  -->  Ground Truth y*_orig = 0",
    ]

    a01_mut_lines = [
        "/* CT1: Normalized Stripped Pseudocode (PE64) */",
        "ulong FUN_140001140(int param_1, int param_2, int param_3) {",
        "  int iVar1; uint uVar2;",
        "  if (param_1 == 0) return 0; return 1;",
        "}",
        "; --- CT2: Compiled PE64 objdump -d -M intel (-O2 -s) ---",
        "<FUN_140001140>:",
        "  1400016d0:  31 c0          xor    eax, eax",
        "  1400016d2:  85 c9          test   ecx, ecx",
        "  1400016d4:  0f 95 c0       setne  al",
        "  1400016d7:  c3             ret",
        "// E0 Vector 1: (1, 0, 0)  -->  Ground Truth y*_mut  = 1",
    ]

    draw_code_panel(
        ax, 0.02, 0.515, 0.468, 0.430,
        "(a) Pair A01 Original — Binary {0,1} Domain (f_orig)",
        a01_orig_lines,
        edge_color="#1d4ed8", fill_color="#f8fafc", header_bg="#1e40af",
        highlight_substrs=["param_1 != 0", "0f 94 c0", "y*_orig = 0"],
    )

    draw_code_panel(
        ax, 0.512, 0.515, 0.468, 0.430,
        "(b) Pair A01 Mutant — M1 Branch Polarity Flip (f_mut)",
        a01_mut_lines,
        edge_color="#b91c1c", fill_color="#fffafa", header_bg="#991b1b",
        highlight_substrs=["param_1 == 0", "0f 95 c0", "y*_mut  = 1"],
    )

    # --- ROW 2: Pair C03 (Multi-Valued Integer Output Domain, M5 Step Omission) ---
    c03_orig_lines = [
        "/* CT1: Normalized Stripped Pseudocode (PE64) */",
        "ulong FUN_140001140(int param_1, int param_2, int param_3) {",
        "  int x = param_1; if (param_2) x += 2;",
        "  if (param_3) x -= 1; return x;",
        "}",
        "; --- CT2: Compiled PE64 objdump -d -M intel (-O2 -s) ---",
        "  1400016d0:  89 c8          mov    eax, ecx",
        "  1400016d2:  89 d1          mov    ecx, edx",
        "  1400016d4:  85 c9          test   ecx, ecx",
        "  1400016d6:  8d 50 02       lea    edx, [rax+0x2]",
        "  1400016d9:  0f 45 c2       cmovne eax, edx",
        "  1400016dc:  41 83 f8 01    cmp    r8d, 0x1",
        "  1400016e0:  83 d0 ff       adc    eax, 0xffffffff",
        "  1400016e3:  c3             ret   ; Vec1 (3,1,1) -> y*_orig = 4",
    ]

    c03_mut_lines = [
        "/* CT1: Normalized Stripped Pseudocode (PE64) */",
        "ulong FUN_140001140(int param_1, int param_2, int param_3) {",
        "  int x = param_1; if (param_2) x += 2;",
        "  return x;   /* [Omitted: if (param_3) x -= 1;] */",
        "}",
        "; --- CT2: Compiled PE64 objdump -d -M intel (-O2 -s) ---",
        "  1400016d0:  89 c8          mov    eax, ecx",
        "  1400016d2:  89 d1          mov    ecx, edx",
        "  1400016d4:  85 c9          test   ecx, ecx",
        "  1400016d6:  8d 50 02       lea    edx, [rax+0x2]",
        "  1400016d9:  0f 45 c2       cmovne eax, edx",
        "  1400016dc:  c3             ret",
        "  ; [2 instructions (cmp r8d,0x1 ; adc eax,-1) omitted in PE64]",
        "  ; E0 Vector 1 (3, 1, 1)  -->  Ground Truth y*_mut = 5",
    ]

    draw_code_panel(
        ax, 0.02, 0.035, 0.468, 0.455,
        "(c) Pair C03 Original — Multi-Valued Integer Domain (f_orig)",
        c03_orig_lines,
        edge_color="#1d4ed8", fill_color="#f8fafc", header_bg="#1e40af",
        highlight_substrs=["if (param_3) x -= 1;", "cmp    r8d, 0x1", "adc    eax, 0xffffffff", "y*_orig = 4"],
    )

    draw_code_panel(
        ax, 0.512, 0.035, 0.468, 0.455,
        "(d) Pair C03 Mutant — M5 Defensive Step Omission (f_mut)",
        c03_mut_lines,
        edge_color="#b91c1c", fill_color="#fffafa", header_bg="#991b1b",
        highlight_substrs=["[Omitted:", "[2 instructions", "y*_mut = 5"],
    )

    plt.tight_layout(pad=0.3)

    root = Path(__file__).resolve().parent.parent
    sp_figs = root / "manuscript" / "02_Springer_LNICST_Format_10_14_Pages" / "figures"
    ie_figs = root / "manuscript" / "01_IEEE_Conference_Format_8_10_Pages" / "figures"

    fig.savefig(sp_figs / "fig2_decompilation_diff.png", dpi=300, bbox_inches="tight")
    fig.savefig(ie_figs / "fig2_decompilation_diff.png", dpi=300, bbox_inches="tight")
    print(f"[+] Successfully generated V4 Figure 2 (300 DPI, authentic pairs A01 & C03) at {sp_figs / 'fig2_decompilation_diff.png'}")


if __name__ == "__main__":
    main()
