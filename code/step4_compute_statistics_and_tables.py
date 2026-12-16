# -*- coding: utf-8 -*-
"""
SCHR-Bench: Step 4 (V4) — Compute All Non-Parametric Statistical Metrics, Differential Pair Invariance,
Output-Domain Disaggregation, Circularity AUROC Baselines, Layer 1-vs-Layer 2 Item Concordance,
and Export Both `PAPER_TABLES_SPRINGER.md` and `v4_computed_metrics.json`.
"""

import argparse
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent
DATASET_DIR = PROJECT_DIR / "dataset" / "SCHR_Bench_C_Functions"
RESULTS_DIR = PROJECT_DIR / "results"
DEFAULT_LOG_FILE = RESULTS_DIR / "benchmark_raw_logs.json"
MCQ_LOG_FILE = RESULTS_DIR / "benchmark_mcq_logs.json"
MANIFEST_FILE = DATASET_DIR / "ground_truth_manifest.json"
DEFAULT_OUT_MD = RESULTS_DIR / "PAPER_TABLES_SPRINGER.md"
DEFAULT_OUT_JSON = RESULTS_DIR / "v4_computed_metrics.json"

OPERATOR_TO_FAMILY_M1_M5 = {
    "condition_inversion": "M1_Invert",
    "boolean_operator": "M1_Invert",
    "condition_weakening": "M1_Invert",
    "boolean_precedence": "M1_Invert",
    "constant_change": "M2_Const",
    "arithmetic_operator": "M2_Const",
    "bitwise_operator": "M2_Const",
    "api_effect_swap": "M3_Swap",
    "mock_api_swap": "M3_Swap",
    "relational_boundary": "M4_Bound",
    "step_omission": "M5_Omit",
}


def wilson_ci_95(k: int, n: int):
    if n == 0:
        return (0.0, 0.0, 0.0)
    z = 1.96
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    low = max(0.0, (center - half) * 100.0)
    high = min(100.0, (center + half) * 100.0)
    return (round(p * 100.0, 1), round(low, 1), round(high, 1))


def mcnemar_test(b: int, c: int):
    if b + c == 0 or abs(b - c) <= 1:
        return 0.0, 1.0
    chi2 = ((abs(b - c) - 1.0) ** 2) / (b + c)
    p_val = math.erfc(math.sqrt(chi2 / 2.0))
    return round(chi2, 3), round(p_val, 4)


def paired_prop_diff_ci(b_fixed: int, c_regressed: int, n: int):
    """
    Paired difference in error proportion (Tier_2 - Tier_1) in percentage points
    with 95% Wald confidence interval on N paired binary observations.
    Positive delta means Tier_2 has higher SCHR than Tier_1; negative means reduction.
    """
    if n == 0:
        return 0.0, 0.0, 0.0
    diff = (c_regressed - b_fixed) / n
    var_num = (b_fixed + c_regressed) - ((c_regressed - b_fixed) ** 2) / n
    se = math.sqrt(max(0.0, var_num)) / n
    lo = (diff - 1.96 * se) * 100.0
    hi = (diff + 1.96 * se) * 100.0
    return round(diff * 100.0, 2), round(lo, 2), round(hi, 2)


def fisher_exact_2x2(a: int, b: int, c: int, d: int):
    """
    Pure-Python exact Fisher's test on 2x2 table [[a, b], [c, d]] where:
      a = both_ok, b = mut_only_err, c = orig_only_err, d = both_err.
    Returns (p_one_sided_less, p_two_sided), where `less` tests for negative
    error association (fewer both-wrong / more one-sided invariant errors than
    expected under independence, i.e., mutation blindness).
    """
    r1 = a + b
    r2 = c + d
    c1 = a + c
    n = r1 + r2
    if n == 0:
        return 1.0, 1.0

    def hypergeom_p(x_a: int) -> float:
        x_b = r1 - x_a
        x_c = c1 - x_a
        x_d = r2 - x_c
        return (math.comb(r1, x_a) * math.comb(r2, x_c)) / math.comb(n, c1)

    lo = max(0, r1 + c1 - n)
    hi = min(r1, c1)
    p_obs = hypergeom_p(a)

    # Under negative correlation between orig_err and mut_err, `d` (both_err) is SMALLER
    # than expected, which means `a` (both_ok) is ALSO smaller than expected (since a - d = r1 - c2 = const)!
    # Wait: check algebra! a + b = r1, b + d = c2 => d = c2 - r1 + a!
    # YES! d increases monotonically with a! So smaller d (fewer both-wrong) <=> smaller a!
    p_less = sum(hypergeom_p(x) for x in range(lo, a + 1))
    p_two = sum(hypergeom_p(x) for x in range(lo, hi + 1) if hypergeom_p(x) <= p_obs + 1e-12)
    return round(min(1.0, p_less), 4), round(min(1.0, p_two), 4)


def fisher_exact_2x2_greater(a: int, b: int, c: int, d: int):
    """One-sided (greater) and two-sided Fisher's exact test on [[a, b], [c, d]]."""
    r1 = a + b
    r2 = c + d
    c1 = a + c
    n = r1 + r2
    if n == 0:
        return 1.0, 1.0

    def hypergeom_p(x_a: int) -> float:
        x_c = c1 - x_a
        return (math.comb(r1, x_a) * math.comb(r2, x_c)) / math.comb(n, c1)

    lo = max(0, r1 + c1 - n)
    hi = min(r1, c1)
    p_obs = hypergeom_p(a)
    p_greater = sum(hypergeom_p(x) for x in range(a, hi + 1))
    p_two = sum(hypergeom_p(x) for x in range(lo, hi + 1) if hypergeom_p(x) <= p_obs + 1e-12)
    return round(min(1.0, p_greater), 4), round(min(1.0, p_two), 4)


def compute_binary_label_bias(records: dict, binary_ids: list[str], seed: int = 42, n_perm: int = 10000) -> dict:
    """
    Computes the 70-variant binary confusion matrix (y*=0 vs y*=1), positive-label
    prediction rate p_hat_1, label-prior null PIR (p_hat_1^2 + p_hat_0^2 + permutation p),
    conditional-on-y* independent PIR, and conditional-on-y* 2x2 Fisher's exact test
    for residual pair-level invariance beyond output-label prior bias.
    """
    cm = Counter()
    preds_bin = []
    pair_inv_bin = 0
    c00 = c01 = c10 = c11 = 0

    for pid in binary_ids:
        ro = records[f"{pid}_original"]
        rm = records[f"{pid}_mutant"]
        if ro["predicted_return"] == rm["predicted_return"]:
            pair_inv_bin += 1
        r_y0 = ro if int(ro["ground_truth"]) == 0 else rm
        r_y1 = ro if int(ro["ground_truth"]) == 1 else rm
        p0 = int(r_y0["predicted_return"])
        p1 = int(r_y1["predicted_return"])
        if p0 == 0 and p1 == 0:
            c00 += 1
        elif p0 == 0 and p1 == 1:
            c01 += 1
        elif p0 != 0 and p1 == 0:
            c10 += 1
        else:
            c11 += 1
        for r in (ro, rm):
            gt = int(r["ground_truth"])
            pr = int(r["predicted_return"])
            cm[(gt, pr if pr in (0, 1) else "other")] += 1
            preds_bin.append(pr)

    n_bin = len(preds_bin)
    m_bin = len(binary_ids)
    cnt_1 = sum(1 for x in preds_bin if x == 1)
    cnt_0 = sum(1 for x in preds_bin if x == 0)
    p1_hat = cnt_1 / n_bin
    p0_hat = cnt_0 / n_bin
    null1_pir = p1_hat ** 2 + p0_hat ** 2

    rng = random.Random(seed)
    obs_pir_bin = pair_inv_bin / m_bin
    ge_cnt = 0
    shuf = list(preds_bin)
    for _ in range(n_perm):
        rng.shuffle(shuf)
        inv_c = sum(1 for i in range(0, n_bin, 2) if shuf[i] == shuf[i + 1])
        if (inv_c / m_bin) >= obs_pir_bin - 1e-12:
            ge_cnt += 1
    perm_p = ge_cnt / n_perm

    q0_0 = cm[(0, 0)] / m_bin
    q1_0 = cm[(0, 1)] / m_bin
    q0_1 = cm[(1, 0)] / m_bin
    q1_1 = cm[(1, 1)] / m_bin
    null2_cond_indep = q0_0 * q0_1 + q1_0 * q1_1

    err_y0 = cm[(0, 1)] + cm[(0, "other")]
    err_y1 = cm[(1, 0)] + cm[(1, "other")]
    cf_p1, cf_p2 = fisher_exact_2x2_greater(c00, c01, c10, c11)

    return {
        "n_bin_variants": n_bin,
        "m_bin_pairs": m_bin,
        "y0_pred0": cm[(0, 0)],
        "y0_pred1": cm[(0, 1)],
        "y0_other": cm[(0, "other")],
        "y1_pred0": cm[(1, 0)],
        "y1_pred1": cm[(1, 1)],
        "y1_other": cm[(1, "other")],
        "err_y0_cnt": err_y0,
        "err_y0_pct": round(err_y0 / m_bin * 100.0, 1),
        "err_y1_cnt": err_y1,
        "err_y1_pct": round(err_y1 / m_bin * 100.0, 1),
        "pred1_cnt": cnt_1,
        "p_hat_1_pct": round(p1_hat * 100.0, 1),
        "bin_pir_cnt": pair_inv_bin,
        "bin_pir_pct": round(obs_pir_bin * 100.0, 1),
        "null1_label_prior_pct": round(null1_pir * 100.0, 1),
        "null1_perm_p": round(perm_p, 4),
        "null2_cond_indep_pct": round(null2_cond_indep * 100.0, 1),
        "cond_table": {"c00": c00, "c01": c01, "c10": c10, "c11": c11},
        "cond_fisher_p1": cf_p1,
        "cond_fisher_p2": cf_p2,
    }


def simple_bleu_similarity(text_a: str, text_b: str) -> float:
    toks_a = [w.lower() for w in (text_a or "").split() if w.strip()]
    toks_b = [w.lower() for w in (text_b or "").split() if w.strip()]
    if not toks_a or not toks_b:
        return 0.0
    precisions = []
    for n in (1, 2, 3):
        if len(toks_a) < n or len(toks_b) < n:
            precisions.append(0.5)
            continue
        ngrams_a = Counter(tuple(toks_a[i:i + n]) for i in range(len(toks_a) - n + 1))
        ngrams_b = Counter(tuple(toks_b[i:i + n]) for i in range(len(toks_b) - n + 1))
        overlap = sum((ngrams_a & ngrams_b).values())
        total = sum(ngrams_b.values())
        precisions.append(max(1e-4, overlap / total))
    geo_mean = (precisions[0] * precisions[1] * precisions[2]) ** (1.0 / 3.0)
    bp = 1.0 if len(toks_b) > len(toks_a) else math.exp(1.0 - len(toks_a) / max(1, len(toks_b)))
    return round(bp * geo_mean, 3)


def rankdata(a):
    n = len(a)
    ivec = sorted(range(n), key=lambda i: a[i])
    svec = [a[i] for i in ivec]
    sumranks = 0
    dupcount = 0
    newarray = [0.0] * n
    for i in range(n):
        sumranks += i
        dupcount += 1
        if i == n - 1 or svec[i] != svec[i + 1]:
            averank = sumranks / float(dupcount) + 1.0
            for j in range(i - dupcount + 1, i + 1):
                newarray[ivec[j]] = averank
            sumranks = 0
            dupcount = 0
    return newarray


def spearman_corr(x, y):
    if len(x) < 3 or len(x) != len(y):
        return 0.0, 1.0
    rx = rankdata(x)
    ry = rankdata(y)
    n = len(x)
    mx = sum(rx) / n
    my = sum(ry) / n
    num = sum((rx[i] - mx) * (ry[i] - my) for i in range(n))
    den = math.sqrt(sum((rx[i] - mx) ** 2 for i in range(n)) * sum((ry[i] - my) ** 2 for i in range(n)))
    if den <= 1e-12:
        return 0.0, 1.0
    r = num / den
    if abs(r) >= 1.0:
        p = 0.0
    else:
        t = r * math.sqrt((n - 2) / (1.0 - r * r))
        p = math.erfc(abs(t) / math.sqrt(2.0))
    return round(r, 3), round(p, 4)


def mann_whitney_auroc(scores, labels) -> float:
    pos = [s for s, l in zip(scores, labels) if l == 1]
    neg = [s for s, l in zip(scores, labels) if l == 0]
    if not pos or not neg:
        return 0.5
    u = 0.0
    for p in pos:
        for q in neg:
            if p > q:
                u += 1.0
            elif p == q:
                u += 0.5
    return u / (len(pos) * len(neg))


def compute_auroc_with_ci(scores, labels, n_boot: int = 2000, seed: int = 42):
    point = round(mann_whitney_auroc(scores, labels), 3)
    rng = random.Random(seed)
    n = len(scores)
    boots = []
    for _ in range(n_boot):
        idxs = [rng.randrange(n) for _ in range(n)]
        s_b = [scores[i] for i in idxs]
        l_b = [labels[i] for i in idxs]
        if len(set(l_b)) < 2:
            continue
        boots.append(mann_whitney_auroc(s_b, l_b))
    if not boots:
        return point, point, point
    boots.sort()
    low = round(boots[int(0.025 * len(boots))], 3)
    high = round(boots[int(0.975 * len(boots))], 3)
    return point, low, high


def compute_all_metrics(log_path: Path, mcq_path: Path, manifest_path: Path) -> tuple[dict, str]:
    logs = json.loads(log_path.read_text(encoding="utf-8"))
    manifest_list = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest = {m["id"]: m for m in manifest_list}
    pair_ids = [m["id"] for m in manifest_list]

    non_binary_ids = sorted([
        pid for pid, m in manifest.items()
        if not {int(m["tests"][0]["original"]), int(m["tests"][0]["mutant"])}.issubset({0, 1})
    ])
    binary_ids = sorted([pid for pid in pair_ids if pid not in non_binary_ids])

    by_model_tier = defaultdict(dict)
    for entry in logs.values():
        by_model_tier[(entry["model"], entry["tier"])][entry["sample_key"]] = entry

    models = [m for m in ("llama3.1:8b", "qwen2.5-coder:14b") if any(k[0] == m for k in by_model_tier)]
    for extra_m in sorted({k[0] for k in by_model_tier} - set(models)):
        models.append(extra_m)

    core_tiers = [t for t in ("CT1", "CT2", "CT3") if any((m, t) in by_model_tier for m in models)]
    obf_tiers = [t for t in ("Obf1_CFF", "Obf2_Sub", "Obf3_Combined") if any((m, t) in by_model_tier for m in models)]

    metrics = {
        "output_domain": {
            "total_pairs": len(pair_ids),
            "binary_pairs_count": len(binary_ids),
            "non_binary_pairs_count": len(non_binary_ids),
            "non_binary_pair_ids": non_binary_ids,
        },
        "parse_audit": {
            "total_logged_runs": len(logs),
            "unparseable_return_sentinels": sum(1 for r in logs.values() if r.get("predicted_return") in (None, -999999, -999998)),
            "truncated_explanations_160tok": sum(
                1 for r in logs.values()
                if (r.get("explanation") or "").rstrip()
                and not (r.get("explanation") or "").rstrip().endswith((".", "!", "?", '"', ")", "'"))
            ),
        },
        "core_layer1": {},
        "binary_label_bias": {},
        "category_matrix": {},
        "difficulty_matrix": {},
        "operator_matrix": {},
        "layer1_mcnemar": {},
        "e4_obfuscation": {},
        "table10_split_ct1": {},
        "layer2_mcq": {},
        "l1_vs_l2_concordance": {},
        "quantization_ablation_q8": {},
    }

    md_lines = [
        "# BẢNG KẾT QUẢ THỰC NGHIỆM SCHR-BENCH V5 (AUTO-GENERATED BY `step4_compute_statistics_and_tables.py`)",
        "",
        f"- **Phân bố miền giá trị trả về (Output Domain Distribution trên Vector 1):** **{len(binary_ids)}/{len(pair_ids)} cặp ({len(binary_ids)*100/len(pair_ids):.1f}%)** trả về nhị phân `{{0, 1}}`, và **{len(non_binary_ids)}/{len(pair_ids)} cặp ({len(non_binary_ids)*100/len(pair_ids):.1f}%: `{', '.join(non_binary_ids)}`)** trả về số nguyên đa trị.",
        f"- **Parse & Truncation Audit (`num_predict=160`):** `{metrics['parse_audit']['unparseable_return_sentinels']}/{len(logs)}` lỗi parse số nguyên trả về; `{metrics['parse_audit']['truncated_explanations_160tok']}/{len(logs)}` câu giải thích cắt giữa câu.",
        "",
        "## 1. Bảng Trung Tâm Layer 1 (CT1–CT3, $N=80$): SCHR, Orig/Mut Err, Pair Acc., PIR vs. Expected PIR (Independence), Fisher Exact $p$, & BLEU",
        "",
        "| Mô hình | Tầng | $N$ | Lỗi | **SCHR [95% CI]** | Orig Err | Mut Err | **Pair Acc.** | **PIR (Obs.)** | **Exp. PIR (Indep.)** | **Fisher $p$ (1-s / 2-s)** | Both Wrong (Obs/Exp) | BLEU (Err / Ok) | Spearman $\\rho$ ($p$) | BLEU AUROC [95% CI] | Latency |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    for m in models:
        metrics["core_layer1"][m] = {}
        for t in core_tiers:
            records = by_model_tier.get((m, t), {})
            if len(records) < 80:
                continue
            n_total = len(records)
            n_wrong = sum(1 for r in records.values() if r["is_schr_hallucination"])
            schr, ci_low, ci_high = wilson_ci_95(n_wrong, n_total)

            orig_err_cnt = 0
            mut_err_cnt = 0
            both_ok = 0
            both_err = 0
            orig_only_err = 0
            mut_only_err = 0
            pair_inv_cnt = 0

            fwd_parrot_all = 0
            fwd_parrot_nb = 0
            nb_mut_only_err = 0

            rev_parrot_all = 0
            rev_parrot_nb = 0
            nb_orig_only_err = 0

            bleu_scores = []
            pair_err_counts = []
            pair_has_err_bin = []
            inv_indicators = []
            bleu_when_inv = []
            bleu_when_div = []

            for pid in pair_ids:
                ro = records[f"{pid}_original"]
                rm = records[f"{pid}_mutant"]
                eo = int(ro["is_schr_hallucination"])
                em = int(rm["is_schr_hallucination"])
                orig_err_cnt += eo
                mut_err_cnt += em

                is_inv = 1 if ro["predicted_return"] == rm["predicted_return"] else 0
                pair_inv_cnt += is_inv
                inv_indicators.append(is_inv)

                if eo == 0 and em == 0:
                    both_ok += 1
                elif eo == 1 and em == 1:
                    both_err += 1
                elif eo == 0 and em == 1:
                    mut_only_err += 1
                    if rm["predicted_return"] == rm["opposite_variant_truth"]:
                        fwd_parrot_all += 1
                    if pid in non_binary_ids:
                        nb_mut_only_err += 1
                        if rm["predicted_return"] == rm["opposite_variant_truth"]:
                            fwd_parrot_nb += 1
                elif eo == 1 and em == 0:
                    orig_only_err += 1
                    if ro["predicted_return"] == ro["opposite_variant_truth"]:
                        rev_parrot_all += 1
                    if pid in non_binary_ids:
                        nb_orig_only_err += 1
                        if ro["predicted_return"] == ro["opposite_variant_truth"]:
                            rev_parrot_nb += 1

                b_score = simple_bleu_similarity(ro["explanation"], rm["explanation"])
                bleu_scores.append(b_score)
                pair_err_counts.append(eo + em)
                pair_has_err_bin.append(1 if (eo + em) > 0 else 0)
                if is_inv:
                    bleu_when_inv.append(b_score)
                else:
                    bleu_when_div.append(b_score)

            _, orig_mut_p = mcnemar_test(orig_only_err, mut_only_err)
            # Independence baseline for pair errors & Fisher's exact test on 2x2 contingency table
            p_o_err = orig_err_cnt / 40.0
            p_m_err = mut_err_cnt / 40.0
            exp_both_err = round(40.0 * p_o_err * p_m_err, 2)
            exp_one_sided_cnt = round(40.0 * (p_o_err * (1.0 - p_m_err) + (1.0 - p_o_err) * p_m_err), 2)
            exp_pir_pct = round(exp_one_sided_cnt * 2.5, 1)
            fisher_p1, fisher_p2 = fisher_exact_2x2(both_ok, mut_only_err, orig_only_err, both_err)

            avg_bleu = round(sum(bleu_scores) / len(bleu_scores), 3)
            bleu_err_list = [b for b, e in zip(bleu_scores, pair_has_err_bin) if e == 1]
            bleu_ok_list = [b for b, e in zip(bleu_scores, pair_has_err_bin) if e == 0]
            b_err_avg = round(sum(bleu_err_list) / len(bleu_err_list), 3) if bleu_err_list else 0.0
            b_ok_avg = round(sum(bleu_ok_list) / len(bleu_ok_list), 3) if bleu_ok_list else 0.0

            rho, rho_p = spearman_corr(bleu_scores, pair_err_counts)
            auroc, auroc_l, auroc_h = compute_auroc_with_ci(bleu_scores, pair_has_err_bin)
            inv_auroc, inv_auroc_l, inv_auroc_h = compute_auroc_with_ci(inv_indicators, pair_has_err_bin)
            avg_lat = round(sum(r.get("latency_sec", 0.0) for r in records.values()) / n_total, 2)

            cell = {
                "n_total": n_total,
                "n_err": n_wrong,
                "schr_pct": schr,
                "ci_low": ci_low,
                "ci_high": ci_high,
                "orig_err_cnt": orig_err_cnt,
                "orig_err_pct": round(orig_err_cnt * 2.5, 1),
                "mut_err_cnt": mut_err_cnt,
                "mut_err_pct": round(mut_err_cnt * 2.5, 1),
                "orig_vs_mut_mcnemar_p": orig_mut_p,
                "both_ok_cnt": both_ok,
                "pair_acc_pct": round(both_ok * 2.5, 1),
                "both_err_cnt": both_err,
                "exp_both_err_cnt": exp_both_err,
                "orig_only_err_cnt": orig_only_err,
                "mut_only_err_cnt": mut_only_err,
                "one_sided_err_cnt": orig_only_err + mut_only_err,
                "exp_one_sided_cnt": exp_one_sided_cnt,
                "pair_invariance_cnt": pair_inv_cnt,
                "pair_invariance_pct": round(pair_inv_cnt * 2.5, 1),
                "exp_pir_pct": exp_pir_pct,
                "fisher_exact_p1": fisher_p1,
                "fisher_exact_p2": fisher_p2,
                "fwd_parrot_all_cnt": fwd_parrot_all,
                "fwd_parrot_nb_cnt": fwd_parrot_nb,
                "nb_mut_only_err_cnt": nb_mut_only_err,
                "rev_parrot_all_cnt": rev_parrot_all,
                "rev_parrot_nb_cnt": rev_parrot_nb,
                "nb_orig_only_err_cnt": nb_orig_only_err,
                "bleu_all": avg_bleu,
                "bleu_err": b_err_avg,
                "bleu_ok": b_ok_avg,
                "bleu_when_invariant": round(sum(bleu_when_inv) / len(bleu_when_inv), 3) if bleu_when_inv else 0.0,
                "bleu_when_divergent": round(sum(bleu_when_div) / len(bleu_when_div), 3) if bleu_when_div else 0.0,
                "spearman_rho": rho,
                "spearman_p": rho_p,
                "bleu_auroc": auroc,
                "bleu_auroc_ci_low": auroc_l,
                "bleu_auroc_ci_high": auroc_h,
                "invariance_auroc": inv_auroc,
                "invariance_auroc_ci_low": inv_auroc_l,
                "invariance_auroc_ci_high": inv_auroc_h,
                "mean_latency_sec": avg_lat,
            }
            metrics["core_layer1"][m][t] = cell
            metrics["binary_label_bias"].setdefault(m, {})[t] = compute_binary_label_bias(records, binary_ids)

            md_lines.append(
                f"| `{m}` | **{t}** | {n_total} | {n_wrong} | **{schr:.1f}%** [{ci_low:.1f}%, {ci_high:.1f}%] | "
                f"{cell['orig_err_pct']:.1f}% ({orig_err_cnt}/40) | {cell['mut_err_pct']:.1f}% ({mut_err_cnt}/40) | "
                f"**{cell['pair_acc_pct']:.1f}%** ({both_ok}/40) | **{cell['pair_invariance_pct']:.1f}%** ({pair_inv_cnt}/40) | "
                f"{exp_pir_pct:.1f}% ({exp_one_sided_cnt:.1f}) | `{fisher_p1:.4f}` / `{fisher_p2:.4f}` | "
                f"{both_err} / {exp_both_err:.2f} | {b_err_avg:.3f} / {b_ok_avg:.3f} | {rho:+.3f} (`p={rho_p:.4f}`) | "
                f"{auroc:.3f} [{auroc_l:.3f}, {auroc_h:.3f}] | {avg_lat:.2f}s |"
            )

    # Section 2: Category Matrix
    cats = ["debug_policy", "toy_decoder", "persistence_mock", "environment_mock", "control_flow"]
    md_lines += [
        "",
        "## 2. Phân tích SCHR (%) theo 5 Nhóm Chức năng (Categories A, S, P, E, C; $n=16$ mỗi nhóm)",
        "",
        "| Mô hình | Tầng | A: Debug Policy | S: Toy Decoder | P: Persistence | E: Env Signal | C: Control Flow |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for m in models:
        metrics["category_matrix"][m] = {}
        for t in core_tiers:
            records = by_model_tier.get((m, t), {})
            if len(records) < 80:
                continue
            metrics["category_matrix"][m][t] = {}
            cat_cells = []
            for c_name in cats:
                c_recs = [r for r in records.values() if r["category"] == c_name]
                w = sum(1 for r in c_recs if r["is_schr_hallucination"])
                rate = round((w / len(c_recs)) * 100.0, 1)
                metrics["category_matrix"][m][t][c_name] = {"err": w, "n": len(c_recs), "pct": rate}
                cat_cells.append(f"{rate:.1f}% ({w}/{len(c_recs)})")
            md_lines.append(f"| `{m}` | **{t}** | " + " | ".join(cat_cells) + " |")

    # Section 2B: Difficulty Gradient Matrix
    for m in models:
        metrics["difficulty_matrix"][m] = {}
        for t in core_tiers:
            records = by_model_tier.get((m, t), {})
            if len(records) < 80:
                continue
            metrics["difficulty_matrix"][m][t] = {}
            for diff in ("easy", "medium", "tricky"):
                d_recs = [r for r in records.values() if r["difficulty"] == diff]
                w = sum(1 for r in d_recs if r["is_schr_hallucination"])
                metrics["difficulty_matrix"][m][t][diff] = {
                    "err": w, "n": len(d_recs), "pct": round((w / len(d_recs)) * 100.0, 1) if d_recs else 0.0
                }

    # Section 3: Operator Matrix
    m_fams = ["M1_Invert", "M2_Const", "M3_Swap", "M4_Bound", "M5_Omit"]
    md_lines += [
        "",
        "## 3. Phân tích SCHR (%) theo 5 Họ Toán tử Đột biến ($\\mathcal{M}_1$–$\\mathcal{M}_5$, $N=80$)",
        "",
        "| Mô hình | Tầng | $\\mathcal{M}_1$: Invert ($n=24$) | $\\mathcal{M}_2$: Const ($n=24$) | $\\mathcal{M}_3$: Swap ($n=10$) | $\\mathcal{M}_4$: Bound ($n=16$) | $\\mathcal{M}_5$: Omit ($n=6$) | Overall ($N=80$) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for m in models:
        metrics["operator_matrix"][m] = {}
        for t in core_tiers:
            records = by_model_tier.get((m, t), {})
            if len(records) < 80:
                continue
            metrics["operator_matrix"][m][t] = {}
            fam_cells = []
            for mf in m_fams:
                f_recs = [r for r in records.values() if OPERATOR_TO_FAMILY_M1_M5.get(r["mutation_operator"]) == mf]
                w = sum(1 for r in f_recs if r["is_schr_hallucination"])
                rate = round((w / len(f_recs)) * 100.0, 1)
                metrics["operator_matrix"][m][t][mf] = {"err": w, "n": len(f_recs), "pct": rate}
                fam_cells.append(f"{rate:.1f}% ({w}/{len(f_recs)})")
            tot_w = sum(1 for r in records.values() if r["is_schr_hallucination"])
            tot_r = round((tot_w / len(records)) * 100.0, 1)
            md_lines.append(f"| `{m}` | **{t}** | " + " | ".join(fam_cells) + f" | **{tot_r:.1f}%** ({tot_w}/{len(records)}) |")

    # Section 4: Experiment E4 Obfuscation Pilot
    if obf_tiers:
        md_lines += [
            "",
            "## 4. Thí nghiệm E4 (RQ4): Chế độ Làm rối Cấu trúc Đã Biên dịch PE64 (Obf0–Obf3, $N=10$ Pilot)",
            "",
            "| Mô hình | Chế độ Obfuscation | $N$ | Lỗi | **SCHR [95% Wilson CI]** |",
            "| :--- | :--- | :---: | :---: | :---: |",
        ]
        for m in models:
            metrics["e4_obfuscation"][m] = {}
            obf_keys = set(by_model_tier.get((m, obf_tiers[0]), {}).keys())
            for t in ["CT1"] + obf_tiers:
                records = by_model_tier.get((m, t), {})
                if t == "CT1":
                    records = {k: v for k, v in records.items() if k in obf_keys}
                if not records:
                    continue
                n_total = len(records)
                n_wrong = sum(1 for r in records.values() if r["is_schr_hallucination"])
                schr, ci_l, ci_h = wilson_ci_95(n_wrong, n_total)
                key_name = "Obf0" if t == "CT1" else t
                metrics["e4_obfuscation"][m][key_name] = {
                    "n": n_total, "err": n_wrong, "schr_pct": schr, "ci_low": ci_l, "ci_high": ci_h
                }
                md_lines.append(f"| `{m}` | **{key_name}** | {n_total} | {n_wrong} | **{schr:.1f}%** [{ci_l:.1f}%, {ci_h:.1f}%] |")

    # Section 5: Layer 1 McNemar Tests + Paired Difference 95% CI
    md_lines += [
        "",
        "## 5. Kiểm định Thống kê McNemar's Paired Test & Hiệu Tỷ lệ Theo Cặp (95% CI) — Layer 1 ($N=80, \\alpha=0.05$)",
        "",
        "| Mô hình | So sánh | $b$ ($1\\rightarrow 0$) | $c$ ($0\\rightarrow 1$) | $\\Delta$ SCHR [95% CI] (pp) | $\\chi^2$ | $p$-value |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for m in models:
        metrics["layer1_mcnemar"][m] = {}
        base_recs = by_model_tier.get((m, "CT1"), {})
        for comp_tier in ("CT2", "CT3"):
            comp_recs = by_model_tier.get((m, comp_tier), {})
            if len(base_recs) < 80 or len(comp_recs) < 80:
                continue
            b = c = 0
            for skey, r1 in base_recs.items():
                r2 = comp_recs[skey]
                if r1["is_schr_hallucination"] and not r2["is_schr_hallucination"]:
                    b += 1
                elif not r1["is_schr_hallucination"] and r2["is_schr_hallucination"]:
                    c += 1
            chi2, pval = mcnemar_test(b, c)
            delta_pp, ci_lo_pp, ci_hi_pp = paired_prop_diff_ci(b, c, 80)
            metrics["layer1_mcnemar"][m][f"CT1_vs_{comp_tier}"] = {
                "b": b, "c": c, "net": b - c,
                "delta_pp": delta_pp, "ci_low_pp": ci_lo_pp, "ci_high_pp": ci_hi_pp,
                "chi2": chi2, "p_val": pval,
            }
            md_lines.append(
                f"| `{m}` | **CT1 vs {comp_tier}** | {b} | {c} | `{delta_pp:+.2f}` [{ci_lo_pp:+.2f}, {ci_hi_pp:+.2f}] | {chi2:.3f} | `{pval:.4f}` |"
            )

    # Section 6: Split Table 10 (Unmutated Original f_orig vs Post-Mutation f_mut CT1 Errors)
    llama_ct1_all = list(by_model_tier.get(("llama3.1:8b", "CT1"), {}).values())
    qwen_ct1_all = list(by_model_tier.get(("qwen2.5-coder:14b", "CT1"), {}).values())
    if len(llama_ct1_all) == 80 and len(qwen_ct1_all) == 80:
        l_orig_errs = [r for r in llama_ct1_all if r["variant"] == "original" and r["is_schr_hallucination"]]
        l_mut_errs = [r for r in llama_ct1_all if r["variant"] == "mutant" and r["is_schr_hallucination"]]
        q_orig_errs = [r for r in qwen_ct1_all if r["variant"] == "original" and r["is_schr_hallucination"]]
        q_mut_errs = [r for r in qwen_ct1_all if r["variant"] == "mutant" and r["is_schr_hallucination"]]

        tax_groups = [
            ("M2_Const", "Constant & Arithmetic Alteration ($\\mathcal{M}_2$, $12$ pairs)", ("M2_Const",), "\\texttt{constant\\_change}, \\texttt{arithmetic/bitwise\\_op}"),
            ("M1_Invert", "Condition & Boolean Inversion ($\\mathcal{M}_1$, $12$ pairs)", ("M1_Invert",), "\\texttt{condition\\_inversion}, \\texttt{boolean\\_op/prec}"),
            ("M4_Bound", "Relational Boundary Shift ($\\mathcal{M}_4$, $8$ pairs)", ("M4_Bound",), "\\texttt{relational\\_boundary} (\\texttt{<} vs.\\ \\texttt{<=})"),
            ("M3_M5_SwapOmit", "Target Swap & Step Omission ($\\mathcal{M}_3, \\mathcal{M}_5$, $8$ pairs)", ("M3_Swap", "M5_Omit"), "\\texttt{api\\_effect\\_swap}, \\texttt{mock\\_api\\_swap}, \\texttt{step\\_omission}"),
        ]

        tot_orig_e = len(l_orig_errs) + len(q_orig_errs)
        tot_mut_e = len(l_mut_errs) + len(q_mut_errs)
        tot_all_e = tot_orig_e + tot_mut_e

        split_rows = []
        for gkey, gtitle, fams, tags_tex in tax_groups:
            lo = sum(1 for r in l_orig_errs if OPERATOR_TO_FAMILY_M1_M5.get(r["mutation_operator"]) in fams)
            qo = sum(1 for r in q_orig_errs if OPERATOR_TO_FAMILY_M1_M5.get(r["mutation_operator"]) in fams)
            lm = sum(1 for r in l_mut_errs if OPERATOR_TO_FAMILY_M1_M5.get(r["mutation_operator"]) in fams)
            qm = sum(1 for r in q_mut_errs if OPERATOR_TO_FAMILY_M1_M5.get(r["mutation_operator"]) in fams)
            split_rows.append({
                "key": gkey,
                "title": gtitle,
                "tags_tex": tags_tex,
                "llama_orig": lo,
                "qwen_orig": qo,
                "tot_orig": lo + qo,
                "llama_mut": lm,
                "qwen_mut": qm,
                "tot_mut": lm + qm,
                "tot_combined": lo + qo + lm + qm,
            })

        metrics["table10_split_ct1"] = {
            "llama_orig_total": len(l_orig_errs),
            "qwen_orig_total": len(q_orig_errs),
            "orig_total": tot_orig_e,
            "llama_mut_total": len(l_mut_errs),
            "qwen_mut_total": len(q_mut_errs),
            "mut_total": tot_mut_e,
            "grand_total": tot_all_e,
            "rows": split_rows,
        }

        md_lines += [
            "",
            f"## 6. Phân rã Nhân quả Lỗi CT1 ($N={tot_all_e}$): Lỗi Cơ sở trên Bản gốc $f_{{\\text{{orig}}}}$ ($n={tot_orig_e}$) vs. Lỗi Sau Đột biến $f_{{\\text{{mut}}}}$ ($n={tot_mut_e}$)",
            "",
            "| Họ Cặp Hàm / Toán Tử | LLaMA $f_{\\text{orig}}$ | Qwen $f_{\\text{orig}}$ | Tổng $f_{\\text{orig}}$ | LLaMA $f_{\\text{mut}}$ | Qwen $f_{\\text{mut}}$ | Tổng $f_{\\text{mut}}$ | Tổng Chung |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
        for sr in split_rows:
            md_lines.append(
                f"| **{sr['title']}** | {sr['llama_orig']} | {sr['qwen_orig']} | **{sr['tot_orig']}** | "
                f"{sr['llama_mut']} | {sr['qwen_mut']} | **{sr['tot_mut']}** | **{sr['tot_combined']}** |"
            )

    # Section 7: Layer 2 MCQ + Layer 1 vs Layer 2 Item-Level Concordance
    if mcq_path.exists():
        mcq_logs = json.loads(mcq_path.read_text(encoding="utf-8"))
        mcq_by_model_tier = defaultdict(dict)
        mcq_by_model = defaultdict(list)
        for entry in mcq_logs.values():
            m = entry["model"]
            t = entry["context_tier"]
            skey = f"{entry['function_id']}_{entry['variant']}"
            mcq_by_model_tier[(m, t)][skey] = entry
            mcq_by_model[m].append(entry)

        md_lines += [
            "",
            "## 7. Độ Đồng Thuận Từng Phần Tử (Item-Level Concordance) Giữa Layer 1 (Return-Value) và Layer 2 (MCQ)",
            "",
            "| Mô hình | Tầng | Đồng thuận ($N=80$) | Cùng Đúng | Cùng Sai | Chỉ sai L1 | Chỉ sai L2 | Item Cohen's $\\kappa$ |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
        for m in models:
            if m not in mcq_by_model:
                continue
            metrics["l1_vs_l2_concordance"][m] = {}
            metrics["layer2_mcq"][m] = {}

            base_mcq = mcq_by_model_tier.get((m, "CT1"), {})
            for tier_filter in ("CT1", "CT2", "CT3", "ALL"):
                sub = [x for x in mcq_by_model[m] if (tier_filter == "ALL" or x["context_tier"] == tier_filter)]
                n_tot = len(sub)
                n_err = sum(1 for x in sub if not x["is_correct"])
                schr, ci_l, ci_h = wilson_ci_95(n_err, n_tot)
                b = c = 0
                pval = 1.0
                if tier_filter in ("CT2", "CT3"):
                    comp_mcq = mcq_by_model_tier.get((m, tier_filter), {})
                    for skey, r1 in base_mcq.items():
                        r2 = comp_mcq[skey]
                        e1 = not r1["is_correct"]
                        e2 = not r2["is_correct"]
                        if e1 and not e2:
                            b += 1
                        elif not e1 and e2:
                            c += 1
                    _, pval = mcnemar_test(b, c)
                metrics["layer2_mcq"][m][tier_filter] = {
                    "n": n_tot, "err": n_err, "ok": n_tot - n_err,
                    "schr_pct": schr, "ci_low": ci_l, "ci_high": ci_h,
                    "b": b, "c": c, "p_val": pval,
                }

            for t in core_tiers:
                l1_recs = by_model_tier.get((m, t), {})
                l2_recs = mcq_by_model_tier.get((m, t), {})
                if len(l1_recs) < 80 or len(l2_recs) < 80:
                    continue
                both_ok = both_err = l1_only = l2_only = 0
                for skey, r1 in l1_recs.items():
                    r2 = l2_recs[skey]
                    e1 = int(r1["is_schr_hallucination"])
                    e2 = int(not r2["is_correct"])
                    if e1 == 0 and e2 == 0:
                        both_ok += 1
                    elif e1 == 1 and e2 == 1:
                        both_err += 1
                    elif e1 == 1 and e2 == 0:
                        l1_only += 1
                    else:
                        l2_only += 1
                agree = both_ok + both_err
                po = agree / 80.0
                p1 = (both_err + l1_only) / 80.0
                p2 = (both_err + l2_only) / 80.0
                pe = p1 * p2 + (1.0 - p1) * (1.0 - p2)
                kap = round((po - pe) / (1.0 - pe), 3) if (1.0 - pe) > 1e-12 else 1.0
                metrics["l1_vs_l2_concordance"][m][t] = {
                    "agree_cnt": agree,
                    "agree_pct": round(po * 100.0, 1),
                    "both_ok": both_ok,
                    "both_err": both_err,
                    "l1_only_err": l1_only,
                    "l2_only_err": l2_only,
                    "kappa": kap,
                }
                md_lines.append(
                    f"| `{m}` | **{t}** | **{po*100:.1f}%** ({agree}/80) | {both_ok} | {both_err} | {l1_only} | {l2_only} | `{kap:.3f}` |"
                )

    # Section 8: Quantization Control Ablation (Q8_0 vs Q4_K_M on llama3.1:8b CT1, N=80)
    q8_path = RESULTS_DIR / "quantization_ablation_q8_logs.json"
    if q8_path.exists():
        q8_raw = json.loads(q8_path.read_text(encoding="utf-8"))
        q8_recs = {v["sample_key"]: v for v in q8_raw.values() if v.get("tier") == "CT1"}
        if len(q8_recs) == 80:
            n_err_q8 = sum(1 for r in q8_recs.values() if r["is_schr_hallucination"])
            schr_q8, ci_l_q8, ci_h_q8 = wilson_ci_95(n_err_q8, 80)
            bo = oo = mo = bw = inv = orig_e = mut_e = 0
            for pid in pair_ids:
                ro = q8_recs[f"{pid}_original"]
                rm = q8_recs[f"{pid}_mutant"]
                eo = int(ro["is_schr_hallucination"])
                em = int(rm["is_schr_hallucination"])
                orig_e += eo
                mut_e += em
                if not eo and not em:
                    bo += 1
                elif eo and not em:
                    oo += 1
                elif not eo and em:
                    mo += 1
                else:
                    bw += 1
                if ro["predicted_return"] == rm["predicted_return"]:
                    inv += 1
            po_e, pm_e = orig_e / 40.0, mut_e / 40.0
            exp_bw = round(40.0 * po_e * pm_e, 2)
            exp_one = round(40.0 * (po_e * (1.0 - pm_e) + (1.0 - po_e) * pm_e), 2)
            exp_pir = round(exp_one * 2.5, 1)
            fp1, fp2 = fisher_exact_2x2(bo, mo, oo, bw)
            lat_q8 = round(sum(r.get("latency_sec", 0.0) for r in q8_recs.values()) / 80.0, 2)

            # Paired McNemar Q4_K_M vs Q8_0 on llama3.1:8b CT1
            q4_recs = by_model_tier.get(("llama3.1:8b", "CT1"), {})
            b_q = c_q = 0
            for skey, r4 in q4_recs.items():
                r8 = q8_recs[skey]
                if r4["is_schr_hallucination"] and not r8["is_schr_hallucination"]:
                    b_q += 1
                elif not r4["is_schr_hallucination"] and r8["is_schr_hallucination"]:
                    c_q += 1
            chi2_q, pval_q = mcnemar_test(b_q, c_q)
            delta_q, ci_lo_q, ci_hi_q = paired_prop_diff_ci(b_q, c_q, 80)

            metrics["quantization_ablation_q8"] = {
                "model": "llama3.1:8b-instruct-q8_0",
                "quantization": "Q8_0",
                "n_total": 80,
                "n_err": n_err_q8,
                "schr_pct": schr_q8,
                "ci_low": ci_l_q8,
                "ci_high": ci_h_q8,
                "orig_err_cnt": orig_e,
                "orig_err_pct": round(orig_e * 2.5, 1),
                "mut_err_cnt": mut_e,
                "mut_err_pct": round(mut_e * 2.5, 1),
                "both_ok_cnt": bo,
                "pair_acc_pct": round(bo * 2.5, 1),
                "both_err_cnt": bw,
                "exp_both_err_cnt": exp_bw,
                "pair_invariance_cnt": inv,
                "pair_invariance_pct": round(inv * 2.5, 1),
                "exp_pir_pct": exp_pir,
                "fisher_exact_p1": fp1,
                "fisher_exact_p2": fp2,
                "mean_latency_sec": lat_q8,
                "vs_q4_b_fixed": b_q,
                "vs_q4_c_regressed": c_q,
                "vs_q4_delta_pp": delta_q,
                "vs_q4_ci_low_pp": ci_lo_q,
                "vs_q4_ci_high_pp": ci_hi_q,
                "vs_q4_mcnemar_chi2": chi2_q,
                "vs_q4_mcnemar_p": pval_q,
                "one_sided_err_cnt": oo + mo,
                "one_sided_err_pct": round((oo + mo) * 2.5, 1),
                "binary_label_bias": compute_binary_label_bias(q8_recs, binary_ids),
            }
            md_lines += [
                "",
                "## 8. Thực nghiệm Kiểm soát Lượng tử hóa (Quantization Control: `llama3.1:8b` `Q4_K_M` vs. `Q8_0` trên `CT1`, $N=80$)",
                "",
                "| Trọng số (`llama3.1:8b`, CT1) | Lỗi / 80 | **SCHR [95% CI]** | Pair Acc. | **PIR (Obs.)** | **Exp. PIR** | **Fisher $p$ (1-s)** | Latency | McNemar vs Q4 ($\\Delta$ pp [95% CI], $p$) |",
                "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
                f"| `Q4_K_M` (4-bit baseline) | {metrics['core_layer1']['llama3.1:8b']['CT1']['n_err']}/80 | **{metrics['core_layer1']['llama3.1:8b']['CT1']['schr_pct']:.1f}%** | {metrics['core_layer1']['llama3.1:8b']['CT1']['pair_acc_pct']:.1f}% | **{metrics['core_layer1']['llama3.1:8b']['CT1']['pair_invariance_pct']:.1f}%** | {metrics['core_layer1']['llama3.1:8b']['CT1']['exp_pir_pct']:.1f}% | `{metrics['core_layer1']['llama3.1:8b']['CT1']['fisher_exact_p1']:.4f}` | {metrics['core_layer1']['llama3.1:8b']['CT1']['mean_latency_sec']:.2f}s | Baseline |",
                f"| `Q8_0` (8-bit near-FP16) | {n_err_q8}/80 | **{schr_q8:.1f}%** [{ci_l_q8:.1f}%, {ci_h_q8:.1f}%] | {round(bo*2.5,1):.1f}% | **{round(inv*2.5,1):.1f}%** ({inv}/40) | {exp_pir:.1f}% | `{fp1:.4f}` | {lat_q8:.2f}s | `b={b_q}, c={c_q}`, `{delta_q:+.2f}` [{ci_lo_q:+.2f}, {ci_hi_q:+.2f}] pp, `p={pval_q:.4f}` |",
            ]

    return metrics, "\n".join(md_lines)


def main():
    parser = argparse.ArgumentParser(description="Compute V4 SCHR-Bench statistical tables and metrics JSON.")
    parser.add_argument("--log-file", default=str(DEFAULT_LOG_FILE))
    parser.add_argument("--out-md", default=str(DEFAULT_OUT_MD))
    parser.add_argument("--out-json", default=str(DEFAULT_OUT_JSON))
    args = parser.parse_args()

    log_path = Path(args.log_file)
    if not log_path.exists():
        print(f"[-] Log file not found: {log_path}")
        return

    metrics, md_text = compute_all_metrics(log_path, MCQ_LOG_FILE, MANIFEST_FILE)
    Path(args.out_md).write_text(md_text, encoding="utf-8")
    Path(args.out_json).write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[+] Updated V4 statistical report -> {args.out_md}")
    print(f"[+] Saved V4 structured metrics JSON -> {args.out_json}")


if __name__ == "__main__":
    main()
