"""Parallel RART (Remove And Re-tune) Optimizer using Optuna TPE & CMA-ES.

Implements Methodology_Resolution.md (§4.3, §5, D6, D7, D8) and R4/R6:
  - Strict Calibration / Test separation: tunes theta*(S) exclusively on Calibration Set.
  - Persistent ProcessPoolExecutor keeps Vidur's RandomForrestExecutionTimePredictor
    warm in RAM on each worker across all optimization trials (5-10x speedup on 9800X3D).
  - Supports:
      * Baseline 3 (`req_priority`) 1-parameter aging tuning (Decision R6)
      * Family-2 subset RART tuning (Step 2 Full DAG & Step 3-4 Partial/Adaptive)
      * Defense Layer 1 Swap Tests (`c_variant`, `w_variant`)
      * Pareto Objective (c) (`lam_p95` in {0.0, 1.0, 3.0})
      * Defense Layer 2 Tiny MLP cross-check via CMA-ES
"""

from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from .config import (
    ObservationMode,
    PolicyConfig,
    SimulatorParams,
    VidurRuntimeConfig,
)
from .metrics_collector import compute_rart_objective, compute_run_metrics
from .policies import tiny_mlp_param_count
from .simulator_engine import AgenticSimulator
from .workflow_manager import load_workflows_jsonl


# Per-worker JSONL cache so workers do not re-parse the same Calibration JSONL on every trial
_WORKER_WORKFLOW_CACHE: Dict[str, List[Dict[str, Any]]] = {}


def _run_single_scenario_task(
    args: Tuple[
        str,
        str,
        SimulatorParams,
        VidurRuntimeConfig,
        ObservationMode,
        PolicyConfig,
        int,
        float,
        Optional[int],
    ]
) -> Tuple[str, Dict[str, Any]]:
    """Top-level picklable worker function executed inside ProcessPoolExecutor."""
    (
        scenario_id,
        jsonl_path_str,
        sim_params,
        runtime_cfg,
        obs_mode,
        policy_cfg,
        realization_seed,
        arrival_rate_scale,
        max_workflows,
    ) = args

    if jsonl_path_str not in _WORKER_WORKFLOW_CACHE:
        _WORKER_WORKFLOW_CACHE[jsonl_path_str] = load_workflows_jsonl(Path(jsonl_path_str))
    raw_wfs = _WORKER_WORKFLOW_CACHE[jsonl_path_str]
    if max_workflows is not None and len(raw_wfs) > max_workflows:
        raw_wfs = raw_wfs[:max_workflows]

    sim = AgenticSimulator(
        raw_workflows=raw_wfs,
        sim_params=sim_params,
        runtime_cfg=runtime_cfg,
        obs_mode=obs_mode,
        policy_cfg=policy_cfg,
        realization_seed=realization_seed,
        arrival_rate_scale=arrival_rate_scale,
    )
    res = sim.run()
    metrics = compute_run_metrics(res, policy_cfg, scenario_id)
    return scenario_id, metrics


def evaluate_policy_across_scenarios(
    scenario_paths: Dict[str, Path],
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
    obs_mode: ObservationMode,
    policy_cfg: PolicyConfig,
    realization_seed: int = 2026,
    arrival_rate_scale: float = 1.0,
    executor: Optional[ProcessPoolExecutor] = None,
    workers: int = 1,
    max_workflows: Optional[int] = None,
) -> Dict[str, Dict[str, Any]]:
    """Evaluate one PolicyConfig across all scenarios in `scenario_paths` (parallelized)."""
    tasks = [
        (
            sid,
            str(path),
            sim_params,
            runtime_cfg,
            obs_mode,
            policy_cfg,
            realization_seed,
            arrival_rate_scale,
            max_workflows,
        )
        for sid, path in sorted(scenario_paths.items())
    ]

    out: Dict[str, Dict[str, Any]] = {}
    if executor is not None:
        for sid, metrics in executor.map(_run_single_scenario_task, tasks):
            out[sid] = metrics
    elif workers > 1 and len(tasks) > 1:
        with ProcessPoolExecutor(max_workers=min(workers, len(tasks))) as pool:
            for sid, metrics in pool.map(_run_single_scenario_task, tasks):
                out[sid] = metrics
    else:
        for t in tasks:
            sid, metrics = _run_single_scenario_task(t)
            out[sid] = metrics
    return out


@dataclass
class RARTResult:
    """Output of one RART calibration study."""

    study_name: str
    best_policy_cfg: PolicyConfig
    best_loss: float
    best_norm_mean_wct: float
    best_norm_p95_wct: float
    n_trials: int
    lam_p95: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "study_name": self.study_name,
            "best_loss": round(self.best_loss, 6),
            "best_norm_mean_wct": round(self.best_norm_mean_wct, 6),
            "best_norm_p95_wct": round(self.best_norm_p95_wct, 6),
            "n_trials": self.n_trials,
            "lam_p95": self.lam_p95,
            "best_policy_cfg": self.best_policy_cfg.to_dict(),
        }


def tune_req_priority(
    calib_scenarios: Dict[str, Path],
    fifo_calib_metrics: Dict[str, Dict[str, Any]],
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
    obs_mode: ObservationMode,
    n_trials: int = 25,
    lam_p95: float = 1.0,
    seed: int = 42,
    arrival_rate_scale: float = 1.0,
    executor: Optional[ProcessPoolExecutor] = None,
    workers: int = 1,
    max_workflows: Optional[int] = None,
) -> RARTResult:
    """Fairly RART-tune the single request-level aging parameter for Baseline 3 (Decision R6)."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="minimize", sampler=sampler)

    best_meta: Dict[str, Any] = {"loss": float("inf"), "norm_mean": 1.0, "norm_p95": 1.0, "cfg": None}
    t_study = time.perf_counter()

    def objective(trial: optuna.Trial) -> float:
        t_trial = time.perf_counter()
        theta_req = trial.suggest_float("theta_req", 0.0, 5.0)
        cfg = PolicyConfig(policy_name="req_priority", theta_req=theta_req)
        metrics = evaluate_policy_across_scenarios(
            calib_scenarios,
            sim_params,
            runtime_cfg,
            obs_mode,
            cfg,
            arrival_rate_scale=arrival_rate_scale,
            executor=executor,
            workers=workers,
            max_workflows=max_workflows,
        )
        loss, nm, np95 = compute_rart_objective(metrics, fifo_calib_metrics, lam_p95=lam_p95)
        if loss < best_meta["loss"]:
            best_meta.update({"loss": loss, "norm_mean": nm, "norm_p95": np95, "cfg": cfg})
        dt = time.perf_counter() - t_trial
        total_dt = time.perf_counter() - t_study
        print(
            f"    [RART baseline3_req_priority] Trial {trial.number + 1}/{n_trials} | "
            f"theta_req={theta_req:.3f} | loss={loss:.5f} (best={best_meta['loss']:.5f}) | "
            f"{dt:.1f}s (elapsed {total_dt:.1f}s)",
            flush=True,
        )
        return loss

    study.optimize(objective, n_trials=n_trials)
    return RARTResult(
        study_name="baseline3_req_priority",
        best_policy_cfg=best_meta["cfg"],
        best_loss=best_meta["loss"],
        best_norm_mean_wct=best_meta["norm_mean"],
        best_norm_p95_wct=best_meta["norm_p95"],
        n_trials=n_trials,
        lam_p95=lam_p95,
    )


def tune_family2_rart(
    study_name: str,
    active_features: Tuple[str, ...],
    calib_scenarios: Dict[str, Path],
    fifo_calib_metrics: Dict[str, Dict[str, Any]],
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
    obs_mode: ObservationMode,
    use_u_gating: bool = False,
    use_load_adaptation: bool = False,
    c_variant: str = "canonical",
    w_variant: str = "wf_log",
    n_trials: int = 60,
    lam_p95: float = 1.0,
    seed: int = 42,
    arrival_rate_scale: float = 1.0,
    executor: Optional[ProcessPoolExecutor] = None,
    workers: int = 1,
    max_workflows: Optional[int] = None,
) -> RARTResult:
    """RART Bayesian Optimization (Optuna TPE) for any Family-2 feature subset S."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="minimize", sampler=sampler)

    feat_set = set(active_features)
    core_keys = [k for k in ("C", "D", "P", "R") if k in feat_set]
    gated_keys = [k for k in ("C", "D", "R") if k in feat_set]
    # Exact algebraic reduction: when a single core feature k in {C, D, R} runs without W
    # under U-gating, any positive scalar w_{k,0}(rho_t) > 0 cancels out across intra-queue
    # ranking, leaving lambda_u[k] as the sole effective parameter.
    single_u_only = (len(core_keys) == 1) and ("W" not in feat_set) and use_u_gating and bool(gated_keys)

    best_meta: Dict[str, Any] = {"loss": float("inf"), "norm_mean": 1.0, "norm_p95": 1.0, "cfg": None}
    t_study = time.perf_counter()

    def objective(trial: optuna.Trial) -> float:
        t_trial = time.perf_counter()
        w_low: Dict[str, float] = {}
        w_high: Dict[str, float] = {}
        if single_u_only:
            k0 = core_keys[0]
            w_low[k0] = 1.0
            w_high[k0] = 1.0
        else:
            for k in core_keys:
                w_low[k] = trial.suggest_float(f"w_low_{k}", 0.0, 3.0)
                if use_load_adaptation:
                    w_high[k] = trial.suggest_float(f"w_high_{k}", 0.0, 3.0)
                else:
                    w_high[k] = w_low[k]

        lambda_u: Dict[str, float] = {}
        if use_u_gating:
            for k in gated_keys:
                lambda_u[k] = trial.suggest_float(f"lambda_u_{k}", 0.0, 4.0)

        theta_w = trial.suggest_float("theta_w", 0.0, 5.0) if "W" in feat_set else 0.0

        cfg = PolicyConfig(
            policy_name="family2",
            active_features=active_features,
            w_low=w_low,
            w_high=w_high,
            lambda_u=lambda_u,
            theta_w=theta_w,
            use_u_gating=use_u_gating,
            use_load_adaptation=use_load_adaptation,
            use_p_eta_flip=True,
            c_variant=c_variant,
            w_variant=w_variant,
        )
        metrics = evaluate_policy_across_scenarios(
            calib_scenarios,
            sim_params,
            runtime_cfg,
            obs_mode,
            cfg,
            arrival_rate_scale=arrival_rate_scale,
            executor=executor,
            workers=workers,
            max_workflows=max_workflows,
        )
        loss, nm, np95 = compute_rart_objective(metrics, fifo_calib_metrics, lam_p95=lam_p95)
        if loss < best_meta["loss"]:
            best_meta.update({"loss": loss, "norm_mean": nm, "norm_p95": np95, "cfg": cfg})
        dt = time.perf_counter() - t_trial
        total_dt = time.perf_counter() - t_study
        print(
            f"    [RART {study_name}] Trial {trial.number + 1}/{n_trials} | "
            f"loss={loss:.5f} (best={best_meta['loss']:.5f}, mean={nm:.4f}, p95={np95:.4f}) | "
            f"{dt:.1f}s (elapsed {total_dt:.1f}s)",
            flush=True,
        )
        return loss

    study.optimize(objective, n_trials=n_trials)
    return RARTResult(
        study_name=study_name,
        best_policy_cfg=best_meta["cfg"],
        best_loss=best_meta["loss"],
        best_norm_mean_wct=best_meta["norm_mean"],
        best_norm_p95_wct=best_meta["norm_p95"],
        n_trials=n_trials,
        lam_p95=lam_p95,
    )


def tune_tiny_mlp_cmaes(
    study_name: str,
    active_features: Tuple[str, ...],
    calib_scenarios: Dict[str, Path],
    fifo_calib_metrics: Dict[str, Dict[str, Any]],
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
    obs_mode: ObservationMode,
    use_u_gating: bool = True,
    use_load_adaptation: bool = True,
    hidden_dim: int = 8,
    max_evals: int = 80,
    lam_p95: float = 1.0,
    seed: int = 42,
    arrival_rate_scale: float = 1.0,
    executor: Optional[ProcessPoolExecutor] = None,
    workers: int = 1,
    max_workflows: Optional[int] = None,
) -> RARTResult:
    """Defense Layer 2: optimize Tiny 2-Layer MLP via CMA-ES (Model-Class Robustness Check)."""
    import cma

    dim = tiny_mlp_param_count(input_dim=7, hidden_dim=hidden_dim)
    x0 = np.zeros(dim, dtype=np.float64)
    es = cma.CMAEvolutionStrategy(
        x0,
        0.5,
        {"seed": seed, "maxfevals": max_evals, "verbose": -9},
    )

    best_meta: Dict[str, Any] = {"loss": float("inf"), "norm_mean": 1.0, "norm_p95": 1.0, "cfg": None}
    n_evals = 0
    t_study = time.perf_counter()

    while not es.stop():
        solutions = es.ask()
        losses: List[float] = []
        for sol in solutions:
            t_eval = time.perf_counter()
            n_evals += 1
            cfg = PolicyConfig(
                policy_name="tiny_mlp",
                active_features=active_features,
                use_u_gating=use_u_gating,
                use_load_adaptation=use_load_adaptation,
                mlp_weights=[float(v) for v in sol],
                mlp_hidden_dim=hidden_dim,
            )
            metrics = evaluate_policy_across_scenarios(
                calib_scenarios,
                sim_params,
                runtime_cfg,
                obs_mode,
                cfg,
                arrival_rate_scale=arrival_rate_scale,
                executor=executor,
                workers=workers,
                max_workflows=max_workflows,
            )
            loss, nm, np95 = compute_rart_objective(metrics, fifo_calib_metrics, lam_p95=lam_p95)
            losses.append(loss)
            if loss < best_meta["loss"]:
                best_meta.update({"loss": loss, "norm_mean": nm, "norm_p95": np95, "cfg": cfg})
            dt = time.perf_counter() - t_eval
            total_dt = time.perf_counter() - t_study
            print(
                f"    [CMA-ES {study_name}] Eval {n_evals}/{max_evals} | "
                f"loss={loss:.5f} (best={best_meta['loss']:.5f}) | "
                f"{dt:.1f}s (elapsed {total_dt:.1f}s)",
                flush=True,
            )
        es.tell(solutions, losses)

    return RARTResult(
        study_name=study_name,
        best_policy_cfg=best_meta["cfg"],
        best_loss=best_meta["loss"],
        best_norm_mean_wct=best_meta["norm_mean"],
        best_norm_p95_wct=best_meta["norm_p95"],
        n_trials=n_evals,
        lam_p95=lam_p95,
    )
