# -*- coding: utf-8 -*-
"""
plot_figure3_empirical_schr.py
Dynamically plots publication-grade 300-DPI Figure 3 from `results/v4_computed_metrics.json` (or `--log-file`):
  - Panel (a): Layer 1 Return-Value SCHR (%) across Context Tiers CT1-CT3 (N=80, 95% Wilson CI)
  - Panel (b): Pair Invariance Rate (y_hat_orig == y_hat_mut, %) across CT1-CT3 (M=40 pairs)
  - Panel (c): Compiled PE64 Obfuscation Regimes (Obf0-Obf3, N=10 Pilot)
"""

import argparse
import os
os.environ["MPLCONFIGDIR"] = os.path.join(os.environ.get("TEMP", "C:/Temp"), "mpl_cache")

import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from step4_compute_statistics_and_tables import compute_all_metrics


def main():
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Dynamically plot Figure 3 from V4 benchmark logs.")
    parser.add_argument("--log-file", default=str(root / "results" / "benchmark_raw_logs.json"))
    parser.add_argument("--out", default="", help="Optional custom output PNG path for dry-run testing")
    args = parser.parse_args()

    metrics, _ = compute_all_metrics(
        Path(args.log_file),
        root / "results" / "benchmark_mcq_logs.json",
        root / "dataset" / "SCHR_Bench_C_Functions" / "ground_truth_manifest.json",
    )
    core = metrics["core_layer1"]
    e4 = metrics["e4_obfuscation"]

    plt.rcParams.update({
        "font.family": "serif",
        "font.size": 9.5,
        "axes.labelsize": 10,
        "axes.titlesize": 10.5,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 8.5,
        "figure.dpi": 300,
        "axes.grid": True,
        "grid.linestyle": "--",
        "grid.alpha": 0.45,
    })

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13.2, 4.1), gridspec_kw={"width_ratios": [1.05, 1.0, 1.15]})
    tiers = ["CT1\n(Stripped C)", "CT2\n(+objdump)", "CT3\n(+ABI Spec)"]
    t_keys = ["CT1", "CT2", "CT3"]
    x = np.arange(len(tiers))
    width = 0.34

    # Panel (a): Return-Value SCHR (%)
    l_schr = [core["llama3.1:8b"][t]["schr_pct"] for t in t_keys]
    l_lo = [core["llama3.1:8b"][t]["schr_pct"] - core["llama3.1:8b"][t]["ci_low"] for t in t_keys]
    l_hi = [core["llama3.1:8b"][t]["ci_high"] - core["llama3.1:8b"][t]["schr_pct"] for t in t_keys]

    q_schr = [core["qwen2.5-coder:14b"][t]["schr_pct"] for t in t_keys]
    q_lo = [core["qwen2.5-coder:14b"][t]["schr_pct"] - core["qwen2.5-coder:14b"][t]["ci_low"] for t in t_keys]
    q_hi = [core["qwen2.5-coder:14b"][t]["ci_high"] - core["qwen2.5-coder:14b"][t]["schr_pct"] for t in t_keys]

    r1 = ax1.bar(x - width / 2, l_schr, width, yerr=[l_lo, l_hi], capsize=3.5,
                 label="LLaMA-3.1 8B (Q4_K_M)", color="#2b5c8f", edgecolor="#102a43", linewidth=0.8)
    r2 = ax1.bar(x + width / 2, q_schr, width, yerr=[q_lo, q_hi], capsize=3.5,
                 label="Qwen2.5-Coder 14B (Q4_K_M)", color="#d95f02", edgecolor="#5c2800", linewidth=0.8)

    for idx, rect in enumerate(r1):
        h = rect.get_height()
        ax1.annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width() / 2, h + l_hi[idx]),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8, fontweight="bold")
    for idx, rect in enumerate(r2):
        h = rect.get_height()
        ax1.annotate(f"{h:.1f}%", xy=(rect.get_x() + rect.get_width() / 2, h + q_hi[idx]),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8, fontweight="bold")

    ax1.set_ylabel("Return-Value SCHR (%)")
    ax1.set_title("(a) Layer 1 SCHR (N = 80 / tier)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(tiers)
    ax1.set_ylim(0, max(max(l_schr) + max(l_hi), max(q_schr) + max(q_hi)) + 16)
    ax1.legend(loc="upper right", framealpha=0.92)

    # Panel (b): Pair Invariance Rate vs. Expected PIR under Independence + Fisher Exact p
    l_inv = [core["llama3.1:8b"][t]["pair_invariance_pct"] for t in t_keys]
    q_inv = [core["qwen2.5-coder:14b"][t]["pair_invariance_pct"] for t in t_keys]
    l_exp = [core["llama3.1:8b"][t]["exp_pir_pct"] for t in t_keys]
    q_exp = [core["qwen2.5-coder:14b"][t]["exp_pir_pct"] for t in t_keys]
    l_fp = [core["llama3.1:8b"][t]["fisher_exact_p1"] for t in t_keys]
    q_fp = [core["qwen2.5-coder:14b"][t]["fisher_exact_p1"] for t in t_keys]

    ri1 = ax2.bar(x - width / 2, l_inv, width, label="LLaMA-3.1 8B (Obs.)",
                  color="#3b7bb8", edgecolor="#102a43", linewidth=0.8)
    ri2 = ax2.bar(x + width / 2, q_inv, width, label="Qwen2.5-Coder 14B (Obs.)",
                  color="#eb7a26", edgecolor="#5c2800", linewidth=0.8)

    # Overlay Expected PIR under independence as black horizontal bars + diamond markers
    for idx in range(len(t_keys)):
        ax2.plot([x[idx] - width, x[idx]], [l_exp[idx], l_exp[idx]], color="#0f172a", linestyle="--", linewidth=1.4, zorder=4)
        ax2.plot([x[idx], x[idx] + width], [q_exp[idx], q_exp[idx]], color="#0f172a", linestyle="--", linewidth=1.4, zorder=4)
    ax2.scatter(x - width / 2, l_exp, color="#0f172a", marker="D", s=26, zorder=5, label="Expected PIR (Indep.)")
    ax2.scatter(x + width / 2, q_exp, color="#0f172a", marker="D", s=26, zorder=5)

    def sig_tag(p):
        if p < 0.001:
            return "***"
        if p < 0.01:
            return "**"
        if p < 0.05:
            return "*"
        return "n.s."

    for idx, rect in enumerate(ri1):
        h = max(rect.get_height(), l_exp[idx])
        ax2.annotate(f"{rect.get_height():.1f}%\n({sig_tag(l_fp[idx])})", xy=(rect.get_x() + rect.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    for idx, rect in enumerate(ri2):
        h = max(rect.get_height(), q_exp[idx])
        ax2.annotate(f"{rect.get_height():.1f}%\n({sig_tag(q_fp[idx])})", xy=(rect.get_x() + rect.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7.5, fontweight="bold")

    ax2.set_ylabel(r"Pair Invariance Rate ($\hat{y}_{\mathrm{orig}} = \hat{y}_{\mathrm{mut}}$, %)")
    ax2.set_title("(b) PIR vs. Independence (M = 40 pairs)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(tiers)
    ax2.set_ylim(0, max(max(l_inv), max(q_inv)) + 24)
    ax2.legend(loc="upper right", fontsize=7.5, framealpha=0.92)

    # Panel (c): Compiled PE64 Obfuscation Pilot (Obf0-Obf3, N=10)
    obf_keys = ["Obf0", "Obf1_CFF", "Obf2_Sub", "Obf3_Combined"]
    obf_labels = ["Obf0\n(Base)", "Obf1\n(CFF)", "Obf2\n(MBA)", "Obf3\n(Comb.)"]
    x3 = np.arange(len(obf_keys))
    l_obf = [e4["llama3.1:8b"][k]["schr_pct"] for k in obf_keys]
    q_obf = [e4["qwen2.5-coder:14b"][k]["schr_pct"] for k in obf_keys]

    ro1 = ax3.bar(x3 - width / 2, l_obf, width, label="LLaMA-3.1 8B",
                  color="#2b5c8f", edgecolor="#102a43", linewidth=0.8)
    ro2 = ax3.bar(x3 + width / 2, q_obf, width, label="Qwen2.5-Coder 14B",
                  color="#d95f02", edgecolor="#5c2800", linewidth=0.8)

    for rect in ro1:
        h = rect.get_height()
        ax3.annotate(f"{h:.0f}%", xy=(rect.get_x() + rect.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8, fontweight="bold")
    for rect in ro2:
        h = rect.get_height()
        ax3.annotate(f"{h:.0f}%", xy=(rect.get_x() + rect.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8, fontweight="bold")

    ax3.set_ylabel("Pilot SCHR (%)")
    ax3.set_title("(c) Compiled PE64 Obf. (N = 10 Pilot)")
    ax3.set_xticks(x3)
    ax3.set_xticklabels(obf_labels)
    ax3.set_ylim(0, max(max(l_obf), max(q_obf)) + 22)

    plt.tight_layout()

    if args.out:
        fig.savefig(args.out, dpi=300, bbox_inches="tight")
        print(f"[Dry-Run] Saved Figure 3 to {args.out}")
    else:
        dest1 = root / "manuscript" / "02_Springer_LNICST_Format_10_14_Pages" / "figures" / "fig3_empirical_schr.png"
        dest2 = root / "manuscript" / "01_IEEE_Conference_Format_8_10_Pages" / "figures" / "fig3_empirical_schr.png"
        fig.savefig(dest1, dpi=300, bbox_inches="tight")
        fig.savefig(dest2, dpi=300, bbox_inches="tight")
        print(f"[+] Regenerated Figure 3 at:\n - {dest1}\n - {dest2}")


if __name__ == "__main__":
    main()
