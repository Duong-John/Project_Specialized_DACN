"""Module 5: Step 4 (Partial DAG Fresh Adaptive RART Ablation with U & rho_t ON)."""

from __future__ import annotations

from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import save_figure, save_table
from .loader import ExperimentDataBundle


def run_mod5_step4_ablation(bundle: ExperimentDataBundle) -> Dict[str, Any]:
    """Analyze Step 4 Partial DAG Adaptive RART Ablation (H1 vs Frontier, k=1..5 curve, LOO delta)."""
    out: Dict[str, Any] = {"figures": [], "tables": [], "highlights": {}}
    s4 = bundle.step4_json
    if not s4 or not s4.get("ablation_records"):
        return out

    paths = bundle.paths
    recs = s4["ablation_records"]
    rdf = pd.DataFrame(
        [
            {
                "label": r["label"],
                "features": ",".join(r["features"]),
                "k": len(r["features"]),
                "rart_trials": int(r.get("rart_trials", 0)),
                "calib_loss": float(r["calib_loss"]),
                "test_loss_h1": float(r["test_loss_h1"]),
                "test_norm_mean_wct_h1": float(r["test_norm_mean_wct_h1"]),
                "test_norm_p95_wct_h1": float(r["test_norm_p95_wct_h1"]),
                "test_loss_frontier": float(r["test_loss_frontier"]),
                "test_norm_mean_wct_frontier": float(r["test_norm_mean_wct_frontier"]),
                "test_norm_p95_wct_frontier": float(r["test_norm_p95_wct_frontier"]),
                "mean_decision_overhead_us": float(r.get("mean_decision_overhead_us", 0.0)),
                "observability_footprint": int(r.get("observability_footprint", len(r["features"]))),
                "reused_from": r.get("reused_from"),
            }
            for r in recs
        ]
    )
    out["tables"].append(save_table(rdf, paths, "tab5_step4_ablation"))

    full_row = rdf[rdf["label"] == "full_5_adaptive"]
    full_h1 = float(full_row["test_loss_h1"].iloc[0]) if not full_row.empty else float(rdf["test_loss_h1"].min())
    full_fr = float(full_row["test_loss_frontier"].iloc[0]) if not full_row.empty else float(rdf["test_loss_frontier"].min())

    out["highlights"] = {
        "s_min_partial": s4.get("s_min_partial"),
        "has_k23": bundle.step4_has_k23,
        "available_k": sorted(rdf["k"].unique().tolist()),
        "full_5_h1": full_h1,
        "full_5_frontier": full_fr,
        "best_h1_label": str(rdf.loc[rdf["test_loss_h1"].idxmin(), "label"]),
        "best_h1_loss": float(rdf["test_loss_h1"].min()),
        "best_frontier_label": str(rdf.loc[rdf["test_loss_frontier"].idxmin(), "label"]),
        "best_frontier_loss": float(rdf["test_loss_frontier"].min()),
    }

    # --- Figure 5.1: Single-Feature & LOO comparison across Partial H=1 vs Frontier-only ---
    singles = rdf[rdf["label"].str.startswith("single_")].sort_values("test_loss_h1")
    loos = rdf[rdf["label"].str.startswith("loo_no_")].copy()

    if not singles.empty and not loos.empty:
        fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8))
        x = np.arange(len(singles))
        w = 0.36
        axes[0].bar(x - w / 2, singles["test_loss_h1"], width=w, color="#0072B2", edgecolor="#222", lw=0.6, label="Partial H=1 (±30%)")
        axes[0].bar(x + w / 2, singles["test_loss_frontier"], width=w, color="#CC79A7", edgecolor="#222", lw=0.6, label="Frontier-only (±30%)")
        axes[0].axhline(2.0, color="#555555", linestyle="--", lw=1.1, label="FIFO (2.0)")
        for xi, v1, v2 in zip(x, singles["test_loss_h1"], singles["test_loss_frontier"]):
            axes[0].text(xi - w / 2, v1 + 0.03, f"{v1:.2f}", ha="center", va="bottom", fontsize=7.8)
            axes[0].text(xi + w / 2, v2 + 0.03, f"{v2:.2f}", ha="center", va="bottom", fontsize=7.8)
        axes[0].set_xticks(x)
        axes[0].set_xticklabels([l.replace("single_", "Only ") for l in singles["label"]])
        axes[0].set_ylabel("Unseen Test Loss $\\mathcal{L}$")
        axes[0].set_title("Single-Feature Performance Under Partial H=1 & Frontier-only")
        axes[0].legend(frameon=False)

        loos["delta_h1"] = loos["test_loss_h1"] - full_h1
        loos["delta_fr"] = loos["test_loss_frontier"] - full_fr
        loos = loos.sort_values("delta_h1", ascending=True)
        y = np.arange(len(loos))
        h = 0.36
        axes[1].barh(y - h / 2, loos["delta_h1"], height=h, color="#0072B2", edgecolor="#222", lw=0.6, label="$\\Delta$ H=1 vs Full-5")
        axes[1].barh(y + h / 2, loos["delta_fr"], height=h, color="#CC79A7", edgecolor="#222", lw=0.6, label="$\\Delta$ Frontier vs Full-5")
        axes[1].axvline(0.0, color="#222222", lw=1.1)
        axes[1].set_yticks(y)
        axes[1].set_yticklabels([l.replace("loo_no_", "Drop ") for l in loos["label"]])
        axes[1].set_xlabel("$\\Delta$ Test Loss (+ = essential when dropped; − = redundant)")
        axes[1].set_title("Leave-One-Out (LOO) Impact (Adaptive U & ρ_t ON)")
        axes[1].legend(frameon=False)

        fig.suptitle("Step 4 (Partial DAG): Fresh Adaptive RART Ablation — Singles & LOO", y=1.03, fontsize=13, fontweight="bold")
        fig.tight_layout()
        out["figures"].extend(save_figure(fig, paths, "fig5_1_partial_ablation_h1_vs_frontier"))

    # --- Figure 5.2: k=1..5 Curve (H1 & Frontier) + Learned Weights of S_min^Partial ---
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8))
    best_h1_k = rdf.loc[rdf.groupby("k")["test_loss_h1"].idxmin()].sort_values("k")
    best_fr_k = rdf.loc[rdf.groupby("k")["test_loss_frontier"].idxmin()].sort_values("k")

    axes[0].plot(best_h1_k["k"], best_h1_k["test_loss_h1"], marker="o", lw=2.2, color="#0072B2", label="Best-per-k (Partial H=1)")
    axes[0].plot(best_fr_k["k"], best_fr_k["test_loss_frontier"], marker="s", lw=2.2, color="#CC79A7", label="Best-per-k (Frontier-only)")
    for _, r in best_h1_k.iterrows():
        axes[0].annotate(f"{r['features']}\n({r['test_loss_h1']:.3f})", (r["k"], r["test_loss_h1"]), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=7.8, color="#0072B2")
    axes[0].set_xticks([1, 2, 3, 4, 5])
    axes[0].set_xlabel("Number of Active Core State Features ($k$)")
    axes[0].set_ylabel("Unseen Test Loss $\\mathcal{L}$")
    k_note = "Complete k=1..5" if bundle.step4_has_k23 else f"Available k={sorted(rdf['k'].unique().tolist())}"
    axes[0].set_title(f"Partial DAG State Footprint Curve ({k_note})")
    axes[0].legend(frameon=False)

    # Panel B: S_min^Partial policy learned weights
    spol = s4.get("s_min_partial_policy", {})
    feats_p = [f for f in ("C", "D", "P", "R") if f in set(spol.get("active_features", []))]
    if feats_p:
        x = np.arange(len(feats_p))
        w = 0.25
        axes[1].bar(x - w, [float(spol.get("w_low", {}).get(k, 0.0)) for k in feats_p], width=w, color="#56B4E9", edgecolor="#222", lw=0.6, label="$w_{\\mathrm{low}}$")
        axes[1].bar(x, [float(spol.get("w_high", {}).get(k, 0.0)) for k in feats_p], width=w, color="#CC79A7", edgecolor="#222", lw=0.6, label="$w_{\\mathrm{high}}$")
        axes[1].bar(x + w, [float(spol.get("lambda_u", {}).get(k, 0.0)) for k in feats_p], width=w, color="#D55E00", edgecolor="#222", lw=0.6, label="$\\lambda_U$")
        axes[1].set_xticks(x)
        axes[1].set_xticklabels(feats_p)
        axes[1].set_ylabel("Parameter Value")
        axes[1].set_title(f"Learned Parameters for S_min^Partial={s4.get('s_min_partial')} (θ_W={spol.get('theta_w', 0):.2f})")
        axes[1].legend(frameon=False)
    else:
        axes[1].text(0.5, 0.5, f"S_min^Partial = {s4.get('s_min_partial')}\n(θ_W = {spol.get('theta_w', 0):.2f})", ha="center", va="center", fontsize=11)
        axes[1].set_axis_off()

    fig.suptitle("Step 4 (Partial DAG): Minimal Sufficient State Selection & Parameter Profile", y=1.03, fontsize=13, fontweight="bold")
    fig.tight_layout()
    out["figures"].extend(save_figure(fig, paths, "fig5_2_partial_k_curve_and_weights"))

    return out
