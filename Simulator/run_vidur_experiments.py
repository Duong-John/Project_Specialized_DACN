#!/usr/bin/env python3
"""Unified CLI Runner for Phase 3.2: Vidur Agentic Scheduling Experiments.

Executes all experimental stages cleanly inside `Simulator/vidur_venv` and saves
auditable CSV/JSON results strictly into `Results/vidur/Full_DAG/` and
`Results/vidur/Partial_DAG/` per PLAN.md §3.2.

Stages:
  - equivalence : Chặng 1 — 100.00% equivalence gate vs. vanilla Vidur + Zero-Oracle audit
  - step1       : Bước 1  — 6 Baselines on Full DAG (Calibration tuning for B3/B6 + Test)
  - step1_5     : Bước 1.5— Phase A Workload & Feature Characterization (Spearman/Kendall)
  - step2       : Bước 2  — RART Feature Ablation (S_min^Full) + Layer 1 Swap Test + Overhead
  - step3       : Bước 3  — Partial Info & Noise Stress-Test (Full->H2->H1->Frontier -> S_min^Partial)
  - step4       : Bước 4  — Proposed Adaptive Scheduler (S_min^Partial + U-Gating + rho_t, 1x A100)
  - step4_5     : Bước 4.5— HPC Multi-GPU Scalability Sweep (1x / 2x / 4x A100 Push LOR)
  - extensions  : Optional— Layer 2 Tiny MLP (CMA-ES), Pareto Objective (c), TP=4 Llama-3-70B
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
VIDUR_REPO_DIR = SCRIPT_DIR / "vidur"
# Place Simulator/vidur BEFORE Simulator/ so the real `vidur` package
# (`Simulator/vidur/vidur/`) is never shadowed by the outer `Simulator/vidur/` folder.
for p in (str(SCRIPT_DIR), str(VIDUR_REPO_DIR)):
    if p in sys.path:
        sys.path.remove(p)
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(VIDUR_REPO_DIR))

from vidur_agentic.config import (
    DATASET_PROCESSED_DIR,
    RESULTS_VIDUR_DIR,
    ObservationMode,
    PolicyConfig,
    SimulatorParams,
    VidurRuntimeConfig,
)
from vidur_agentic.metrics_collector import compute_rart_objective, compute_run_metrics
from vidur_agentic.observation_wrapper import CandidateFeatures, ObservationWrapper
from vidur_agentic.policies import score_candidates
from vidur_agentic.rart_optimizer import (
    evaluate_policy_across_scenarios,
    tune_family2_rart,
    tune_req_priority,
    tune_tiny_mlp_cmaes,
)
from vidur_agentic.simulator_engine import (
    AgenticSimulator,
    run_equivalence_validation_gate,
)
from vidur_agentic.workflow_manager import WorkflowDAGManager, load_workflows_jsonl


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run Phase 3.2 Vidur Agentic Workflow Scheduling Experiments."
    )
    parser.add_argument(
        "--stage",
        required=True,
        choices=[
            "equivalence",
            "step1",
            "step1_5",
            "step2",
            "step3",
            "step4",
            "step4_5",
            "extensions",
        ],
        help="Experimental stage to run.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,
        help="Number of parallel worker processes (default: 8 for Ryzen 7 9800X3D).",
    )
    parser.add_argument(
        "--rart-trials",
        type=int,
        default=40,
        help="Optuna TPE trials for RART studies (default: 40 for Steps 1-3/extensions; pass 60 for Step 4 Adaptive; --quick overrides to 10).",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Fast smoke-test mode (6 representative scenarios, 50 workflows/scenario, 10 RART trials) to verify pipeline end-to-end.",
    )
    parser.add_argument(
        "--max-workflows",
        type=int,
        default=None,
        help="Optional cap on workflows per scenario (default: 50 when --quick is set, else all 200 workflows).",
    )
    parser.add_argument(
        "--load-multiplier",
        type=float,
        default=14.0,
        help=(
            "Global Continuous Batching load multiplier M_batch on 1x A100 (default: 14.0, "
            "calibrated to match B / gamma(B) for batch_size_cap=16 so rho_real aligns with "
            "rho in {0.4, 0.7, 0.9}; Step 4.5 weak-scales linearly as M_batch * num_gpus). "
            "Set 1.0 for unscaled batch-1 serial arrival rates."
        ),
    )
    parser.add_argument(
        "--batch-size-cap",
        type=int,
        default=16,
        help=(
            "SarathiSchedulerConfig `batch_size_cap` (max concurrent running sequences per GPU "
            "for interactive TBT-SLO serving, default: 16; set 128 for Vidur raw max cap)."
        ),
    )
    parser.add_argument(
        "--features",
        nargs="+",
        default=None,
        help="Optional manual override for active features in Step 4 / 4.5 (e.g., --features C P R W).",
    )
    parser.add_argument(
        "--include-70b",
        action="store_true",
        help="In `--stage extensions`, also run optional 4x A100 TP=4 Meta-Llama-3-70B sweep.",
    )
    parser.add_argument(
        "--load-multiplier-70b",
        type=float,
        default=4.5,
        help=(
            "Arrival rate multiplier for optional 4x A100 TP=4 Meta-Llama-3-70B sweep "
            "(default: 4.5, scaled down from 8B 14.0x to avoid 100%% queue collapse)."
        ),
    )
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=DATASET_PROCESSED_DIR,
        help="Path to Phase 3.1 Dataset/processed directory.",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=RESULTS_VIDUR_DIR,
        help="Root output directory (default: Results/vidur).",
    )
    return parser.parse_args()


def _save_json(payload: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _policy_cfg_from_dict(d: Dict[str, Any]) -> PolicyConfig:
    return PolicyConfig(
        policy_name=d["policy_name"],
        active_features=tuple(d.get("active_features", ("C", "D", "P", "R", "W"))),
        w_low=dict(d.get("w_low", {})),
        w_high=dict(d.get("w_high", {})),
        lambda_u=dict(d.get("lambda_u", {})),
        theta_w=float(d.get("theta_w", 0.5)),
        theta_req=float(d.get("theta_req", 0.5)),
        autellix_beta=float(d.get("autellix_beta", 2.0)),
        use_u_gating=bool(d.get("use_u_gating", False)),
        use_load_adaptation=bool(d.get("use_load_adaptation", False)),
        use_p_eta_flip=bool(d.get("use_p_eta_flip", True)),
        c_variant=str(d.get("c_variant", "canonical")),
        w_variant=str(d.get("w_variant", "wf_log")),
        mlp_hidden_dim=int(d.get("mlp_hidden_dim", 8)),
    )


def discover_scenarios(
    dataset_dir: Path,
    split: str,
    quick: bool = False,
    for_calibration_tuning: bool = False,
) -> Dict[str, Path]:
    """Load scenario_id -> jsonl Path mapping from Phase 3.1 dataset_manifest.json."""
    manifest = _load_json(dataset_dir / "dataset_manifest.json")
    by_tier: Dict[str, List[Tuple[str, Path]]] = {
        "tier1_parametric": [],
        "tier2_real_lifted": [],
        "tier3_dynamic_agentic": [],
    }
    for rec in manifest["scenarios"]:
        if rec["split"] != split:
            continue
        tier = rec["tier"]
        if tier in by_tier:
            by_tier[tier].append((rec["scenario_id"], dataset_dir / rec["file"]))

    selected: Dict[str, Path] = {}
    if quick:
        # 2 balanced representative scenarios per tier (6 total)
        for tier_items in by_tier.values():
            if not tier_items:
                continue
            picks = [tier_items[0], tier_items[-1]] if len(tier_items) > 1 else [tier_items[0]]
            for sid, p in picks:
                selected[sid] = p
        return selected

    if for_calibration_tuning:
        # 18 ultra-balanced Calibration scenarios spanning ALL 3 tiers, deep & wide topologies,
        # all 3 loads (0.4, 0.7, 0.9), low & high CV, and both ReAct regimes (eta>0 & eta<-0.05)
        t1 = by_tier["tier1_parametric"]
        for sid, p in t1[::2]:  # 6 scenarios covering alpha in {0.5,2.0}, CV in {0.5,2.0}, all 3 loads
            selected[sid] = p
        t2 = by_tier["tier2_real_lifted"]
        for fam_idx in range(min(6, len(t2) // 3)):
            sid, p = t2[fam_idx * 3 + (fam_idx % 3)]  # All 6 WfInstances families across all 3 loads
            selected[sid] = p
        t3_map = dict(by_tier["tier3_dynamic_agentic"])
        preferred_t3 = [
            "t3_helium_map_reduce_rho0p7",
            "t3_helium_reflection_rho0p7",
            "t3_react_memoryful_rho0p7",
            "t3_react_memoryless_rho0p7",
            "t3_lats_tree_rho0p4",
            "t3_lats_tree_rho0p9",
        ]
        for sid in preferred_t3:
            if sid in t3_map:
                selected[sid] = t3_map[sid]
        return selected

    for tier_items in by_tier.values():
        for sid, p in tier_items:
            selected[sid] = p
    return selected


def _effective_max_workflows(args: argparse.Namespace) -> Optional[int]:
    """Resolve workflow cap per scenario: explicit flag > 50 in --quick > None (all 200)."""
    if args.max_workflows is not None:
        return int(args.max_workflows)
    if args.quick:
        return 50
    return None


def _build_synthetic_dag_workflow(wf_idx: int, num_nodes: int) -> Dict[str, Any]:
    """Build a deterministic layered fork-join WorkflowIR with exact size `num_nodes` for RQ6 microbenchmark."""
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []
    parents_map: Dict[str, List[str]] = {f"n{i}": [] for i in range(num_nodes)}

    # Layered fork-join DAG: width = 4 per layer, guaranteed acyclic with rich edges
    width = min(4, max(2, num_nodes // 4)) if num_nodes >= 8 else 2
    for i in range(1, num_nodes):
        dst = f"n{i}"
        layer = (i - 1) // width
        if layer == 0:
            src_indices = [0]
        else:
            prev_start = 1 + (layer - 1) * width
            prev_end = min(i, prev_start + width)
            # Connect to 1 or 2 parents in previous layer
            p1 = prev_start + ((i - 1) % max(1, prev_end - prev_start))
            src_indices = [p1]
            if (i % 3 == 0) and (p1 + 1 < prev_end):
                src_indices.append(p1 + 1)

        for s_idx in src_indices:
            src = f"n{s_idx}"
            parents_map[dst].append(src)
            has_tool = (i % 4 == 0)
            edges.append(
                {
                    "src": src,
                    "dst": dst,
                    "branch_semantics": "AND",
                    "branch_prob": 1.0,
                    "tool_type": "api_search" if has_tool else "none",
                    "tool_delay_true_s": 0.45 if has_tool else 0.0,
                }
            )

    for i in range(num_nodes):
        nid = f"n{i}"
        nodes.append(
            {
                "node_id": nid,
                "prompt_tokens": 384 + (i % 4) * 128,
                "output_tokens_true": 96 + (i % 3) * 32,
                "parents": parents_map[nid],
                "join_semantics": "AND",
                "retry_prob": 0.1 if (i % 5 == 0) else 0.0,
                "max_retries": 2 if (i % 5 == 0) else 0,
            }
        )

    return {
        "workflow_id": f"bench_v{num_nodes}_wf{wf_idx}",
        "scenario_id": f"microbench_v{num_nodes}",
        "tier": "microbenchmark",
        "source_family": "bench_dag",
        "dag_mode": "full",
        "arrival_time_s": 0.0,
        "nodes": nodes,
        "edges": edges,
    }


def run_uncached_overhead_microbenchmark(
    sim_params: SimulatorParams,
    dag_sizes: Tuple[int, ...] = (4, 8, 16, 32, 64),
    queue_sizes: Tuple[int, ...] = (4, 16, 32),
    reps: int = 100,
) -> Dict[str, Any]:
    """RQ6 / H5: Measure uncached per-update DAG recomputation & scoring latency (`use_event_cache=False`).

    Complements the cached Amortized Online Overhead recorded during Vidur simulation so the
    thesis reports BOTH:
      1. True O(|V|+|E|) uncached DAG feature extraction + scoring cost across v in {4..64}, |R_t| in {4,16,32}
      2. Amortized Online Overhead under event-driven DAG memoization in production serving.
    """
    bench_policies: Dict[str, PolicyConfig] = {
        "sjf": PolicyConfig("sjf"),
        "heft": PolicyConfig("heft"),
        "s_min_adaptive": PolicyConfig(
            policy_name="family2",
            active_features=("C", "P", "R", "W"),
            w_low={"C": 1.0, "P": 0.5, "R": 1.0},
            w_high={"C": 1.2, "P": 0.8, "R": 1.5},
            lambda_u={"C": 1.0, "R": 1.0},
            theta_w=0.8,
            use_u_gating=True,
            use_load_adaptation=True,
        ),
        "full_state_rart": PolicyConfig(
            policy_name="family2",
            active_features=("C", "D", "P", "R", "W"),
            w_low={"C": 1.0, "D": 0.5, "P": 0.5, "R": 1.0},
            w_high={"C": 1.0, "D": 0.5, "P": 0.5, "R": 1.0},
            theta_w=0.8,
        ),
    }

    records: List[Dict[str, Any]] = []
    for obs_name in ("full", "partial_h1"):
        obs_mode = ObservationMode(obs_name, "none", 0.0)
        for v in dag_sizes:
            max_q = max(queue_sizes)
            raw_wfs = [_build_synthetic_dag_workflow(i, v) for i in range(max_q)]
            dag_mgr = WorkflowDAGManager(raw_wfs, sim_params, obs_mode, realization_seed=2026)
            obs_wrap = ObservationWrapper(
                dag_mgr, sim_params, obs_mode, use_event_cache=False
            )
            # Warm online statistics past cold-start so full online lookup paths execute
            for k in range(40):
                obs_wrap.on_tool_observed("api_search", 0.35 + 0.01 * (k % 10))
                obs_wrap.wf_history.record_completed_workflow("bench_dag", v)

            dummy_reqs: List[Any] = []
            for idx, raw in enumerate(raw_wfs):
                req_id = idx + 1
                dag_mgr.register_vidur_request(req_id, raw["workflow_id"], "n0", 0)
                dummy_reqs.append(SimpleNamespace(id=req_id, arrived_at=0.0))

            for q_len in queue_sizes:
                req_slice = dummy_reqs[:q_len]
                for plbl, pcfg in bench_policies.items():
                    # 5 warm-up calls before timing
                    for _ in range(5):
                        f_warm = obs_wrap.extract_batch_features(req_slice, 1.0, pcfg)
                        score_candidates(f_warm, 0.5, pcfg, sim_params)

                    totals_us: List[float] = []
                    for _ in range(reps):
                        t0 = time.perf_counter_ns()
                        feats = obs_wrap.extract_batch_features(req_slice, 1.0, pcfg)
                        scores = score_candidates(feats, 0.5, pcfg, sim_params)
                        _ = sorted(
                            zip(scores, req_slice),
                            key=lambda item: (-item[0], item[1].arrived_at, item[1].id),
                        )
                        totals_us.append((time.perf_counter_ns() - t0) / 1000.0)

                    arr = np.asarray(totals_us, dtype=np.float64)
                    records.append(
                        {
                            "obs_mode": obs_name,
                            "dag_nodes_v": v,
                            "queue_size_R": q_len,
                            "policy": plbl,
                            "reps": reps,
                            "mean_total_decision_us": round(float(np.mean(arr)), 3),
                            "p95_total_decision_us": round(float(np.percentile(arr, 95)), 3),
                            "mean_per_req_us": round(float(np.mean(arr)) / q_len, 3),
                            "p95_per_req_us": round(float(np.percentile(arr, 95)) / q_len, 3),
                        }
                    )

    return {
        "note": "Uncached per-update DAG recomputation + scoring latency (use_event_cache=False) for RQ6/H5.",
        "dag_sizes": list(dag_sizes),
        "queue_sizes": list(queue_sizes),
        "reps_per_cell": reps,
        "records": records,
    }


def run_load_calibration_probe(
    dataset_dir: Path,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
    multipliers: Tuple[float, ...] = (1.0, 4.0, 6.0, 8.0, 10.0),
    max_workflows: int = 50,
    workers: int = 8,
) -> Dict[str, Any]:
    """Calibration-only probe measuring A100 Continuous Batching saturation vs. M_batch (0% Test leakage)."""
    calib_all = discover_scenarios(dataset_dir, "calibration", quick=False)
    probe_scens: Dict[str, Path] = {}
    for prefix in ("t1_", "t2_", "t3_"):
        for sid, p in sorted(calib_all.items()):
            if sid.startswith(prefix) and sid.endswith("_rho0p9"):
                probe_scens[sid] = p
                break
    if not probe_scens:
        return {"probe_scenarios": [], "records": []}

    obs_full = ObservationMode("full", "none", 0.0)
    fifo_cfg = PolicyConfig("fifo")
    records: List[Dict[str, Any]] = []

    with ProcessPoolExecutor(max_workers=min(workers, len(probe_scens))) as pool:
        for mult in multipliers:
            m_res = evaluate_policy_across_scenarios(
                probe_scens,
                sim_params,
                runtime_cfg,
                obs_full,
                fifo_cfg,
                arrival_rate_scale=float(mult),
                executor=pool,
                max_workflows=max_workflows,
            )
            for sid, rec in sorted(m_res.items()):
                records.append(
                    {
                        "load_multiplier": float(mult),
                        "scenario_id": sid,
                        "gpu_utilization": rec["gpu_utilization"],
                        "mean_batch_size": rec["mean_batch_size"],
                        "mean_kv_block_util": rec["mean_kv_block_util"],
                        "max_kv_block_util": rec["max_kv_block_util"],
                        "mean_queue_delay_s": rec["mean_queue_delay_s"],
                        "p95_queue_delay_s": rec["p95_queue_delay_s"],
                        "mean_wct_s": rec["mean_wct_s"],
                        "total_preemptions": rec["total_preemptions"],
                    }
                )

    return {
        "note": (
            "Calibration-split-only FIFO saturation probe across M_batch multipliers on 1x A100 "
            "(Llama-3-8B, Sarathi Continuous Batching). Zero Test-split leakage."
        ),
        "probe_scenarios": sorted(probe_scens.keys()),
        "max_workflows": max_workflows,
        "multipliers": [float(m) for m in multipliers],
        "records": records,
    }


def _write_metrics_table(
    rows: List[Dict[str, Any]],
    out_csv: Path,
) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out_csv, index=False)


# =============================================================================
# STAGE IMPLEMENTATIONS
# =============================================================================


def stage_equivalence(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Chặng 1: Equivalence Validation Gate (100.00% match vs. vanilla Vidur) + speed benchmark."""
    print("[Chặng 1] Running Equivalence Validation Gate & Zero-Oracle-Leakage Audit...")
    gate = run_equivalence_validation_gate(
        sim_params=sim_params,
        runtime_cfg=runtime_cfg,
        num_flat_requests=100,
    )

    # Benchmark 1 realistic Tier-1 200-workflow scenario at operating load M_batch (with event cache)
    calib_scens = discover_scenarios(args.dataset_dir, "calibration", quick=True)
    bench_sid, bench_path = next(iter(calib_scens.items()))
    raw_wfs = load_workflows_jsonl(bench_path)
    sim = AgenticSimulator(
        raw_workflows=raw_wfs,
        sim_params=sim_params,
        runtime_cfg=runtime_cfg,
        obs_mode=ObservationMode("full"),
        policy_cfg=PolicyConfig(policy_name="family2"),
        arrival_rate_scale=float(args.load_multiplier),
    )
    res = sim.run()
    bench_metrics = compute_run_metrics(res, PolicyConfig(policy_name="family2"), bench_sid)

    print("  -> Running RQ6 Uncached DAG Recomputation Microbenchmark (use_event_cache=False)...", flush=True)
    uncached_bench = run_uncached_overhead_microbenchmark(sim_params=sim_params, reps=60)

    print(
        f"  -> Running Calibration-only Continuous Batching Load Probe "
        f"(batch_size_cap={runtime_cfg.batch_size_cap}, M in {{1, 8, 12, 14, 16}})...",
        flush=True,
    )
    load_probe = run_load_calibration_probe(
        dataset_dir=args.dataset_dir,
        sim_params=sim_params,
        runtime_cfg=runtime_cfg,
        multipliers=(1.0, 8.0, 12.0, 14.0, 16.0),
        max_workflows=50,
        workers=args.workers,
    )

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "default_load_multiplier": float(args.load_multiplier),
        "batch_size_cap": int(runtime_cfg.batch_size_cap),
        "validation_gate": gate,
        "speed_benchmark": {
            "scenario_id": bench_sid,
            "load_multiplier": float(args.load_multiplier),
            "num_workflows": bench_metrics["num_workflows"],
            "wall_clock_s": bench_metrics["wall_clock_s"],
            "amortized_online_overhead_us": bench_metrics["mean_decision_overhead_us"],
            "mean_wct_s": bench_metrics["mean_wct_s"],
            "gpu_utilization": bench_metrics["gpu_utilization"],
        },
        "continuous_batching_load_probe": load_probe,
        "uncached_overhead_microbenchmark": uncached_bench,
    }
    out_path = args.results_dir / "Full_DAG" / "equivalence_check.json"
    _save_json(report, out_path)

    print(f"  Equivalence Passed         : {gate['equivalence_passed']} (max diffs: {gate['max_abs_diffs']})")
    print(f"  Zero-Oracle-Leakage Passed : {gate['zero_oracle_leakage_passed']}")
    print(f"  Benchmark 200-wf Wall Time : {bench_metrics['wall_clock_s']:.3f}s (amortized overhead: {bench_metrics['mean_decision_overhead_us']:.2f} us/req)")
    if load_probe["records"]:
        print("  Calibration Load Probe (FIFO on rho=0.9 Calibration scenarios, 50 wfs):")
        for r in load_probe["records"]:
            print(
                f"    M={r['load_multiplier']:4.1f}x | {r['scenario_id']:<30s} | "
                f"GPU={r['gpu_utilization']*100:5.1f}% | BS={r['mean_batch_size']:5.1f} | "
                f"maxKV={r['max_kv_block_util']*100:5.1f}% | qDelay={r['mean_queue_delay_s']:6.2f}s | "
                f"preempt={r['total_preemptions']}"
            )
    print(f"  Saved report to            : {out_path}")


def stage_step1_baselines(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 1: Tune Baseline 3 & Baseline 6 on Calibration, evaluate all 6 Baselines on Full DAG Test."""
    out_dir = args.results_dir / "Full_DAG" / "step1_baselines"
    obs_full = ObservationMode("full", "none", 0.0)
    trials = 10 if args.quick else args.rart_trials
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)

    calib_scens = discover_scenarios(
        args.dataset_dir, "calibration", quick=args.quick, for_calibration_tuning=True
    )
    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)

    print(
        f"[Bước 1] Running 6 Baselines (Calib={len(calib_scens)}, Test={len(test_scens)}, "
        f"max_wfs={max_wfs or 'all'}, M_batch={load_mult}x, trials={trials}, workers={args.workers})...",
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        print("  -> Evaluating FIFO reference on Calibration...", flush=True)
        fifo_calib = evaluate_policy_across_scenarios(
            calib_scens, sim_params, runtime_cfg, obs_full, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        print("  -> RART-tuning Baseline 3 (Req-Priority, 1 param) on Calibration...", flush=True)
        b3_res = tune_req_priority(
            calib_scens, fifo_calib, sim_params, runtime_cfg, obs_full,
            n_trials=min(25, trials), arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        print("  -> RART-tuning Baseline 6 (Full-State {C,D,P,R,W}) on Calibration...", flush=True)
        b6_res = tune_family2_rart(
            study_name="baseline6_full_state",
            active_features=("C", "D", "P", "R", "W"),
            calib_scenarios=calib_scens,
            fifo_calib_metrics=fifo_calib,
            sim_params=sim_params,
            runtime_cfg=runtime_cfg,
            obs_mode=obs_full,
            n_trials=trials,
            arrival_rate_scale=load_mult,
            executor=pool,
            max_workflows=max_wfs,
        )

        baselines: Dict[str, PolicyConfig] = {
            "fifo": PolicyConfig("fifo"),
            "sjf": PolicyConfig("sjf"),
            "req_priority": b3_res.best_policy_cfg,
            "autellix": PolicyConfig("autellix"),
            "heft": PolicyConfig("heft"),
            "full_state_rart": b6_res.best_policy_cfg,
        }
        _save_json(
            {k: v.to_dict() for k, v in baselines.items()},
            out_dir / "tuned_baselines.json",
        )

        all_rows: List[Dict[str, Any]] = []
        test_by_policy: Dict[str, Dict[str, Dict[str, Any]]] = {}
        for label, pcfg in baselines.items():
            t0 = time.perf_counter()
            print(f"  -> Evaluating '{label}' on Unseen Test Set ({len(test_scens)} scenarios)...", flush=True)
            m = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_full, pcfg,
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            print(f"     done '{label}' in {time.perf_counter() - t0:.1f}s", flush=True)
            test_by_policy[label] = m
            for sid, rec in sorted(m.items()):
                row = dict(rec)
                row["policy_label"] = label
                all_rows.append(row)

    summary: Dict[str, Any] = {}
    fifo_test = test_by_policy["fifo"]
    for label, m in test_by_policy.items():
        loss, nm, np95 = compute_rart_objective(m, fifo_test, lam_p95=1.0)
        summary[label] = {
            "loss_L": round(loss, 6),
            "norm_mean_wct": round(nm, 6),
            "norm_p95_wct": round(np95, 6),
            "mean_wct_avg_s": round(float(np.mean([v["mean_wct_s"] for v in m.values()])), 4),
            "p95_wct_avg_s": round(float(np.mean([v["p95_wct_s"] for v in m.values()])), 4),
            "p99_wct_avg_s": round(float(np.mean([v["p99_wct_s"] for v in m.values()])), 4),
            "mean_gpu_util": round(float(np.mean([v["gpu_utilization"] for v in m.values()])), 4),
            "mean_jains_fairness": round(float(np.mean([v["jains_fairness_index"] for v in m.values()])), 4),
            "mean_overhead_us": round(float(np.mean([v["mean_decision_overhead_us"] for v in m.values()])), 4),
        }

    _write_metrics_table(all_rows, out_dir / "metrics_per_scenario.csv")
    _save_json(
        {
            "load_multiplier": load_mult,
            "batch_size_cap": int(runtime_cfg.batch_size_cap),
            "summary": summary,
            "num_test_scenarios": len(test_scens),
        },
        out_dir / "summary.json",
    )
    print(f"[Bước 1] Done! Saved results to {out_dir}")


def stage_step1_5_characterization(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 1.5 (Phase A): Spearman/Kendall rank correlation between 6 workflow features & WCT."""
    from scipy.stats import kendalltau, spearmanr

    out_dir = args.results_dir / "Full_DAG" / "step1_5_characterization"
    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)
    obs_full = ObservationMode("full", "none", 0.0)
    fifo_cfg = PolicyConfig("fifo")

    print(
        f"[Bước 1.5 - Phase A] Characterizing workflow features on {len(test_scens)} scenarios "
        f"(max_wfs={max_wfs or 'all'}, M_batch={load_mult}x)...",
        flush=True,
    )
    wf_feature_rows: List[Dict[str, Any]] = []

    for idx, (sid, path) in enumerate(sorted(test_scens.items()), start=1):
        raw_wfs = load_workflows_jsonl(path)
        if max_wfs is not None and len(raw_wfs) > max_wfs:
            raw_wfs = raw_wfs[:max_wfs]
        per_wf_feats: Dict[str, List[CandidateFeatures]] = {}
        print(f"  -> [{idx}/{len(test_scens)}] {sid} ({len(raw_wfs)} wfs)...", flush=True)

        def _record_cb(feat: CandidateFeatures, _rho: float) -> None:
            per_wf_feats.setdefault(feat.workflow_id, []).append(feat)

        sim = AgenticSimulator(
            raw_workflows=raw_wfs,
            sim_params=sim_params,
            runtime_cfg=runtime_cfg,
            obs_mode=obs_full,
            policy_cfg=fifo_cfg,
            arrival_rate_scale=load_mult,
            characterization_callback=_record_cb,
        )
        res = sim.run()
        for wf in res.workflows:
            if wf.completed_at_s is None:
                continue
            flist = per_wf_feats.get(wf.workflow_id, [])
            if not flist:
                continue
            wf_feature_rows.append(
                {
                    "scenario_id": sid,
                    "tier": wf.tier,
                    "source_family": wf.source_family,
                    "wct_s": wf.completed_at_s - wf.arrival_time_s,
                    "C": float(np.mean([f.criticality for f in flist])),
                    "D": float(np.mean([f.downstream_impact for f in flist])),
                    "P": float(np.mean([f.progress for f in flist])),
                    "R": float(np.mean([f.remaining_work for f in flist])),
                    "W": float(np.mean([f.waiting_time for f in flist])),
                    "U": float(np.mean([f.uncertainty for f in flist])),
                }
            )

    df = pd.DataFrame(wf_feature_rows)
    corr_summary: Dict[str, Any] = {"overall": {}, "by_tier": {}}

    for feat in ("C", "D", "P", "R", "W", "U"):
        sp_r, sp_p = spearmanr(df[feat], df["wct_s"])
        kt_r, kt_p = kendalltau(df[feat], df["wct_s"])
        corr_summary["overall"][feat] = {
            "spearman_r": None if not np.isfinite(sp_r) else round(float(sp_r), 6),
            "spearman_p": None if not np.isfinite(sp_p) else float(sp_p),
            "kendall_tau": None if not np.isfinite(kt_r) else round(float(kt_r), 6),
            "kendall_p": None if not np.isfinite(kt_p) else float(kt_p),
        }

    for tier_name, sub_df in df.groupby("tier"):
        corr_summary["by_tier"][str(tier_name)] = {}
        for feat in ("C", "D", "P", "R", "W", "U"):
            sp_r, _ = spearmanr(sub_df[feat], sub_df["wct_s"])
            kt_r, _ = kendalltau(sub_df[feat], sub_df["wct_s"])
            corr_summary["by_tier"][str(tier_name)][feat] = {
                "spearman_r": None if not np.isfinite(sp_r) else round(float(sp_r), 6),
                "kendall_tau": None if not np.isfinite(kt_r) else round(float(kt_r), 6),
            }

    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / "workflow_feature_samples.csv", index=False)
    _save_json(corr_summary, out_dir / "correlations_summary.json")
    print(f"[Bước 1.5] Done! Saved correlations to {out_dir}")


def stage_step2_ablation(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 2 (Phase B): RART Feature Ablation -> S_min^Full + Layer 1 Swap Test + Overhead."""
    out_dir = args.results_dir / "Full_DAG" / "step2_ablation_rart"
    obs_full = ObservationMode("full", "none", 0.0)
    trials = 10 if args.quick else args.rart_trials
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)

    calib_scens = discover_scenarios(
        args.dataset_dir, "calibration", quick=args.quick, for_calibration_tuning=True
    )
    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)
    all_5 = ("C", "D", "P", "R", "W")

    print(
        f"[Bước 2] Running RART Ablation + Layer 1 Swap Test "
        f"(trials={trials}, max_wfs={max_wfs or 'all'}, M_batch={load_mult}x, workers={args.workers})...",
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fifo_calib = evaluate_policy_across_scenarios(
            calib_scens, sim_params, runtime_cfg, obs_full, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        fifo_test = evaluate_policy_across_scenarios(
            test_scens, sim_params, runtime_cfg, obs_full, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )

        ablation_records: List[Dict[str, Any]] = []
        all_test_rows: List[Dict[str, Any]] = []
        # Exact in-stage deduplication cache: (sorted_feats, c_var, w_var) -> previous result
        # Guarantees 100% identical n_trials / load_multiplier / batch_size_cap / scenarios
        evaluated_cache: Dict[
            Tuple[Tuple[str, ...], str, str],
            Tuple[PolicyConfig, float, float, float, Dict[str, Any], Dict[str, Dict[str, Any]]],
        ] = {}

        def _tune_and_eval(
            label: str,
            feats: Tuple[str, ...],
            c_var: str = "canonical",
            w_var: str = "wf_log",
        ) -> Tuple[PolicyConfig, float, float, float]:
            cache_key = (tuple(sorted(feats)), c_var, w_var)
            if cache_key in evaluated_cache:
                prev_cfg, prev_closs, prev_tloss, prev_tnm, prev_rec, prev_test_m = evaluated_cache[
                    cache_key
                ]
                print(
                    f"  -> RART [{label}] reusing exact in-stage result from [{prev_rec['label']}] "
                    f"for features={cache_key[0]} (100% identical subset & budget).",
                    flush=True,
                )
                dup_rec = dict(prev_rec)
                dup_rec["label"] = label
                dup_rec["reused_from"] = prev_rec["label"]
                ablation_records.append(dup_rec)
                for sid, rec in sorted(prev_test_m.items()):
                    r = dict(rec)
                    r["policy_label"] = label
                    all_test_rows.append(r)
                return prev_cfg, prev_closs, prev_tloss, prev_tnm

            if len(feats) == 1:
                # Exact 1-trial monotone shortcut: any single positive weight w_f > 0 (or theta_w > 0)
                # yields the identical strict queue order under Family-2 without U-gating / rho_t.
                f0 = feats[0]
                print(
                    f"  -> RART [{label}] features={feats} (C={c_var}, W={w_var}) "
                    f"[1-trial exact monotone shortcut]...",
                    flush=True,
                )
                best_cfg = PolicyConfig(
                    policy_name="family2",
                    active_features=feats,
                    w_low={f0: 1.0} if f0 != "W" else {},
                    w_high={f0: 1.0} if f0 != "W" else {},
                    theta_w=1.0 if f0 == "W" else 0.0,
                    use_u_gating=False,
                    use_load_adaptation=False,
                    use_p_eta_flip=True,
                    c_variant=c_var,
                    w_variant=w_var,
                )
                calib_m = evaluate_policy_across_scenarios(
                    calib_scens, sim_params, runtime_cfg, obs_full, best_cfg,
                    arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
                )
                best_calib_loss, _, _ = compute_rart_objective(calib_m, fifo_calib, lam_p95=1.0)
            else:
                print(f"  -> RART [{label}] features={feats} (C={c_var}, W={w_var})...", flush=True)
                res = tune_family2_rart(
                    study_name=label,
                    active_features=feats,
                    calib_scenarios=calib_scens,
                    fifo_calib_metrics=fifo_calib,
                    sim_params=sim_params,
                    runtime_cfg=runtime_cfg,
                    obs_mode=obs_full,
                    c_variant=c_var,
                    w_variant=w_var,
                    n_trials=trials,
                    arrival_rate_scale=load_mult,
                    executor=pool,
                    max_workflows=max_wfs,
                )
                best_cfg = res.best_policy_cfg
                best_calib_loss = res.best_loss

            test_m = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_full, best_cfg,
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            t_loss, t_nm, t_np95 = compute_rart_objective(test_m, fifo_test, lam_p95=1.0)
            mean_ov = float(np.mean([v["mean_decision_overhead_us"] for v in test_m.values()]))
            p95_ov = float(np.mean([v["p95_decision_overhead_us"] for v in test_m.values()]))
            rec_entry = {
                "label": label,
                "features": list(feats),
                "c_variant": c_var,
                "w_variant": w_var,
                "calib_loss": round(best_calib_loss, 6),
                "test_loss": round(t_loss, 6),
                "test_norm_mean_wct": round(t_nm, 6),
                "test_norm_p95_wct": round(t_np95, 6),
                "mean_decision_overhead_us": round(mean_ov, 4),
                "p95_decision_overhead_us": round(p95_ov, 4),
                "observability_footprint": best_cfg.observability_footprint(),
                "best_policy_cfg": best_cfg.to_dict(),
            }
            ablation_records.append(rec_entry)
            for sid, rec in sorted(test_m.items()):
                r = dict(rec)
                r["policy_label"] = label
                all_test_rows.append(r)
            evaluated_cache[cache_key] = (
                best_cfg,
                best_calib_loss,
                t_loss,
                t_nm,
                rec_entry,
                test_m,
            )
            return best_cfg, best_calib_loss, t_loss, t_nm

        # 1. Full-State reference
        full_cfg, full_calib_loss, full_test_loss, _ = _tune_and_eval("full_5", all_5)
        fifo_loss = 2.0  # By definition NormMean=1.0 + 1.0 * NormP95=1.0
        full_gain = max(fifo_loss - full_calib_loss, 1e-6)

        # 2. Single-feature RART (5 subsets)
        single_losses: Dict[str, Tuple[PolicyConfig, float]] = {}
        for f in all_5:
            cfg, c_loss, _, _ = _tune_and_eval(f"single_{f}", (f,))
            single_losses[f] = (cfg, c_loss)

        # 3. Leave-One-Out RART (5 subsets of size 4)
        for drop_f in all_5:
            sub = tuple(x for x in all_5 if x != drop_f)
            _tune_and_eval(f"loo_no_{drop_f}", sub)

        # 4. Greedy Forward Selection -> lock S_min^Full (>= 95% of Full-State gain over FIFO)
        best_f1 = min(single_losses.keys(), key=lambda f: single_losses[f][1])
        selected_feats: List[str] = [best_f1]
        cur_cfg, cur_loss = single_losses[best_f1]

        while len(selected_feats) < len(all_5):
            achieved_frac = (fifo_loss - cur_loss) / full_gain
            if achieved_frac >= 0.95:
                break
            rem = [f for f in all_5 if f not in selected_feats]
            best_next_f = None
            best_next_loss = cur_loss
            best_next_cfg = cur_cfg
            for cand_f in rem:
                cand_tuple = tuple(sorted(selected_feats + [cand_f]))
                lbl = "fwd_" + "_".join(cand_tuple)
                cfg, c_loss, _, _ = _tune_and_eval(lbl, cand_tuple)
                if c_loss < best_next_loss:
                    best_next_loss = c_loss
                    best_next_f = cand_f
                    best_next_cfg = cfg
            if best_next_f is None:
                break
            selected_feats.append(best_next_f)
            cur_loss = best_next_loss
            cur_cfg = best_next_cfg

        s_min_full = tuple(sorted(selected_feats))
        print(f"  => Locked S_min^Full = {s_min_full} (calib_loss={cur_loss:.5f} vs full={full_calib_loss:.5f})")

        # 5. Defense Layer 1: Targeted Swap Tests for C (depth, float) and W (call_wait, linear_add)
        _tune_and_eval("swap_C_depth", all_5, c_var="depth", w_var="wf_log")
        _tune_and_eval("swap_C_float", all_5, c_var="float", w_var="wf_log")
        _tune_and_eval("swap_W_call_wait", all_5, c_var="canonical", w_var="call_wait")
        _tune_and_eval("swap_W_linear_add", all_5, c_var="canonical", w_var="linear_add")

    # 6. RQ6 / H5: Uncached per-update DAG recomputation microbenchmark (use_event_cache=False)
    print("  -> Running RQ6 Uncached Overhead Microbenchmark (use_event_cache=False)...", flush=True)
    uncached_bench = run_uncached_overhead_microbenchmark(
        sim_params=sim_params, reps=60 if args.quick else 150
    )
    _save_json(uncached_bench, out_dir / "overhead_microbenchmark.json")

    _write_metrics_table(all_test_rows, out_dir / "metrics_per_scenario.csv")
    _save_json(
        {
            "load_multiplier": load_mult,
            "batch_size_cap": int(runtime_cfg.batch_size_cap),
            "s_min_full": list(s_min_full),
            "s_min_full_policy": cur_cfg.to_dict(),
            "full_state_policy": full_cfg.to_dict(),
            "ablation_records": ablation_records,
        },
        out_dir / "s_min_full.json",
    )
    print(f"[Bước 2] Done! Saved Ablation, Swap Test & RQ6 Overhead results to {out_dir}", flush=True)


def stage_step3_partial_stress(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 3 (Phase C): Partial Info + Noise Stress-Test & re-evaluating anchor P -> S_min^Partial."""
    out_dir = args.results_dir / "Partial_DAG" / "step3_partial_stress"
    trials = 10 if args.quick else args.rart_trials
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)

    s2_file = args.results_dir / "Full_DAG" / "step2_ablation_rart" / "s_min_full.json"
    if s2_file.exists():
        s2_data = _load_json(s2_file)
        s_min_full = tuple(s2_data["s_min_full"])
        s_min_full_cfg = _policy_cfg_from_dict(s2_data["s_min_full_policy"])
        full_cfg = _policy_cfg_from_dict(s2_data["full_state_policy"])
    else:
        s_min_full = ("C", "R", "W")
        s_min_full_cfg = PolicyConfig("family2", active_features=s_min_full)
        full_cfg = PolicyConfig("family2", active_features=("C", "D", "P", "R", "W"))

    b1_file = args.results_dir / "Full_DAG" / "step1_baselines" / "tuned_baselines.json"
    b1_cfgs = _load_json(b1_file) if b1_file.exists() else {}
    req_prio_cfg = (
        _policy_cfg_from_dict(b1_cfgs["req_priority"])
        if "req_priority" in b1_cfgs
        else PolicyConfig("req_priority")
    )

    calib_scens = discover_scenarios(
        args.dataset_dir, "calibration", quick=args.quick, for_calibration_tuning=True
    )
    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)

    stress_modes: List[Tuple[str, ObservationMode]] = [
        ("full_clean", ObservationMode("full", "none", 0.0)),
        ("partial_h2_n10", ObservationMode("partial_h2", "multiplicative", 0.10)),
        ("partial_h1_n30", ObservationMode("partial_h1", "multiplicative", 0.30)),
        ("frontier_n30", ObservationMode("frontier_only", "multiplicative", 0.30)),
        ("partial_h1_half", ObservationMode("partial_h1", "extreme_half", 0.5)),
        ("partial_h1_double", ObservationMode("partial_h1", "extreme_double", 2.0)),
    ]

    print(
        f"[Bước 3] Running Partial Info Stress-Test & S_min^Partial Selection "
        f"(trials={trials}, max_wfs={max_wfs or 'all'}, M_batch={load_mult}x, workers={args.workers})...",
        flush=True,
    )
    all_rows: List[Dict[str, Any]] = []
    stress_summary: Dict[str, Any] = {}

    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        # 1. Re-evaluate S_min^Full vs. S_min^Full + {P} under partial_h1 + 30% noise (Decision R2)
        obs_p1 = ObservationMode("partial_h1", "multiplicative", 0.30)
        fifo_calib_p1 = evaluate_policy_across_scenarios(
            calib_scens, sim_params, runtime_cfg, obs_p1, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        res_without_p = tune_family2_rart(
            "step3_smin_full_partial", s_min_full, calib_scens, fifo_calib_p1,
            sim_params, runtime_cfg, obs_p1, n_trials=trials,
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        feats_with_p = tuple(sorted(set(s_min_full) | {"P"}))
        if feats_with_p != s_min_full:
            res_with_p = tune_family2_rart(
                "step3_smin_with_P_partial", feats_with_p, calib_scens, fifo_calib_p1,
                sim_params, runtime_cfg, obs_p1, n_trials=trials,
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            if res_with_p.best_loss <= res_without_p.best_loss + 0.005:
                s_min_partial = feats_with_p
                s_min_partial_cfg = res_with_p.best_policy_cfg
            else:
                s_min_partial = s_min_full
                s_min_partial_cfg = res_without_p.best_policy_cfg
        else:
            res_with_p = res_without_p
            s_min_partial = s_min_full
            s_min_partial_cfg = res_without_p.best_policy_cfg

        print(
            f"  => Locked S_min^Partial = {s_min_partial} "
            f"(loss w/o P={res_without_p.best_loss:.5f}, w/ P={res_with_p.best_loss:.5f})",
            flush=True,
        )

        # 2. Evaluate degradation across all observation & noise regimes on Unseen Test
        eval_policies = {
            "fifo": PolicyConfig("fifo"),
            "sjf": PolicyConfig("sjf"),
            "req_priority": req_prio_cfg,
            "autellix": PolicyConfig("autellix"),
            "heft": PolicyConfig("heft"),
            "full_state_static": full_cfg,
            "s_min_full_static": s_min_full_cfg,
            "s_min_partial_static": s_min_partial_cfg,
        }
        for mode_label, obs_m in stress_modes:
            print(f"  -> Stress mode '{mode_label}'...", flush=True)
            mode_res: Dict[str, Dict[str, Dict[str, Any]]] = {}
            for plbl, pcfg in eval_policies.items():
                m = evaluate_policy_across_scenarios(
                    test_scens, sim_params, runtime_cfg, obs_m, pcfg,
                    arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
                )
                mode_res[plbl] = m
                for sid, rec in sorted(m.items()):
                    r = dict(rec)
                    r["policy_label"] = plbl
                    r["obs_regime"] = mode_label
                    all_rows.append(r)

            fifo_m = mode_res["fifo"]
            stress_summary[mode_label] = {}
            for plbl, m in mode_res.items():
                loss, nm, np95 = compute_rart_objective(m, fifo_m, lam_p95=1.0)
                stress_summary[mode_label][plbl] = {
                    "loss_L": round(loss, 6),
                    "norm_mean_wct": round(nm, 6),
                    "norm_p95_wct": round(np95, 6),
                }

    _write_metrics_table(all_rows, out_dir / "metrics_per_scenario.csv")
    _save_json(
        {
            "load_multiplier": load_mult,
            "batch_size_cap": int(runtime_cfg.batch_size_cap),
            "rart_trials": trials,
            "max_workflows": max_wfs,
            "s_min_full": list(s_min_full),
            "s_min_partial": list(s_min_partial),
            "s_min_partial_static_policy": s_min_partial_cfg.to_dict(),
            "stress_summary": stress_summary,
        },
        out_dir / "s_min_partial.json",
    )
    print(f"[Bước 3] Done! Saved Partial Stress results to {out_dir}")


def stage_step4_adaptive(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 4 (Phase D): Proposed Adaptive Scheduler (S_min^Partial + U-Gating + rho_t) on 1x A100."""
    out_dir = args.results_dir / "Partial_DAG" / "step4_adaptive"
    trials = 10 if args.quick else int(args.rart_trials)
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)

    s3_file = args.results_dir / "Partial_DAG" / "step3_partial_stress" / "s_min_partial.json"
    s3_data: Optional[Dict[str, Any]] = _load_json(s3_file) if s3_file.exists() else None
    if args.features:
        s_min_partial = tuple(args.features)
    elif s3_data is not None:
        s_min_partial = tuple(s3_data["s_min_partial"])
    else:
        s_min_partial = ("C", "P", "R", "W")

    reused_static_cfg: Optional[PolicyConfig] = None
    static_trials_target = min(40, trials)
    if (
        not args.features
        and s3_data is not None
        and "s_min_partial_static_policy" in s3_data
        and float(s3_data.get("load_multiplier", -1.0)) == load_mult
        and int(s3_data.get("batch_size_cap", -1)) == int(runtime_cfg.batch_size_cap)
        and s3_data.get("max_workflows", "__missing__") == max_wfs
        and int(s3_data.get("rart_trials", -1)) == static_trials_target
        and tuple(s3_data["s_min_partial_static_policy"].get("active_features", ())) == s_min_partial
    ):
        reused_static_cfg = _policy_cfg_from_dict(s3_data["s_min_partial_static_policy"])

    b1_file = args.results_dir / "Full_DAG" / "step1_baselines" / "tuned_baselines.json"
    b1_cfgs = _load_json(b1_file) if b1_file.exists() else {}
    req_prio_cfg = (
        _policy_cfg_from_dict(b1_cfgs["req_priority"])
        if "req_priority" in b1_cfgs
        else PolicyConfig("req_priority")
    )
    full_cfg = (
        _policy_cfg_from_dict(b1_cfgs["full_state_rart"])
        if "full_state_rart" in b1_cfgs
        else PolicyConfig("family2", active_features=("C", "D", "P", "R", "W"))
    )

    calib_scens = discover_scenarios(
        args.dataset_dir, "calibration", quick=args.quick, for_calibration_tuning=True
    )
    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)
    obs_train = ObservationMode("partial_h1", "multiplicative", 0.30)

    print(
        f"[Bước 4] Tuning Proposed Adaptive Scheduler on S_min^Partial={s_min_partial} "
        f"(trials={trials}, max_wfs={max_wfs or 'all'}, M_batch={load_mult}x, workers={args.workers})...",
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fifo_calib = evaluate_policy_across_scenarios(
            calib_scens, sim_params, runtime_cfg, obs_train, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        if reused_static_cfg is not None:
            print(
                f"  -> Reusing exact static S_min^Partial policy from Step 3 "
                f"(identical features={s_min_partial}, trials={static_trials_target}, "
                f"M_batch={load_mult}x, cap={runtime_cfg.batch_size_cap}).",
                flush=True,
            )
            static_policy_cfg = reused_static_cfg
        else:
            static_res = tune_family2_rart(
                "step4_static_smin_partial", s_min_partial, calib_scens, fifo_calib,
                sim_params, runtime_cfg, obs_train,
                use_u_gating=False, use_load_adaptation=False,
                n_trials=static_trials_target, arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            static_policy_cfg = static_res.best_policy_cfg
        adaptive_res = tune_family2_rart(
            "step4_proposed_adaptive", s_min_partial, calib_scens, fifo_calib,
            sim_params, runtime_cfg, obs_train,
            use_u_gating=True, use_load_adaptation=True,
            n_trials=trials, arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )

        compare_policies: Dict[str, PolicyConfig] = {
            "fifo": PolicyConfig("fifo"),
            "sjf": PolicyConfig("sjf"),
            "req_priority": req_prio_cfg,
            "autellix": PolicyConfig("autellix"),
            "heft": PolicyConfig("heft"),
            "full_state_static": full_cfg,
            "s_min_partial_static": static_policy_cfg,
            "proposed_adaptive": adaptive_res.best_policy_cfg,
        }

        all_rows: List[Dict[str, Any]] = []
        summary: Dict[str, Any] = {}

        for regime_name, obs_eval in (
            ("full_clean", ObservationMode("full", "none", 0.0)),
            ("partial_h1_n30", ObservationMode("partial_h1", "multiplicative", 0.30)),
            ("frontier_n30", ObservationMode("frontier_only", "multiplicative", 0.30)),
        ):
            print(f"  -> Evaluating all 8 policies on Unseen Test [{regime_name}]...", flush=True)
            reg_res: Dict[str, Dict[str, Dict[str, Any]]] = {}
            for plbl, pcfg in compare_policies.items():
                m = evaluate_policy_across_scenarios(
                    test_scens, sim_params, runtime_cfg, obs_eval, pcfg,
                    arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
                )
                reg_res[plbl] = m
                for sid, rec in sorted(m.items()):
                    r = dict(rec)
                    r["policy_label"] = plbl
                    r["obs_regime"] = regime_name
                    all_rows.append(r)

            fifo_m = reg_res["fifo"]
            summary[regime_name] = {}
            for plbl, m in reg_res.items():
                loss, nm, np95 = compute_rart_objective(m, fifo_m, lam_p95=1.0)
                summary[regime_name][plbl] = {
                    "loss_L": round(loss, 6),
                    "norm_mean_wct": round(nm, 6),
                    "norm_p95_wct": round(np95, 6),
                    "mean_wct_avg_s": round(float(np.mean([v["mean_wct_s"] for v in m.values()])), 4),
                    "p95_wct_avg_s": round(float(np.mean([v["p95_wct_s"] for v in m.values()])), 4),
                    "p99_wct_avg_s": round(float(np.mean([v["p99_wct_s"] for v in m.values()])), 4),
                    "total_preemptions": int(sum(v["total_preemptions"] for v in m.values())),
                    "mean_kv_util": round(float(np.mean([v["mean_kv_block_util"] for v in m.values()])), 4),
                    "mean_overhead_us": round(float(np.mean([v["mean_decision_overhead_us"] for v in m.values()])), 4),
                }

    _write_metrics_table(all_rows, out_dir / "metrics_per_scenario.csv")
    _save_json(
        {
            "load_multiplier": load_mult,
            "batch_size_cap": int(runtime_cfg.batch_size_cap),
            "s_min_partial": list(s_min_partial),
            "proposed_adaptive_policy": adaptive_res.best_policy_cfg.to_dict(),
            "static_s_min_partial_policy": static_policy_cfg.to_dict(),
            "reused_static_from_step3": reused_static_cfg is not None,
            "summary": summary,
        },
        out_dir / "proposed_adaptive_policy.json",
    )
    print(f"[Bước 4] Done! Saved Adaptive results to {out_dir}")


def stage_step4_5_hpc_scalability(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    base_runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 4.5 (HPC Multi-GPU): 1x / 2x / 4x A100 Push LOR + Local Priority Queue (R5a)."""
    out_dir = args.results_dir / "Partial_DAG" / "step4_5_hpc_scalability"
    s4_file = args.results_dir / "Partial_DAG" / "step4_adaptive" / "proposed_adaptive_policy.json"
    if s4_file.exists():
        s4_data = _load_json(s4_file)
        proposed_cfg = _policy_cfg_from_dict(s4_data["proposed_adaptive_policy"])
        static_cfg = _policy_cfg_from_dict(s4_data["static_s_min_partial_policy"])
    else:
        feats = tuple(args.features) if args.features else ("C", "P", "R", "W")
        proposed_cfg = PolicyConfig("family2", active_features=feats, use_u_gating=True, use_load_adaptation=True)
        static_cfg = PolicyConfig("family2", active_features=feats)

    b1_file = args.results_dir / "Full_DAG" / "step1_baselines" / "tuned_baselines.json"
    b1_cfgs = _load_json(b1_file) if b1_file.exists() else {}
    req_prio_cfg = (
        _policy_cfg_from_dict(b1_cfgs["req_priority"])
        if "req_priority" in b1_cfgs
        else PolicyConfig("req_priority")
    )

    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)
    obs_eval = ObservationMode("partial_h1", "multiplicative", 0.30)

    policies = {
        "fifo": PolicyConfig("fifo"),
        "sjf": PolicyConfig("sjf"),
        "req_priority": req_prio_cfg,
        "autellix": PolicyConfig("autellix"),
        "heft": PolicyConfig("heft"),
        "s_min_partial_static": static_cfg,
        "proposed_adaptive": proposed_cfg,
    }

    all_rows: List[Dict[str, Any]] = []
    scale_summary: Dict[str, Any] = {}

    print(
        f"[Bước 4.5 - HPC Scalability] Running 1x, 2x, 4x A100 Push LOR sweeps "
        f"(max_wfs={max_wfs or 'all'}, M_batch={load_mult}x, batch_size_cap={base_runtime_cfg.batch_size_cap}, "
        f"workers={args.workers}, no re-tuning)...",
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for num_gpus in (1, 2, 4):
            cfg_gpu = VidurRuntimeConfig(
                device=base_runtime_cfg.device,
                network_device=base_runtime_cfg.network_device,
                model_name=base_runtime_cfg.model_name,
                num_replicas=num_gpus,
                tensor_parallel_size=1,
                batch_size_cap=base_runtime_cfg.batch_size_cap,
                max_tokens=base_runtime_cfg.max_tokens,
            )
            eff_scale = load_mult * float(num_gpus)
            print(
                f"  -> Cluster: {num_gpus}x A100 (arrival_rate_scale={eff_scale:.1f}x = "
                f"{load_mult:.1f}x * {num_gpus} GPUs)...",
                flush=True,
            )
            gpu_res: Dict[str, Dict[str, Dict[str, Any]]] = {}
            for plbl, pcfg in policies.items():
                m = evaluate_policy_across_scenarios(
                    test_scens,
                    sim_params,
                    cfg_gpu,
                    obs_eval,
                    pcfg,
                    arrival_rate_scale=eff_scale,
                    executor=pool,
                    max_workflows=max_wfs,
                )
                gpu_res[plbl] = m
                for sid, rec in sorted(m.items()):
                    r = dict(rec)
                    r["policy_label"] = plbl
                    r["cluster_gpus"] = num_gpus
                    all_rows.append(r)

            fifo_m = gpu_res["fifo"]
            scale_summary[f"{num_gpus}x_a100"] = {}
            for plbl, m in gpu_res.items():
                loss, nm, np95 = compute_rart_objective(m, fifo_m, lam_p95=1.0)
                scale_summary[f"{num_gpus}x_a100"][plbl] = {
                    "loss_L": round(loss, 6),
                    "norm_mean_wct": round(nm, 6),
                    "norm_p95_wct": round(np95, 6),
                    "throughput_avg": round(float(np.mean([v["workflow_throughput_per_s"] for v in m.values()])), 4),
                    "mean_gpu_util": round(float(np.mean([v["gpu_utilization"] for v in m.values()])), 4),
                    "total_preemptions": int(sum(v["total_preemptions"] for v in m.values())),
                }

    _write_metrics_table(all_rows, out_dir / "metrics_per_scenario.csv")
    _save_json(
        {
            "load_multiplier": load_mult,
            "batch_size_cap": int(base_runtime_cfg.batch_size_cap),
            "scalability_summary": scale_summary,
        },
        out_dir / "summary.json",
    )
    print(f"[Bước 4.5] Done! Saved HPC Multi-GPU results to {out_dir}")


def stage_extensions(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Optional Post-Step-4.5 Extensions: Layer 2 Tiny MLP (CMA-ES), Pareto (c), TP=4 70B."""
    out_dir = args.results_dir / "Partial_DAG" / "extensions"
    trials = 10 if args.quick else args.rart_trials
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)

    s3_file = args.results_dir / "Partial_DAG" / "step3_partial_stress" / "s_min_partial.json"
    s_min_partial = (
        tuple(_load_json(s3_file)["s_min_partial"])
        if s3_file.exists()
        else ("C", "P", "R", "W")
    )

    calib_scens = discover_scenarios(
        args.dataset_dir, "calibration", quick=args.quick, for_calibration_tuning=True
    )
    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)
    obs_p1 = ObservationMode("partial_h1", "multiplicative", 0.30)

    ext_summary: Dict[str, Any] = {
        "load_multiplier": load_mult,
        "batch_size_cap": int(runtime_cfg.batch_size_cap),
        "pareto_objective_c": {},
        "layer2_tiny_mlp": {},
    }

    print(
        f"[Extensions] Running Pareto Objective (c) & Defense Layer 2 Tiny MLP "
        f"(trials={trials}, max_wfs={max_wfs or 'all'}, M_batch={load_mult}x, workers={args.workers})...",
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fifo_calib = evaluate_policy_across_scenarios(
            calib_scens, sim_params, runtime_cfg, obs_p1, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        fifo_test = evaluate_policy_across_scenarios(
            test_scens, sim_params, runtime_cfg, obs_p1, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )

        # 1. Pareto Objective (c): Mean-oriented (lam=0.0) vs Tail-oriented (lam=3.0)
        for lam_val, name in ((0.0, "mean_oriented_lam0"), (3.0, "tail_oriented_lam3")):
            print(f"  -> Pareto RART [{name}]...", flush=True)
            res = tune_family2_rart(
                name, s_min_partial, calib_scens, fifo_calib,
                sim_params, runtime_cfg, obs_p1,
                use_u_gating=True, use_load_adaptation=True,
                n_trials=trials, lam_p95=lam_val,
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            tm = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_p1, res.best_policy_cfg,
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            loss, nm, np95 = compute_rart_objective(tm, fifo_test, lam_p95=lam_val)
            ext_summary["pareto_objective_c"][name] = {
                "lam_p95": lam_val,
                "test_loss": round(loss, 6),
                "test_norm_mean_wct": round(nm, 6),
                "test_norm_p95_wct": round(np95, 6),
                "policy": res.best_policy_cfg.to_dict(),
            }

        # 2. Defense Layer 2: Tiny MLP (CMA-ES, hidden_dim=4 -> 37 params) on S_min^Partial vs Full-5
        mlp_hidden = 4
        mlp_max_evals = 20 if args.quick else max(trials * 3, 150)
        for lbl, feats in (
            ("mlp_s_min_partial", s_min_partial),
            ("mlp_full_5", ("C", "D", "P", "R", "W")),
        ):
            print(
                f"  -> Layer 2 Tiny MLP CMA-ES [{lbl}] (H={mlp_hidden}, max_evals={mlp_max_evals})...",
                flush=True,
            )
            mlp_res = tune_tiny_mlp_cmaes(
                lbl, feats, calib_scens, fifo_calib,
                sim_params, runtime_cfg, obs_p1,
                hidden_dim=mlp_hidden,
                max_evals=mlp_max_evals,
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            tm = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_p1, mlp_res.best_policy_cfg,
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            loss, nm, np95 = compute_rart_objective(tm, fifo_test, lam_p95=1.0)
            ext_summary["layer2_tiny_mlp"][lbl] = {
                "features": list(feats),
                "hidden_dim": mlp_hidden,
                "max_evals": mlp_max_evals,
                "calib_loss": round(mlp_res.best_loss, 6),
                "test_loss": round(loss, 6),
                "test_norm_mean_wct": round(nm, 6),
                "test_norm_p95_wct": round(np95, 6),
            }

        # 3. Optional 4x A100 TP=4 Meta-Llama-3-70B sweep
        if args.include_70b:
            load_mult_70b = float(args.load_multiplier_70b)
            print(
                f"  -> Optional 4x A100 TP=4 Meta-Llama-3-70B validation "
                f"(M_batch_70b={load_mult_70b}x)...",
                flush=True,
            )
            cfg_70b = VidurRuntimeConfig(
                device="a100",
                network_device="a100_pairwise_nvlink",
                model_name="meta-llama/Meta-Llama-3-70B",
                num_replicas=1,
                tensor_parallel_size=4,
                batch_size_cap=runtime_cfg.batch_size_cap,
                max_tokens=runtime_cfg.max_tokens,
            )
            s4_file = args.results_dir / "Partial_DAG" / "step4_adaptive" / "proposed_adaptive_policy.json"
            prop_cfg = (
                _policy_cfg_from_dict(_load_json(s4_file)["proposed_adaptive_policy"])
                if s4_file.exists()
                else PolicyConfig("family2", active_features=s_min_partial, use_u_gating=True, use_load_adaptation=True)
            )
            f70 = evaluate_policy_across_scenarios(
                test_scens, sim_params, cfg_70b, obs_p1, PolicyConfig("fifo"),
                arrival_rate_scale=load_mult_70b, executor=pool, max_workflows=max_wfs,
            )
            p70 = evaluate_policy_across_scenarios(
                test_scens, sim_params, cfg_70b, obs_p1, prop_cfg,
                arrival_rate_scale=load_mult_70b, executor=pool, max_workflows=max_wfs,
            )
            loss70, nm70, np95_70 = compute_rart_objective(p70, f70, lam_p95=1.0)
            ext_summary["llama3_70b_tp4"] = {
                "load_multiplier_70b": load_mult_70b,
                "test_loss": round(loss70, 6),
                "test_norm_mean_wct": round(nm70, 6),
                "test_norm_p95_wct": round(np95_70, 6),
            }

    _save_json(ext_summary, out_dir / "extensions_summary.json")
    print(f"[Extensions] Done! Saved to {out_dir}")


def main() -> int:
    args = parse_args()
    sim_params = SimulatorParams.from_json(args.dataset_dir / "simulator_params.json")
    runtime_cfg = VidurRuntimeConfig(
        device="a100",
        network_device="a100_pairwise_nvlink",
        model_name="meta-llama/Meta-Llama-3-8B",
        num_replicas=1,
        tensor_parallel_size=1,
        batch_size_cap=int(args.batch_size_cap),
        max_tokens=sim_params.max_context_len,
    )

    dispatch = {
        "equivalence": stage_equivalence,
        "step1": stage_step1_baselines,
        "step1_5": stage_step1_5_characterization,
        "step2": stage_step2_ablation,
        "step3": stage_step3_partial_stress,
        "step4": stage_step4_adaptive,
        "step4_5": stage_step4_5_hpc_scalability,
        "extensions": stage_extensions,
    }
    dispatch[args.stage](args, sim_params, runtime_cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
