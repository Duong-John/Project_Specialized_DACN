"""Module 0: Dataset Audit, Continuous Batching Load Calibration Probe, and RQ6 Uncached Overhead."""

from __future__ import annotations

from typing import Any, Dict, List

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import AnalysisPaths, save_figure, save_table
from .loader import ExperimentDataBundle


def run_mod0_dataset_equiv(bundle: ExperimentDataBundle) -> Dict[str, Any]:
    """Generate Module 0 audit tables and figures (Dataset, Equivalence Gate, Load Probe, RQ6 Uncached)."""
    out: Dict[str, Any] = {"figures": [], "tables": [], "highlights": {}}
    paths: AnalysisPaths = bundle.paths

    # 1. Dataset & Equivalence audit table
    audit_rows: List[Dict[str, Any]] = []
    if bundle.dataset_manifest:
        m = bundle.dataset_manifest
        bg = m.get("raw_sources", {}).get("burstgpt", {})
        wf = m.get("raw_sources", {}).get("wfinstances", {})
        qp = m.get("quadratic_proxy_summary", {})
        scens = m.get("scenarios", [])
        memless = [s for s in scens if s.get("source_family") == "react_memoryless"]
        memful = [s for s in scens if s.get("source_family") == "react_memoryful"]

        audit_rows.extend(
            [
                {"category": "Dataset", "metric": "Total Scenarios (Calib + Test)", "value": m.get("total_scenarios")},
                {"category": "Dataset", "metric": "Total Workflows", "value": m.get("total_workflows")},
                {"category": "Dataset", "metric": "BurstGPT Kept Rows", "value": bg.get("kept_rows")},
                {"category": "Dataset", "metric": "BurstGPT Filtered Out Ratio", "value": bg.get("filtered_out_ratio")},
                {"category": "Dataset", "metric": "WfInstances Calib/Test Overlap Count", "value": wf.get("overlap_count")},
                {
                    "category": "Dataset",
                    "metric": "Max Total Tokens Observed (<=4096)",
                    "value": max((s["max_total_tokens_observed"] for s in scens), default=0),
                },
                {"category": "Proxy O(1)", "metric": "Quadratic Proxy R^2", "value": round(float(qp.get("r2_score", 0.0)), 6)},
                {"category": "Proxy O(1)", "metric": "Quadratic Proxy MAPE (%)", "value": round(float(qp.get("mape_pct", 0.0)), 4)},
                {
                    "category": "Tier 3 ReAct",
                    "metric": "react_memoryful eta range",
                    "value": f"[{min(s['empirical_eta'] for s in memful):.3f}, {max(s['empirical_eta'] for s in memful):.3f}]" if memful else "n/a",
                },
                {
                    "category": "Tier 3 ReAct",
                    "metric": "react_memoryless eta range (all < -0.05)",
                    "value": f"[{min(s['empirical_eta'] for s in memless):.3f}, {max(s['empirical_eta'] for s in memless):.3f}]" if memless else "n/a",
                },
            ]
        )
        out["highlights"]["dataset"] = {
            "total_scenarios": m.get("total_scenarios"),
            "overlap_count": wf.get("overlap_count"),
            "proxy_r2": qp.get("r2_score"),
            "proxy_mape_pct": qp.get("mape_pct"),
            "react_memoryless_all_below_deadzone": all(
                s["empirical_eta"] is not None and s["empirical_eta"] < -0.05 for s in memless
            ),
        }

    if bundle.simulator_params:
        sc = bundle.simulator_params.get("scheduler_constants", {})
        audit_rows.append({"category": "Scheduler", "metric": "H_age_s (Calibration Median)", "value": sc.get("H_age_s")})

    if bundle.equivalence_json:
        eq = bundle.equivalence_json
        vg = eq.get("validation_gate", {})
        sb = eq.get("speed_benchmark", {})
        audit_rows.extend(
            [
                {"category": "Equivalence Gate", "metric": "Equivalence Passed (100% vs stock Vidur)", "value": vg.get("equivalence_passed")},
                {"category": "Equivalence Gate", "metric": "Zero-Oracle-Leakage Passed", "value": vg.get("zero_oracle_leakage_passed")},
                {"category": "Equivalence Gate", "metric": "Max Abs Diffs (all 5 metrics)", "value": str(vg.get("max_abs_diffs"))},
                {"category": "Speed Benchmark", "metric": "200-wf Wall Clock (s)", "value": sb.get("wall_clock_s")},
                {"category": "Speed Benchmark", "metric": "Amortized Online Overhead (us/req)", "value": sb.get("amortized_online_overhead_us")},
            ]
        )
        out["highlights"]["equivalence"] = {
            "passed": vg.get("equivalence_passed"),
            "zero_oracle": vg.get("zero_oracle_leakage_passed"),
            "bench_wall_s": sb.get("wall_clock_s"),
            "bench_overhead_us": sb.get("amortized_online_overhead_us"),
            "batch_size_cap": eq.get("batch_size_cap"),
            "load_multiplier": eq.get("default_load_multiplier"),
        }

    if audit_rows:
        out["tables"].append(save_table(pd.DataFrame(audit_rows), paths, "tab0_dataset_and_equiv_audit"))

    # 2. Figure 0.1: Continuous Batching Load Calibration Probe (M_batch sweep on Calibration rho=0.9)
    if bundle.equivalence_json:
        probe_recs = bundle.equivalence_json.get("continuous_batching_load_probe", {}).get("records", [])
        if probe_recs:
            pdf = pd.DataFrame(probe_recs)
            out["tables"].append(save_table(pdf, paths, "tab0_load_calibration_probe"))
            fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.0))
            scens = sorted(pdf["scenario_id"].unique())
            markers = ["o", "s", "^", "D"]
            colors = ["#0072B2", "#D55E00", "#009E73", "#CC79A7"]

            for idx, sid in enumerate(scens):
                sub = pdf[pdf["scenario_id"] == sid].sort_values("load_multiplier")
                short = sid.replace("_rho0p9", "")
                mk = markers[idx % len(markers)]
                col = colors[idx % len(colors)]
                axes[0].plot(sub["load_multiplier"], sub["mean_batch_size"], marker=mk, lw=2, color=col, label=short)
                axes[1].plot(sub["load_multiplier"], sub["mean_queue_delay_s"], marker=mk, lw=2, color=col, label=short)
                axes[2].plot(sub["load_multiplier"], sub["gpu_utilization"] * 100.0, marker=mk, lw=2, color=col, label=short)

            chosen_m = float(bundle.equivalence_json.get("default_load_multiplier", 14.0))
            cap_b = int(bundle.equivalence_json.get("batch_size_cap", 16))
            for ax in axes:
                ax.axvline(chosen_m, color="#333333", linestyle=":", lw=1.4, label=f"Selected M={chosen_m:g}x")
                ax.set_xlabel("Load Multiplier $M_{\\mathrm{batch}}$")

            axes[0].axhline(cap_b, color="#888888", linestyle="--", lw=1.0, alpha=0.7)
            axes[0].set_title(f"Mean Batch Size (cap={cap_b})")
            axes[0].set_ylabel("Concurrent Sequences")
            axes[1].set_title("Mean Request Queue Delay (s)")
            axes[1].set_ylabel("Queue Delay (s)")
            axes[2].set_title("GPU Utilization (%)")
            axes[2].set_ylabel("GPU Util (%)")
            axes[2].set_ylim(0, 105)

            handles, labels = axes[0].get_legend_handles_labels()
            fig.legend(handles, labels, loc="upper center", ncol=len(scens) + 1, frameon=False, bbox_to_anchor=(0.5, 1.06))
            fig.suptitle("Calibration-Only Continuous Batching Load Probe (FIFO, 1x A100 Llama-3-8B)", y=1.12, fontsize=12.5, fontweight="bold")
            fig.tight_layout()
            out["figures"].extend(save_figure(fig, paths, "fig0_1_load_calibration_probe"))

    # 3. Figure 0.2: RQ6 Uncached Overhead Microbenchmark (prefer Step 2 higher-rep bench, fallback Equivalence)
    ov_json = bundle.step2_overhead_json or (
        bundle.equivalence_json.get("uncached_overhead_microbenchmark") if bundle.equivalence_json else None
    )
    if ov_json and ov_json.get("records"):
        odf = pd.DataFrame(ov_json["records"])
        out["tables"].append(save_table(odf, paths, "tab0_rq6_uncached_overhead"))
        obs_modes = sorted(odf["obs_mode"].unique())
        q_sizes = sorted(odf["queue_size_R"].unique())
        q_focus = 16 if 16 in q_sizes else q_sizes[len(q_sizes) // 2]

        fig, axes = plt.subplots(1, len(obs_modes), figsize=(6.2 * len(obs_modes), 4.2), sharey=True)
        if len(obs_modes) == 1:
            axes = [axes]
        pol_styles = {
            "sjf": ("#56B4E9", "o", "SJF (O(1))"),
            "heft": ("#D55E00", "s", "HEFT (rank_u)"),
            "s_min_adaptive": ("#CC79A7", "^", "S_min Adaptive (C,P,R,W+U+ρ_t)"),
            "full_state_rart": ("#009E73", "D", "Full-5 Static (C,D,P,R,W)"),
        }
        for ax, om in zip(axes, obs_modes):
            sub_om = odf[(odf["obs_mode"] == om) & (odf["queue_size_R"] == q_focus)]
            for pol, (col, mk, lbl) in pol_styles.items():
                sp = sub_om[sub_om["policy"] == pol].sort_values("dag_nodes_v")
                if not sp.empty:
                    ax.plot(sp["dag_nodes_v"], sp["mean_per_req_us"], marker=mk, lw=2, color=col, label=lbl)
                    ax.fill_between(
                        sp["dag_nodes_v"],
                        sp["mean_per_req_us"],
                        sp["p95_per_req_us"],
                        color=col,
                        alpha=0.12,
                    )
            ax.set_title(f"Obs Mode: {om} (|R_t|={q_focus}, shaded = Mean→P95)")
            ax.set_xlabel("DAG Size $|V|$ (nodes)")
            ax.set_xscale("log", base=2)
            ax.set_xticks(sorted(odf["dag_nodes_v"].unique()))
            ax.get_xaxis().set_major_formatter(plt.ScalarFormatter())
        axes[0].set_ylabel("Uncached Decision Latency (µs / request)")
        handles, labels = axes[0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.07))
        fig.suptitle("RQ6 / H5: Uncached Per-Update DAG Recomputation & Scoring Overhead", y=1.13, fontsize=12.5, fontweight="bold")
        fig.tight_layout()
        out["figures"].extend(save_figure(fig, paths, "fig0_2_rq6_uncached_overhead"))

        # Record peak uncached latency at v=64, |R_t|=32 for report
        peak_row = odf[(odf["dag_nodes_v"] == odf["dag_nodes_v"].max()) & (odf["queue_size_R"] == odf["queue_size_R"].max())]
        if not peak_row.empty:
            out["highlights"]["rq6_uncached_peak_us"] = {
                f"{r['obs_mode']}/{r['policy']}": float(r["mean_per_req_us"])
                for _, r in peak_row.iterrows()
            }

    return out
