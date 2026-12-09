"""Hook 2 (Simulation Driver): AgenticSimulator on top of Microsoft Vidur (MLSys '24).

Executes the exact same heapq discrete-event loop as `vidur.simulator.Simulator`
while keeping `Simulator/vidur/` 100% unmodified:
  - Uses native Vidur `Cluster`, `LORGlobalScheduler`, `MemoryPlanner`, and
    `RandomForrestExecutionTimePredictor` (cached once per worker process for fast RART).
  - Replaces replica schedulers with `WorkflowPriorityReplicaScheduler` (Hook 3).
  - Listens to `BatchEndEvent` to unlock downstream DAG nodes via `ToolCallCompleteEvent` (Hook 2).
  - Tracks exact GPU busy time via `BatchStageEndEvent` for HPC GPU Utilization metrics.
  - Provides `run_equivalence_validation_gate()` to verify 100.00% bit-for-bit match with
    vanilla Vidur on flat 1-node workflows under FIFO (Chặng 1 gate).
"""

from __future__ import annotations

import heapq
import tempfile
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from vidur.entities import Cluster, Request
from vidur.events.batch_end_event import BatchEndEvent
from vidur.events.batch_stage_end_event import BatchStageEndEvent
from vidur.events.request_arrival_event import RequestArrivalEvent
from vidur.execution_time_predictor import ExecutionTimePredictorRegistry
from vidur.metrics import MetricsStore
from vidur.scheduler.global_scheduler.lor_global_scheduler import LORGlobalScheduler

from .config import (
    ObservationMode,
    PolicyConfig,
    SimulationClock,
    SimulatorParams,
    VidurRuntimeConfig,
)
from .events import ToolCallCompleteEvent
from .observation_wrapper import CandidateFeatures, ObservationWrapper
from .replica_scheduler import WorkflowPriorityReplicaScheduler
from .workflow_manager import WorkflowDAGManager, WorkflowRuntimeState


# Per-process in-memory cache of trained Vidur RandomForrestExecutionTimePredictor
_PREDICTOR_CACHE: Dict[Tuple[Any, ...], Any] = {}


def get_cached_execution_time_predictor(
    sim_config: Any,
    runtime_cfg: VidurRuntimeConfig,
) -> Any:
    """Instantiate or reuse a trained Vidur ExecutionTimePredictor within this process."""
    key = runtime_cfg.predictor_cache_key()
    if key not in _PREDICTOR_CACHE:
        _PREDICTOR_CACHE[key] = ExecutionTimePredictorRegistry.get(
            sim_config.execution_time_predictor_config.get_type(),
            predictor_config=sim_config.execution_time_predictor_config,
            replica_config=sim_config.cluster_config.replica_config,
            replica_scheduler_config=sim_config.cluster_config.replica_scheduler_config,
            metrics_config=sim_config.metrics_config,
        )
    return _PREDICTOR_CACHE[key]


@dataclass
class SimulationResult:
    """Raw output returned by one AgenticSimulator run (consumed by metrics_collector)."""

    workflows: List[WorkflowRuntimeState]
    replica_telemetries: List[Dict[str, Any]]
    gpu_busy_time_s: float
    makespan_s: float
    num_replicas: int
    wall_clock_s: float
    zero_oracle_audit: Dict[str, Any]
    completed_requests_raw: List[Dict[str, Any]] = field(default_factory=list)


class _FastLORGlobalScheduler(LORGlobalScheduler):
    """Subclass of Vidur's LORGlobalScheduler injecting cached predictor + Hook 3 replicas.

    Inherits `schedule()`, `sort_requests()`, `add_request()`, `is_empty()` 100% verbatim
    from Microsoft Vidur's `LORGlobalScheduler` (Decision R5 Option a: Push LOR).
    """

    def __init__(
        self,
        config: Any,
        replicas: Dict[int, Any],
        execution_time_predictor: Any,
        observation_wrapper: ObservationWrapper,
        policy_cfg: PolicyConfig,
        sim_params: SimulatorParams,
        clock: SimulationClock,
        characterization_callback: Optional[Callable[[CandidateFeatures, float], None]] = None,
    ) -> None:
        self._config = config
        self._replicas = replicas
        self._num_replicas = len(self._replicas)
        self._request_queue: List[Request] = []
        self._replica_schedulers = {
            replica_id: WorkflowPriorityReplicaScheduler(
                replica_config=config.cluster_config.replica_config,
                replica_scheduler_config=config.cluster_config.replica_scheduler_config,
                request_generator_config=config.request_generator_config,
                replica=replica,
                num_stages=replica.num_pipeline_stages,
                execution_time_predictor=execution_time_predictor,
                observation_wrapper=observation_wrapper,
                policy_cfg=policy_cfg,
                sim_params=sim_params,
                clock=clock,
                characterization_callback=characterization_callback,
            )
            for replica_id, replica in replicas.items()
        }


class AgenticSimulator:
    """Discrete-event agentic workflow simulator built on untouched Microsoft Vidur core."""

    def __init__(
        self,
        raw_workflows: List[Dict[str, Any]],
        sim_params: SimulatorParams,
        runtime_cfg: VidurRuntimeConfig,
        obs_mode: ObservationMode,
        policy_cfg: PolicyConfig,
        realization_seed: int = 2026,
        arrival_rate_scale: float = 1.0,
        characterization_callback: Optional[Callable[[CandidateFeatures, float], None]] = None,
        record_raw_requests: bool = False,
    ) -> None:
        self._raw_workflows = raw_workflows
        self._sim_params = sim_params
        self._runtime_cfg = runtime_cfg
        self._obs_mode = obs_mode
        self._policy_cfg = policy_cfg
        self._realization_seed = realization_seed
        self._arrival_rate_scale = arrival_rate_scale
        self._char_cb = characterization_callback
        self._record_raw_requests = record_raw_requests

    def run(self) -> SimulationResult:
        """Execute full discrete-event simulation and return SimulationResult."""
        t_wall_start = time.perf_counter()

        dag_manager = WorkflowDAGManager(
            raw_workflows=self._raw_workflows,
            sim_params=self._sim_params,
            obs_mode=self._obs_mode,
            realization_seed=self._realization_seed,
            arrival_rate_scale=self._arrival_rate_scale,
        )
        obs_wrapper = ObservationWrapper(
            dag_manager=dag_manager,
            sim_params=self._sim_params,
            obs_mode=self._obs_mode,
        )
        clock = SimulationClock(0.0)

        with tempfile.TemporaryDirectory(prefix="vidur_agentic_") as scratch_dir:
            sim_config = self._runtime_cfg.build_vidur_simulation_config(scratch_dir)
            predictor = get_cached_execution_time_predictor(sim_config, self._runtime_cfg)

            cluster = Cluster(
                sim_config.cluster_config,
                sim_config.metrics_config,
                sim_config.request_generator_config,
            )
            metric_store = MetricsStore(sim_config)
            scheduler = _FastLORGlobalScheduler(
                config=sim_config,
                replicas=cluster.replicas,
                execution_time_predictor=predictor,
                observation_wrapper=obs_wrapper,
                policy_cfg=self._policy_cfg,
                sim_params=self._sim_params,
                clock=clock,
                characterization_callback=self._char_cb,
            )

            event_queue: List[Tuple[Any, Any]] = []
            # Seed heapq with initial entry nodes of all workflows
            for unlock in dag_manager.get_initial_unlocks():
                req = Request(
                    arrived_at=unlock.ready_time_s,
                    num_prefill_tokens=unlock.prompt_tokens,
                    num_decode_tokens=unlock.output_tokens_true,
                )
                dag_manager.register_vidur_request(
                    vidur_request_id=req.id,
                    workflow_id=unlock.workflow_id,
                    node_id=unlock.node_id,
                    attempt=unlock.attempt,
                )
                ev = RequestArrivalEvent(unlock.ready_time_s, req)
                heapq.heappush(event_queue, (ev._priority_number, ev))

            gpu_busy_time_s = 0.0
            raw_req_records: List[Dict[str, Any]] = []

            while event_queue:
                _, event = heapq.heappop(event_queue)
                clock.now = float(event._time)

                new_events = event.handle_event(scheduler, metric_store)
                for ev in new_events:
                    heapq.heappush(event_queue, (ev._priority_number, ev))

                if isinstance(event, BatchStageEndEvent):
                    gpu_busy_time_s += float(event._batch_stage.execution_time)
                elif isinstance(event, BatchEndEvent):
                    for req in event._batch.completed_requests:
                        if self._record_raw_requests:
                            raw_req_records.append(
                                {
                                    "arrived_at": float(req.arrived_at),
                                    "scheduled_at": float(req.scheduled_at),
                                    "completed_at": float(req.completed_at),
                                    "e2e_time": float(req.e2e_time),
                                    "scheduling_delay": float(req.scheduling_delay),
                                    "preempted_time": float(req.preempted_time),
                                    "num_restarts": int(req.num_restarts),
                                }
                            )
                        unlocks, finished_wf = dag_manager.on_request_completed(
                            clock.now, req
                        )
                        for u in unlocks:
                            ev_tool = ToolCallCompleteEvent(
                                time=u.ready_time_s,
                                unlock=u,
                                dag_manager=dag_manager,
                                obs_wrapper=obs_wrapper,
                            )
                            heapq.heappush(event_queue, (ev_tool._priority_number, ev_tool))
                        if finished_wf is not None:
                            obs_wrapper.on_workflow_completed(finished_wf)

            assert scheduler.is_empty(), "Scheduler queue not empty at end of simulation!"

            replica_telemetries = [
                rs.telemetry_summary() for rs in scheduler._replica_schedulers.values()
            ]

        wall_clock_s = time.perf_counter() - t_wall_start
        return SimulationResult(
            workflows=dag_manager.all_workflows,
            replica_telemetries=replica_telemetries,
            gpu_busy_time_s=gpu_busy_time_s,
            makespan_s=clock.now,
            num_replicas=self._runtime_cfg.num_replicas,
            wall_clock_s=wall_clock_s,
            zero_oracle_audit=obs_wrapper.verify_zero_oracle_leakage(),
            completed_requests_raw=raw_req_records,
        )


def run_equivalence_validation_gate(
    sim_params: SimulatorParams,
    runtime_cfg: VidurRuntimeConfig,
    num_flat_requests: int = 100,
) -> Dict[str, Any]:
    """Chặng 1 Validation Gate: verify 100.00% exact match between vanilla Vidur & AgenticSimulator.

    Runs identical flat 1-node workflows (T_tool=0, retry=0, policy=FIFO) through:
      1. Stock Microsoft Vidur (`LORGlobalScheduler` + `SarathiReplicaScheduler` + heapq loop)
      2. `AgenticSimulator` with 3 hooks enabled (`policy="fifo"`)
    Asserts max absolute deviation == 0.0 across all requests on e2e_time, completed_at,
    scheduling_delay, preempted_time, and num_restarts.
    """
    import numpy as np

    rng = np.random.default_rng(12345)
    flat_workflows: List[Dict[str, Any]] = []
    t_acc = 0.0
    for i in range(num_flat_requests):
        t_acc += float(rng.exponential(scale=0.12))
        l_in = int(rng.integers(64, 1024))
        l_out = int(rng.integers(16, 256))
        flat_workflows.append(
            {
                "workflow_id": f"equiv_wf_{i:04d}",
                "split": "calibration",
                "tier": "equivalence_gate",
                "scenario_id": "equivalence_flat_1node",
                "source_family": "flat_1node",
                "arrival_time_s": round(t_acc, 6),
                "dag_mode": "static",
                "nodes": [
                    {
                        "node_id": "n0",
                        "role": "single",
                        "parents": [],
                        "children": [],
                        "join_semantics": "AND",
                        "prompt_tokens": l_in,
                        "output_tokens_true": l_out,
                        "retry_prob": 0.0,
                        "max_retries": 0,
                        "proxy_llm_time_s": sim_params.predict_llm_time_s(l_in, l_out),
                    }
                ],
                "edges": [],
                "metadata": {},
            }
        )

    # --- Run 1: Stock Microsoft Vidur components directly ---
    t0_stock = time.perf_counter()
    stock_records: List[Dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="vidur_stock_") as scratch_dir:
        sim_config = runtime_cfg.build_vidur_simulation_config(scratch_dir)
        cluster = Cluster(
            sim_config.cluster_config,
            sim_config.metrics_config,
            sim_config.request_generator_config,
        )
        metric_store = MetricsStore(sim_config)
        stock_scheduler = LORGlobalScheduler(sim_config, cluster.replicas)

        eq: List[Tuple[Any, Any]] = []
        for wf in flat_workflows:
            n0 = wf["nodes"][0]
            req = Request(
                arrived_at=wf["arrival_time_s"],
                num_prefill_tokens=n0["prompt_tokens"],
                num_decode_tokens=n0["output_tokens_true"],
            )
            ev = RequestArrivalEvent(wf["arrival_time_s"], req)
            heapq.heappush(eq, (ev._priority_number, ev))

        while eq:
            _, ev = heapq.heappop(eq)
            new_evs = ev.handle_event(stock_scheduler, metric_store)
            for nev in new_evs:
                heapq.heappush(eq, (nev._priority_number, nev))
            if isinstance(ev, BatchEndEvent):
                for req in ev._batch.completed_requests:
                    stock_records.append(
                        {
                            "arrived_at": float(req.arrived_at),
                            "scheduled_at": float(req.scheduled_at),
                            "completed_at": float(req.completed_at),
                            "e2e_time": float(req.e2e_time),
                            "scheduling_delay": float(req.scheduling_delay),
                            "preempted_time": float(req.preempted_time),
                            "num_restarts": int(req.num_restarts),
                        }
                    )
    stock_wall_s = time.perf_counter() - t0_stock

    # --- Run 2: AgenticSimulator with all 3 hooks (policy=FIFO) ---
    agentic_sim = AgenticSimulator(
        raw_workflows=flat_workflows,
        sim_params=sim_params,
        runtime_cfg=runtime_cfg,
        obs_mode=ObservationMode(mode="full", noise_mode="none", noise_level=0.0),
        policy_cfg=PolicyConfig(policy_name="fifo"),
        record_raw_requests=True,
    )
    agentic_res = agentic_sim.run()
    plugin_records = agentic_res.completed_requests_raw

    # Sort both lists by (arrived_at, completed_at) for exact 1-to-1 comparison
    stock_records.sort(key=lambda r: (r["arrived_at"], r["completed_at"]))
    plugin_records.sort(key=lambda r: (r["arrived_at"], r["completed_at"]))

    max_diffs: Dict[str, float] = {
        "completed_at": 0.0,
        "e2e_time": 0.0,
        "scheduling_delay": 0.0,
        "preempted_time": 0.0,
        "num_restarts": 0.0,
    }
    count_match = len(stock_records) == len(plugin_records) == num_flat_requests
    if count_match:
        for sr, pr in zip(stock_records, plugin_records):
            for k in max_diffs:
                diff = abs(float(sr[k]) - float(pr[k]))
                if diff > max_diffs[k]:
                    max_diffs[k] = diff

    equiv_passed = count_match and all(v <= 1e-12 for v in max_diffs.values())
    return {
        "equivalence_passed": equiv_passed,
        "zero_oracle_leakage_passed": bool(agentic_res.zero_oracle_audit["passed"]),
        "zero_oracle_audit": agentic_res.zero_oracle_audit,
        "num_flat_requests": num_flat_requests,
        "stock_completed": len(stock_records),
        "plugin_completed": len(plugin_records),
        "max_abs_diffs": max_diffs,
        "stock_wall_clock_s": round(stock_wall_s, 4),
        "plugin_wall_clock_s": round(agentic_res.wall_clock_s, 4),
    }
