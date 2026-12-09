"""JSONL WorkflowIR serializer, sanity statistics calculator, and manifest exporter.

Implements Dataset_Benchmark_Resolution.md (§4, B5) and FATE Appendix C.4
(auditable dataset_manifest.json + reproducible simulator_params.json).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from .burstgpt_loader import BurstGPTStats
from .config import (
    CONTINUUM_TOOL_PROFILES,
    RAW_SOURCE_PROVENANCE,
    VIDUR_LLAMA3_8B_SPECS,
    DatasetConfig,
)
from .proxy_calibrator import QuadraticProxyModel
from .schema import WorkflowIR


def compute_empirical_eta(workflows: List[WorkflowIR]) -> Optional[float]:
    """Compute Continuum §4.1 memoryfulness factor eta = -Corr(k, N - k).

    For every workflow i with N_i = len(nodes) >= 2, generates all in-flight step
    observations (k, N_i - k) for k = 1, ..., N_i - 1 and computes the negative
    Pearson correlation between elapsed steps k and remaining steps N_i - k.
    Returns None if variance of k or (N - k) is zero.
    """
    ks: List[int] = []
    rems: List[int] = []
    for wf in workflows:
        n = len(wf.nodes)
        if n < 2:
            continue
        for k in range(1, n):
            ks.append(k)
            rems.append(n - k)

    if len(ks) < 2:
        return None

    k_arr = np.asarray(ks, dtype=np.float64)
    r_arr = np.asarray(rems, dtype=np.float64)
    if float(np.std(k_arr)) < 1e-12 or float(np.std(r_arr)) < 1e-12:
        return None

    corr = float(np.corrcoef(k_arr, r_arr)[0, 1])
    if not np.isfinite(corr):
        return None
    return round(-corr, 6)


def compute_scenario_stats(
    workflows: List[WorkflowIR],
    output_rel_path: str,
) -> Dict[str, Any]:
    """Compute auditable sanity statistics for one WorkflowIR scenario."""
    node_counts = np.asarray([len(wf.nodes) for wf in workflows], dtype=np.int32)
    isolated_wcts = np.asarray(
        [wf.isolated_critical_path_s() for wf in workflows], dtype=np.float64
    )
    all_llm_times: List[float] = []
    all_tool_delays: List[float] = []
    max_total_tokens = 0

    for wf in workflows:
        for node in wf.nodes:
            all_llm_times.append(node.proxy_llm_time_s)
            tot = node.prompt_tokens + node.output_tokens_true
            if tot > max_total_tokens:
                max_total_tokens = tot
        for edge in wf.edges:
            if edge.tool_type != "none":
                all_tool_delays.append(edge.tool_delay_true_s)

    llm_arr = np.asarray(all_llm_times, dtype=np.float64)
    mean_llm = float(np.mean(llm_arr)) if len(llm_arr) > 0 else 0.0

    if all_tool_delays:
        tool_arr = np.asarray(all_tool_delays, dtype=np.float64)
        mean_tool = float(np.mean(tool_arr))
        std_tool = float(np.std(tool_arr))
        max_tool = float(np.max(tool_arr))
        cv_tool = float(std_tool / mean_tool) if mean_tool > 1e-12 else 0.0
        ccr_tool = float(mean_tool / mean_llm) if mean_llm > 1e-12 else 0.0
    else:
        mean_tool = 0.0
        max_tool = 0.0
        cv_tool = 0.0
        ccr_tool = 0.0

    arrivals = [wf.arrival_time_s for wf in workflows]
    span_s = float(max(arrivals) - min(arrivals)) if arrivals else 0.0
    eta = compute_empirical_eta(workflows)

    first = workflows[0]
    return {
        "scenario_id": first.scenario_id,
        "split": first.split,
        "tier": first.tier,
        "source_family": first.source_family,
        "dag_mode": first.dag_mode,
        "scenario_seed": first.metadata.get("scenario_seed"),
        "file": output_rel_path,
        "num_workflows": len(workflows),
        "nodes_min": int(np.min(node_counts)),
        "nodes_median": float(np.median(node_counts)),
        "nodes_max": int(np.max(node_counts)),
        "max_total_tokens_observed": int(max_total_tokens),
        "mean_call_llm_proxy_s": round(mean_llm, 6),
        "mean_edge_tool_delay_s": round(mean_tool, 6),
        "max_tool_delay_observed_s": round(max_tool, 6),
        "actual_ccr_tool": round(ccr_tool, 4),
        "actual_tool_cv": round(cv_tool, 4),
        "empirical_eta": eta,
        "mean_isolated_wct_s": round(float(np.mean(isolated_wcts)), 4),
        "median_isolated_wct_s": round(float(np.median(isolated_wcts)), 4),
        "arrival_span_s": round(span_s, 4),
    }


def write_scenario_jsonl(workflows: List[WorkflowIR], out_file: Path) -> None:
    """Write a scenario's WorkflowIR list as UTF-8 JSON Lines (1 workflow per line)."""
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", encoding="utf-8") as fh:
        for wf in workflows:
            fh.write(json.dumps(wf.to_dict(), ensure_ascii=False) + "\n")


def write_simulator_params(
    config: DatasetConfig,
    proxy: QuadraticProxyModel,
    calib_isolated_wcts: Optional[List[float]] = None,
    out_path: Optional[Path] = None,
) -> Path:
    """Save offline calibrated simulator & scheduler constants to simulator_params.json."""
    target = out_path or (config.output_dir / "simulator_params.json")
    target.parent.mkdir(parents=True, exist_ok=True)

    # H_age (TOPAS Eq. 12 aging scale) calibrated strictly from Calibration workflows.
    # When running partial CLI updates without Calibration workflows, preserve any existing
    # calibrated H_age_s on disk instead of silently resetting to the 10.0s fallback.
    if calib_isolated_wcts:
        h_age_s = round(float(np.median(calib_isolated_wcts)), 4)
        h_age_source = "median_isolated_wct_calibration_set"
    elif target.exists():
        try:
            with target.open("r", encoding="utf-8") as fh:
                prev = json.load(fh)
            prev_sc = prev.get("scheduler_constants", {})
            h_age_s = float(prev_sc.get("H_age_s", 10.0))
            h_age_source = str(
                prev_sc.get("H_age_source", "preserved_from_existing_simulator_params")
            )
        except Exception:
            h_age_s = 10.0
            h_age_source = "topas_default_10s_pending_calibration"
    else:
        h_age_s = 10.0
        h_age_source = "topas_default_10s_pending_calibration"

    payload: Dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "hardware_model_specs": VIDUR_LLAMA3_8B_SPECS,
        "quadratic_proxy": proxy.to_dict(),
        "scheduler_constants": {
            "H_age_s": h_age_s,
            "H_age_source": h_age_source,
            "kappa_ref": config.kappa_ref,
            "epsilon_0": config.epsilon_0,
            "tool_timeout_s": config.tool_timeout_s,
            "max_context_len": config.max_context_len,
            "eta_min_completed_workflows": 30,
            "eta_deadzone_threshold": -0.05,
            "u_struct_frontier_min_tail_count": 5,
            "tau_w_definition": "workflow_arrival_time_a_w",
        },
        "continuum_tool_profiles": {
            name: {
                "mean_s": prof.mean_s,
                "std_s": prof.std_s,
                "cv": round(prof.cv, 4),
                "source": prof.source,
            }
            for name, prof in CONTINUUM_TOOL_PROFILES.items()
        },
    }

    with target.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
    return target


def write_dataset_manifest(
    config: DatasetConfig,
    proxy: QuadraticProxyModel,
    burstgpt_stats: BurstGPTStats,
    wfinstances_audit: Optional[Dict[str, Any]],
    scenario_records: List[Dict[str, Any]],
    out_path: Optional[Path] = None,
    merge_existing: bool = False,
) -> Path:
    """Save complete auditable dataset_manifest.json (FATE Appendix C.4)."""
    target = out_path or (config.output_dir / "dataset_manifest.json")
    target.parent.mkdir(parents=True, exist_ok=True)

    merged_records = list(scenario_records)
    merged_wf_audit = wfinstances_audit
    if merge_existing and target.exists():
        try:
            with target.open("r", encoding="utf-8") as fh:
                prev = json.load(fh)
            by_key: Dict[tuple[str, str], Dict[str, Any]] = {}
            for rec in prev.get("scenarios", []):
                by_key[(str(rec["split"]), str(rec["scenario_id"]))] = rec
            for rec in scenario_records:
                by_key[(str(rec["split"]), str(rec["scenario_id"]))] = rec
            merged_records = [by_key[k] for k in sorted(by_key.keys())]
            if merged_wf_audit is None:
                merged_wf_audit = prev.get("raw_sources", {}).get("wfinstances")
        except Exception:
            pass

    payload: Dict[str, Any] = {
        "manifest_version": "1.1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_provenance": RAW_SOURCE_PROVENANCE,
        "methodology_bounds": {
            "max_context_len": config.max_context_len,
            "max_wf_nodes": config.max_wf_nodes,
            "tool_timeout_s": config.tool_timeout_s,
            "kappa_ref": config.kappa_ref,
            "calib_seed_base": config.calib_seed_base,
            "test_seed_base": config.test_seed_base,
            "workflows_per_scenario": config.workflows_per_scenario,
            "load_levels": list(config.load_levels),
        },
        "quadratic_proxy_summary": proxy.to_dict(),
        "raw_sources": {
            "burstgpt": burstgpt_stats.to_dict(),
            "wfinstances": merged_wf_audit,
        },
        "total_scenarios": len(merged_records),
        "total_workflows": int(sum(r["num_workflows"] for r in merged_records)),
        "scenarios": merged_records,
    }

    with target.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
    return target
