"""Module 1: Step 1 (Full DAG 6 Baselines) Holistic & Stratified Analysis."""

from __future__ import annotations

from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import (
    TIER_LABELS,
    TIER_ORDER,
    ordered_subset,
    policy_color,
    policy_label,
    save_figure,
    save_table,
)
from .loader import ExperimentDataBundle
from .stats_utils import bootstrap_rart_ci, compute_group_rart, paired_wilcoxon_and_wtl

STEP1_ORDER = ["fifo", "sjf", "req_priority", "autellix", "heft", "full_state_rart"]


def run_mod1_step1_baselines(bundle: ExperimentDataBundle) -> Dict[str, Any]:
    """Analyze Step 1 (6 Baselines on Full DAG Test Set) across all strata, HPC metrics & Wilcoxon tests."""
    out: Dict[str, Any] = {"figures": [], "tables": [], "highlights": {}}
    df = bundle.step1_df
    if df is None or df.empty:
        return out

    paths = bundle.paths
    pols = ordered_subset(df["policy_label"].unique().tolist(), STEP1_ORDER)
    df_fifo = df[df["policy_label"] == "fifo"]
    if df_fifo.empty:
        return out

    # --- 1. Overall + Bootstrap 95% CI + Stratified Table (Tier x Load) ---
    strat_rows: List[Dict[str, Any]] = []
    overall_ci: Dict[str, Dict[str, Any]] = {}
    for p in pols:
        dp = df[df["policy_label"] == p]
        m_all = compute_group_rart(dp, df_fifo)
        ci = bootstrap_rart_ci(dp, df_fifo, n_boot=5000)
        overall_ci[p] = {**m_all, "ci_loss": ci["loss_L"], "ci_mean": ci["norm_mean"], "ci_p95": ci["norm_p95"]}
        strat_rows.append(
            {
                "stratum_type": "overall",
                "stratum_value": "all_72",
                "policy_label": p,
                "loss_L": round(m_all["loss_L"], 6),
                "loss_ci_lo": round(ci["loss_L"][1], 6),
                "loss_ci_hi": round(ci["loss_L"][2], 6),
                "norm_mean_wct": round(m_all["norm_mean_wct"], 6),
                "norm_p95_wct": round(m_all["norm_p95_wct"], 6),
                "mean_wct_avg_s": round(m_all["mean_wct_avg_s"], 4),
                "p95_wct_avg_s": round(m_all["p95_wct_avg_s"], 4),
                "p99_wct_avg_s": round(m_all["p99_wct_avg_s"], 4),
                "mean_slr": round(m_all["mean_slr"], 4),
                "scaled_slo_req95": round(m_all["scaled_slo_req95"], 4),
                "gpu_util": round(m_all["gpu_util"], 4),
                "mean_batch_size": round(m_all["mean_batch_size"], 3),
                "mean_queue_delay_s": round(m_all["mean_queue_delay_s"], 4),
                "jains_fairness": round(m_all["jains_fairness"], 4),
                "max_slowdown": round(m_all["max_slowdown"], 4),
                "mean_overhead_us": round(m_all["mean_overhead_us"], 3),
                "n_scenarios": m_all["n_scenarios"],
            }
        )

    # Stratify by Tier, by Load rho, and by Tier x Load
    if "tier" in df.columns:
        for tier in TIER_ORDER:
            sub_f = df_fifo[df_fifo["tier"] == tier]
            if sub_f.empty:
                continue
            for p in pols:
                m = compute_group_rart(df[(df["policy_label"] == p) & (df["tier"] == tier)], sub_f)
                strat_rows.append({"stratum_type": "tier", "stratum_value": tier, "policy_label": p, **m})

    if "rho_target" in df.columns:
        for rho in sorted(df["rho_target"].dropna().unique()):
            sub_f = df_fifo[df_fifo["rho_target"] == rho]
            if sub_f.empty:
                continue
            for p in pols:
                m = compute_group_rart(df[(df["policy_label"] == p) & (df["rho_target"] == rho)], sub_f)
                strat_rows.append({"stratum_type": "rho", "stratum_value": f"rho={rho:g}", "policy_label": p, **m})

    if "tier" in df.columns and "rho_target" in df.columns:
        for tier in TIER_ORDER:
            for rho in sorted(df["rho_target"].dropna().unique()):
                sub_f = df_fifo[(df_fifo["tier"] == tier) & (df_fifo["rho_target"] == rho)]
                if sub_f.empty:
                    continue
                for p in pols:
                    dp = df[(df["policy_label"] == p) & (df["tier"] == tier) & (df["rho_target"] == rho)]
                    m = compute_group_rart(dp, sub_f)
                    strat_rows.append(
                        {"stratum_type": "tier_x_rho", "stratum_value": f"{tier}|rho={rho:g}", "policy_label": p, **m}
                    )

    strat_df = pd.DataFrame(strat_rows)
    out["tables"].append(save_table(strat_df, paths, "tab1_baselines_stratified"))

    # --- 2. Paired Wilcoxon Signed-Rank Tests (full_state_rart vs every other baseline) ---
    wilcoxon_rows: List[Dict[str, Any]] = []
    if "full_state_rart" in pols:
        df_full = df[df["policy_label"] == "full_state_rart"]
        for other in pols:
            if other == "full_state_rart":
                continue
            res_w = paired_wilcoxon_and_wtl(df_full, df[df["policy_label"] == other], df_fifo)
            wilcoxon_rows.append({"policy_a": "full_state_rart", "policy_b": other, **res_w})
        out["tables"].append(save_table(pd.DataFrame(wilcoxon_rows), paths, "tab1_wilcoxon_tests"))
        out["highlights"]["wilcoxon_vs_baselines"] = wilcoxon_rows

    out["highlights"]["overall"] = overall_ci

    # --- Figure 1.1: Overall Loss L (with 95% Bootstrap CI) & NormMean vs NormP95 decomposition ---
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
    x = np.arange(len(pols))
    losses = [overall_ci[p]["loss_L"] for p in pols]
    ci_lo = [overall_ci[p]["loss_L"] - overall_ci[p]["ci_loss"][1] for p in pols]
    ci_hi = [overall_ci[p]["ci_loss"][2] - overall_ci[p]["loss_L"] for p in pols]
    colors = [policy_color(p) for p in pols]
    labels = [policy_label(p) for p in pols]

    bars = axes[0].bar(x, losses, color=colors, edgecolor="#222222", linewidth=0.7, alpha=0.9)
    axes[0].errorbar(x, losses, yerr=[ci_lo, ci_hi], fmt="none", ecolor="#111111", capsize=4, lw=1.2)
    axes[0].axhline(2.0, color="#555555", linestyle="--", lw=1.2, label="FIFO Reference (L=2.0)")
    for b, val in zip(bars, losses):
        axes[0].text(b.get_x() + b.get_width() / 2.0, val + 0.07, f"{val:.3f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, rotation=18, ha="right")
    axes[0].set_ylabel("Composite RART Loss $\\mathcal{L}$ (lower is better)")
    axes[0].set_title("Overall RART Loss with 95% Bootstrap CI (72 Test Scenarios)")
    axes[0].set_ylim(0, max(losses) * 1.16)

    # Panel B: NormMean vs NormP95 grouped bars
    w = 0.36
    nm_vals = [overall_ci[p]["norm_mean_wct"] for p in pols]
    np_vals = [overall_ci[p]["norm_p95_wct"] for p in pols]
    axes[1].bar(x - w / 2, nm_vals, width=w, color="#0072B2", alpha=0.88, edgecolor="#222222", lw=0.6, label="NormMeanWCT")
    axes[1].bar(x + w / 2, np_vals, width=w, color="#D55E00", alpha=0.88, edgecolor="#222222", lw=0.6, label="NormP95WCT")
    axes[1].axhline(1.0, color="#555555", linestyle="--", lw=1.2)
    for xi, vm, vp in zip(x, nm_vals, np_vals):
        axes[1].text(xi - w / 2, vm + 0.03, f"{vm:.2f}", ha="center", va="bottom", fontsize=7.8)
        axes[1].text(xi + w / 2, vp + 0.03, f"{vp:.2f}", ha="center", va="bottom", fontsize=7.8)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels, rotation=18, ha="right")
    axes[1].set_ylabel("Normalized Ratio vs. FIFO (1.0 = FIFO)")
    axes[1].set_title("Mean vs. P95 Tail Decomposition (SJF/Req-Priority Tail Blow-up)")
    axes[1].set_ylim(0, max(max(nm_vals), max(np_vals)) * 1.16)
    axes[1].legend(frameon=False)
    fig.suptitle("Step 1 (Full DAG): 6 Baselines Overall Performance on Unseen Test Set", y=1.03, fontsize=13, fontweight="bold")
    fig.tight_layout()
    out["figures"].extend(save_figure(fig, paths, "fig1_1_baselines_overall_ci"))

    # --- Figure 1.2: Stratified Heatmap (Tier x Load rho) ---
    txr = strat_df[strat_df["stratum_type"] == "tier_x_rho"]
    if not txr.empty:
        piv = txr.pivot(index="stratum_value", columns="policy_label", values="loss_L")
        piv = piv[[p for p in pols if p in piv.columns]]
        piv.columns = [policy_label(c) for c in piv.columns]
        piv.index = [
            idx.replace("tier1_parametric", "T1 Parametric")
            .replace("tier2_real_lifted", "T2 Real-Lifted")
            .replace("tier3_dynamic_agentic", "T3 Dynamic")
            .replace("|", " | ")
            for idx in piv.index
        ]
        fig, ax = plt.subplots(figsize=(10.5, 5.4))
        sns.heatmap(
            piv,
            annot=True,
            fmt=".3f",
            cmap="RdYlGn_r",
            center=2.0,
            vmin=1.3,
            vmax=2.8,
            linewidths=0.6,
            cbar_kws={"label": "Geometric-Mean RART Loss L (Green < 2.0 better than FIFO)"},
            ax=ax,
        )
        ax.set_title("Step 1 Stratified RART Loss Across Tier × Load Level (ρ ∈ {0.4, 0.7, 0.9})", pad=12)
        ax.set_xlabel("Scheduling Policy")
        ax.set_ylabel("Benchmark Stratum")
        fig.tight_layout()
        out["figures"].extend(save_figure(fig, paths, "fig1_2_baselines_by_tier_and_load"))

    # --- Figure 1.3: HPC Infrastructure & Fairness Multi-Panel ---
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.0))
    metric_specs = [
        ("mean_queue_delay_s", "Mean Request Queue Delay (s)", axes[0, 0]),
        ("scaled_slo_req95", "Scaled-SLO Req95 (95th %tile SLR)", axes[0, 1]),
        ("jains_fairness", "Jain's Fairness Index (higher = fairer)", axes[1, 0]),
        ("mean_overhead_us", "Amortized Decision Overhead (µs/req)", axes[1, 1]),
    ]
    for mkey, title, ax in metric_specs:
        vals = [overall_ci[p].get(mkey, 0.0) for p in pols]
        bars = ax.bar(x, vals, color=colors, edgecolor="#222222", lw=0.6, alpha=0.9)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2.0, v + max(vals) * 0.02 + 1e-4, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=18, ha="right")
        ax.set_title(title)
        ax.set_ylim(0, max(max(vals) * 1.18, 1.05 if mkey == "jains_fairness" else 0.1))
    fig.suptitle("Step 1 (Full DAG): HPC Queueing, Scaled-SLO, Fairness & Overhead Breakdown", y=1.02, fontsize=13, fontweight="bold")
    fig.tight_layout()
    out["figures"].extend(save_figure(fig, paths, "fig1_3_baselines_hpc_fairness"))

    # --- Figure 1.4: Tier 2 (6 WfInstances Families) & Tier 3 (8 Dynamic Families) Breakdown ---
    if "source_family" in df.columns and "tier" in df.columns:
        focus_pols = [p for p in ("fifo", "req_priority", "autellix", "heft", "full_state_rart") if p in pols]
        fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.2))
        for ax, tier_key, panel_title in (
            (axes[0], "tier2_real_lifted", "Tier 2: 6 Real WfInstances Families"),
            (axes[1], "tier3_dynamic_agentic", "Tier 3: 8 Dynamic Agentic Families (Helium / ReAct / LATS)"),
        ):
            sub_t = df[df["tier"] == tier_key]
            sub_tf = df_fifo[df_fifo["tier"] == tier_key]
            fams = sorted(sub_t["source_family"].dropna().unique())
            if not fams:
                continue
            mat = np.zeros((len(fams), len(focus_pols)))
            for i, fam in enumerate(fams):
                ff = sub_tf[sub_tf["source_family"] == fam]
                for j, p in enumerate(focus_pols):
                    dp = sub_t[(sub_t["policy_label"] == p) & (sub_t["source_family"] == fam)]
                    mat[i, j] = compute_group_rart(dp, ff)["loss_L"]
            short_fams = [f.replace("wfcommons_", "").replace("_deep", " (D)").replace("_wide", " (W)").replace("_intermediate", " (I)") for f in fams]
            hm_df = pd.DataFrame(mat, index=short_fams, columns=[policy_label(p) for p in focus_pols])
            sns.heatmap(
                hm_df,
                annot=True,
                fmt=".2f",
                cmap="RdYlGn_r",
                center=2.0,
                vmin=1.3,
                vmax=2.8,
                linewidths=0.5,
                ax=ax,
                cbar_kws={"label": "Loss L"},
            )
            ax.set_title(panel_title)
            ax.set_xlabel("")
        fig.suptitle("Step 1 Family-Level Breakdown (All 3 Load Levels Aggregated per Family)", y=1.03, fontsize=13, fontweight="bold")
        fig.tight_layout()
        out["figures"].extend(save_figure(fig, paths, "fig1_4_baselines_families"))

    # --- Figure 1.5: Tier 1 OFAT Sensitivity Sweeps (v, alpha, out_degree, CCR, CV, retry/bursty) ---
    if "ofat_axis" in df.columns:
        ofat_df = df[df["ofat_axis"] != "none"]
        axes_list = [a for a in ("num_nodes", "alpha", "out_degree", "ccr_tool", "cv", "retry_prob") if a in set(ofat_df["ofat_axis"])]
        if axes_list:
            focus_ofat = [p for p in ("fifo", "req_priority", "autellix", "heft", "full_state_rart") if p in pols]
            fig, axes = plt.subplots(2, 3, figsize=(13.8, 7.2))
            for ax, axis_name in zip(axes.flat, axes_list):
                sub_a = ofat_df[ofat_df["ofat_axis"] == axis_name].copy()
                sub_a["val_num"] = pd.to_numeric(sub_a["ofat_value"], errors="coerce")
                sub_a = sub_a.dropna(subset=["val_num"]).sort_values("val_num")
                xvals = sorted(sub_a["val_num"].unique())
                for p in focus_ofat:
                    ys = []
                    for xv in xvals:
                        dp = sub_a[(sub_a["policy_label"] == p) & (sub_a["val_num"] == xv)]
                        ff = sub_a[(sub_a["policy_label"] == "fifo") & (sub_a["val_num"] == xv)]
                        ys.append(compute_group_rart(dp, ff)["loss_L"])
                    ax.plot(xvals, ys, marker="o", lw=2.0 if p == "full_state_rart" else 1.5, color=policy_color(p), label=policy_label(p))
                ax.axhline(2.0, color="#666", linestyle="--", lw=0.9)
                ax.set_title(f"OFAT Axis: {axis_name}")
                ax.set_xlabel(axis_name)
                ax.set_ylabel("Loss L")
            for idx_extra in range(len(axes_list), 6):
                axes.flat[idx_extra].set_axis_off()
            handles, labels = axes[0, 0].get_legend_handles_labels()
            fig.legend(handles, labels, loc="upper center", ncol=len(focus_ofat), frameon=False, bbox_to_anchor=(0.5, 1.03))
            fig.suptitle("Step 1 (Tier 1 OFAT Sweeps at ρ=0.7): Sensitivity to Topology, Tool Variance & Retries", y=1.07, fontsize=12.5, fontweight="bold")
            fig.tight_layout()
            out["figures"].extend(save_figure(fig, paths, "fig1_5_baselines_tier1_ofat"))

    return out
