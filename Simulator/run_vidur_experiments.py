#!/usr/bin/env python3
"""Unified CLI Runner for Phase 3.2: Vidur Agentic Scheduling Experiments.

Executes all experimental stages cleanly inside `Simulator/vidur_venv` and saves
auditable CSV/JSON results strictly into `Results/vidur/Full_DAG/` and
`Results/vidur/Partial_DAG/` per PLAN.md §3.2.

Stages:
  - equivalence : Chặng 1 — 100.00% equivalence gate vs. vanilla Vidur + Zero-Oracle audit
  - step1       : Bước 1  — 6 Baselines on Full DAG (Calibration tuning for B3/B6 + Test)
  - step1_5     : Bước 1.5— Phase A Workload & Feature Characterization (Spearman/Kendall)
  - step2       : Bước 2  — RART Feature Ablation (S_min^Full) + Layer 1 Swap Test + Overhead (+ --supplement-k23)
  - step3       : Bước 3  — Full Adaptive (Full-5 + U + rho_t) vs. 7 Baselines across 6 Partial/Noise Regimes
  - step4       : Bước 4  — Fresh Adaptive RART Ablation (U & rho_t ON) -> S_min^Partial (+ --supplement-k23)
  - step4_1     : Bước 4.1— Explicit 2x2 Factorial Ablation (Static / +U / +rho_t / +U+rho_t) on --features
  - step4_5     : Bước 4.5— HPC Multi-GPU Scalability Sweep (1x / 2x / 4x A100 Push LOR)
  - extensions  : Optional— Layer 2 Tiny MLP (CMA-ES), Pareto Objective (c), TP=4 Llama-3-70B
"""

from __future__ import annotations

import argparse
import json
import shutil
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
            "step4_1",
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
        help=(
            "Explicit active feature subset (REQUIRED for `--stage step4_1`, optional override "
            "for `--stage step4_5` / `extensions`, e.g., --features C P R W)."
        ),
    )
    parser.add_argument(
        "--supplement-k23",
        action="store_true",
        help=(
            "For `--stage step2` or `step4`: run ONLY missing k=2 (4 pairs from best k=1) and "
            "k=3 (3 triples from best k=2) subsets into separate `supplement_k23.{json,csv}` files "
            "(safe for secondary-machine parallel execution without touching base results)."
        ),
    )
    parser.add_argument(
        "--seed-feature",
        type=str,
        default=None,
        help=(
            "Optional k=1 anchor feature for `--supplement-k23` (e.g., --seed-feature P). "
            "Auto-detected from existing `s_min_*.json` if omitted."
        ),
    )
    parser.add_argument(
        "--extra-subsets",
        nargs="+",
        default=None,
        help=(
            "Optional extra comma-separated feature subsets evaluated alongside `--supplement-k23` "
            "(e.g., --extra-subsets R,W)."
        ),
    )
    parser.add_argument(
        "--reeval-supplement-test",
        action="store_true",
        help=(
            "For `--stage step2` or `step4`: re-run ONLY the Test-set evaluation on the tuned "
            "policies inside `supplement_k23.json` (0 RART trials) to measure RQ6 CPU overhead on "
            "the primary machine."
        ),
    )
    parser.add_argument(
        "--merge-supplement",
        action="store_true",
        help=(
            "For `--stage step2` or `step4`: safely merge `supplement_k23.{json,csv}` into the "
            "stage's main `s_min_*.json` & `metrics_per_scenario.csv` (creates `.bak` backups first)."
        ),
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


VALID_CORE_FEATURES = frozenset({"C", "D", "P", "R", "W"})


def _parse_extra_subsets(raw_subsets: Optional[List[str]]) -> List[Tuple[str, ...]]:
    """Parse CLI `--extra-subsets` (e.g., ['R,W', 'C,R,W']) into validated sorted feature tuples."""
    if not raw_subsets:
        return []
    parsed: List[Tuple[str, ...]] = []
    seen = set()
    for item in raw_subsets:
        feats = tuple(sorted({tok.strip().upper() for tok in item.split(",") if tok.strip()}))
        if not feats or not set(feats).issubset(VALID_CORE_FEATURES):
            raise ValueError(
                f"Invalid subset '{item}' in --extra-subsets; allowed features: {sorted(VALID_CORE_FEATURES)}"
            )
        if feats not in seen:
            seen.add(feats)
            parsed.append(feats)
    return parsed


def _resolve_seed_feature(args: argparse.Namespace, base_json_path: Path) -> str:
    """Resolve k=1 anchor feature for `--supplement-k23` from CLI flag or base stage JSON."""
    if args.seed_feature:
        f = args.seed_feature.strip().upper()
        if f not in VALID_CORE_FEATURES:
            raise ValueError(f"Invalid --seed-feature '{args.seed_feature}'; expected one of C,D,P,R,W.")
        return f
    if base_json_path.exists():
        data = _load_json(base_json_path)
        singles = [
            r for r in data.get("ablation_records", [])
            if len(r.get("features", [])) == 1
            and r.get("c_variant", "canonical") == "canonical"
            and r.get("w_variant", "wf_log") == "wf_log"
        ]
        if singles:
            best = min(singles, key=lambda r: float(r["calib_loss"]))
            return str(best["features"][0])
    raise ValueError(
        f"Cannot auto-detect k=1 anchor feature because '{base_json_path}' is missing or has no "
        "single-feature records. Pass `--seed-feature P` (or desired feature) explicitly."
    )


def _merge_supplement_into_stage(
    base_json_path: Path,
    base_csv_path: Path,
    supp_json_path: Path,
    supp_csv_path: Path,
) -> None:
    """Safely merge supplement_k23.{json,csv} into base stage files after creating .bak backups."""
    if not base_json_path.exists():
        raise FileNotFoundError(f"Base stage JSON not found: {base_json_path}")
    if not supp_json_path.exists():
        raise FileNotFoundError(f"Supplement JSON not found: {supp_json_path}")

    shutil.copy2(base_json_path, base_json_path.with_suffix(".json.bak"))
    if base_csv_path.exists():
        shutil.copy2(base_csv_path, base_csv_path.with_suffix(".csv.bak"))

    base_data = _load_json(base_json_path)
    supp_data = _load_json(supp_json_path)

    def _rec_key(r: Dict[str, Any]) -> Tuple[str, Tuple[str, ...], str, str]:
        return (
            str(r["label"]),
            tuple(sorted(r.get("features", []))),
            str(r.get("c_variant", "canonical")),
            str(r.get("w_variant", "wf_log")),
        )

    merged_map: Dict[Tuple[str, Tuple[str, ...], str, str], Dict[str, Any]] = {}
    ordered_keys: List[Tuple[str, Tuple[str, ...], str, str]] = []
    for rec in base_data.get("ablation_records", []):
        k = _rec_key(rec)
        if k not in merged_map:
            ordered_keys.append(k)
        merged_map[k] = rec

    added, updated = 0, 0
    for rec in supp_data.get("ablation_records", []):
        k = _rec_key(rec)
        if k in merged_map:
            updated += 1
        else:
            ordered_keys.append(k)
            added += 1
        merged_map[k] = rec

    base_data["ablation_records"] = [merged_map[k] for k in ordered_keys]
    base_data["supplement_merged_at_utc"] = datetime.now(timezone.utc).isoformat()
    base_data["supplement_overhead_cpu_reevaluated"] = bool(
        supp_data.get("overhead_cpu_reevaluated", False)
    )
    _save_json(base_data, base_json_path)

    if supp_csv_path.exists() and supp_csv_path.stat().st_size > 1:
        supp_df = pd.read_csv(supp_csv_path)
        if not supp_df.empty:
            if base_csv_path.exists() and base_csv_path.stat().st_size > 1:
                base_df = pd.read_csv(base_csv_path)
                combined = pd.concat([base_df, supp_df], ignore_index=True)
                dedup_cols = [
                    c for c in ("policy_label", "scenario_id", "obs_regime") if c in combined.columns
                ]
                if dedup_cols:
                    combined = combined.drop_duplicates(subset=dedup_cols, keep="last")
            else:
                combined = supp_df
            combined.to_csv(base_csv_path, index=False)

    print(
        f"  => Merged supplement into {base_json_path.name} "
        f"(+{added} added, {updated} updated; backups saved as .bak).",
        flush=True,
    )


def _load_step1_baselines(results_dir: Path) -> Tuple[PolicyConfig, PolicyConfig]:
    """Load (req_priority_cfg, full_state_static_full_cfg) from Step 1 outputs (with safe fallbacks)."""
    b1_file = results_dir / "Full_DAG" / "step1_baselines" / "tuned_baselines.json"
    b1_cfgs = _load_json(b1_file) if b1_file.exists() else {}
    req_prio_cfg = (
        _policy_cfg_from_dict(b1_cfgs["req_priority"])
        if "req_priority" in b1_cfgs
        else PolicyConfig("req_priority")
    )
    full_static_full_cfg = (
        _policy_cfg_from_dict(b1_cfgs["full_state_rart"])
        if "full_state_rart" in b1_cfgs
        else PolicyConfig("family2", active_features=("C", "D", "P", "R", "W"))
    )
    return req_prio_cfg, full_static_full_cfg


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
    base_json = out_dir / "s_min_full.json"
    base_csv = out_dir / "metrics_per_scenario.csv"
    supp_json = out_dir / "supplement_k23.json"
    supp_csv = out_dir / "supplement_k23_metrics.csv"

    if args.merge_supplement:
        print("[Bước 2 — Merge Supplement] Merging supplement_k23 into s_min_full...", flush=True)
        _merge_supplement_into_stage(base_json, base_csv, supp_json, supp_csv)
        return

    obs_full = ObservationMode("full", "none", 0.0)
    trials = 10 if args.quick else args.rart_trials
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)

    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)
    all_5 = ("C", "D", "P", "R", "W")

    if args.reeval_supplement_test:
        if not supp_json.exists():
            raise FileNotFoundError(f"Supplement JSON not found for re-evaluation: {supp_json}")
        supp_data = _load_json(supp_json)
        recs = supp_data.get("ablation_records", [])
        print(
            f"[Bước 2 — Re-eval Supplement Test] Re-evaluating {len(recs)} policies on Test "
            f"({len(test_scens)} scenarios, 0 RART trials, workers={args.workers}) for homogeneous RQ6 CPU timing...",
            flush=True,
        )
        new_rows: List[Dict[str, Any]] = []
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            fifo_test = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_full, PolicyConfig("fifo"),
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            for rec in recs:
                lbl = str(rec["label"])
                pcfg = _policy_cfg_from_dict(rec["best_policy_cfg"])
                print(f"  -> Test re-eval [{lbl}] features={rec['features']}...", flush=True)
                test_m = evaluate_policy_across_scenarios(
                    test_scens, sim_params, runtime_cfg, obs_full, pcfg,
                    arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
                )
                t_loss, t_nm, t_np95 = compute_rart_objective(test_m, fifo_test, lam_p95=1.0)
                rec["test_loss"] = round(t_loss, 6)
                rec["test_norm_mean_wct"] = round(t_nm, 6)
                rec["test_norm_p95_wct"] = round(t_np95, 6)
                rec["mean_decision_overhead_us"] = round(
                    float(np.mean([v["mean_decision_overhead_us"] for v in test_m.values()])), 4
                )
                rec["p95_decision_overhead_us"] = round(
                    float(np.mean([v["p95_decision_overhead_us"] for v in test_m.values()])), 4
                )
                for sid, mrec in sorted(test_m.items()):
                    r = dict(mrec)
                    r["policy_label"] = lbl
                    new_rows.append(r)

        supp_data["overhead_cpu_reevaluated"] = True
        supp_data["reevaluated_at_utc"] = datetime.now(timezone.utc).isoformat()
        _write_metrics_table(new_rows, supp_csv)
        _save_json(supp_data, supp_json)
        print(f"[Bước 2 — Re-eval Supplement Test] Done! Updated {supp_json}", flush=True)
        return

    calib_scens = discover_scenarios(
        args.dataset_dir, "calibration", quick=args.quick, for_calibration_tuning=True
    )

    if args.supplement_k23:
        best_f1 = _resolve_seed_feature(args, base_json)
        extra_subsets = _parse_extra_subsets(args.extra_subsets)
        existing_subsets: Dict[Tuple[str, ...], float] = {}
        if base_json.exists():
            base_data = _load_json(base_json)
            for r in base_data.get("ablation_records", []):
                if r.get("c_variant", "canonical") == "canonical" and r.get("w_variant", "wf_log") == "wf_log":
                    existing_subsets[tuple(sorted(r.get("features", [])))] = float(r["calib_loss"])

        print(
            f"[Bước 2 — Supplement k=2,3] Seed k=1='{best_f1}', extra={extra_subsets}, "
            f"trials={trials}, max_wfs={max_wfs or 'all'}, M_batch={load_mult}x, workers={args.workers}...",
            flush=True,
        )
        supp_records: List[Dict[str, Any]] = []
        supp_rows: List[Dict[str, Any]] = []
        supp_cache: Dict[Tuple[str, ...], float] = {}

        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            fifo_calib = evaluate_policy_across_scenarios(
                calib_scens, sim_params, runtime_cfg, obs_full, PolicyConfig("fifo"),
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            fifo_test = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_full, PolicyConfig("fifo"),
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )

            def _run_supp_subset(label: str, feats: Tuple[str, ...]) -> float:
                key = tuple(sorted(feats))
                if key in supp_cache:
                    return supp_cache[key]
                print(f"  -> RART Supplement [{label}] features={key}...", flush=True)
                res = tune_family2_rart(
                    study_name=label,
                    active_features=key,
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
                best_cfg = res.best_policy_cfg
                test_m = evaluate_policy_across_scenarios(
                    test_scens, sim_params, runtime_cfg, obs_full, best_cfg,
                    arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
                )
                t_loss, t_nm, t_np95 = compute_rart_objective(test_m, fifo_test, lam_p95=1.0)
                rec_entry = {
                    "label": label,
                    "features": list(key),
                    "c_variant": "canonical",
                    "w_variant": "wf_log",
                    "calib_loss": round(res.best_loss, 6),
                    "test_loss": round(t_loss, 6),
                    "test_norm_mean_wct": round(t_nm, 6),
                    "test_norm_p95_wct": round(t_np95, 6),
                    "mean_decision_overhead_us": round(
                        float(np.mean([v["mean_decision_overhead_us"] for v in test_m.values()])), 4
                    ),
                    "p95_decision_overhead_us": round(
                        float(np.mean([v["p95_decision_overhead_us"] for v in test_m.values()])), 4
                    ),
                    "observability_footprint": best_cfg.observability_footprint(),
                    "best_policy_cfg": best_cfg.to_dict(),
                }
                supp_records.append(rec_entry)
                for sid, mrec in sorted(test_m.items()):
                    r = dict(mrec)
                    r["policy_label"] = label
                    supp_rows.append(r)
                supp_cache[key] = res.best_loss
                return res.best_loss

            # k = 2 pairs anchored on best_f1
            k2_losses: Dict[Tuple[str, ...], float] = {}
            for cand_f in all_5:
                if cand_f == best_f1:
                    continue
                pair = tuple(sorted((best_f1, cand_f)))
                if pair in existing_subsets:
                    print(f"  -> Skipping already-existing subset {pair} in base s_min_full.json.", flush=True)
                    k2_losses[pair] = existing_subsets[pair]
                    continue
                k2_losses[pair] = _run_supp_subset("fwd_" + "_".join(pair), pair)

            # k = 3 triples anchored on best k = 2 pair
            if k2_losses:
                best_k2 = min(k2_losses.keys(), key=lambda p: k2_losses[p])
                print(f"  => Best k=2 pair from '{best_f1}': {best_k2} (calib_loss={k2_losses[best_k2]:.5f})", flush=True)
                for cand_f in all_5:
                    if cand_f in best_k2:
                        continue
                    triple = tuple(sorted(best_k2 + (cand_f,)))
                    if triple in existing_subsets:
                        print(f"  -> Skipping already-existing subset {triple} in base s_min_full.json.", flush=True)
                        continue
                    _run_supp_subset("fwd_" + "_".join(triple), triple)

            # Optional extra subsets (e.g., R,W)
            for ex in extra_subsets:
                if ex in existing_subsets or ex in supp_cache:
                    print(f"  -> Skipping already-evaluated extra subset {ex}.", flush=True)
                    continue
                _run_supp_subset("extra_" + "_".join(ex), ex)

        _write_metrics_table(supp_rows, supp_csv)
        _save_json(
            {
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "stage": "step2_supplement_k23",
                "seed_feature": best_f1,
                "extra_subsets": [list(x) for x in extra_subsets],
                "load_multiplier": load_mult,
                "batch_size_cap": int(runtime_cfg.batch_size_cap),
                "rart_trials": trials,
                "max_workflows": max_wfs,
                "overhead_cpu_reevaluated": False,
                "ablation_records": supp_records,
            },
            supp_json,
        )
        print(f"[Bước 2 — Supplement k=2,3] Done! Saved to {supp_json} & {supp_csv}", flush=True)
        return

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


def _resolve_final_partial_policies(
    args: argparse.Namespace,
) -> Tuple[Tuple[str, ...], PolicyConfig, PolicyConfig]:
    """Resolve (active_features, proposed_adaptive_cfg, static_cfg) for Step 4.5 & Extensions.

    Priority order:
      1. `step4_1_factorial_2x2/factorial_2x2_summary.json` (if present and compatible with `--features`)
      2. `step4_partial_ablation/s_min_partial.json`
      3. `step3_partial_stress/full_adaptive_stress.json`
      4. Fallback default `("C", "P", "R", "W")`
    """
    manual_feats = (
        tuple(sorted({f.strip().upper() for f in args.features})) if args.features else None
    )

    s41_file = args.results_dir / "Partial_DAG" / "step4_1_factorial_2x2" / "factorial_2x2_summary.json"
    if s41_file.exists():
        d41 = _load_json(s41_file)
        f41 = tuple(sorted(d41["selected_features"]))
        if manual_feats is None or manual_feats == f41:
            return (
                f41,
                _policy_cfg_from_dict(d41["policies"]["both_u_rho"]),
                _policy_cfg_from_dict(d41["policies"]["static"]),
            )

    s4_file = args.results_dir / "Partial_DAG" / "step4_partial_ablation" / "s_min_partial.json"
    if s4_file.exists():
        d4 = _load_json(s4_file)
        f4 = tuple(sorted(d4["s_min_partial"]))
        if manual_feats is None or manual_feats == f4:
            prop = _policy_cfg_from_dict(d4["s_min_partial_policy"])
            stat = PolicyConfig("family2", active_features=f4)
            return f4, prop, stat

    s3_file = args.results_dir / "Partial_DAG" / "step3_partial_stress" / "full_adaptive_stress.json"
    if s3_file.exists():
        d3 = _load_json(s3_file)
        f3 = ("C", "D", "P", "R", "W")
        if manual_feats is None or manual_feats == f3:
            return (
                f3,
                _policy_cfg_from_dict(d3["proposed_full_adaptive_policy"]),
                _policy_cfg_from_dict(d3["full_state_static_partial_policy"]),
            )

    feats = manual_feats or ("C", "P", "R", "W")
    return (
        feats,
        PolicyConfig("family2", active_features=feats, use_u_gating=True, use_load_adaptation=True),
        PolicyConfig("family2", active_features=feats),
    )


def stage_step3_partial_stress(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 3 (Partial DAG): Full Adaptive (Full-5 + U + rho_t) vs. 7 Baselines across 6 Regimes."""
    out_dir = args.results_dir / "Partial_DAG" / "step3_partial_stress"
    trials = 10 if args.quick else int(args.rart_trials)
    static_trials = min(40, trials)
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)
    all_5 = ("C", "D", "P", "R", "W")

    req_prio_cfg, full_static_full_cfg = _load_step1_baselines(args.results_dir)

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
        f"[Bước 3] Full Adaptive (Full-5 + U + rho_t) vs. 7 Baselines across 6 Visibility/Noise Regimes "
        f"(adaptive_trials={trials}, static_trials={static_trials}, max_wfs={max_wfs or 'all'}, "
        f"M_batch={load_mult}x, workers={args.workers})...",
        flush=True,
    )
    all_rows: List[Dict[str, Any]] = []
    stress_summary: Dict[str, Any] = {}

    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        obs_train = ObservationMode("partial_h1", "multiplicative", 0.30)
        print("  -> Evaluating FIFO reference on Calibration (partial_h1_n30)...", flush=True)
        fifo_calib = evaluate_policy_across_scenarios(
            calib_scens, sim_params, runtime_cfg, obs_train, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        print(
            f"  -> RART-tuning Full-5 Static on partial_h1_n30 ({static_trials} trials)...",
            flush=True,
        )
        res_static_p1 = tune_family2_rart(
            "step3_full5_static_partial", all_5, calib_scens, fifo_calib,
            sim_params, runtime_cfg, obs_train,
            use_u_gating=False, use_load_adaptation=False,
            n_trials=static_trials, arrival_rate_scale=load_mult,
            executor=pool, max_workflows=max_wfs,
        )
        print(
            f"  -> RART-tuning Proposed Full Adaptive (Full-5 + U + rho_t) on partial_h1_n30 ({trials} trials)...",
            flush=True,
        )
        res_adaptive_p1 = tune_family2_rart(
            "step3_full5_proposed_adaptive", all_5, calib_scens, fifo_calib,
            sim_params, runtime_cfg, obs_train,
            use_u_gating=True, use_load_adaptation=True,
            n_trials=trials, arrival_rate_scale=load_mult,
            executor=pool, max_workflows=max_wfs,
        )

        eval_policies: Dict[str, PolicyConfig] = {
            "fifo": PolicyConfig("fifo"),
            "sjf": PolicyConfig("sjf"),
            "req_priority": req_prio_cfg,
            "autellix": PolicyConfig("autellix"),
            "heft": PolicyConfig("heft"),
            "full_state_static_full": full_static_full_cfg,
            "full_state_static_partial": res_static_p1.best_policy_cfg,
            "proposed_full_adaptive": res_adaptive_p1.best_policy_cfg,
        }

        for mode_label, obs_m in stress_modes:
            print(f"  -> Evaluating all 8 policies on Unseen Test [{mode_label}]...", flush=True)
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
                    "mean_wct_avg_s": round(float(np.mean([v["mean_wct_s"] for v in m.values()])), 4),
                    "p95_wct_avg_s": round(float(np.mean([v["p95_wct_s"] for v in m.values()])), 4),
                    "p99_wct_avg_s": round(float(np.mean([v["p99_wct_s"] for v in m.values()])), 4),
                    "mean_overhead_us": round(float(np.mean([v["mean_decision_overhead_us"] for v in m.values()])), 4),
                }

    _write_metrics_table(all_rows, out_dir / "metrics_per_scenario.csv")
    _save_json(
        {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "load_multiplier": load_mult,
            "batch_size_cap": int(runtime_cfg.batch_size_cap),
            "rart_trials": trials,
            "static_trials": static_trials,
            "max_workflows": max_wfs,
            "full_adaptive_calib_loss": round(res_adaptive_p1.best_loss, 6),
            "full_static_partial_calib_loss": round(res_static_p1.best_loss, 6),
            "proposed_full_adaptive_policy": res_adaptive_p1.best_policy_cfg.to_dict(),
            "full_state_static_partial_policy": res_static_p1.best_policy_cfg.to_dict(),
            "full_state_static_full_policy": full_static_full_cfg.to_dict(),
            "stress_summary": stress_summary,
        },
        out_dir / "full_adaptive_stress.json",
    )
    print(f"[Bước 3] Done! Saved Full Adaptive Partial Stress results to {out_dir}", flush=True)


def stage_step4_partial_ablation(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 4 (Partial DAG): Fresh Adaptive RART Ablation (U & rho_t ON) -> S_min^Partial (+ k=2,3 supplement)."""
    out_dir = args.results_dir / "Partial_DAG" / "step4_partial_ablation"
    base_json = out_dir / "s_min_partial.json"
    base_csv = out_dir / "metrics_per_scenario.csv"
    supp_json = out_dir / "supplement_k23.json"
    supp_csv = out_dir / "supplement_k23_metrics.csv"

    if args.merge_supplement:
        print("[Bước 4 — Merge Supplement] Merging supplement_k23 into s_min_partial...", flush=True)
        _merge_supplement_into_stage(base_json, base_csv, supp_json, supp_csv)
        return

    trials = 10 if args.quick else int(args.rart_trials)
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)
    all_5 = ("C", "D", "P", "R", "W")
    obs_h1 = ObservationMode("partial_h1", "multiplicative", 0.30)
    obs_fr = ObservationMode("frontier_only", "multiplicative", 0.30)

    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)

    def _eval_partial_test(
        pool: ProcessPoolExecutor,
        pcfg: PolicyConfig,
        fifo_h1: Dict[str, Dict[str, Any]],
        fifo_fr: Dict[str, Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        m_h1 = evaluate_policy_across_scenarios(
            test_scens, sim_params, runtime_cfg, obs_h1, pcfg,
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        m_fr = evaluate_policy_across_scenarios(
            test_scens, sim_params, runtime_cfg, obs_fr, pcfg,
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        l_h1, nm_h1, np95_h1 = compute_rart_objective(m_h1, fifo_h1, lam_p95=1.0)
        l_fr, nm_fr, np95_fr = compute_rart_objective(m_fr, fifo_fr, lam_p95=1.0)
        mean_ov = float(np.mean([v["mean_decision_overhead_us"] for v in m_h1.values()]))
        p95_ov = float(np.mean([v["p95_decision_overhead_us"] for v in m_h1.values()]))
        summary_fields = {
            "test_loss_h1": round(l_h1, 6),
            "test_norm_mean_wct_h1": round(nm_h1, 6),
            "test_norm_p95_wct_h1": round(np95_h1, 6),
            "test_loss_frontier": round(l_fr, 6),
            "test_norm_mean_wct_frontier": round(nm_fr, 6),
            "test_norm_p95_wct_frontier": round(np95_fr, 6),
            "mean_decision_overhead_us": round(mean_ov, 4),
            "p95_decision_overhead_us": round(p95_ov, 4),
        }
        rows_out: List[Dict[str, Any]] = []
        for reg_lbl, m_dict in (("partial_h1_n30", m_h1), ("frontier_n30", m_fr)):
            for sid, mrec in sorted(m_dict.items()):
                r = dict(mrec)
                r["obs_regime"] = reg_lbl
                rows_out.append(r)
        return summary_fields, rows_out

    if args.reeval_supplement_test:
        if not supp_json.exists():
            raise FileNotFoundError(f"Supplement JSON not found for re-evaluation: {supp_json}")
        supp_data = _load_json(supp_json)
        recs = supp_data.get("ablation_records", [])
        print(
            f"[Bước 4 — Re-eval Supplement Test] Re-evaluating {len(recs)} policies on Test "
            f"(partial_h1_n30 & frontier_n30, 0 RART trials, workers={args.workers})...",
            flush=True,
        )
        new_rows: List[Dict[str, Any]] = []
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            fifo_h1 = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_h1, PolicyConfig("fifo"),
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            fifo_fr = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_fr, PolicyConfig("fifo"),
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            for rec in recs:
                lbl = str(rec["label"])
                pcfg = _policy_cfg_from_dict(rec["best_policy_cfg"])
                print(f"  -> Test re-eval [{lbl}] features={rec['features']}...", flush=True)
                sf, rlist = _eval_partial_test(pool, pcfg, fifo_h1, fifo_fr)
                rec.update(sf)
                for r in rlist:
                    r["policy_label"] = lbl
                    new_rows.append(r)

        supp_data["overhead_cpu_reevaluated"] = True
        supp_data["reevaluated_at_utc"] = datetime.now(timezone.utc).isoformat()
        _write_metrics_table(new_rows, supp_csv)
        _save_json(supp_data, supp_json)
        print(f"[Bước 4 — Re-eval Supplement Test] Done! Updated {supp_json}", flush=True)
        return

    calib_scens = discover_scenarios(
        args.dataset_dir, "calibration", quick=args.quick, for_calibration_tuning=True
    )

    def _trials_for_subset(feats: Tuple[str, ...]) -> int:
        if len(feats) == 1:
            return 1 if feats[0] in ("P", "W") else min(15, trials)
        if len(feats) in (2, 3):
            return min(40, trials)
        return trials

    def _tune_adaptive_subset(
        pool: ProcessPoolExecutor,
        label: str,
        feats: Tuple[str, ...],
        fifo_calib: Dict[str, Dict[str, Any]],
    ) -> Tuple[PolicyConfig, float, int]:
        n_tr = _trials_for_subset(feats)
        if len(feats) == 1 and feats[0] in ("P", "W"):
            f0 = feats[0]
            print(
                f"  -> RART Adaptive [{label}] features={feats} [1-trial exact monotone shortcut]...",
                flush=True,
            )
            best_cfg = PolicyConfig(
                policy_name="family2",
                active_features=feats,
                w_low={f0: 1.0} if f0 != "W" else {},
                w_high={f0: 1.0} if f0 != "W" else {},
                lambda_u={},
                theta_w=1.0 if f0 == "W" else 0.0,
                use_u_gating=True,
                use_load_adaptation=True,
                use_p_eta_flip=True,
            )
            calib_m = evaluate_policy_across_scenarios(
                calib_scens, sim_params, runtime_cfg, obs_h1, best_cfg,
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            c_loss, _, _ = compute_rart_objective(calib_m, fifo_calib, lam_p95=1.0)
            return best_cfg, c_loss, 1

        print(
            f"  -> RART Adaptive [{label}] features={feats} (U=ON, rho_t=ON, trials={n_tr})...",
            flush=True,
        )
        res = tune_family2_rart(
            study_name=label,
            active_features=feats,
            calib_scenarios=calib_scens,
            fifo_calib_metrics=fifo_calib,
            sim_params=sim_params,
            runtime_cfg=runtime_cfg,
            obs_mode=obs_h1,
            use_u_gating=True,
            use_load_adaptation=True,
            n_trials=n_tr,
            arrival_rate_scale=load_mult,
            executor=pool,
            max_workflows=max_wfs,
        )
        return res.best_policy_cfg, res.best_loss, n_tr

    if args.supplement_k23:
        best_f1 = _resolve_seed_feature(args, base_json)
        extra_subsets = _parse_extra_subsets(args.extra_subsets)
        existing_subsets: Dict[Tuple[str, ...], float] = {}
        if base_json.exists():
            base_data = _load_json(base_json)
            for r in base_data.get("ablation_records", []):
                existing_subsets[tuple(sorted(r.get("features", [])))] = float(r["calib_loss"])

        print(
            f"[Bước 4 — Supplement k=2,3 (Adaptive U+rho_t)] Seed k=1='{best_f1}', extra={extra_subsets}, "
            f"k23_trials={min(40, trials)}, max_wfs={max_wfs or 'all'}, M_batch={load_mult}x, workers={args.workers}...",
            flush=True,
        )
        supp_records: List[Dict[str, Any]] = []
        supp_rows: List[Dict[str, Any]] = []
        supp_cache: Dict[Tuple[str, ...], float] = {}

        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            fifo_calib = evaluate_policy_across_scenarios(
                calib_scens, sim_params, runtime_cfg, obs_h1, PolicyConfig("fifo"),
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            fifo_h1 = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_h1, PolicyConfig("fifo"),
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )
            fifo_fr = evaluate_policy_across_scenarios(
                test_scens, sim_params, runtime_cfg, obs_fr, PolicyConfig("fifo"),
                arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
            )

            def _run_supp4(label: str, feats: Tuple[str, ...]) -> float:
                key = tuple(sorted(feats))
                if key in supp_cache:
                    return supp_cache[key]
                best_cfg, c_loss, n_tr = _tune_adaptive_subset(pool, label, key, fifo_calib)
                sf, rlist = _eval_partial_test(pool, best_cfg, fifo_h1, fifo_fr)
                rec_entry: Dict[str, Any] = {
                    "label": label,
                    "features": list(key),
                    "use_u_gating": True,
                    "use_load_adaptation": True,
                    "rart_trials": n_tr,
                    "calib_loss": round(c_loss, 6),
                    **sf,
                    "observability_footprint": best_cfg.observability_footprint(),
                    "best_policy_cfg": best_cfg.to_dict(),
                }
                supp_records.append(rec_entry)
                for r in rlist:
                    r["policy_label"] = label
                    supp_rows.append(r)
                supp_cache[key] = c_loss
                return c_loss

            k2_losses: Dict[Tuple[str, ...], float] = {}
            for cand_f in all_5:
                if cand_f == best_f1:
                    continue
                pair = tuple(sorted((best_f1, cand_f)))
                if pair in existing_subsets:
                    print(f"  -> Skipping already-existing subset {pair} in base s_min_partial.json.", flush=True)
                    k2_losses[pair] = existing_subsets[pair]
                    continue
                k2_losses[pair] = _run_supp4("fwd_" + "_".join(pair), pair)

            if k2_losses:
                best_k2 = min(k2_losses.keys(), key=lambda p: k2_losses[p])
                print(f"  => Best k=2 pair from '{best_f1}': {best_k2} (calib_loss={k2_losses[best_k2]:.5f})", flush=True)
                for cand_f in all_5:
                    if cand_f in best_k2:
                        continue
                    triple = tuple(sorted(best_k2 + (cand_f,)))
                    if triple in existing_subsets:
                        print(f"  -> Skipping already-existing subset {triple} in base s_min_partial.json.", flush=True)
                        continue
                    _run_supp4("fwd_" + "_".join(triple), triple)

            for ex in extra_subsets:
                if ex in existing_subsets or ex in supp_cache:
                    print(f"  -> Skipping already-evaluated extra subset {ex}.", flush=True)
                    continue
                _run_supp4("extra_" + "_".join(ex), ex)

        _write_metrics_table(supp_rows, supp_csv)
        _save_json(
            {
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "stage": "step4_supplement_k23",
                "seed_feature": best_f1,
                "extra_subsets": [list(x) for x in extra_subsets],
                "load_multiplier": load_mult,
                "batch_size_cap": int(runtime_cfg.batch_size_cap),
                "rart_trials": min(40, trials),
                "max_workflows": max_wfs,
                "overhead_cpu_reevaluated": False,
                "ablation_records": supp_records,
            },
            supp_json,
        )
        print(f"[Bước 4 — Supplement k=2,3] Done! Saved to {supp_json} & {supp_csv}", flush=True)
        return

    # --- Normal Step 4 Fresh Adaptive RART Ablation ---
    s3_file = args.results_dir / "Partial_DAG" / "step3_partial_stress" / "full_adaptive_stress.json"
    reused_full5_cfg: Optional[PolicyConfig] = None
    reused_full5_closs: Optional[float] = None
    if s3_file.exists():
        s3_data = _load_json(s3_file)
        if (
            "proposed_full_adaptive_policy" in s3_data
            and "full_adaptive_calib_loss" in s3_data
            and float(s3_data.get("load_multiplier", -1.0)) == load_mult
            and int(s3_data.get("batch_size_cap", -1)) == int(runtime_cfg.batch_size_cap)
            and s3_data.get("max_workflows", "__missing__") == max_wfs
            and int(s3_data.get("rart_trials", -1)) == trials
        ):
            reused_full5_cfg = _policy_cfg_from_dict(s3_data["proposed_full_adaptive_policy"])
            reused_full5_closs = float(s3_data["full_adaptive_calib_loss"])

    print(
        f"[Bước 4] Fresh Adaptive RART Ablation (U=ON, rho_t=ON, partial_h1_n30) "
        f"(trials={trials}, max_wfs={max_wfs or 'all'}, M_batch={load_mult}x, workers={args.workers})...",
        flush=True,
    )
    ablation_records: List[Dict[str, Any]] = []
    all_test_rows: List[Dict[str, Any]] = []
    evaluated_cache: Dict[
        Tuple[str, ...],
        Tuple[PolicyConfig, float, Dict[str, Any], List[Dict[str, Any]]],
    ] = {}

    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fifo_calib = evaluate_policy_across_scenarios(
            calib_scens, sim_params, runtime_cfg, obs_h1, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        fifo_h1 = evaluate_policy_across_scenarios(
            test_scens, sim_params, runtime_cfg, obs_h1, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )
        fifo_fr = evaluate_policy_across_scenarios(
            test_scens, sim_params, runtime_cfg, obs_fr, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )

        def _tune_and_eval_p4(
            label: str,
            feats: Tuple[str, ...],
            prebuilt_cfg: Optional[PolicyConfig] = None,
            prebuilt_closs: Optional[float] = None,
        ) -> Tuple[PolicyConfig, float]:
            key = tuple(sorted(feats))
            if key in evaluated_cache:
                prev_cfg, prev_closs, prev_rec, prev_rows = evaluated_cache[key]
                print(
                    f"  -> RART Adaptive [{label}] reusing exact in-stage result from [{prev_rec['label']}] "
                    f"for features={key}.",
                    flush=True,
                )
                dup_rec = dict(prev_rec)
                dup_rec["label"] = label
                dup_rec["reused_from"] = prev_rec["label"]
                ablation_records.append(dup_rec)
                for r0 in prev_rows:
                    r = dict(r0)
                    r["policy_label"] = label
                    all_test_rows.append(r)
                return prev_cfg, prev_closs

            if prebuilt_cfg is not None and prebuilt_closs is not None:
                print(
                    f"  -> Reusing exact Full-5 Adaptive policy from Step 3 [{label}] "
                    f"(calib_loss={prebuilt_closs:.5f}, trials={trials}).",
                    flush=True,
                )
                best_cfg, c_loss, n_tr = prebuilt_cfg, prebuilt_closs, trials
            else:
                best_cfg, c_loss, n_tr = _tune_adaptive_subset(pool, label, key, fifo_calib)

            sf, rlist = _eval_partial_test(pool, best_cfg, fifo_h1, fifo_fr)
            rec_entry: Dict[str, Any] = {
                "label": label,
                "features": list(key),
                "use_u_gating": True,
                "use_load_adaptation": True,
                "rart_trials": n_tr,
                "reused_from_step3": prebuilt_cfg is not None,
                "calib_loss": round(c_loss, 6),
                **sf,
                "observability_footprint": best_cfg.observability_footprint(),
                "best_policy_cfg": best_cfg.to_dict(),
            }
            ablation_records.append(rec_entry)
            for r in rlist:
                r_copy = dict(r)
                r_copy["policy_label"] = label
                all_test_rows.append(r_copy)
            evaluated_cache[key] = (best_cfg, c_loss, rec_entry, rlist)
            return best_cfg, c_loss

        # 1. Full-5 Adaptive reference (reused from Step 3 if matching)
        full_cfg, full_calib_loss = _tune_and_eval_p4(
            "full_5_adaptive", all_5,
            prebuilt_cfg=reused_full5_cfg,
            prebuilt_closs=reused_full5_closs,
        )
        fifo_loss = 2.0
        full_gain = max(fifo_loss - full_calib_loss, 1e-6)

        # 2. Single-feature RART (1-trial for P/W; 1-param lambda_k for C/D/R)
        single_losses: Dict[str, Tuple[PolicyConfig, float]] = {}
        for f in all_5:
            cfg, c_loss = _tune_and_eval_p4(f"single_{f}", (f,))
            single_losses[f] = (cfg, c_loss)

        # 3. Leave-One-Out RART (5 subsets of size 4, U & rho_t ON)
        for drop_f in all_5:
            sub = tuple(x for x in all_5 if x != drop_f)
            _tune_and_eval_p4(f"loo_no_{drop_f}", sub)

        # 4. Greedy Forward Selection -> lock S_min^Partial (>= 95% gain of Full-5 Adaptive)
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
                cfg, c_loss = _tune_and_eval_p4(lbl, cand_tuple)
                if c_loss < best_next_loss:
                    best_next_loss = c_loss
                    best_next_f = cand_f
                    best_next_cfg = cfg
            if best_next_f is None:
                break
            selected_feats.append(best_next_f)
            cur_loss = best_next_loss
            cur_cfg = best_next_cfg

        s_min_partial = tuple(sorted(selected_feats))
        print(
            f"  => Locked S_min^Partial = {s_min_partial} "
            f"(calib_loss={cur_loss:.5f} vs full_5_adaptive={full_calib_loss:.5f})",
            flush=True,
        )

    _write_metrics_table(all_test_rows, base_csv)
    _save_json(
        {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "load_multiplier": load_mult,
            "batch_size_cap": int(runtime_cfg.batch_size_cap),
            "rart_trials": trials,
            "max_workflows": max_wfs,
            "s_min_partial": list(s_min_partial),
            "s_min_partial_policy": cur_cfg.to_dict(),
            "full_adaptive_policy": full_cfg.to_dict(),
            "reused_full5_from_step3": reused_full5_cfg is not None,
            "ablation_records": ablation_records,
        },
        base_json,
    )
    print(f"[Bước 4] Done! Saved Partial RART Ablation results to {out_dir}", flush=True)


def stage_step4_1_factorial_u_rho(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 4.1: Explicit 2x2 Factorial Ablation (Static / +U / +rho_t / +U+rho_t) on `--features`."""
    if not args.features:
        raise ValueError(
            "`--stage step4_1` requires explicit `--features` (e.g., `--features C P R W`). "
            "Review Step 4 ablation results first, then pass the desired feature subset explicitly."
        )

    target_feats = tuple(sorted({f.strip().upper() for f in args.features if f.strip()}))
    if not target_feats or not set(target_feats).issubset(VALID_CORE_FEATURES):
        raise ValueError(
            f"Invalid `--features {args.features}`; allowed features: {sorted(VALID_CORE_FEATURES)}"
        )

    # Fail-fast algebraic guard: ensure both U and rho_t actually affect priority ordering
    has_u_target = bool(set(target_feats) & {"C", "D", "R"})
    core_count = len(set(target_feats) & {"C", "D", "P", "R"})
    has_rho_effect = (core_count >= 2) or (core_count >= 1 and "W" in target_feats)
    if not has_u_target or not has_rho_effect:
        reasons = []
        if not has_u_target:
            reasons.append("no forward-looking feature in {C, D, R} for U-gating")
        if not has_rho_effect:
            reasons.append("<=1 core feature without W makes rho_t scalar-invariant")
        raise ValueError(
            f"Selected `--features {list(target_feats)}` cannot meaningfully test 2x2 (U, rho_t) "
            f"factorial ablation: {'; '.join(reasons)}. Choose a subset with >=1 feature in {{C,D,R}} "
            f"and >=2 features total (e.g., `--features C P R W` or `--features P R W`)."
        )

    out_dir = args.results_dir / "Partial_DAG" / "step4_1_factorial_2x2"
    trials = 10 if args.quick else int(args.rart_trials)
    static_trials = min(40, trials)
    max_wfs = _effective_max_workflows(args)
    load_mult = float(args.load_multiplier)

    req_prio_cfg, full_static_full_cfg = _load_step1_baselines(args.results_dir)

    # Auto-reuse exact `both_u_rho` policy from Step 4 (or Step 3 if Full-5) when config matches 100%
    reused_both_cfg: Optional[PolicyConfig] = None
    reused_both_source: Optional[str] = None
    s4_candidates = [
        ("step4_s_min_partial", args.results_dir / "Partial_DAG" / "step4_partial_ablation" / "s_min_partial.json"),
        ("step4_supplement_k23", args.results_dir / "Partial_DAG" / "step4_partial_ablation" / "supplement_k23.json"),
    ]
    for src_lbl, cand_path in s4_candidates:
        if reused_both_cfg is not None or not cand_path.exists():
            continue
        cdata = _load_json(cand_path)
        if (
            float(cdata.get("load_multiplier", -1.0)) == load_mult
            and int(cdata.get("batch_size_cap", -1)) == int(runtime_cfg.batch_size_cap)
            and cdata.get("max_workflows", "__missing__") == max_wfs
        ):
            for rec in cdata.get("ablation_records", []):
                if (
                    tuple(sorted(rec.get("features", []))) == target_feats
                    and bool(rec.get("use_u_gating", False))
                    and bool(rec.get("use_load_adaptation", False))
                    and int(rec.get("rart_trials", -1)) == trials
                ):
                    reused_both_cfg = _policy_cfg_from_dict(rec["best_policy_cfg"])
                    reused_both_source = f"{src_lbl}:{rec['label']}"
                    break

    if reused_both_cfg is None and target_feats == ("C", "D", "P", "R", "W"):
        s3_file = args.results_dir / "Partial_DAG" / "step3_partial_stress" / "full_adaptive_stress.json"
        if s3_file.exists():
            s3_data = _load_json(s3_file)
            if (
                float(s3_data.get("load_multiplier", -1.0)) == load_mult
                and int(s3_data.get("batch_size_cap", -1)) == int(runtime_cfg.batch_size_cap)
                and s3_data.get("max_workflows", "__missing__") == max_wfs
                and int(s3_data.get("rart_trials", -1)) == trials
            ):
                reused_both_cfg = _policy_cfg_from_dict(s3_data["proposed_full_adaptive_policy"])
                reused_both_source = "step3_full_adaptive"

    calib_scens = discover_scenarios(
        args.dataset_dir, "calibration", quick=args.quick, for_calibration_tuning=True
    )
    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)
    obs_train = ObservationMode("partial_h1", "multiplicative", 0.30)

    print(
        f"[Bước 4.1 — 2x2 Factorial U & rho_t] Target features={target_feats} "
        f"(trials={trials}, static_trials={static_trials}, max_wfs={max_wfs or 'all'}, "
        f"M_batch={load_mult}x, workers={args.workers})...",
        flush=True,
    )

    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        fifo_calib = evaluate_policy_across_scenarios(
            calib_scens, sim_params, runtime_cfg, obs_train, PolicyConfig("fifo"),
            arrival_rate_scale=load_mult, executor=pool, max_workflows=max_wfs,
        )

        print(f"  -> [1/4] Tuning 'static' (U=OFF, rho_t=OFF, {static_trials} trials)...", flush=True)
        res_static = tune_family2_rart(
            "step4_1_static", target_feats, calib_scens, fifo_calib,
            sim_params, runtime_cfg, obs_train,
            use_u_gating=False, use_load_adaptation=False,
            n_trials=static_trials, arrival_rate_scale=load_mult,
            executor=pool, max_workflows=max_wfs,
        )
        print(f"  -> [2/4] Tuning 'only_u' (U=ON, rho_t=OFF, {trials} trials)...", flush=True)
        res_only_u = tune_family2_rart(
            "step4_1_only_u", target_feats, calib_scens, fifo_calib,
            sim_params, runtime_cfg, obs_train,
            use_u_gating=True, use_load_adaptation=False,
            n_trials=trials, arrival_rate_scale=load_mult,
            executor=pool, max_workflows=max_wfs,
        )
        print(f"  -> [3/4] Tuning 'only_rho' (U=OFF, rho_t=ON, {trials} trials)...", flush=True)
        res_only_rho = tune_family2_rart(
            "step4_1_only_rho", target_feats, calib_scens, fifo_calib,
            sim_params, runtime_cfg, obs_train,
            use_u_gating=False, use_load_adaptation=True,
            n_trials=trials, arrival_rate_scale=load_mult,
            executor=pool, max_workflows=max_wfs,
        )
        if reused_both_cfg is not None:
            print(
                f"  -> [4/4] Reusing exact 'both_u_rho' (U=ON, rho_t=ON) from {reused_both_source}.",
                flush=True,
            )
            both_cfg = reused_both_cfg
        else:
            print(f"  -> [4/4] Tuning 'both_u_rho' (U=ON, rho_t=ON, {trials} trials)...", flush=True)
            res_both = tune_family2_rart(
                "step4_1_both_u_rho", target_feats, calib_scens, fifo_calib,
                sim_params, runtime_cfg, obs_train,
                use_u_gating=True, use_load_adaptation=True,
                n_trials=trials, arrival_rate_scale=load_mult,
                executor=pool, max_workflows=max_wfs,
            )
            both_cfg = res_both.best_policy_cfg

        compare_policies: Dict[str, PolicyConfig] = {
            "fifo": PolicyConfig("fifo"),
            "sjf": PolicyConfig("sjf"),
            "req_priority": req_prio_cfg,
            "autellix": PolicyConfig("autellix"),
            "heft": PolicyConfig("heft"),
            "full_state_static_full": full_static_full_cfg,
            "static": res_static.best_policy_cfg,
            "only_u": res_only_u.best_policy_cfg,
            "only_rho": res_only_rho.best_policy_cfg,
            "both_u_rho": both_cfg,
        }

        all_rows: List[Dict[str, Any]] = []
        summary: Dict[str, Any] = {}
        deltas_vs_static: Dict[str, Any] = {}

        for regime_name, obs_eval in (
            ("full_clean", ObservationMode("full", "none", 0.0)),
            ("partial_h1_n30", ObservationMode("partial_h1", "multiplicative", 0.30)),
            ("frontier_n30", ObservationMode("frontier_only", "multiplicative", 0.30)),
        ):
            print(f"  -> Evaluating all 10 policies on Unseen Test [{regime_name}]...", flush=True)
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

            base_l = max(summary[regime_name]["static"]["loss_L"], 1e-9)
            deltas_vs_static[regime_name] = {
                lbl: {
                    "loss_diff": round(summary[regime_name][lbl]["loss_L"] - base_l, 6),
                    "rel_reduction_pct": round(100.0 * (base_l - summary[regime_name][lbl]["loss_L"]) / base_l, 3),
                }
                for lbl in ("only_u", "only_rho", "both_u_rho")
            }

    _write_metrics_table(all_rows, out_dir / "metrics_per_scenario.csv")
    _save_json(
        {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "load_multiplier": load_mult,
            "batch_size_cap": int(runtime_cfg.batch_size_cap),
            "rart_trials": trials,
            "static_trials": static_trials,
            "max_workflows": max_wfs,
            "selected_features": list(target_feats),
            "reused_both_u_rho_from": reused_both_source,
            "policies": {
                "static": res_static.best_policy_cfg.to_dict(),
                "only_u": res_only_u.best_policy_cfg.to_dict(),
                "only_rho": res_only_rho.best_policy_cfg.to_dict(),
                "both_u_rho": both_cfg.to_dict(),
            },
            "factorial_deltas_vs_static": deltas_vs_static,
            "summary": summary,
        },
        out_dir / "factorial_2x2_summary.json",
    )
    print(f"[Bước 4.1] Done! Saved 2x2 Factorial (U, rho_t) results to {out_dir}", flush=True)


def stage_step4_5_hpc_scalability(
    args: argparse.Namespace,
    sim_params: SimulatorParams,
    base_runtime_cfg: VidurRuntimeConfig,
) -> None:
    """Bước 4.5 (HPC Multi-GPU): 1x / 2x / 4x A100 Push LOR + Local Priority Queue (R5a)."""
    out_dir = args.results_dir / "Partial_DAG" / "step4_5_hpc_scalability"
    sel_feats, proposed_cfg, static_cfg = _resolve_final_partial_policies(args)
    req_prio_cfg, _ = _load_step1_baselines(args.results_dir)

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
        f"[Bước 4.5 - HPC Scalability] Running 1x, 2x, 4x A100 Push LOR sweeps on features={sel_feats} "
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
            "selected_features": list(sel_feats),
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

    s_min_partial, prop_cfg, _ = _resolve_final_partial_policies(args)

    calib_scens = discover_scenarios(
        args.dataset_dir, "calibration", quick=args.quick, for_calibration_tuning=True
    )
    test_scens = discover_scenarios(args.dataset_dir, "test", quick=args.quick)
    obs_p1 = ObservationMode("partial_h1", "multiplicative", 0.30)

    ext_summary: Dict[str, Any] = {
        "load_multiplier": load_mult,
        "batch_size_cap": int(runtime_cfg.batch_size_cap),
        "selected_features": list(s_min_partial),
        "pareto_objective_c": {},
        "layer2_tiny_mlp": {},
    }

    print(
        f"[Extensions] Running Pareto Objective (c) & Defense Layer 2 Tiny MLP on features={s_min_partial} "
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
        "step4": stage_step4_partial_ablation,
        "step4_1": stage_step4_1_factorial_u_rho,
        "step4_5": stage_step4_5_hpc_scalability,
        "extensions": stage_extensions,
    }
    dispatch[args.stage](args, sim_params, runtime_cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
