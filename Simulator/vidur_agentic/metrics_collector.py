"""Comprehensive HPC, Workflow, Fairness, and 3-Dim Overhead Metrics Collector.

Implements Methodology_Resolution.md (§4.3, D7, D10) and Plan110.md (§8.7):
  1. End-to-End Workflow: Mean/P50/P95/P99 WCT, Throughput, SLR, Scaled-SLO (Req95/Req99)
  2. HPC Infrastructure (from Vidur core): GPU Utilization, Batch Occupancy,
     KV-Cache Block Utilization (Mean/Max), Preemption Count, Request Queue Delay (Mean/P95)
  3. Fairness / Starvation: Jain's Fairness Index on Normalized Slowdown & Max Slowdown
  4. 3-Dim Overhead (RQ6/H5): Decision Latency (Mean/P95 us/req), Observability Footprint
  5. RART Objective L(S) = NormMeanWCT(S) + lambda * NormP95WCT(S) (Geometric Mean, FATE App. C.2)
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from .config import PolicyConfig
from .simulator_engine import SimulationResult


def compute_run_metrics(
    sim_res: SimulationResult,
    policy_cfg: PolicyConfig,
    scenario_id: str,
) -> Dict[str, Any]:
    """Aggregate complete workflow + HPC + fairness + overhead metrics for one simulation run."""
    wcts: List[float] = []
    slrs: List[float] = []
    arrivals: List[float] = []
    all_q_delays: List[float] = []
    total_preemptions = 0

    for wf in sim_res.workflows:
        arrivals.append(wf.arrival_time_s)
        total_preemptions += wf.total_preemptions
        all_q_delays.extend(wf.request_queue_delays_s)
        if wf.completed_at_s is not None:
            wct = max(0.0, wf.completed_at_s - wf.arrival_time_s)
            wcts.append(wct)
            iso = max(wf.isolated_wct_proxy_s, 1e-6)
            slrs.append(wct / iso)

    if not wcts:
        raise RuntimeError(f"Scenario '{scenario_id}' completed 0 workflows!")
    if len(wcts) != len(sim_res.workflows):
        missing = len(sim_res.workflows) - len(wcts)
        raise RuntimeError(
            f"Scenario '{scenario_id}' completed only {len(wcts)}/{len(sim_res.workflows)} "
            f"workflows ({missing} incomplete — possible DAG deadlock)."
        )

    wct_arr = np.asarray(wcts, dtype=np.float64)
    slr_arr = np.asarray(slrs, dtype=np.float64)
    min_arr = min(arrivals) if arrivals else 0.0
    active_span_s = max(sim_res.makespan_s - min_arr, 1e-6)

    # 1. End-to-End Workflow metrics
    mean_wct = float(np.mean(wct_arr))
    p50_wct = float(np.percentile(wct_arr, 50))
    p95_wct = float(np.percentile(wct_arr, 95))
    p99_wct = float(np.percentile(wct_arr, 99))
    throughput = float(len(wcts) / active_span_s)
    mean_slr = float(np.mean(slr_arr))
    scaled_slo_req95 = float(np.percentile(slr_arr, 95))
    scaled_slo_req99 = float(np.percentile(slr_arr, 99))

    # 2. HPC Infrastructure metrics directly from Vidur
    gpu_util = min(
        1.0,
        float(sim_res.gpu_busy_time_s / max(active_span_s * sim_res.num_replicas, 1e-6)),
    )
    kv_utils: List[float] = []
    batch_occs: List[float] = []
    batch_sizes_all: List[int] = []
    dec_latencies_us: List[float] = []

    for tel in sim_res.replica_telemetries:
        kv_utils.extend(tel["kv_block_utils"])
        max_bs = max(int(tel["max_batch_size"]), 1)
        bs_list = tel["batch_sizes"]
        batch_sizes_all.extend(bs_list)
        batch_occs.extend([b / max_bs for b in bs_list])
        dec_latencies_us.extend(tel["decision_latencies_us"])

    mean_kv_util = float(np.mean(kv_utils)) if kv_utils else 0.0
    max_kv_util = float(np.max(kv_utils)) if kv_utils else 0.0
    mean_batch_occ = float(np.mean(batch_occs)) if batch_occs else 0.0
    mean_batch_size = float(np.mean(batch_sizes_all)) if batch_sizes_all else 0.0

    q_arr = np.asarray(all_q_delays, dtype=np.float64) if all_q_delays else np.zeros(1)
    mean_q_delay = float(np.mean(q_arr))
    p95_q_delay = float(np.percentile(q_arr, 95))

    # 3. Fairness / Starvation (Jain's Fairness Index on Normalized Workflow Slowdown)
    sum_s = float(np.sum(slr_arr))
    sum_s2 = float(np.sum(slr_arr * slr_arr))
    jains_fairness = (
        float((sum_s * sum_s) / (len(slr_arr) * sum_s2)) if sum_s2 > 1e-12 else 1.0
    )
    max_slowdown = float(np.max(slr_arr))

    # 4. Compute Decision Overhead (us/req) & Observability Footprint (RQ6 / H5)
    if dec_latencies_us:
        lat_arr = np.asarray(dec_latencies_us, dtype=np.float64)
        mean_dec_us = float(np.mean(lat_arr))
        p95_dec_us = float(np.percentile(lat_arr, 95))
    else:
        mean_dec_us = 0.0
        p95_dec_us = 0.0

    return {
        "scenario_id": scenario_id,
        "policy_name": policy_cfg.policy_name,
        "num_workflows": len(wcts),
        "num_replicas": sim_res.num_replicas,
        "mean_wct_s": round(mean_wct, 6),
        "p50_wct_s": round(p50_wct, 6),
        "p95_wct_s": round(p95_wct, 6),
        "p99_wct_s": round(p99_wct, 6),
        "workflow_throughput_per_s": round(throughput, 6),
        "mean_slr": round(mean_slr, 6),
        "scaled_slo_req95": round(scaled_slo_req95, 6),
        "scaled_slo_req99": round(scaled_slo_req99, 6),
        "gpu_utilization": round(gpu_util, 6),
        "mean_batch_occupancy": round(mean_batch_occ, 6),
        "mean_batch_size": round(mean_batch_size, 4),
        "mean_kv_block_util": round(mean_kv_util, 6),
        "max_kv_block_util": round(max_kv_util, 6),
        "total_preemptions": int(total_preemptions),
        "mean_queue_delay_s": round(mean_q_delay, 6),
        "p95_queue_delay_s": round(p95_q_delay, 6),
        "jains_fairness_index": round(jains_fairness, 6),
        "max_workflow_slowdown": round(max_slowdown, 6),
        "mean_decision_overhead_us": round(mean_dec_us, 4),
        "p95_decision_overhead_us": round(p95_dec_us, 4),
        "observability_footprint": int(policy_cfg.observability_footprint()),
        "makespan_s": round(sim_res.makespan_s, 4),
        "wall_clock_s": round(sim_res.wall_clock_s, 4),
    }


def compute_rart_objective(
    policy_metrics_by_scenario: Dict[str, Dict[str, Any]],
    fifo_metrics_by_scenario: Dict[str, Dict[str, Any]],
    lam_p95: float = 1.0,
) -> Tuple[float, float, float]:
    """Compute FATE-style Geometric Mean normalized objective (Methodology §4.3, D7).

    Returns (loss_L, norm_mean_wct, norm_p95_wct):
        NormMeanWCT = (prod_m MeanWCT_m(S) / MeanWCT_m(FIFO))^(1/M)
        NormP95WCT  = (prod_m P95WCT_m(S)  / P95WCT_m(FIFO))^(1/M)
        L(S)        = NormMeanWCT + lam_p95 * NormP95WCT
    """
    common = sorted(
        set(policy_metrics_by_scenario.keys()) & set(fifo_metrics_by_scenario.keys())
    )
    if not common:
        raise ValueError("No overlapping scenarios between policy and FIFO reference metrics.")

    log_mean_ratios: List[float] = []
    log_p95_ratios: List[float] = []
    for sid in common:
        p_m = policy_metrics_by_scenario[sid]
        f_m = fifo_metrics_by_scenario[sid]
        r_mean = max(float(p_m["mean_wct_s"]), 1e-9) / max(float(f_m["mean_wct_s"]), 1e-9)
        r_p95 = max(float(p_m["p95_wct_s"]), 1e-9) / max(float(f_m["p95_wct_s"]), 1e-9)
        log_mean_ratios.append(math.log(r_mean))
        log_p95_ratios.append(math.log(r_p95))

    norm_mean = math.exp(sum(log_mean_ratios) / len(log_mean_ratios))
    norm_p95 = math.exp(sum(log_p95_ratios) / len(log_p95_ratios))
    loss = norm_mean + lam_p95 * norm_p95
    return float(loss), float(norm_mean), float(norm_p95)
