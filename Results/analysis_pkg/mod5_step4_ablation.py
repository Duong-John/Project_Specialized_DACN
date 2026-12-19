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

    # --- Figure 5.2: k=1..5 Curve (H1 & Frontier) + RQ6 Overhead-Quality Pareto (symmetric with fig3_2) ---
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.2))
    best_h1_k = rdf.loc[rdf.groupby("k")["test_loss_h1"].idxmin()].sort_values("k")
    best_fr_k = rdf.loc[rdf.groupby("k")["test_loss_frontier"].idxmin()].sort_values("k")

    # Panel A: Best-per-k curve for both Partial H=1 and Frontier-only
    axes[0].plot(
        best_h1_k["k"], best_h1_k["test_loss_h1"],
        marker="o", lw=2.4, markersize=7.5, color="#0072B2", zorder=4, label="Best-per-k (Partial H=1)",
    )
    axes[0].plot(
        best_fr_k["k"], best_fr_k["test_loss_frontier"],
        marker="s", lw=2.2, markersize=6.8, color="#CC79A7", zorder=3, label="Best-per-k (Frontier-only)",
    )
    axes[0].axhline(full_h1, color="#0072B2", linestyle="--", lw=1.0, alpha=0.45, label=f"Full-5 H=1 ({full_h1:.4f})")

    for _, r in best_h1_k.iterrows():
        kv = int(r["k"])
        x_off = 6 if kv == 1 else (-10 if kv == 5 else 0)
        y_off = 9 if kv in (1, 2) else -23
        axes[0].annotate(
            f"{r['features']}\n({r['test_loss_h1']:.4f})",
            (r["k"], r["test_loss_h1"]),
            textcoords="offset points",
            xytext=(x_off, y_off),
            ha="center",
            fontsize=7.8,
            fontweight="bold",
            color="#004C77",
        )

    for _, r in best_fr_k.iterrows():
        kv = int(r["k"])
        if kv == 1:
            continue  # Identical point to H1 (P = 1.7072)
        x_off = -16 if kv == 5 else (0 if kv != 2 else 4)
        y_off = -20 if kv in (2, 5) else 9
        axes[0].annotate(
            f"{r['features']} ({r['test_loss_frontier']:.4f})",
            (r["k"], r["test_loss_frontier"]),
            textcoords="offset points",
            xytext=(x_off, y_off),
            ha="center",
            fontsize=7.6,
            fontweight="bold",
            color="#9E3B72",
        )

    y_a_lo = min(float(best_h1_k["test_loss_h1"].min()), float(best_fr_k["test_loss_frontier"].min())) - 0.0045
    y_a_hi = max(float(best_h1_k["test_loss_h1"].max()), float(best_fr_k["test_loss_frontier"].max())) + 0.0045
    axes[0].set_xticks([1, 2, 3, 4, 5])
    axes[0].set_xlim(0.65, 5.45)
    axes[0].set_ylim(y_a_lo, y_a_hi)
    axes[0].yaxis.set_major_locator(plt.MultipleLocator(0.005))
    axes[0].yaxis.set_major_formatter(plt.FormatStrFormatter("%.3f"))
    axes[0].grid(True, linestyle=":", alpha=0.45)
    axes[0].set_xlabel("Number of Active Core State Features ($k$)")
    axes[0].set_ylabel("Unseen Test RART Loss $\\mathcal{L}$ (lower = better)")
    k_note = "Complete k=1..5" if bundle.step4_has_k23 else f"Available k={sorted(rdf['k'].unique().tolist())}"
    axes[0].set_title(f"Partial DAG State Footprint Curve ({k_note})")
    axes[0].legend(frameon=True, facecolor="white", framealpha=0.90, fontsize=8.0, loc="upper left")

    # Panel B: RQ6 Pareto — Partial H=1 Scheduling Quality vs. Decision Overhead (zoomed optimal band)
    in_band = rdf[rdf["test_loss_h1"] <= full_h1 + 0.010].copy()
    outliers = rdf[rdf["test_loss_h1"] > full_h1 + 0.010].sort_values("test_loss_h1", ascending=False)

    pareto_sorted = in_band.sort_values(["mean_decision_overhead_us", "test_loss_h1"])
    pareto_pts = []
    min_l_seen = float("inf")
    for _, r in pareto_sorted.iterrows():
        if float(r["test_loss_h1"]) < min_l_seen - 1e-9:
            pareto_pts.append(r)
            min_l_seen = float(r["test_loss_h1"])
    pareto_df = pd.DataFrame(pareto_pts)
    pareto_labels = set(pareto_df["label"].tolist()) if not pareto_df.empty else set()

    if len(pareto_df) >= 2:
        axes[1].plot(
            pareto_df["mean_decision_overhead_us"], pareto_df["test_loss_h1"],
            color="#222222", linestyle="--", lw=1.6, zorder=3, label="Pareto-optimal frontier (H=1)",
        )

    for _, r in in_band.iterrows():
        is_p = r["label"] in pareto_labels
        col = "#D55E00" if str(r["label"]).startswith("extra_") else ("#0072B2" if int(r["k"]) in (1, 5) else "#009E73")
        mk = "*" if is_p else "o"
        sz = 145 if is_p else 52
        axes[1].scatter(
            r["mean_decision_overhead_us"], r["test_loss_h1"],
            color=col, marker=mk, s=sz, alpha=0.9, edgecolor="#222222" if is_p else "none", lw=0.6, zorder=4 if is_p else 2,
        )

    offset_map_p4 = {
        "single_W": (6, 4),
        "single_P": (6, 3),
        "fwd_P_W": (6, -11),
        "fwd_P_R_W": (-36, -13),
        "extra_R_W": (6, -12),
        "fwd_D_P_W": (-42, 6),
        "loo_no_D": (-12, -14),
        "loo_no_C": (-42, 6),
        "extra_C_R_W": (6, -9),
        "fwd_C_P_W": (-32, 6),
        "loo_no_P": (5, -11),
        "full_5_adaptive": (-44, 5),
        "loo_no_R": (-42, -12),
    }
    for _, r in in_band.iterrows():
        lbl = str(r["label"])
        dx, dy = offset_map_p4.get(lbl, (5, 4))
        txt = "Full-5" if lbl == "full_5_adaptive" else str(r["features"])
        axes[1].annotate(
            txt,
            (r["mean_decision_overhead_us"], r["test_loss_h1"]),
            textcoords="offset points",
            xytext=(dx, dy),
            fontsize=7.6,
            fontweight="bold" if lbl in pareto_labels or lbl == "full_5_adaptive" else "normal",
            color="#222222",
        )

    axes[1].axhline(full_h1, color="#009E73", linestyle="--", lw=1.0, alpha=0.65, label=f"Full-5 H=1 ({full_h1:.4f})")
    y_b_lo = float(in_band["test_loss_h1"].min()) - 0.0022
    y_b_hi = float(in_band["test_loss_h1"].max()) + 0.0025
    axes[1].set_ylim(y_b_lo, y_b_hi)
    axes[1].yaxis.set_major_locator(plt.MultipleLocator(0.002))
    axes[1].yaxis.set_major_formatter(plt.FormatStrFormatter("%.3f"))
    axes[1].grid(True, linestyle=":", alpha=0.45)
    axes[1].set_xlabel("Amortized Online Decision Overhead (µs / request)")
    axes[1].set_ylabel("Unseen Test RART Loss $\\mathcal{L}$ on H=1 (zoomed)")
    axes[1].set_title("RQ6 Pareto (Partial H=1): Quality vs. Decision Overhead")
    axes[1].legend(frameon=True, facecolor="white", framealpha=0.90, fontsize=8.0, loc="upper left")

    fig.suptitle("Step 4 (Partial DAG): State Footprint & Overhead Pareto Analysis (U & ρ_t ON)", y=0.99, fontsize=13, fontweight="bold")
    if not outliers.empty:
        out_txt = "Note — Poor/no-W outliers clipped from Panel B zoom (H=1 L > {:.2f}): ".format(full_h1 + 0.010) + ", ".join(
            f"{r['features']} ({r['test_loss_h1']:.2f})" for _, r in outliers.iterrows()
        )
        fig.text(0.50, 0.01, out_txt, ha="center", va="bottom", fontsize=7.8, color="#555555", style="italic")
        fig.tight_layout(rect=[0.0, 0.04, 1.0, 0.95])
    else:
        fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.95])
    out["figures"].extend(save_figure(fig, paths, "fig5_2_partial_k_curve_and_weights"))

    return out
