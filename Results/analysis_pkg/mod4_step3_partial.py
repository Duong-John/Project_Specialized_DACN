"""Module 4: Step 3 (Full Adaptive vs. 7 Baselines across 6 Partial Visibility & Noise Regimes)."""

from __future__ import annotations

from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import (
    REGIME_LABELS,
    REGIME_ORDER,
    TIER_ORDER,
    ordered_subset,
    policy_color,
    policy_label,
    save_figure,
    save_table,
)
from .loader import ExperimentDataBundle
from .stats_utils import bootstrap_rart_ci, compute_group_rart, paired_wilcoxon_and_wtl

STEP3_POL_ORDER = [
    "fifo",
    "sjf",
    "req_priority",
    "autellix",
    "heft",
    "full_state_static_full",
    "full_state_static_partial",
    "proposed_full_adaptive",
]


def run_mod4_step3_partial(bundle: ExperimentDataBundle) -> Dict[str, Any]:
    """Analyze Step 3 across 6 visibility/noise regimes, stratified subgroups, Wilcoxon & learned weights."""
    out: Dict[str, Any] = {"figures": [], "tables": [], "highlights": {}}
    s3_json = bundle.step3_json
    df = bundle.step3_df
    if not s3_json or df is None or df.empty:
        return out

    paths = bundle.paths
    regimes = ordered_subset(df["obs_regime"].unique().tolist(), REGIME_ORDER)
    pols = ordered_subset(df["policy_label"].unique().tolist(), STEP3_POL_ORDER)

    # --- 1. Summary Table across all 6 Regimes with 95% Bootstrap CI ---
    reg_rows: List[Dict[str, Any]] = []
    wilcoxon_rows: List[Dict[str, Any]] = []
    for reg in regimes:
        sub_r = df[df["obs_regime"] == reg]
        df_fifo = sub_r[sub_r["policy_label"] == "fifo"]
        if df_fifo.empty:
            continue
        for p in pols:
            dp = sub_r[sub_r["policy_label"] == p]
            m = compute_group_rart(dp, df_fifo)
            ci = bootstrap_rart_ci(dp, df_fifo, n_boot=3000)
            reg_rows.append(
                {
                    "obs_regime": reg,
                    "policy_label": p,
                    "loss_L": round(m["loss_L"], 6),
                    "loss_ci_lo": round(ci["loss_L"][1], 6),
                    "loss_ci_hi": round(ci["loss_L"][2], 6),
                    "norm_mean_wct": round(m["norm_mean_wct"], 6),
                    "norm_p95_wct": round(m["norm_p95_wct"], 6),
                    "mean_wct_avg_s": round(m["mean_wct_avg_s"], 4),
                    "p95_wct_avg_s": round(m["p95_wct_avg_s"], 4),
                    "p99_wct_avg_s": round(m["p99_wct_avg_s"], 4),
                    "jains_fairness": round(m["jains_fairness"], 4),
                    "mean_overhead_us": round(m["mean_overhead_us"], 3),
                }
            )
        if "proposed_full_adaptive" in pols:
            dp_ad = sub_r[sub_r["policy_label"] == "proposed_full_adaptive"]
            for cmp_p in ("fifo", "req_priority", "autellix", "heft", "full_state_static_full", "full_state_static_partial"):
                if cmp_p in pols:
                    wres = paired_wilcoxon_and_wtl(dp_ad, sub_r[sub_r["policy_label"] == cmp_p], df_fifo)
                    wilcoxon_rows.append({"obs_regime": reg, "policy_a": "proposed_full_adaptive", "policy_b": cmp_p, **wres})

    reg_df = pd.DataFrame(reg_rows)
    out["tables"].append(save_table(reg_df, paths, "tab4_step3_regimes_summary"))
    if wilcoxon_rows:
        out["tables"].append(save_table(pd.DataFrame(wilcoxon_rows), paths, "tab4_step3_wilcoxon"))
        out["highlights"]["wilcoxon"] = wilcoxon_rows

    out["highlights"]["stress_summary"] = s3_json.get("stress_summary", {})
    out["highlights"]["calib_losses"] = {
        "static_partial": s3_json.get("full_static_partial_calib_loss"),
        "full_adaptive": s3_json.get("full_adaptive_calib_loss"),
    }

    # --- Figure 4.1: Degradation Curves across Visibility (Full->H2->H1->Frontier) & Extreme Noise ---
    vis_regs = [r for r in ("full_clean", "partial_h2_n10", "partial_h1_n30", "frontier_n30") if r in regimes]
    bias_regs = [r for r in ("partial_h1_n30", "partial_h1_half", "partial_h1_double") if r in regimes]

    fig, axes = plt.subplots(1, 2, figsize=(14.0, 4.9), gridspec_kw={"width_ratios": [1.35, 1.0]})
    markers = ["o", "s", "^", "D", "v", "P", "X", "*"]
    for idx, p in enumerate(pols):
        col = policy_color(p)
        mk = markers[idx % len(markers)]
        lw = 2.6 if p == "proposed_full_adaptive" else (2.0 if "static" in p else 1.5)
        ls = "-" if p in ("proposed_full_adaptive", "full_state_static_partial", "fifo") else "--"

        sub_v = reg_df[(reg_df["policy_label"] == p) & (reg_df["obs_regime"].isin(vis_regs))]
        sub_v = sub_v.set_index("obs_regime").reindex(vis_regs).reset_index()
        axes[0].plot(range(len(vis_regs)), sub_v["loss_L"], marker=mk, lw=lw, ls=ls, color=col, label=policy_label(p))

        if bias_regs:
            sub_b = reg_df[(reg_df["policy_label"] == p) & (reg_df["obs_regime"].isin(bias_regs))]
            sub_b = sub_b.set_index("obs_regime").reindex(bias_regs).reset_index()
            axes[1].plot(range(len(bias_regs)), sub_b["loss_L"], marker=mk, lw=lw, ls=ls, color=col)

    axes[0].set_xticks(range(len(vis_regs)))
    axes[0].set_xticklabels([REGIME_LABELS.get(r, r) for r in vis_regs])
    axes[0].set_ylabel("Composite RART Loss $\\mathcal{L}$ (lower = better)")
    axes[0].set_title("Visibility Degradation: Full → H=2 → H=1 → Frontier")

    axes[1].set_xticks(range(len(bias_regs)))
    axes[1].set_xticklabels([REGIME_LABELS.get(r, r) for r in bias_regs])
    axes[1].set_title("Extreme Length-Bias Robustness (×0.5 & ×2.0)")

    # Zoom inset / sensible y-limits excluding extreme HEFT if desired? Keep full scale so HEFT drop is visible!
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.09))
    fig.suptitle("Step 3 (Partial DAG): Full Adaptive vs. 7 Baselines Across 6 Observation & Noise Regimes", y=1.15, fontsize=13, fontweight="bold")
    fig.tight_layout()
    out["figures"].extend(save_figure(fig, paths, "fig4_1_partial_degradation_curves"))

    # --- Figure 4.2: Zoomed Stratified Comparison (Static Full vs Static Partial vs Full Adaptive) ---
    focus_3 = [p for p in ("full_state_static_full", "full_state_static_partial", "proposed_full_adaptive") if p in pols]
    if len(focus_3) >= 2 and "tier" in df.columns and "rho_target" in df.columns:
        eval_pair = [r for r in ("partial_h1_n30", "frontier_n30") if r in regimes]
        if eval_pair:
            fig, axes = plt.subplots(1, len(eval_pair), figsize=(6.8 * len(eval_pair), 5.4), sharey=True)
            if len(eval_pair) == 1:
                axes = [axes]
            strat_export: List[Dict[str, Any]] = []
            for ax, reg in zip(axes, eval_pair):
                sub_r = df[df["obs_regime"] == reg]
                df_f = sub_r[sub_r["policy_label"] == "fifo"]
                strata_specs = [
                    ("All 72", pd.Series(True, index=sub_r.index)),
                    ("Load ρ=0.4", sub_r["rho_target"] == 0.4),
                    ("Load ρ=0.7", sub_r["rho_target"] == 0.7),
                    ("Load ρ=0.9 (Heavy)", sub_r["rho_target"] == 0.9),
                    ("Tier 1 (Param)", sub_r["tier"] == "tier1_parametric"),
                    ("Tier 2 (Real-Lifted)", sub_r["tier"] == "tier2_real_lifted"),
                    ("Tier 3 (Dynamic)", sub_r["tier"] == "tier3_dynamic_agentic"),
                    ("ReAct Memoryful (η>0)", sub_r["source_family"] == "react_memoryful"),
                    ("ReAct Memoryless (η<0)", sub_r["source_family"] == "react_memoryless"),
                    ("LATS Tree (OR+Retry)", sub_r["source_family"] == "lats_tree"),
                ]
                mat = []
                row_names = []
                for sname, mask in strata_specs:
                    s_df = sub_r[mask]
                    s_ff = df_f[df_f["scenario_id"].isin(s_df["scenario_id"].unique())]
                    if s_ff.empty:
                        continue
                    row_names.append(sname)
                    vals = []
                    for p in focus_3:
                        m = compute_group_rart(s_df[s_df["policy_label"] == p], s_ff)
                        vals.append(m["loss_L"])
                        strat_export.append({"obs_regime": reg, "stratum": sname, "policy_label": p, **m})
                    mat.append(vals)
                hm = pd.DataFrame(mat, index=row_names, columns=[policy_label(p) for p in focus_3])
                sns.heatmap(hm, annot=True, fmt=".3f", cmap="RdYlGn_r", center=1.75, linewidths=0.5, ax=ax, cbar_kws={"label": "Loss L"})
                ax.set_title(f"Regime: {reg}")
            if strat_export:
                out["tables"].append(save_table(pd.DataFrame(strat_export), paths, "tab4_step3_stratified_subgroups"))
            fig.suptitle("Step 3 Zoomed Stratification: Static (Full) vs. Static (Partial) vs. Proposed Full Adaptive", y=1.03, fontsize=12.5, fontweight="bold")
            fig.tight_layout()
            out["figures"].extend(save_figure(fig, paths, "fig4_2_step3_adaptive_vs_static_stratified"))

    # --- Figure 4.3: Learned Adaptive Parameters (w_low vs w_high, lambda_u, theta_w) ---
    ad_pol = s3_json.get("proposed_full_adaptive_policy", {})
    st_pol = s3_json.get("full_state_static_partial_policy", {})
    if ad_pol and ad_pol.get("w_low"):
        fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.3))
        core_k = ["C", "D", "P", "R"]
        x = np.arange(len(core_k))
        w = 0.26
        w_lo = [float(ad_pol.get("w_low", {}).get(k, 0.0)) for k in core_k]
        w_hi = [float(ad_pol.get("w_high", {}).get(k, 0.0)) for k in core_k]
        w_st = [float(st_pol.get("w_low", {}).get(k, 0.0)) for k in core_k]

        axes[0].bar(x - w, w_lo, width=w, color="#56B4E9", edgecolor="#222", lw=0.6, label="Adaptive $w_{\\mathrm{low}}$ ($\\rho_t\\to 0$)")
        axes[0].bar(x, w_hi, width=w, color="#CC79A7", edgecolor="#222", lw=0.6, label="Adaptive $w_{\\mathrm{high}}$ ($\\rho_t\\to 1$)")
        axes[0].bar(x + w, w_st, width=w, color="#009E73", edgecolor="#222", lw=0.6, label="Static Partial $w$")
        axes[0].set_xticks(x)
        axes[0].set_xticklabels(core_k)
        axes[0].set_ylabel("Learned Weight Value")
        axes[0].set_title(
            f"Load-Interpolated Core Weights (θ_W: Adaptive={ad_pol.get('theta_w', 0):.2f} vs Static={st_pol.get('theta_w', 0):.2f})"
        )
        axes[0].legend(frameon=False, fontsize=8.5)

        u_keys = ["C", "D", "R"]
        lams = [float(ad_pol.get("lambda_u", {}).get(k, 0.0)) for k in u_keys]
        u_grid = np.linspace(0.0, 1.0, 50)
        u_cols = {"C": "#D55E00", "D": "#E69F00", "R": "#0072B2"}
        for k, lam in zip(u_keys, lams):
            axes[1].plot(u_grid, np.exp(-lam * u_grid), lw=2.3, color=u_cols[k], label=f"{k}: $\\lambda_{k}={lam:.2f}$ ($e^{{-\\lambda U}}$)")
        axes[1].set_xlabel("Uncertainty $U(r, t) \\in [0, 1]$")
        axes[1].set_ylabel("Effective Weight Multiplier $\\exp(-\\lambda_k U)$")
        axes[1].set_title("Learned Risk-Averse Uncertainty Discounting Curves")
        axes[1].set_ylim(0, 1.05)
        axes[1].legend(frameon=False)

        fig.suptitle("Step 3 Policy Interpretability: Learned Adaptive Parameters on Partial H=1 (±30% Noise)", y=1.03, fontsize=12.5, fontweight="bold")
        fig.tight_layout()
        out["figures"].extend(save_figure(fig, paths, "fig4_3_step3_learned_weights"))

    return out
