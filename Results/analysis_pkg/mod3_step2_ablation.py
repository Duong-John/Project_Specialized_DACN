"""Module 3: Step 2 (Full DAG RART Ablation, k=1..5 Pareto Curve, Layer-1 Swap Test, Stratified Analysis)."""

from __future__ import annotations

from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import TIER_ORDER, save_figure, save_table
from .loader import ExperimentDataBundle
from .stats_utils import compute_group_rart


def run_mod3_step2_ablation(bundle: ExperimentDataBundle) -> Dict[str, Any]:
    """Analyze Step 2 Full DAG Ablation (resilient whether k=2,3 supplement is merged or pending)."""
    out: Dict[str, Any] = {"figures": [], "tables": [], "highlights": {}}
    s2 = bundle.step2_json
    if not s2 or not s2.get("ablation_records"):
        return out

    paths = bundle.paths
    recs = s2["ablation_records"]
    rdf = pd.DataFrame(
        [
            {
                "label": r["label"],
                "features": ",".join(r["features"]),
                "k": len(r["features"]),
                "c_variant": r.get("c_variant", "canonical"),
                "w_variant": r.get("w_variant", "wf_log"),
                "calib_loss": float(r["calib_loss"]),
                "test_loss": float(r["test_loss"]),
                "test_norm_mean_wct": float(r["test_norm_mean_wct"]),
                "test_norm_p95_wct": float(r["test_norm_p95_wct"]),
                "mean_decision_overhead_us": float(r.get("mean_decision_overhead_us", 0.0)),
                "p95_decision_overhead_us": float(r.get("p95_decision_overhead_us", 0.0)),
                "observability_footprint": int(r.get("observability_footprint", len(r["features"]))),
                "reused_from": r.get("reused_from"),
            }
            for r in recs
        ]
    )
    out["tables"].append(save_table(rdf, paths, "tab3_step2_ablation_full"))

    canon = rdf[(rdf["c_variant"] == "canonical") & (rdf["w_variant"] == "wf_log")]
    full_row = canon[canon["label"] == "full_5"]
    full_test = float(full_row["test_loss"].iloc[0]) if not full_row.empty else float(canon["test_loss"].min())
    full_calib = float(full_row["calib_loss"].iloc[0]) if not full_row.empty else float(canon["calib_loss"].min())

    out["highlights"] = {
        "s_min_full": s2.get("s_min_full"),
        "has_k23": bundle.step2_has_k23,
        "available_k": sorted(canon["k"].unique().tolist()),
        "full_5_test_loss": full_test,
        "full_5_calib_loss": full_calib,
        "best_overall_label": str(rdf.loc[rdf["test_loss"].idxmin(), "label"]),
        "best_overall_test_loss": float(rdf["test_loss"].min()),
    }

    # --- Figure 3.1: 2-Panel Single Features (Mean vs P95 trade-off) & LOO Delta ---
    singles = canon[canon["label"].str.startswith("single_")].copy()
    loos = canon[canon["label"].str.startswith("loo_no_")].copy()

    if not singles.empty and not loos.empty:
        fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8))

        # Panel A: Single features Mean vs P95
        singles = singles.sort_values("test_loss")
        x = np.arange(len(singles))
        w = 0.36
        axes[0].bar(x - w / 2, singles["test_norm_mean_wct"], width=w, color="#0072B2", edgecolor="#222", lw=0.6, label="NormMeanWCT")
        axes[0].bar(x + w / 2, singles["test_norm_p95_wct"], width=w, color="#D55E00", edgecolor="#222", lw=0.6, label="NormP95WCT")
        axes[0].axhline(1.0, color="#555555", linestyle="--", lw=1.1, label="FIFO (1.0)")
        for xi, vm, vp in zip(x, singles["test_norm_mean_wct"], singles["test_norm_p95_wct"]):
            axes[0].text(xi - w / 2, vm + 0.03, f"{vm:.2f}", ha="center", va="bottom", fontsize=8)
            axes[0].text(xi + w / 2, vp + 0.03, f"{vp:.2f}", ha="center", va="bottom", fontsize=8)
        axes[0].set_xticks(x)
        axes[0].set_xticklabels([lbl.replace("single_", "Only ") for lbl in singles["label"]])
        axes[0].set_ylabel("Normalized Ratio vs. FIFO")
        axes[0].set_title("Single-Feature Trade-off (R wins Mean; W & P guard P95)")
        axes[0].legend(frameon=False)

        # Panel B: Leave-One-Out Delta Test Loss vs Full-5 (positive = feature is essential!)
        loos["delta_loss"] = loos["test_loss"] - full_test
        loos["dropped"] = loos["label"].str.replace("loo_no_", "Drop ", regex=False)
        loos = loos.sort_values("delta_loss", ascending=True)
        bar_cols = ["#009E73" if d <= 0 else "#D55E00" for d in loos["delta_loss"]]
        y = np.arange(len(loos))
        axes[1].barh(y, loos["delta_loss"], color=bar_cols, edgecolor="#222", lw=0.6, alpha=0.9)
        axes[1].axvline(0.0, color="#222222", lw=1.1)
        for yi, dv in zip(y, loos["delta_loss"]):
            offset = 0.003 if dv >= 0 else -0.003
            ha = "left" if dv >= 0 else "right"
            axes[1].text(dv + offset, yi, f"{dv:+.4f}", va="center", ha=ha, fontsize=8.5, fontweight="bold")
        axes[1].set_yticks(y)
        axes[1].set_yticklabels(loos["dropped"])
        axes[1].set_xlabel("$\\Delta$ Test Loss vs. Full-5 (+ = hurts when dropped; − = redundant)")
        axes[1].set_title(f"Leave-One-Out (LOO) Impact (Full-5 Test L={full_test:.4f})")

        fig.suptitle("Step 2 (Full DAG): Single-Feature Trade-offs & Leave-One-Out Importance", y=1.03, fontsize=13, fontweight="bold")
        fig.tight_layout()
        out["figures"].extend(save_figure(fig, paths, "fig3_1_full_ablation_single_loo"))

    # --- Figure 3.2: k=1..5 Pareto Curve (Performance vs Footprint & Overhead; handles missing k=2,3 cleanly) ---
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8))
    best_by_k = canon.loc[canon.groupby("k")["test_loss"].idxmin()].sort_values("k")

    # Scatter all canonical subsets + connect best-per-k Pareto envelope
    axes[0].scatter(canon["k"], canon["test_loss"], color="#888888", alpha=0.55, s=42, label="All evaluated subsets")
    axes[0].plot(best_by_k["k"], best_by_k["test_loss"], color="#0072B2", marker="o", lw=2.2, markersize=7, label="Best-per-k envelope")
    for _, r in best_by_k.iterrows():
        axes[0].annotate(
            f"{r['features']}\n({r['test_loss']:.3f})",
            (r["k"], r["test_loss"]),
            textcoords="offset points",
            xytext=(0, 9),
            ha="center",
            fontsize=8,
            fontweight="bold",
        )
    # Highlight extra subsets (e.g., extra_R_W, extra_C_R_W) if merged
    extras = canon[canon["label"].str.startswith("extra_")]
    if not extras.empty:
        axes[0].scatter(extras["k"], extras["test_loss"], color="#D55E00", marker="*", s=130, zorder=5, label="Extra strategic subsets")
        for _, r in extras.iterrows():
            axes[0].annotate(
                f"{r['features']} ({r['test_loss']:.3f})",
                (r["k"], r["test_loss"]),
                textcoords="offset points",
                xytext=(6, -12),
                fontsize=7.8,
                color="#D55E00",
            )
    axes[0].axhline(full_test, color="#009E73", linestyle="--", lw=1.1, label=f"Full-5 Test L={full_test:.3f}")
    axes[0].set_xticks([1, 2, 3, 4, 5])
    axes[0].set_xlabel("Number of Active Workflow State Features ($k$)")
    axes[0].set_ylabel("Unseen Test RART Loss $\\mathcal{L}$ (lower = better)")
    status_note = "Complete k=1..5" if bundle.step2_has_k23 else "Current k={1,4,5} (k=2,3 supplement pending)"
    axes[0].set_title(f"Performance vs. State Footprint ({status_note})")
    axes[0].legend(frameon=False, fontsize=8.2)

    # Panel B: Overhead vs Test Loss trade-off
    for _, r in canon.iterrows():
        col = "#D55E00" if r["label"].startswith("extra_") else ("#0072B2" if r["k"] in (1, 5) else "#009E73")
        axes[1].scatter(r["mean_decision_overhead_us"], r["test_loss"], color=col, s=55, alpha=0.85)
        if r["label"] in ("full_5", "single_P", "single_W", "single_R", "loo_no_D") or r["label"].startswith(("fwd_", "extra_")):
            axes[1].annotate(
                r["features"],
                (r["mean_decision_overhead_us"], r["test_loss"]),
                textcoords="offset points",
                xytext=(4, 4),
                fontsize=7.8,
            )
    axes[1].set_xlabel("Amortized Online Decision Overhead (µs / request)")
    axes[1].set_ylabel("Unseen Test RART Loss $\\mathcal{L}$")
    axes[1].set_title("RQ6 Pareto: Scheduling Quality vs. Decision Overhead")
    fig.suptitle("Step 2 (Full DAG): State Footprint & Overhead Pareto Analysis", y=1.03, fontsize=13, fontweight="bold")
    fig.tight_layout()
    out["figures"].extend(save_figure(fig, paths, "fig3_2_full_pareto_k_curve"))

    # --- Figure 3.3: Defense Layer 1 Swap Tests (C and W operationalization sensitivity) ---
    swaps = rdf[rdf["label"].isin(["full_5", "swap_C_depth", "swap_C_float", "swap_W_call_wait", "swap_W_linear_add"])].copy()
    if len(swaps) >= 2:
        fig, ax = plt.subplots(figsize=(9.2, 4.4))
        x = np.arange(len(swaps))
        w = 0.35
        ax.bar(x - w / 2, swaps["calib_loss"], width=w, color="#56B4E9", edgecolor="#222", lw=0.6, label="Calibration Loss")
        ax.bar(x + w / 2, swaps["test_loss"], width=w, color="#0072B2", edgecolor="#222", lw=0.6, label="Unseen Test Loss")
        ax.axhline(full_test, color="#009E73", linestyle="--", lw=1.1, label=f"Canonical Full-5 Test ({full_test:.4f})")
        for xi, vc, vt in zip(x, swaps["calib_loss"], swaps["test_loss"]):
            ax.text(xi - w / 2, vc + 0.015, f"{vc:.3f}", ha="center", va="bottom", fontsize=8)
            ax.text(xi + w / 2, vt + 0.015, f"{vt:.3f}", ha="center", va="bottom", fontsize=8, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(
            [
                lbl.replace("full_5", "Canonical\n(rank_u + wf_log)")
                .replace("swap_C_depth", "Swap C:\nUnweighted Depth")
                .replace("swap_C_float", "Swap C:\nCPM Total Float")
                .replace("swap_W_call_wait", "Swap W:\nCall-Level Wait")
                .replace("swap_W_linear_add", "Swap W:\nLinear Additive")
                for lbl in swaps["label"]
            ]
        )
        ax.set_ylabel("Composite RART Loss $\\mathcal{L}$")
        ax.set_title("Defense Layer 1: Operationalization Sensitivity Swap Test (C and W Variants)")
        ax.set_ylim(min(swaps["calib_loss"].min(), swaps["test_loss"].min()) * 0.9, max(swaps["test_loss"].max(), full_test) * 1.08)
        ax.legend(frameon=False)
        fig.tight_layout()
        out["figures"].extend(save_figure(fig, paths, "fig3_3_swap_test_layer1"))

    # --- Figure 3.4: Stratified Heatmap comparing key Step 2 subsets across Tier x Load ---
    s2_df = bundle.step2_df
    s1_df = bundle.step1_df
    if s2_df is not None and not s2_df.empty and s1_df is not None and "tier" in s2_df.columns:
        df_fifo = s1_df[s1_df["policy_label"] == "fifo"]
        key_pols = [p for p in ("single_P", "single_W", "single_R", "loo_no_D", "loo_no_W", "full_5", "swap_W_linear_add") if p in set(s2_df["policy_label"])]
        if not df_fifo.empty and key_pols:
            hrows = []
            for tier in TIER_ORDER:
                for rho in sorted(s2_df["rho_target"].dropna().unique()):
                    ff = df_fifo[(df_fifo["tier"] == tier) & (df_fifo["rho_target"] == rho)]
                    if ff.empty:
                        continue
                    for p in key_pols:
                        dp = s2_df[(s2_df["policy_label"] == p) & (s2_df["tier"] == tier) & (s2_df["rho_target"] == rho)]
                        hrows.append(
                            {
                                "stratum": f"{tier.replace('tier1_parametric','T1').replace('tier2_real_lifted','T2').replace('tier3_dynamic_agentic','T3')} | ρ={rho:g}",
                                "policy": p,
                                "loss_L": compute_group_rart(dp, ff)["loss_L"],
                            }
                        )
            hdf = pd.DataFrame(hrows).pivot(index="stratum", columns="policy", values="loss_L")[key_pols]
            fig, ax = plt.subplots(figsize=(10.5, 5.2))
            sns.heatmap(hdf, annot=True, fmt=".3f", cmap="RdYlGn_r", center=2.0, vmin=1.3, vmax=2.2, linewidths=0.5, ax=ax)
            ax.set_title("Step 2 Stratified Test Loss (Tier × Load): Where P, W, R, and Full-5 Win")
            ax.set_xlabel("Ablation Variant")
            ax.set_ylabel("Benchmark Stratum")
            fig.tight_layout()
            out["figures"].extend(save_figure(fig, paths, "fig3_4_step2_stratified_heatmap"))

    return out
