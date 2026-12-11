"""Module 7: Step 4.5 (HPC Multi-GPU Scalability Sweep: 1x / 2x / 4x A100 Push LOR)."""

from __future__ import annotations

from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import ordered_subset, policy_color, policy_label, save_figure, save_table
from .loader import ExperimentDataBundle

STEP45_POL_ORDER = [
    "fifo",
    "sjf",
    "req_priority",
    "autellix",
    "heft",
    "s_min_partial_static",
    "proposed_adaptive",
]


def run_mod7_step4_5_hpc(bundle: ExperimentDataBundle) -> Dict[str, Any]:
    """Visualize Multi-GPU Weak-Scaling Loss, Throughput Linearity, GPU Utilization & Queue Delay."""
    out: Dict[str, Any] = {"figures": [], "tables": [], "highlights": {}}
    s45 = bundle.step4_5_json
    df = bundle.step4_5_df
    if not s45 or not s45.get("scalability_summary"):
        return out

    paths = bundle.paths
    sc = s45["scalability_summary"]
    gpu_keys = [k for k in ("1x_a100", "2x_a100", "4x_a100") if k in sc]
    if not gpu_keys:
        return out
    gpu_nums = [int(k.split("x_")[0]) for k in gpu_keys]
    pols = ordered_subset(list(sc[gpu_keys[0]].keys()), STEP45_POL_ORDER)

    rows: List[Dict[str, Any]] = []
    for gk, gnum in zip(gpu_keys, gpu_nums):
        for p in pols:
            rec = sc[gk][p]
            q_mean = float("nan")
            if df is not None and not df.empty:
                sub = df[(df["cluster_gpus"] == gnum) & (df["policy_label"] == p)]
                if not sub.empty:
                    q_mean = float(sub["mean_queue_delay_s"].mean())
            rows.append(
                {
                    "cluster_gpus": gnum,
                    "policy_label": p,
                    "loss_L": rec["loss_L"],
                    "norm_mean_wct": rec["norm_mean_wct"],
                    "norm_p95_wct": rec["norm_p95_wct"],
                    "throughput_avg": rec["throughput_avg"],
                    "mean_gpu_util": rec["mean_gpu_util"],
                    "total_preemptions": rec["total_preemptions"],
                    "mean_queue_delay_s": round(q_mean, 4) if np.isfinite(q_mean) else None,
                }
            )
    tdf = pd.DataFrame(rows)
    out["tables"].append(save_table(tdf, paths, "tab7_step4_5_scalability"))
    out["highlights"] = {"selected_features": s45.get("selected_features"), "scalability_summary": sc}

    # --- Figure 7.1: 3-Panel Multi-GPU Scalability (Loss L, Throughput Scaling, Mean Queue Delay) ---
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4))
    markers = ["o", "s", "^", "D", "v", "P", "*"]
    for idx, p in enumerate(pols):
        sub = tdf[tdf["policy_label"] == p].sort_values("cluster_gpus")
        col = policy_color(p)
        mk = markers[idx % len(markers)]
        lw = 2.5 if p == "proposed_adaptive" else 1.6
        axes[0].plot(sub["cluster_gpus"], sub["loss_L"], marker=mk, lw=lw, color=col, label=policy_label(p))
        axes[1].plot(sub["cluster_gpus"], sub["throughput_avg"], marker=mk, lw=lw, color=col)
        if sub["mean_queue_delay_s"].notna().any():
            axes[2].plot(sub["cluster_gpus"], sub["mean_queue_delay_s"], marker=mk, lw=lw, color=col)

    # Ideal linear throughput reference anchored at 1x A100 Proposed Adaptive
    ref_tp = tdf[(tdf["cluster_gpus"] == gpu_nums[0]) & (tdf["policy_label"] == ("proposed_adaptive" if "proposed_adaptive" in pols else pols[0]))]["throughput_avg"].iloc[0]
    axes[1].plot(gpu_nums, [ref_tp * (g / gpu_nums[0]) for g in gpu_nums], linestyle=":", color="#333333", lw=1.4, label="Ideal Linear Scaling")

    for ax in axes:
        ax.set_xticks(gpu_nums)
        ax.set_xticklabels([f"{g}× A100" for g in gpu_nums])
        ax.set_xlabel("Cluster Scale (Push LOR + Local Priority Queue)")

    axes[0].axhline(2.0, color="#666666", linestyle="--", lw=1.0)
    axes[0].set_ylabel("Composite RART Loss $\\mathcal{L}$")
    axes[0].set_title("Weak-Scaling RART Loss")
    axes[1].set_ylabel("Mean Workflow Throughput (wf/s)")
    axes[1].set_title("Cluster Throughput Scaling")
    axes[2].set_ylabel("Mean Request Queue Delay (s)")
    axes[2].set_title("Queueing Delay Across Cluster Sizes")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.09))
    fig.suptitle(
        f"Step 4.5 (HPC Multi-GPU): 1× / 2× / 4× A100 Push LOR Scalability (Features={s45.get('selected_features')})",
        y=1.15,
        fontsize=12.5,
        fontweight="bold",
    )
    fig.tight_layout()
    out["figures"].extend(save_figure(fig, paths, "fig7_1_multigpu_scalability"))

    return out
