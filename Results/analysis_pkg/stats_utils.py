"""Statistical rigor utilities: Geometric-mean RART L(S), Wilcoxon signed-rank, Bootstrap 95% CI, Win/Tie/Loss."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon


def compute_group_rart(
    df_policy: pd.DataFrame,
    df_fifo: pd.DataFrame,
    lam_p95: float = 1.0,
) -> Dict[str, float]:
    """Compute FATE-style Geometric Mean normalized RART objective on any matched scenario subset.

    Returns dict with keys: n_scenarios, loss_L, norm_mean_wct, norm_p95_wct,
    mean_wct_avg_s, p95_wct_avg_s, p99_wct_avg_s, mean_slr, scaled_slo_req95,
    gpu_util, mean_batch_size, mean_queue_delay_s, jains_fairness, mean_overhead_us.
    """
    merged = df_policy.merge(
        df_fifo[["scenario_id", "mean_wct_s", "p95_wct_s"]],
        on="scenario_id",
        suffixes=("", "_fifo"),
        how="inner",
    )
    if merged.empty:
        return {
            "n_scenarios": 0,
            "loss_L": float("nan"),
            "norm_mean_wct": float("nan"),
            "norm_p95_wct": float("nan"),
        }

    r_mean = np.maximum(merged["mean_wct_s"].to_numpy(dtype=np.float64), 1e-9) / np.maximum(
        merged["mean_wct_s_fifo"].to_numpy(dtype=np.float64), 1e-9
    )
    r_p95 = np.maximum(merged["p95_wct_s"].to_numpy(dtype=np.float64), 1e-9) / np.maximum(
        merged["p95_wct_s_fifo"].to_numpy(dtype=np.float64), 1e-9
    )

    norm_mean = float(np.exp(np.mean(np.log(r_mean))))
    norm_p95 = float(np.exp(np.mean(np.log(r_p95))))
    loss_l = norm_mean + lam_p95 * norm_p95

    out: Dict[str, float] = {
        "n_scenarios": int(len(merged)),
        "loss_L": loss_l,
        "norm_mean_wct": norm_mean,
        "norm_p95_wct": norm_p95,
        "mean_wct_avg_s": float(merged["mean_wct_s"].mean()),
        "p95_wct_avg_s": float(merged["p95_wct_s"].mean()),
        "p99_wct_avg_s": float(merged["p99_wct_s"].mean()) if "p99_wct_s" in merged else float("nan"),
        "mean_slr": float(merged["mean_slr"].mean()) if "mean_slr" in merged else float("nan"),
        "scaled_slo_req95": float(merged["scaled_slo_req95"].mean()) if "scaled_slo_req95" in merged else float("nan"),
        "gpu_util": float(merged["gpu_utilization"].mean()) if "gpu_utilization" in merged else float("nan"),
        "mean_batch_size": float(merged["mean_batch_size"].mean()) if "mean_batch_size" in merged else float("nan"),
        "mean_kv_util": float(merged["mean_kv_block_util"].mean()) if "mean_kv_block_util" in merged else float("nan"),
        "mean_queue_delay_s": float(merged["mean_queue_delay_s"].mean()) if "mean_queue_delay_s" in merged else float("nan"),
        "p95_queue_delay_s": float(merged["p95_queue_delay_s"].mean()) if "p95_queue_delay_s" in merged else float("nan"),
        "jains_fairness": float(merged["jains_fairness_index"].mean()) if "jains_fairness_index" in merged else float("nan"),
        "max_slowdown": float(merged["max_workflow_slowdown"].mean()) if "max_workflow_slowdown" in merged else float("nan"),
        "mean_overhead_us": float(merged["mean_decision_overhead_us"].mean()) if "mean_decision_overhead_us" in merged else float("nan"),
    }
    return out


def bootstrap_rart_ci(
    df_policy: pd.DataFrame,
    df_fifo: pd.DataFrame,
    lam_p95: float = 1.0,
    n_boot: int = 5000,
    seed: int = 42,
) -> Dict[str, Tuple[float, float, float]]:
    """Compute point estimate and 95% percentile bootstrap CI for (loss_L, norm_mean, norm_p95)."""
    merged = df_policy.merge(
        df_fifo[["scenario_id", "mean_wct_s", "p95_wct_s"]],
        on="scenario_id",
        suffixes=("", "_fifo"),
        how="inner",
    )
    n = len(merged)
    if n == 0:
        nan3 = (float("nan"), float("nan"), float("nan"))
        return {"loss_L": nan3, "norm_mean": nan3, "norm_p95": nan3}

    log_m = np.log(
        np.maximum(merged["mean_wct_s"].to_numpy(dtype=np.float64), 1e-9)
        / np.maximum(merged["mean_wct_s_fifo"].to_numpy(dtype=np.float64), 1e-9)
    )
    log_p = np.log(
        np.maximum(merged["p95_wct_s"].to_numpy(dtype=np.float64), 1e-9)
        / np.maximum(merged["p95_wct_s_fifo"].to_numpy(dtype=np.float64), 1e-9)
    )

    pt_m = float(np.exp(np.mean(log_m)))
    pt_p = float(np.exp(np.mean(log_p)))
    pt_l = pt_m + lam_p95 * pt_p

    if n < 2:
        return {"loss_L": (pt_l, pt_l, pt_l), "norm_mean": (pt_m, pt_m, pt_m), "norm_p95": (pt_p, pt_p, pt_p)}

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    bm = np.exp(np.mean(log_m[idx], axis=1))
    bp = np.exp(np.mean(log_p[idx], axis=1))
    bl = bm + lam_p95 * bp

    return {
        "loss_L": (pt_l, float(np.percentile(bl, 2.5)), float(np.percentile(bl, 97.5))),
        "norm_mean": (pt_m, float(np.percentile(bm, 2.5)), float(np.percentile(bm, 97.5))),
        "norm_p95": (pt_p, float(np.percentile(bp, 2.5)), float(np.percentile(bp, 97.5))),
    }


def paired_wilcoxon_and_wtl(
    df_a: pd.DataFrame,
    df_b: pd.DataFrame,
    df_fifo: Optional[pd.DataFrame] = None,
    tie_tol_rel: float = 0.005,
    lam_p95: float = 1.0,
) -> Dict[str, Any]:
    """Paired Wilcoxon signed-rank test & Win/Tie/Loss comparing Policy A (better=lower) vs Policy B.

    Compares per-scenario composite normalized loss `r_mean + lam_p95 * r_p95` (when `df_fifo` is
    provided) as well as raw `mean_wct_s` and `p95_wct_s`.
    """
    m = df_a[["scenario_id", "mean_wct_s", "p95_wct_s"]].merge(
        df_b[["scenario_id", "mean_wct_s", "p95_wct_s"]],
        on="scenario_id",
        suffixes=("_a", "_b"),
        how="inner",
    )
    if df_fifo is not None:
        m = m.merge(
            df_fifo[["scenario_id", "mean_wct_s", "p95_wct_s"]].rename(
                columns={"mean_wct_s": "mean_wct_s_f", "p95_wct_s": "p95_wct_s_f"}
            ),
            on="scenario_id",
            how="inner",
        )

    n = len(m)
    if n == 0:
        return {"n": 0, "wins": 0, "ties": 0, "losses": 0, "wilcoxon_p": None}

    if df_fifo is not None:
        score_a = (
            np.maximum(m["mean_wct_s_a"].to_numpy(dtype=np.float64), 1e-9)
            / np.maximum(m["mean_wct_s_f"].to_numpy(dtype=np.float64), 1e-9)
            + lam_p95
            * np.maximum(m["p95_wct_s_a"].to_numpy(dtype=np.float64), 1e-9)
            / np.maximum(m["p95_wct_s_f"].to_numpy(dtype=np.float64), 1e-9)
        )
        score_b = (
            np.maximum(m["mean_wct_s_b"].to_numpy(dtype=np.float64), 1e-9)
            / np.maximum(m["mean_wct_s_f"].to_numpy(dtype=np.float64), 1e-9)
            + lam_p95
            * np.maximum(m["p95_wct_s_b"].to_numpy(dtype=np.float64), 1e-9)
            / np.maximum(m["p95_wct_s_f"].to_numpy(dtype=np.float64), 1e-9)
        )
    else:
        score_a = m["mean_wct_s_a"].to_numpy(dtype=np.float64) + lam_p95 * m["p95_wct_s_a"].to_numpy(dtype=np.float64)
        score_b = m["mean_wct_s_b"].to_numpy(dtype=np.float64) + lam_p95 * m["p95_wct_s_b"].to_numpy(dtype=np.float64)

    rel_imp = (score_b - score_a) / np.maximum(score_b, 1e-9)
    wins = int(np.sum(rel_imp > tie_tol_rel))
    losses = int(np.sum(rel_imp < -tie_tol_rel))
    ties = n - wins - losses

    diffs = score_a - score_b
    non_zero = diffs[np.abs(diffs) > 1e-12]
    p_val: Optional[float] = None
    if len(non_zero) >= 5:
        try:
            _, p_raw = wilcoxon(non_zero, alternative="two-sided")
            p_val = float(p_raw) if math.isfinite(float(p_raw)) else None
        except Exception:
            p_val = None

    # Also test Mean WCT and P95 WCT separately
    mean_diff_pct = 100.0 * float(np.median((m["mean_wct_s_b"] - m["mean_wct_s_a"]) / np.maximum(m["mean_wct_s_b"], 1e-9)))
    p95_diff_pct = 100.0 * float(np.median((m["p95_wct_s_b"] - m["p95_wct_s_a"]) / np.maximum(m["p95_wct_s_b"], 1e-9)))

    return {
        "n": n,
        "wins": wins,
        "ties": ties,
        "losses": losses,
        "median_rel_reduction_pct": round(100.0 * float(np.median(rel_imp)), 3),
        "mean_rel_reduction_pct": round(100.0 * float(np.mean(rel_imp)), 3),
        "median_mean_wct_red_pct": round(mean_diff_pct, 3),
        "median_p95_wct_red_pct": round(p95_diff_pct, 3),
        "wilcoxon_p": p_val,
        "sig_0p05": bool(p_val is not None and p_val < 0.05),
        "sig_0p01": bool(p_val is not None and p_val < 0.01),
    }


def format_p_value(p: Optional[float]) -> str:
    if p is None or not math.isfinite(p):
        return "n/a"
    if p < 1e-4:
        return f"{p:.2e} ***"
    if p < 0.01:
        return f"{p:.4f} **"
    if p < 0.05:
        return f"{p:.4f} *"
    return f"{p:.4f} (ns)"
