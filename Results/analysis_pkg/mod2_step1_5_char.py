"""Module 2: Step 1.5 (Phase A Workload & Feature Characterization) Analysis."""

from __future__ import annotations

from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import TIER_LABELS, TIER_ORDER, save_figure, save_table
from .loader import ExperimentDataBundle

FEATS = ["C", "D", "P", "R", "W", "U"]
FEAT_TITLES = {
    "C": "C (Criticality)",
    "D": "D (Downstream)",
    "P": "P (Progress)",
    "R": "R (Remaining Work)",
    "W": "W (Workflow Wait)",
    "U": "U (Uncertainty)",
}


def run_mod2_step1_5_char(bundle: ExperimentDataBundle) -> Dict[str, Any]:
    """Visualize Spearman/Kendall rank correlations (Simpson's Paradox) and feature-vs-WCT profiles."""
    out: Dict[str, Any] = {"figures": [], "tables": [], "highlights": {}}
    corr = bundle.step1_5_corr
    if not corr:
        return out

    paths = bundle.paths
    overall = corr.get("overall", {})
    by_tier = corr.get("by_tier", {})

    # 1. Build unified correlation table
    rows: List[Dict[str, Any]] = []
    for f in FEATS:
        ov = overall.get(f, {})
        row: Dict[str, Any] = {
            "feature": f,
            "overall_spearman_r": ov.get("spearman_r"),
            "overall_spearman_p": ov.get("spearman_p"),
            "overall_kendall_tau": ov.get("kendall_tau"),
            "overall_kendall_p": ov.get("kendall_p"),
        }
        for t in TIER_ORDER:
            td = by_tier.get(t, {}).get(f, {})
            row[f"{t}_spearman_r"] = td.get("spearman_r")
            row[f"{t}_kendall_tau"] = td.get("kendall_tau")
        rows.append(row)

    corr_df = pd.DataFrame(rows)
    out["tables"].append(save_table(corr_df, paths, "tab2_correlations_full"))
    out["highlights"]["overall_spearman"] = {f: overall.get(f, {}).get("spearman_r") for f in FEATS}
    out["highlights"]["simpson_D"] = {
        "overall": overall.get("D", {}).get("spearman_r"),
        "by_tier": {t: by_tier.get(t, {}).get("D", {}).get("spearman_r") for t in TIER_ORDER},
    }

    # --- Figure 2.1: Spearman & Kendall Heatmaps highlighting Simpson's Paradox ---
    col_labels = ["Overall (All 72)"] + [TIER_LABELS[t] for t in TIER_ORDER]
    sp_mat = np.zeros((len(FEATS), len(col_labels)))
    kt_mat = np.zeros((len(FEATS), len(col_labels)))
    for i, f in enumerate(FEATS):
        sp_mat[i, 0] = float(overall.get(f, {}).get("spearman_r") or 0.0)
        kt_mat[i, 0] = float(overall.get(f, {}).get("kendall_tau") or 0.0)
        for j, t in enumerate(TIER_ORDER, start=1):
            sp_mat[i, j] = float(by_tier.get(t, {}).get(f, {}).get("spearman_r") or 0.0)
            kt_mat[i, j] = float(by_tier.get(t, {}).get(f, {}).get("kendall_tau") or 0.0)

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8), sharey=True)
    for ax, mat, title in (
        (axes[0], sp_mat, "Spearman Rank Correlation ($r_s$) vs. WCT"),
        (axes[1], kt_mat, "Kendall Rank Correlation ($\\tau$) vs. WCT"),
    ):
        hm = pd.DataFrame(mat, index=[FEAT_TITLES[f] for f in FEATS], columns=col_labels)
        sns.heatmap(
            hm,
            annot=True,
            fmt="+.3f",
            cmap="coolwarm",
            center=0.0,
            vmin=-1.0,
            vmax=1.0,
            linewidths=0.6,
            ax=ax,
            cbar_kws={"label": "Correlation with WCT"},
        )
        ax.set_title(title)
        ax.set_xticklabels(ax.get_xticklabels(), rotation=16, ha="right")

    fig.suptitle(
        "Step 1.5 (Phase A): Feature–WCT Rank Correlations (Simpson's Paradox on D; Static vs. Dynamic P)",
        y=1.03,
        fontsize=12.5,
        fontweight="bold",
    )
    fig.tight_layout()
    out["figures"].extend(save_figure(fig, paths, "fig2_1_spearman_kendall_simpson"))

    # --- Figure 2.2: Binned Median + IQR Feature vs. WCT Profiles from 14,400 workflow samples ---
    sdf = bundle.step1_5_samples_df
    if sdf is not None and not sdf.empty:
        out["highlights"]["num_workflow_samples"] = int(len(sdf))
        fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.6))
        tier_colors = {
            "tier1_parametric": "#0072B2",
            "tier2_real_lifted": "#D55E00",
            "tier3_dynamic_agentic": "#009E73",
        }
        for ax, f in zip(axes.flat, FEATS):
            if f not in sdf.columns:
                continue
            for t in TIER_ORDER:
                sub = sdf[sdf["tier"] == t][[f, "wct_s"]].dropna()
                if len(sub) < 20:
                    continue
                try:
                    bins = pd.qcut(sub[f], q=8, duplicates="drop")
                    grp = sub.groupby(bins, observed=True).agg(
                        x_med=(f, "median"),
                        y_med=("wct_s", "median"),
                        y_q25=("wct_s", lambda s: np.percentile(s, 25)),
                        y_q75=("wct_s", lambda s: np.percentile(s, 75)),
                    )
                    ax.plot(grp["x_med"], grp["y_med"], marker="o", lw=1.8, color=tier_colors[t], label=TIER_LABELS[t])
                    ax.fill_between(grp["x_med"], grp["y_q25"], grp["y_q75"], color=tier_colors[t], alpha=0.12)
                except Exception:
                    continue
            ax.set_title(FEAT_TITLES[f])
            ax.set_xlabel(f"Workflow Mean {f}")
            ax.set_ylabel("Median WCT (s, shaded IQR)")
        handles, labels = axes[0, 0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.03))
        fig.suptitle(
            f"Step 1.5: Binned Workflow Feature Profiles vs. End-to-End WCT (N={len(sdf):,} Workflows, FIFO)",
            y=1.07,
            fontsize=12.5,
            fontweight="bold",
        )
        fig.tight_layout()
        out["figures"].extend(save_figure(fig, paths, "fig2_2_feature_vs_wct_profiles"))

    return out
