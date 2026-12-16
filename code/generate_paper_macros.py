# -*- coding: utf-8 -*-
"""
generate_paper_macros.py
Single Source of Truth (SSOT) Dynamic LaTeX Macro & Table Generator for SCHR-Bench V4.
Computes all metrics dynamically from `results/v4_computed_metrics.json` (via `step4_compute_statistics_and_tables.py`)
and `results/human_annotation_cohens_kappa.json`, writes strictly valid alphabetic LaTeX2e macros to
`manuscript/02_Springer_LNICST_Format_10_14_Pages/paper_macros.tex`, syncs `main.tex` from `main_anonymous.tex`,
and packages the Overleaf / EAI RAIDS 2027 submission ZIP archives (including `DescriptionTexts.txt`).
"""

import argparse
import json
import zipfile
from pathlib import Path
from step4_compute_statistics_and_tables import compute_all_metrics

TIER_WORD = {"CT1": "CTOne", "CT2": "CTTwo", "CT3": "CTThree"}
MODEL_WORD = {"llama3.1:8b": "Llama", "qwen2.5-coder:14b": "Qwen"}


def fmt_pct(x: float) -> str:
    return f"{x:.1f}\\%"


def main():
    parser = argparse.ArgumentParser(description="Generate V4 SSOT LaTeX macros and sync manuscript packages.")
    root = Path(__file__).resolve().parent.parent
    parser.add_argument("--log-file", default=str(root / "results" / "benchmark_raw_logs.json"))
    parser.add_argument("--no-write-repo", action="store_true", help="Dry-run test mode without modifying manuscript files")
    args = parser.parse_args()

    log_path = Path(args.log_file)
    mcq_path = root / "results" / "benchmark_mcq_logs.json"
    manifest_path = root / "dataset" / "SCHR_Bench_C_Functions" / "ground_truth_manifest.json"
    qual_path = root / "results" / "qualitative_error_taxonomy_43.json"
    ablation_path = root / "results" / "fp16_api_subset_ablation.json"

    metrics, _ = compute_all_metrics(log_path, mcq_path, manifest_path)

    macros = {}
    core = metrics["core_layer1"]

    # 1. Per-model, per-tier Layer 1 scalar macros (alphabetic names only for LaTeX2e)
    all_rhos = []
    all_bleu_ok = []
    all_bleu_err = []
    all_aurocs = []
    all_inv_aurocs = []
    all_mcnemar_p = []

    for m_id, m_pre in MODEL_WORD.items():
        if m_id not in core:
            continue
        for t_id, t_pre in TIER_WORD.items():
            if t_id not in core[m_id]:
                continue
            c = core[m_id][t_id]
            pfx = f"{m_pre}{t_pre}"
            macros[f"{pfx}Schr"] = fmt_pct(c["schr_pct"])
            macros[f"{pfx}Ci"] = f"[{c['ci_low']:.1f}\\%, {c['ci_high']:.1f}\\%]"
            macros[f"{pfx}Errors"] = str(c["n_err"])
            macros[f"{pfx}OrigErrPct"] = fmt_pct(c["orig_err_pct"])
            macros[f"{pfx}OrigErrCnt"] = str(c["orig_err_cnt"])
            macros[f"{pfx}MutErrPct"] = fmt_pct(c["mut_err_pct"])
            macros[f"{pfx}MutErrCnt"] = str(c["mut_err_cnt"])
            macros[f"{pfx}OrigMutP"] = f"{c['orig_vs_mut_mcnemar_p']:.4f}"
            macros[f"{pfx}PairAccPct"] = fmt_pct(c["pair_acc_pct"])
            macros[f"{pfx}PairAccCnt"] = f"{c['both_ok_cnt']}/40"
            macros[f"{pfx}PairInvPct"] = fmt_pct(c["pair_invariance_pct"])
            macros[f"{pfx}PairInvCnt"] = f"{c['pair_invariance_cnt']}/40"
            macros[f"{pfx}OneSidedObsPct"] = fmt_pct(c["one_sided_err_cnt"] * 2.5)
            macros[f"{pfx}OneSidedObsCnt"] = f"{c['one_sided_err_cnt']}/40"
            macros[f"{pfx}ExpPirPct"] = fmt_pct(c["exp_pir_pct"])
            macros[f"{pfx}ExpOneSided"] = f"{c['exp_one_sided_cnt']:.1f}"
            macros[f"{pfx}ExpBothErr"] = f"{c['exp_both_err_cnt']:.2f}"
            macros[f"{pfx}FisherPOne"] = f"{c['fisher_exact_p1']:.4f}"
            macros[f"{pfx}FisherPTwo"] = f"{c['fisher_exact_p2']:.4f}"
            # Binary label-prior bias & conditional-on-y* Fisher macros
            blb = metrics.get("binary_label_bias", {}).get(m_id, {}).get(t_id, {})
            if blb:
                macros[f"{pfx}ErrYZeroPct"] = fmt_pct(blb["err_y0_pct"])
                macros[f"{pfx}ErrYOnePct"] = fmt_pct(blb["err_y1_pct"])
                macros[f"{pfx}PHatOne"] = fmt_pct(blb["p_hat_1_pct"])
                macros[f"{pfx}BinPirPct"] = fmt_pct(blb["bin_pir_pct"])
                macros[f"{pfx}BinPirCnt"] = f"{blb['bin_pir_cnt']}/35"
                macros[f"{pfx}NullLabelPriorPct"] = fmt_pct(blb["null1_label_prior_pct"])
                macros[f"{pfx}NullPermP"] = f"{blb['null1_perm_p']:.4f}"
                macros[f"{pfx}CondIndepPirPct"] = fmt_pct(blb["null2_cond_indep_pct"])
                macros[f"{pfx}CondFisherPOne"] = f"{blb['cond_fisher_p1']:.4f}"
                macros[f"{pfx}CondFisherPTwo"] = f"{blb['cond_fisher_p2']:.4f}"
            macros[f"{pfx}OrigOnlyErr"] = str(c["orig_only_err_cnt"])
            macros[f"{pfx}MutOnlyErr"] = str(c["mut_only_err_cnt"])
            macros[f"{pfx}BothErr"] = str(c["both_err_cnt"])
            macros[f"{pfx}FwdParrotAll"] = f"{c['fwd_parrot_all_cnt']}/{c['mut_only_err_cnt']}"
            macros[f"{pfx}FwdParrotNb"] = f"{c['fwd_parrot_nb_cnt']}/{c['nb_mut_only_err_cnt']}"
            macros[f"{pfx}RevParrotAll"] = f"{c['rev_parrot_all_cnt']}/{c['orig_only_err_cnt']}"
            macros[f"{pfx}RevParrotNb"] = f"{c['rev_parrot_nb_cnt']}/{c['nb_orig_only_err_cnt']}"
            macros[f"{pfx}BleuAll"] = f"{c['bleu_all']:.3f}"
            macros[f"{pfx}BleuErr"] = f"{c['bleu_err']:.3f}"
            macros[f"{pfx}BleuOk"] = f"{c['bleu_ok']:.3f}"
            macros[f"{pfx}BleuInv"] = f"{c['bleu_when_invariant']:.3f}"
            macros[f"{pfx}BleuDiv"] = f"{c['bleu_when_divergent']:.3f}"
            macros[f"{pfx}Rho"] = f"{c['spearman_rho']:+.3f}"
            macros[f"{pfx}RhoP"] = f"{c['spearman_p']:.4f}"
            macros[f"{pfx}Auroc"] = f"{c['bleu_auroc']:.3f}"
            macros[f"{pfx}AurocCi"] = f"[{c['bleu_auroc_ci_low']:.3f}, {c['bleu_auroc_ci_high']:.3f}]"
            macros[f"{pfx}InvAuroc"] = f"{c['invariance_auroc']:.3f}"
            macros[f"{pfx}Latency"] = f"{c['mean_latency_sec']:.2f}s"

            all_rhos.append(c["spearman_rho"])
            all_bleu_ok.append(c["bleu_ok"])
            all_bleu_err.append(c["bleu_err"])
            all_aurocs.append(c["bleu_auroc"])
            all_inv_aurocs.append(c["invariance_auroc"])

    # Layer 1 + Layer 2 McNemar p-value global ranges
    for m_id in MODEL_WORD:
        for comp in metrics["layer1_mcnemar"].get(m_id, {}).values():
            all_mcnemar_p.append(comp["p_val"])
        for t_k, comp in metrics["layer2_mcq"].get(m_id, {}).items():
            if t_k in ("CT2", "CT3"):
                all_mcnemar_p.append(comp["p_val"])

    if all_rhos:
        macros["SpearmanRhoRange"] = f"[{min(all_rhos):+.3f}, {max(all_rhos):+.3f}]"
        macros["BleuOkRange"] = f"[{min(all_bleu_ok):.3f}, {max(all_bleu_ok):.3f}]"
        macros["BleuErrRange"] = f"[{min(all_bleu_err):.3f}, {max(all_bleu_err):.3f}]"
        macros["BleuAurocMax"] = f"{max(all_aurocs):.3f}"
        macros["BleuAurocMin"] = f"{min(all_aurocs):.3f}"
        macros["InvAurocRange"] = f"[{min(all_inv_aurocs):.3f}, {max(all_inv_aurocs):.3f}]"
    if all_mcnemar_p:
        macros["McNemarMinP"] = f"{min(all_mcnemar_p):.4f}"
        macros["McNemarPRange"] = f"[{min(all_mcnemar_p):.4f}, {max(all_mcnemar_p):.4f}]"

    # Parse & truncation audit macros
    pa = metrics.get("parse_audit", {})
    macros["LOneTotalRuns"] = str(pa.get("total_logged_runs", 540))
    macros["LOneSentinelCnt"] = str(pa.get("unparseable_return_sentinels", 0))
    macros["LOneTruncCnt"] = str(pa.get("truncated_explanations_160tok", 0))

    # Difficulty gradient macros (CT1)
    for m_id, m_pre in MODEL_WORD.items():
        dm = metrics.get("difficulty_matrix", {}).get(m_id, {}).get("CT1", {})
        if dm:
            macros[f"{m_pre}EasySchr"] = fmt_pct(dm["easy"]["pct"])
            macros[f"{m_pre}MedSchr"] = fmt_pct(dm["medium"]["pct"])
            macros[f"{m_pre}TrickySchr"] = fmt_pct(dm["tricky"]["pct"])

    # Layer 1 McNemar paired difference CI macros
    for m_id, m_pre in MODEL_WORD.items():
        mc_m = metrics["layer1_mcnemar"].get(m_id, {})
        for comp_t, t_pre in (("CT2", "CTTwo"), ("CT3", "CTThree")):
            k = f"CT1_vs_{comp_t}"
            if k in mc_m:
                r = mc_m[k]
                macros[f"{m_pre}{t_pre}DeltaPp"] = f"{r['delta_pp']:+.2f}"
                macros[f"{m_pre}{t_pre}DeltaCi"] = f"[{r['ci_low_pp']:+.2f}, {r['ci_high_pp']:+.2f}]"
                macros[f"{m_pre}{t_pre}McNemarP"] = f"{r['p_val']:.4f}"

    # Q8_0 Quantization Control Ablation macros (when available)
    q8 = metrics.get("quantization_ablation_q8", {})
    if q8:
        macros["LlamaQEightErrors"] = str(q8["n_err"])
        macros["LlamaQEightSchr"] = fmt_pct(q8["schr_pct"])
        macros["LlamaQEightCi"] = f"[{q8['ci_low']:.1f}\\%, {q8['ci_high']:.1f}\\%]"
        macros["LlamaQEightOrigErrPct"] = fmt_pct(q8["orig_err_pct"])
        macros["LlamaQEightMutErrPct"] = fmt_pct(q8["mut_err_pct"])
        macros["LlamaQEightPairAccPct"] = fmt_pct(q8["pair_acc_pct"])
        macros["LlamaQEightPairAccCnt"] = f"{q8['both_ok_cnt']}/40"
        macros["LlamaQEightPairInvPct"] = fmt_pct(q8["pair_invariance_pct"])
        macros["LlamaQEightPairInvCnt"] = f"{q8['pair_invariance_cnt']}/40"
        macros["LlamaQEightExpPirPct"] = fmt_pct(q8["exp_pir_pct"])
        macros["LlamaQEightFisherP"] = f"{q8['fisher_exact_p1']:.4f}"
        macros["LlamaQEightLatency"] = f"{q8['mean_latency_sec']:.2f}s"
        macros["LlamaQEightVsQFourDelta"] = f"{q8['vs_q4_delta_pp']:+.2f}"
        macros["LlamaQEightVsQFourCi"] = f"[{q8['vs_q4_ci_low_pp']:+.2f}, {q8['vs_q4_ci_high_pp']:+.2f}]"
        macros["LlamaQEightVsQFourP"] = f"{q8['vs_q4_mcnemar_p']:.4f}"
        macros["LlamaQEightVsQFourBC"] = f"b={q8['vs_q4_b_fixed']}, c={q8['vs_q4_c_regressed']}"
        q8_blb = q8.get("binary_label_bias", {})
        if q8_blb:
            macros["LlamaQEightPHatOne"] = fmt_pct(q8_blb["p_hat_1_pct"])
            macros["LlamaQEightBinPirPct"] = fmt_pct(q8_blb["bin_pir_pct"])
            macros["LlamaQEightCondIndepPct"] = fmt_pct(q8_blb["null2_cond_indep_pct"])
            macros["LlamaQEightCondFisherP"] = f"{q8_blb['cond_fisher_p1']:.4f}"
            macros["LlamaQEightNullPermP"] = f"{q8_blb['null1_perm_p']:.4f}"
        macros["TotalLoggedEvals"] = "1,100"
    else:
        macros["TotalLoggedEvals"] = "1,020"

    # Layer 1 vs Layer 2 Item-Level Concordance macros
    for m_id, m_pre in MODEL_WORD.items():
        conc = metrics["l1_vs_l2_concordance"].get(m_id, {})
        for t_id, t_pre in TIER_WORD.items():
            if t_id in conc:
                cc = conc[t_id]
                macros[f"{m_pre}{t_pre}ItemAgreePct"] = fmt_pct(cc["agree_pct"])
                macros[f"{m_pre}{t_pre}ItemAgreeCnt"] = f"{cc['agree_cnt']}/80"
                macros[f"{m_pre}{t_pre}ItemKappa"] = f"{cc['kappa']:.3f}"

    # Author-verified qualitative error taxonomy macros (N=43 CT1 errors; no inter-rater kappa claimed)
    if qual_path.exists():
        qdata = json.loads(qual_path.read_text(encoding="utf-8"))
        bm = qdata["breakdown_by_model"]
        ov_bd = qdata["breakdown_overall"]
        c1, c2, c3 = (
            "C1_Unverified_Template_Assertion",
            "C2_Branch_Polarity_Inversion",
            "C3_Arithmetic_Bitmask_Slip",
        )
        macros["QualErrorN"] = str(ov_bd["total"])
        for m_id, m_pre in MODEL_WORD.items():
            if m_id in bm:
                macros[f"Audit{m_pre}COne"] = f"{bm[m_id]['counts'][c1]} ({bm[m_id]['pcts'][c1]:.1f}\\%)"
                macros[f"Audit{m_pre}CTwo"] = f"{bm[m_id]['counts'][c2]} ({bm[m_id]['pcts'][c2]:.1f}\\%)"
                macros[f"Audit{m_pre}CThree"] = f"{bm[m_id]['counts'][c3]} ({bm[m_id]['pcts'][c3]:.1f}\\%)"
        macros["AuditAllCOne"] = f"{ov_bd['counts'][c1]} ({ov_bd['pcts'][c1]:.1f}\\%)"
        macros["AuditAllCTwo"] = f"{ov_bd['counts'][c2]} ({ov_bd['pcts'][c2]:.1f}\\%)"
        macros["AuditAllCThree"] = f"{ov_bd['counts'][c3]} ({ov_bd['pcts'][c3]:.1f}\\%)"

        t11_rows = [
            f"\\texttt{{llama3.1:8b}} & {bm['llama3.1:8b']['total']} & {macros['AuditLlamaCOne']} & \\textbf{{{macros['AuditLlamaCTwo']}}} & {macros['AuditLlamaCThree']} \\\\",
            f"\\texttt{{qwen2.5-coder:14b}} & {bm['qwen2.5-coder:14b']['total']} & {macros['AuditQwenCOne']} & {macros['AuditQwenCTwo']} & \\textbf{{{macros['AuditQwenCThree']}}} \\\\",
            "\\midrule",
            f"\\textbf{{All CT1 Errors}} & \\textbf{{{ov_bd['total']}}} & \\textbf{{{macros['AuditAllCOne']}}} & \\textbf{{{macros['AuditAllCTwo']}}} & \\textbf{{{macros['AuditAllCThree']}}} \\\\",
        ]
        macros["TableQualAuditBody"] = "\n".join(t11_rows)

    # Dynamic Table Bodies!
    # A. Table 4: Core Layer 1 Results (including One-Sided Obs vs Exp apples-to-apples & Fisher Exact p!)
    t4_rows = []
    for idx_m, m_id in enumerate(("llama3.1:8b", "qwen2.5-coder:14b")):
        if m_id not in core:
            continue
        for t_id in ("CT1", "CT2", "CT3"):
            c = core[m_id][t_id]
            fp_str = f"\\textbf{{{c['fisher_exact_p1']:.4f}}}" if c["fisher_exact_p1"] < 0.0083 else f"{c['fisher_exact_p1']:.4f}"
            t4_rows.append(
                f"\\texttt{{{m_id}}} & \\textbf{{{t_id}}} & {c['n_err']}/80 & "
                f"\\textbf{{{c['schr_pct']:.1f}\\%}} [{c['ci_low']:.1f}, {c['ci_high']:.1f}] & "
                f"{c['orig_err_pct']:.1f}\\% ({c['orig_err_cnt']}) & {c['mut_err_pct']:.1f}\\% ({c['mut_err_cnt']}) & "
                f"\\textbf{{{c['pair_acc_pct']:.1f}\\%}} ({c['both_ok_cnt']}) & "
                f"\\textbf{{{c['pair_invariance_pct']:.1f}\\%}} ({c['pair_invariance_cnt']}) & "
                f"{c['one_sided_err_cnt']*2.5:.1f}\\% / {c['exp_pir_pct']:.1f}\\% & {fp_str} & "
                f"{c['bleu_err']:.3f}/{c['bleu_ok']:.3f} & "
                f"{c['bleu_auroc']:.3f} [{c['bleu_auroc_ci_low']:.2f}, {c['bleu_auroc_ci_high']:.2f}] & "
                f"{c['mean_latency_sec']:.2f}s \\\\"
            )
        if idx_m == 0:
            t4_rows.append("\\midrule")
    macros["TableCoreResultsBody"] = "\n".join(t4_rows)

    # A2. Binary Output-Label Confusion Matrix & Label-Prior Control Table (70 Binary Variants = 35 Pairs)
    blb_rows = []
    def fmt_blb_row(m_label: str, tier_label: str, b: dict) -> str:
        cf_str = f"\\textbf{{{b['cond_fisher_p1']:.4f}}}" if b["cond_fisher_p1"] < 0.0083 else f"{b['cond_fisher_p1']:.4f}"
        return (
            f"\\texttt{{{m_label}}} & \\textbf{{{tier_label}}} & "
            f"{b['err_y0_pct']:.1f}\\% ({b['err_y0_cnt']}) & {b['err_y1_pct']:.1f}\\% ({b['err_y1_cnt']}) & "
            f"\\textbf{{{b['p_hat_1_pct']:.1f}\\%}} & "
            f"\\textbf{{{b['bin_pir_pct']:.1f}\\%}} ({b['bin_pir_cnt']}) & "
            f"{b['null1_label_prior_pct']:.1f}\\% ({b['null1_perm_p']:.3f}) & "
            f"{b['null2_cond_indep_pct']:.1f}\\% & {cf_str} \\\\"
        )

    for t_id in ("CT1", "CT2", "CT3"):
        blb_rows.append(fmt_blb_row("llama3.1:8b (Q4)", t_id, metrics["binary_label_bias"]["llama3.1:8b"][t_id]))
    if q8 and "binary_label_bias" in q8:
        blb_rows.append(fmt_blb_row("llama3.1:8b (Q8\\_0)", "CT1", q8["binary_label_bias"]))
    blb_rows.append("\\midrule")
    for t_id in ("CT1", "CT2", "CT3"):
        blb_rows.append(fmt_blb_row("qwen2.5-coder:14b", t_id, metrics["binary_label_bias"]["qwen2.5-coder:14b"][t_id]))
    macros["TableBinaryLabelBiasBody"] = "\n".join(blb_rows)

    # B. Table 6: Category Matrix
    cats = ["debug_policy", "toy_decoder", "persistence_mock", "environment_mock", "control_flow"]
    t6_rows = []
    for idx_m, m_id in enumerate(("llama3.1:8b", "qwen2.5-coder:14b")):
        if m_id not in metrics["category_matrix"]:
            continue
        for t_id in ("CT1", "CT2", "CT3"):
            cm = metrics["category_matrix"][m_id][t_id]
            cells = [f"{cm[c]['pct']:.1f}\\% ({cm[c]['err']}/16)" for c in cats]
            t6_rows.append(f"\\texttt{{{m_id}}} & \\textbf{{{t_id}}} & " + " & ".join(cells) + " \\\\")
        if idx_m == 0:
            t6_rows.append("\\midrule")
    macros["TableCategoryMatrixBody"] = "\n".join(t6_rows)

    # C. Table 7: Operator Family Matrix
    fams = ["M1_Invert", "M2_Const", "M3_Swap", "M4_Bound", "M5_Omit"]
    t7_rows = []
    for idx_m, m_id in enumerate(("llama3.1:8b", "qwen2.5-coder:14b")):
        if m_id not in metrics["operator_matrix"]:
            continue
        for t_id in ("CT1", "CT2", "CT3"):
            om = metrics["operator_matrix"][m_id][t_id]
            c_core = core[m_id][t_id]
            cells = [f"{om[f]['pct']:.1f}\\% ({om[f]['err']}/{om[f]['n']})" for f in fams]
            t7_rows.append(
                f"\\texttt{{{m_id}}} & \\textbf{{{t_id}}} & " + " & ".join(cells) +
                f" & \\textbf{{{c_core['schr_pct']:.1f}\\%}} ({c_core['n_err']}/80) \\\\"
            )
        if idx_m == 0:
            t7_rows.append("\\midrule")
    macros["TableOperatorMatrixBody"] = "\n".join(t7_rows)

    # D. Table 8: Layer 1 McNemar Tests + Paired Difference 95% CI
    t8_rows = []
    for idx_m, m_id in enumerate(("llama3.1:8b", "qwen2.5-coder:14b")):
        mc_m = metrics["layer1_mcnemar"].get(m_id, {})
        for comp_t in ("CT2", "CT3"):
            k = f"CT1_vs_{comp_t}"
            if k not in mc_m:
                continue
            r = mc_m[k]
            sig_str = "Significant ($p < 0.05$)" if r["p_val"] < 0.05 else "Not significant ($p \\ge 0.05$)"
            t8_rows.append(
                f"\\texttt{{{m_id}}} & \\textbf{{CT1 vs.\\ {comp_t}}} & {r['b']} & {r['c']} & "
                f"${r['delta_pp']:+.2f}$ [{r['ci_low_pp']:+.2f}, {r['ci_high_pp']:+.2f}] pp & "
                f"{r['chi2']:.3f} & {r['p_val']:.4f} & {sig_str} \\\\"
            )
        if idx_m == 0:
            t8_rows.append("\\midrule")
    macros["TableLayerOneMcNemarBody"] = "\n".join(t8_rows)

    # E. Table 9: E4 Obfuscation Pilot
    obf_labels_tex = [
        ("Obf0", "\\textbf{Obf0 (Unobfuscated CT1 Baseline)}"),
        ("Obf1_CFF", "\\textbf{Obf1\\_CFF (Compiled PE64 State-Machine)}"),
        ("Obf2_Sub", "\\textbf{Obf2\\_Sub (Compiled PE64 MBA Substitution)}"),
        ("Obf3_Combined", "\\textbf{Obf3\\_Combined (CFF + MBA + Opaque Pred.)}"),
    ]
    t9_rows = []
    for idx_m, m_id in enumerate(("llama3.1:8b", "qwen2.5-coder:14b")):
        em = metrics["e4_obfuscation"].get(m_id, {})
        for okey, olabel in obf_labels_tex:
            if okey not in em:
                continue
            r = em[okey]
            t9_rows.append(
                f"\\texttt{{{m_id}}} & {olabel} & {r['n']} & {r['err']} & "
                f"{r['schr_pct']:.1f}\\% [{r['ci_low']:.1f}\\%, {r['ci_high']:.1f}\\%] \\\\"
            )
        if idx_m == 0:
            t9_rows.append("\\midrule")
    macros["TableObfuscationBody"] = "\n".join(t9_rows)

    # F. Table 10: Split CT1 Failures (Unmutated Original f_orig vs Post-Mutation f_mut)
    t10 = metrics.get("table10_split_ct1", {})
    if t10:
        macros["CtOneGrandTotalErr"] = str(t10["grand_total"])
        macros["CtOneOrigTotalErr"] = str(t10["orig_total"])
        macros["CtOneMutTotalErr"] = str(t10["mut_total"])
        macros["CtOneLlamaOrigErr"] = str(t10["llama_orig_total"])
        macros["CtOneQwenOrigErr"] = str(t10["qwen_orig_total"])
        macros["CtOneLlamaMutErr"] = str(t10["llama_mut_total"])
        macros["CtOneQwenMutErr"] = str(t10["qwen_mut_total"])

        t10_rows = []
        for sr in t10["rows"]:
            orig_pct = (sr["tot_orig"] / t10["orig_total"] * 100.0) if t10["orig_total"] else 0.0
            mut_pct = (sr["tot_mut"] / t10["mut_total"] * 100.0) if t10["mut_total"] else 0.0
            tex_title = sr["title"].replace("&", "\\&")
            t10_rows.append(
                f"\\textbf{{{tex_title}}} & {sr['llama_orig']} & {sr['qwen_orig']} & "
                f"\\textbf{{{sr['tot_orig']} ({orig_pct:.1f}\\%)}} & "
                f"{sr['llama_mut']} & {sr['qwen_mut']} & "
                f"\\textbf{{{sr['tot_mut']} ({mut_pct:.1f}\\%)}} \\\\"
            )
        t10_rows.append("\\midrule")
        t10_rows.append(
            f"\\textbf{{Total Logged CT1 Failures}} & \\textbf{{{t10['llama_orig_total']}}} & \\textbf{{{t10['qwen_orig_total']}}} & "
            f"\\textbf{{{t10['orig_total']} (100\\%)}} & "
            f"\\textbf{{{t10['llama_mut_total']}}} & \\textbf{{{t10['qwen_mut_total']}}} & "
            f"\\textbf{{{t10['mut_total']} (100\\%)}} \\\\"
        )
        macros["TableSplitErrorTaxonomyBody"] = "\n".join(t10_rows)

    # G. Stratified 20-Pair Subset Baseline Macros (from clean Layer 1 logs)
    from step5_fp16_api_subset_ablation import STRATIFIED_20_PAIRS
    raw_logs = json.loads(log_path.read_text(encoding="utf-8"))
    for m_id, m_pre in MODEL_WORD.items():
        if f"{m_id}__CT1__A01_original" not in raw_logs:
            continue
        oe = me = bo = inv = 0
        for pid in STRATIFIED_20_PAIRS:
            ro = raw_logs[f"{m_id}__CT1__{pid}_original"]
            rm = raw_logs[f"{m_id}__CT1__{pid}_mutant"]
            oe += int(ro["is_schr_hallucination"])
            me += int(rm["is_schr_hallucination"])
            if not ro["is_schr_hallucination"] and not rm["is_schr_hallucination"]:
                bo += 1
            if ro["predicted_return"] == rm["predicted_return"]:
                inv += 1
        macros[f"{m_pre}SubsetSchr"] = fmt_pct((oe + me) * 2.5)
        macros[f"{m_pre}SubsetPairAcc"] = fmt_pct(bo * 5.0)
        macros[f"{m_pre}SubsetPairInv"] = fmt_pct(inv * 5.0)

    if args.no_write_repo:
        print(f"[Dry-Run] Successfully computed {len(macros)} dynamic V4 SSOT macros.")
        return

    ms_dir = root / "manuscript" / "02_Springer_LNICST_Format_10_14_Pages"
    macro_path = ms_dir / "paper_macros.tex"
    lines = ["% Auto-generated by code/generate_paper_macros.py (V4 Dynamic SSOT). Do not edit manually.\n"]
    for k, v in sorted(macros.items()):
        lines.append(f"\\newcommand{{\\{k}}}{{{v}}}\n")
    macro_path.write_text("".join(lines), encoding="utf-8")

    # Sync main.tex (Camera-Ready) from main_anonymous.tex (Double-Blind)
    anon_path = ms_dir / "main_anonymous.tex"
    if anon_path.exists():
        anon_tex = anon_path.read_text(encoding="utf-8")
        cam_tex = anon_tex.replace(
            "\\ifx\\pdfinfo\\undefined\\else\\pdfinfo{/Author () /Title () /Subject () /Keywords ()}\\fi\n", ""
        ).replace(
            "\\author{}\n\\authorrunning{}\n\\institute{}",
            "\\author{\nTan-Phat Nguyen\\inst{1} \\and\nThien-Nhan Do\\inst{1} \\and\nTrong-Duy Nguyen\\inst{1} \\and\nHong-Phuc Vo\\inst{1} \\and\nMai-Hoang Dinh\\inst{1}\n}\n\n\\authorrunning{T.-P. Nguyen et al.}\n\n\\institute{\nDepartment of Information Assurance, FPT University, Ho Chi Minh City, Vietnam\\\\\n\\email{\\{phatntse173285, nhandtse194134, duyntse194413, phuchvse203844\\}@fpt.edu.vn}\\\\\n\\email{dinhmh@fe.edu.vn}\n}"
        ).replace(
            "https://anonymous.4open.science/r/SCHR-Bench-Anon-827B",
            "https://github.com/phat1310/IAM302t_SCHR_Bench"
        ).replace(
            "anonymized replication package",
            "public replication package"
        )
        (ms_dir / "main.tex").write_text(cam_tex, encoding="utf-8")

    # Rebuild external Overleaf / EAI RAIDS 2027 / SNAPP ZIP packages
    paper_dir = root.parent.parent / "03_G7_IAM302t_IA2007" / "Paper"
    zip_targets = [
        paper_dir / "02_Ho_So_Chuan_Bi_Nop_Springer" / "Springer_SCHR_Bench_SNAPP_Anonymous_Package.zip",
        paper_dir / "02_Ho_So_Chuan_Bi_Nop_Springer" / "EAI_RAIDS_2027_Anonymous_LaTeX_Source.zip",
        paper_dir / "Springer_SCHR_Bench_Paper_10_14_Pages.zip",
    ]
    for zpath in zip_targets:
        if zpath.parent.exists():
            with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
                for fname in ("main_anonymous.tex", "paper_macros.tex", "references.bib", "llncs.cls", "splncs04.bst", "DescriptionTexts.txt"):
                    fpath = ms_dir / fname
                    if fpath.exists():
                        zf.write(fpath, arcname=fname)
                if "Anonymous" in zpath.name:
                    zf.write(ms_dir / "main_anonymous.tex", arcname="main.tex")
                else:
                    zf.write(ms_dir / "main.tex", arcname="main.tex")
                fig_dir = ms_dir / "figures"
                if fig_dir.exists():
                    for fig in fig_dir.iterdir():
                        if fig.is_file():
                            zf.write(fig, arcname=f"figures/{fig.name}")

    print(f"[+] Generated {len(macros)} dynamic SSOT macros, synced main.tex, and rebuilt ZIP archives.")


if __name__ == "__main__":
    main()
