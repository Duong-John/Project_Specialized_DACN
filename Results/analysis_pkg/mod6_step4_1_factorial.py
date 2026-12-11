"""Module 6: Step 4.1 (Explicit 2x2 Factorial Ablation isolating U-Gating and rho_t)."""

from __future__ import annotations

from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import (
    REGIME_LABELS,
    TIER_ORDER,
    policy_color,
    policy_label,
    save_figure,
    save_table,
)
from .loader import ExperimentDataBundle
from .stats_utils import bootstrap_rart_ci, compute_group_rart, paired_wilcoxon_and_wtl

FACTORIAL_CELLS = ["static", "only_u", "only_rho", "both_u_rho"]


def run_mod6_step4_1_factorial(bundle: ExperimentDataBundle) -> Dict[str, Any]:
    """Analyze Step 4.1 2x2 Factorial (Static / +U / +rho_t / +U+rho_t) with CI, Wilcoxon & Stratification."""
    out: Dict[str, Any] = {"figures": [], "tables": [], "highlights": {}}
    s41 = bundle.step4_1_json
    df = bundle.step4_1_df
    if not s41 or df is None or df.empty:
        return out

    paths = bundle.paths
    sel_feats = s41.get("selected_features", [])
    regimes = [r for r in ("full_clean", "partial_h1_n30", "frontier_n30") if r in set(df["obs_regime"])]

    # --- 1. Full Factorial Table with 95% Bootstrap CI & Paired Wilcoxon vs. Static ---
    rows: List[Dict[str, Any]] = []
    wilcoxon_rows: List[Dict[str, Any]] = []
    for reg in regimes:
        sub_r = df[df["obs_regime"] == reg]
        df_fifo = sub_r[sub_r["policy_label"] == "fifo"]
        df_static = sub_r[sub_r["policy_label"] == "static"]
        if df_fifo.empty or df_static.empty:
            continue
        base_l = compute_group_rart(df_static, df_fifo)["loss_L"]
        for cell in FACTORIAL_CELLS:
            dc = sub_r[sub_r["policy_label"] == cell]
            m = compute_group_rart(dc, df_fifo)
            ci = bootstrap_rart_ci(dc, df_fifo, n_boot=5000)
            rel_red = 100.0 * (base_l - m["loss_L"]) / max(base_l, 1e-9)
            rows.append(
                {
                    "obs_regime": reg,
                    "cell": cell,
                    "loss_L": round(m["loss_L"], 6),
                    "loss_ci_lo": round(ci["loss_L"][1], 6),
                    "loss_ci_hi": round(ci["loss_L"][2], 6),
                    "norm_mean_wct": round(m["norm_mean_wct"], 6),
                    "norm_p95_wct": round(m["norm_p95_wct"], 6),
                    "rel_reduction_vs_static_pct": round(rel_red, 3),
                    "mean_overhead_us": round(m["mean_overhead_us"], 3),
                }
            )
            if cell != "static":
                wres = paired_wilcoxon_and_wtl(dc, df_static, df_fifo)
                wilcoxon_rows.append({"obs_regime": reg, "policy_a": cell, "policy_b": "static", **wres})

    fdf = pd.DataFrame(rows)
    out["tables"].append(save_table(fdf, paths, "tab6_step4_1_factorial_summary"))
    if wilcoxon_rows:
        out["tables"].append(save_table(pd.DataFrame(wilcoxon_rows), paths, "tab6_step4_1_factorial_wilcoxon"))
    out["highlights"] = {
        "selected_features": sel_feats,
        "deltas_vs_static": s41.get("factorial_deltas_vs_static", {}),
        "wilcoxon_vs_static": wilcoxon_rows,
    }

    # --- Figure 6.1: 2x2 Factorial Grouped Bars with 95% CI across Full / H=1 / Frontier ---
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8), gridspec_kw={"width_ratios": [1.35, 1.0]})
    x = np.arange(len(regimes))
    w = 0.19
    offsets = [-1.5 * w, -0.5 * w, 0.5 * w, 1.5 * w]
    for off, cell in zip(offsets, FACTORIAL_CELLS):
        sub_c = fdf[fdf["cell"] == cell].set_index("obs_regime").reindex(regimes)
        vals = sub_c["loss_L"].to_numpy()
        yerr_lo = vals - sub_c["loss_ci_lo"].to_numpy()
        yerr_hi = sub_c["loss_ci_hi"].to_numpy() - vals
        axes[0].bar(x + off, vals, width=w, color=policy_color(cell), edgecolor="#222", lw=0.6, label=policy_label(cell))
        axes[0].errorbar(x + off, vals, yerr=[yerr_lo, yerr_hi], fmt="none", ecolor="#111", capsize=3, lw=1.0)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([REGIME_LABELS.get(r, r) for r in regimes])
    axes[0].set_ylabel("Composite RART Loss $\\mathcal{L}$ (95% Bootstrap CI)")
    axes[0].set_title(f"2×2 Factorial Ablation on S={sel_feats}")
    axes[0].legend(frameon=False, fontsize=8.3)
    ymin = max(0.0, float(fdf["loss_ci_lo"].min()) * 0.94)
    ymax = float(fdf["loss_ci_hi"].max()) * 1.06
    axes[0].set_ylim(ymin, ymax)

    # Panel B: Relative % Reduction vs. Static
    for idx, cell in enumerate(("only_u", "only_rho", "both_u_rho")):
        sub_c = fdf[fdf["cell"] == cell].set_index("obs_regime").reindex(regimes)
        vals = sub_c["rel_reduction_vs_static_pct"].to_numpy()
        off = (idx - 1) * 0.25
        bars = axes[1].bar(x + off, vals, width=0.24, color=policy_color(cell), edgecolor="#222", lw=0.6, label=policy_label(cell))
        for b, v in zip(bars, vals):
            axes[1].text(b.get_x() + b.get_width() / 2.0, v + (0.08 if v >= 0 else -0.18), f"{v:+.2f}%", ha="center", va="bottom", fontsize=7.6)
    axes[1].axhline(0.0, color="#222222", lw=1.1)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([REGIME_LABELS.get(r, r) for r in regimes])
    axes[1].set_ylabel("Relative Loss Reduction vs. Static (%)")
    axes[1].set_title("Isolated Marginal Gains (+U, +ρ_t, +U+ρ_t; + = better)")
    axes[1].legend(frameon=False, fontsize=8.3)

    fig.suptitle("Step 4.1: 2×2 Factorial Decomposition of Uncertainty Gating (U) and Load Adaptation (ρ_t)", y=1.03, fontsize=12.5, fontweight="bold")
    fig.tight_layout()
    out["figures"].extend(save_figure(fig, paths, "fig6_1_factorial_2x2_regimes"))

    # --- Figure 6.2: Stratified Heatmap of % Gain over Static across Tier x Load on H1 & Frontier ---
    if "tier" in df.columns and "rho_target" in df.columns:
        eval_regs = [r for r in ("partial_h1_n30", "frontier_n30") if r in regimes]
        if eval_regs:
            fig, axes = plt.subplots(1, len(eval_regs), figsize=(6.5 * len(eval_regs), 5.0), sharey=True)
            if len(eval_regs) == 1:
                axes = [axes]
            for ax, reg in zip(axes, eval_regs):
                sub_r = df[df["obs_regime"] == reg]
                df_f = sub_r[sub_r["policy_label"] == "fifo"]
                mat_rows = []
                idx_labels = []
                for tier in TIER_ORDER:
                    for rho in sorted(sub_r["rho_target"].dropna().unique()):
                        ff = df_f[(df_f["tier"] == tier) & (df_f["rho_target"] == rho)]
                        if ff.empty:
                            continue
                        st_l = compute_group_rart(
                            sub_r[(sub_r["policy_label"] == "static") & (sub_r["tier"] == tier) & (sub_r["rho_target"] == rho)],
                            ff,
                        )["loss_L"]
                        row_v = []
                        for cell in ("only_u", "only_rho", "both_u_rho"):
                            cl = compute_group_rart(
                                sub_r[(sub_r["policy_label"] == cell) & (sub_r["tier"] == tier) & (sub_r["rho_target"] == rho)],
                                ff,
                            )["loss_L"]
                            row_v.append(100.0 * (st_l - cl) / max(st_l, 1e-9))
                        mat_rows.append(row_v)
                        tshort = tier.replace("tier1_parametric", "T1").replace("tier2_real_lifted", "T2").replace("tier3_dynamic_agentic", "T3")
                        idx_labels.append(f"{tshort} | ρ={rho:g}")
                hm = pd.DataFrame(mat_rows, index=idx_labels, columns=["+U Only (%)", "+ρ_t Only (%)", "+U+ρ_t (%)"])
                sns.heatmap(hm, annot=True, fmt="+.2f", cmap="RdYlGn", center=0.0, linewidths=0.5, ax=ax, cbar_kws={"label": "% Reduction vs Static"})
                ax.set_title(f"Regime: {reg}")
            fig.suptitle("Step 4.1 Stratified Marginal Gains vs. Static (Green = Positive Gain from U / ρ_t)", y=1.03, fontsize=12.5, fontweight="bold")
            fig.tight_layout()
            out["figures"].extend(save_figure(fig, paths, "fig6_2_factorial_2x2_stratified_heatmap"))

    return out
