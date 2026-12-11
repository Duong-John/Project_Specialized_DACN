"""Module 8: Optional Extensions (Pareto Objective (c), Defense Layer 2 Tiny MLP, optional TP=4 70B)."""

from __future__ import annotations

from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import save_figure, save_table
from .loader import ExperimentDataBundle


def run_mod8_extensions(bundle: ExperimentDataBundle) -> Dict[str, Any]:
    """Visualize Pareto Objective (c) frontier, Layer-2 Tiny MLP cross-check, and optional 70B sweep."""
    out: Dict[str, Any] = {"figures": [], "tables": [], "highlights": {}}
    ext = bundle.extensions_json
    if not ext:
        return out

    paths = bundle.paths
    pareto = ext.get("pareto_objective_c", {})
    mlp = ext.get("layer2_tiny_mlp", {})
    l70 = ext.get("llama3_70b_tp4")

    rows: List[Dict[str, Any]] = []
    for k, v in pareto.items():
        rows.append(
            {
                "section": "pareto_objective_c",
                "label": k,
                "lam_p95": v.get("lam_p95"),
                "test_loss": v.get("test_loss"),
                "test_norm_mean_wct": v.get("test_norm_mean_wct"),
                "test_norm_p95_wct": v.get("test_norm_p95_wct"),
            }
        )
    for k, v in mlp.items():
        rows.append(
            {
                "section": "layer2_tiny_mlp",
                "label": k,
                "features": ",".join(v.get("features", [])),
                "calib_loss": v.get("calib_loss"),
                "test_loss": v.get("test_loss"),
                "test_norm_mean_wct": v.get("test_norm_mean_wct"),
                "test_norm_p95_wct": v.get("test_norm_p95_wct"),
            }
        )
    if l70:
        rows.append(
            {
                "section": "llama3_70b_tp4",
                "label": f"tp4_70b_M{l70.get('load_multiplier_70b')}",
                "test_loss": l70.get("test_loss"),
                "test_norm_mean_wct": l70.get("test_norm_mean_wct"),
                "test_norm_p95_wct": l70.get("test_norm_p95_wct"),
            }
        )

    if rows:
        out["tables"].append(save_table(pd.DataFrame(rows), paths, "tab8_extensions"))
    out["highlights"] = ext

    # --- Figure 8.1: 2-Panel Pareto Mean vs P95 Frontier & Layer-2 Tiny MLP Cross-Check ---
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.6))

    # Panel A: Pareto Objective (c) including balanced lam=1 point from Step 4.1 if present
    pts = []
    if "mean_oriented_lam0" in pareto:
        v = pareto["mean_oriented_lam0"]
        pts.append(("Mean-Oriented (λ=0)", v["test_norm_mean_wct"], v["test_norm_p95_wct"], "#0072B2"))
    if bundle.step4_1_json and "partial_h1_n30" in bundle.step4_1_json.get("summary", {}):
        b = bundle.step4_1_json["summary"]["partial_h1_n30"].get("both_u_rho")
        if b:
            pts.append(("Balanced (λ=1, Step 4.1)", b["norm_mean_wct"], b["norm_p95_wct"], "#009E73"))
    if "tail_oriented_lam3" in pareto:
        v = pareto["tail_oriented_lam3"]
        pts.append(("Tail-Oriented (λ=3)", v["test_norm_mean_wct"], v["test_norm_p95_wct"], "#D55E00"))
    pts.append(("FIFO Reference", 1.0, 1.0, "#7F7F7F"))

    if len(pts) >= 2:
        pareto_pts = [p for p in pts if "FIFO" not in p[0]]
        pareto_pts.sort(key=lambda t: t[1])
        axes[0].plot([p[1] for p in pareto_pts], [p[2] for p in pareto_pts], linestyle="--", color="#444444", lw=1.4, zorder=1)
        for lbl, xm, yp, col in pts:
            axes[0].scatter(xm, yp, color=col, s=95, edgecolor="#222", lw=0.8, zorder=3, label=lbl)
            axes[0].annotate(f"({xm:.3f}, {yp:.3f})", (xm, yp), textcoords="offset points", xytext=(6, 5), fontsize=8)
        axes[0].set_xlabel("NormMeanWCT (lower = faster average)")
        axes[0].set_ylabel("NormP95WCT (lower = tighter tail)")
        axes[0].set_title("Pareto Objective (c): Mean vs. Tail Trade-off")
        axes[0].legend(frameon=False, fontsize=8.2)

    # Panel B: Defense Layer 2 Tiny MLP vs Family-2 Parametric
    mlp_bars = []
    for k, v in mlp.items():
        mlp_bars.append((k.replace("mlp_", "Tiny MLP\n"), v["test_loss"], "#CC79A7"))
    if bundle.step4_1_json and "partial_h1_n30" in bundle.step4_1_json.get("summary", {}):
        b = bundle.step4_1_json["summary"]["partial_h1_n30"].get("both_u_rho")
        if b:
            mlp_bars.append(("Family-2\n(S_min^Partial)", b["loss_L"], "#009E73"))
    if bundle.step3_json and "partial_h1_n30" in bundle.step3_json.get("stress_summary", {}):
        b3 = bundle.step3_json["stress_summary"]["partial_h1_n30"].get("proposed_full_adaptive")
        if b3:
            mlp_bars.append(("Family-2\n(Full-5)", b3["loss_L"], "#0072B2"))

    if mlp_bars:
        xb = np.arange(len(mlp_bars))
        bars = axes[1].bar(xb, [t[1] for t in mlp_bars], color=[t[2] for t in mlp_bars], edgecolor="#222", lw=0.7)
        for b, (_, val, _) in zip(bars, mlp_bars):
            axes[1].text(b.get_x() + b.get_width() / 2.0, val + 0.02, f"{val:.3f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        axes[1].axhline(2.0, color="#666", linestyle="--", lw=1.0)
        axes[1].set_xticks(xb)
        axes[1].set_xticklabels([t[0] for t in mlp_bars])
        axes[1].set_ylabel("Unseen Test RART Loss $\\mathcal{L}$ (Partial H=1)")
        axes[1].set_title("Defense Layer 2: Tiny MLP (CMA-ES) vs. Structured Family-2")

    fig.suptitle("Extensions: Objective (c) Pareto Frontier & Defense Layer 2 Model-Class Cross-Check", y=1.03, fontsize=12.5, fontweight="bold")
    fig.tight_layout()
    out["figures"].extend(save_figure(fig, paths, "fig8_1_pareto_and_mlp_crosscheck"))

    return out
