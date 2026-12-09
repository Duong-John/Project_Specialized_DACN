"""Hook 3: WorkflowPriorityReplicaScheduler inheriting Vidur's SarathiReplicaScheduler.

Preserves 100% of Microsoft Vidur's GPU execution & memory management logic:
  - Continuous Batching
  - Chunked Prefill (Sarathi)
  - Block-based KV-Cache Allocation (MemoryPlanner)
  - Preemption & Request Restart

Overrides ONLY candidate queue ordering (`self._request_queue`) right before
`super()._get_next_batch()` while:
  1. Reading local HPC hardware pressure rho_t directly from KV blocks & pending tokens (S4/R6)
  2. Measuring true Scheduler Compute Decision Latency via `time.perf_counter_ns()` (RQ6/H5)
  3. Optionally recording Phase A Characterization snapshots (Step 1.5)
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional, Set

from vidur.entities.batch import Batch
from vidur.scheduler.replica_scheduler.sarathi_replica_scheduler import (
    SarathiReplicaScheduler,
)

from .config import PolicyConfig, SimulationClock, SimulatorParams
from .observation_wrapper import CandidateFeatures, ObservationWrapper
from .policies import score_candidates


class WorkflowPriorityReplicaScheduler(SarathiReplicaScheduler):
    """Sarathi replica scheduler augmented with workflow-aware queue prioritization."""

    def __init__(
        self,
        *args: Any,
        observation_wrapper: ObservationWrapper,
        policy_cfg: PolicyConfig,
        sim_params: SimulatorParams,
        clock: SimulationClock,
        characterization_callback: Optional[Callable[[CandidateFeatures, float], None]] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        self._obs_wrapper = observation_wrapper
        self._policy_cfg = policy_cfg
        self._sim_params = sim_params
        self._clock = clock
        self._char_cb = characterization_callback
        self._char_seen_req_ids: Set[int] = set()

        # HPC & Overhead telemetry accumulators
        self.decision_latencies_us: List[float] = []
        self.decision_queue_sizes: List[int] = []
        self.kv_block_utils: List[float] = []
        self.rho_history: List[float] = []
        self.batch_sizes: List[int] = []
        self.total_batches_scheduled: int = 0

    def compute_local_hpc_pressure(self) -> float:
        """Compute local HPC hardware pressure rho_t in [0, 1] (Simulator_Resolution §2.1 & R6).

        rho_t = max(KV_Block_Util(t), Normalized_Batch_Pressure(t))
          - KV_Block_Util(t) = num_allocated_blocks / num_total_blocks
          - Normalized_Batch_Pressure(t) = min(1, pending_tokens / (chunk_size * kappa_ref))
            with kappa_ref = 4 (locked by Decision R6).
        """
        total_blocks = max(int(self._config.num_blocks), 1)
        kv_util = float(self._num_allocated_blocks) / float(total_blocks)

        pending_tokens = 0
        for req in self._request_queue:
            if req.is_prefill_complete:
                pending_tokens += 1
            else:
                pending_tokens += max(0, int(req.num_prefill_tokens) - int(req.num_processed_tokens))

        denom = max(float(self._config.chunk_size * self._sim_params.kappa_ref), 1.0)
        batch_pressure = min(1.0, float(pending_tokens) / denom)
        return min(1.0, max(kv_util, batch_pressure))

    def _emit_char_unseen(self, rho_t: float) -> None:
        """Record Step 1.5 characterization snapshot exactly once per waiting request."""
        if self._char_cb is None:
            return
        unseen = [r for r in self._request_queue if int(r.id) not in self._char_seen_req_ids]
        if not unseen:
            return
        feats = self._obs_wrapper.extract_batch_features(
            unseen, self._clock.now, self._policy_cfg
        )
        for req, feat in zip(unseen, feats):
            self._char_seen_req_ids.add(int(req.id))
            self._char_cb(feat, rho_t)

    def _reorder_request_queue(self, rho_t: float) -> None:
        """Sort `self._request_queue` using PolicyConfig and time the exact decision overhead."""
        q_len = len(self._request_queue)
        if q_len <= 1:
            if q_len == 1 and self._char_cb is not None:
                self._emit_char_unseen(rho_t)
            return

        # Fast path for pure FIFO: exact Vidur stock behavior with 0 decision overhead
        if self._policy_cfg.policy_name == "fifo":
            if self._char_cb is not None:
                self._emit_char_unseen(rho_t)
            return

        t0_ns = time.perf_counter_ns()
        feats = self._obs_wrapper.extract_batch_features(
            self._request_queue, self._clock.now, self._policy_cfg
        )
        scores = score_candidates(
            candidates=feats,
            rho_t=rho_t,
            policy_cfg=self._policy_cfg,
            sim_params=self._sim_params,
        )
        # Deterministic sort: highest score first, tie-break by earliest arrival then request.id
        ranked = sorted(
            zip(scores, self._request_queue, feats),
            key=lambda item: (-item[0], item[1].arrived_at, item[1].id),
        )
        self._request_queue = [item[1] for item in ranked]
        elapsed_us = (time.perf_counter_ns() - t0_ns) / 1000.0

        # Record per-request compute overhead (us/req) for RQ6 / H5
        self.decision_latencies_us.append(elapsed_us / q_len)
        self.decision_queue_sizes.append(q_len)

        if self._char_cb is not None:
            for _, req, feat in ranked:
                rid = int(req.id)
                if rid not in self._char_seen_req_ids:
                    self._char_seen_req_ids.add(rid)
                    self._char_cb(feat, rho_t)

    def _can_possibly_admit_from_queue(self) -> bool:
        """Strictly safe check determining whether Sarathi._get_next_batch() can pop _request_queue.

        Guaranteed 0% behavioral divergence from SarathiReplicaScheduler:
        - NEVER inspects `_request_queue[0]` prompt length before sorting (avoids skipping when
          a shorter higher-priority prompt further back in the queue would fit in VRAM).
        - NEVER skips when running requests might trigger preemption (requires free_blocks >=
          len(_preempted_requests) so no running decode can be evicted).
        - Returns False ONLY when running requests already saturate chunk_size, batch_size_cap,
          or _max_micro_batch_size with zero preemption risk, OR when free VRAM blocks above
          watermark cannot fit even a single 1-block request while no preemption is pending.
        """
        free_blocks = int(self._config.num_blocks) - int(self._num_allocated_blocks)
        n_decodes = 0
        running_prefill_tokens = 0
        for req in self._preempted_requests:
            if req.is_prefill_complete:
                n_decodes += 1
            else:
                running_prefill_tokens += max(
                    0, int(req.num_prefill_tokens) - int(req.num_processed_tokens)
                )

        # If running decodes might trigger preemption this tick, NEVER short-circuit
        if n_decodes > 0 and free_blocks < n_decodes:
            return True

        # Safe Case 1: Batch capacity already completely full with running requests
        if len(self._allocation_map) >= self._config.batch_size_cap:
            return False
        if n_decodes >= self._max_micro_batch_size:
            return False

        # Safe Case 2: Running decodes + running prefills already saturate chunk_size
        if (n_decodes + running_prefill_tokens) >= self._config.chunk_size:
            return False

        # Safe Case 3: Not even a minimum 1-block new request can pass watermark check
        if free_blocks - 1 < self._watermark_blocks:
            return False

        return True

    def _get_next_batch(self) -> Optional[Batch]:
        total_blocks = max(int(self._config.num_blocks), 1)
        kv_util = float(self._num_allocated_blocks) / float(total_blocks)
        rho_t = self.compute_local_hpc_pressure()

        if self._request_queue and (
            self._char_cb is not None or self._can_possibly_admit_from_queue()
        ):
            self._reorder_request_queue(rho_t)

        batch = super()._get_next_batch()
        if batch is not None:
            self.total_batches_scheduled += 1
            self.batch_sizes.append(batch.size)
            self.kv_block_utils.append(kv_util)
            self.rho_history.append(rho_t)
        return batch

    def telemetry_summary(self) -> Dict[str, Any]:
        return {
            "replica_id": self._replica_id,
            "num_total_blocks": int(self._config.num_blocks),
            "max_batch_size": int(self._max_batch_size),
            "total_batches_scheduled": self.total_batches_scheduled,
            "kv_block_utils": self.kv_block_utils,
            "rho_history": self.rho_history,
            "batch_sizes": self.batch_sizes,
            "decision_latencies_us": self.decision_latencies_us,
            "decision_queue_sizes": self.decision_queue_sizes,
        }
