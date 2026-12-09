"""Hook 2 (Custom Event): ToolCallCompleteEvent for Vidur's heapq event loop.

Fired at `t_ready = t_now + T_tool_true` after a parent LLM node finishes and
its external tool/API call completes. Only at this point does ObservationWrapper
observe the realized tool latency (0% Oracle Leakage) and submit the child LLM
call to Vidur via `RequestArrivalEvent`.
"""

from __future__ import annotations

from typing import List

from vidur.entities import Request
from vidur.events import BaseEvent, RequestArrivalEvent
from vidur.metrics import MetricsStore
from vidur.scheduler import BaseGlobalScheduler
from vidur.types import EventType

from .observation_wrapper import ObservationWrapper
from .workflow_manager import ToolCallUnlock, WorkflowDAGManager


class ToolCallCompleteEvent(BaseEvent):
    """Represents completion of an external tool/API wait between DAG nodes."""

    def __init__(
        self,
        time: float,
        unlock: ToolCallUnlock,
        dag_manager: WorkflowDAGManager,
        obs_wrapper: ObservationWrapper,
    ) -> None:
        # Use REQUEST_ARRIVAL priority level so tool completions trigger strictly before
        # GLOBAL_SCHEDULE and REPLICA_SCHEDULE at the same timestamp.
        super().__init__(time, EventType.REQUEST_ARRIVAL)
        self._unlock = unlock
        self._dag_manager = dag_manager
        self._obs_wrapper = obs_wrapper

    def handle_event(
        self,
        scheduler: BaseGlobalScheduler,
        metrics_store: MetricsStore,
    ) -> List[BaseEvent]:
        # 1. Record tool delay online ONLY after tool execution has completed (Zero Oracle Leakage)
        self._obs_wrapper.on_tool_observed(
            self._unlock.tool_type, self._unlock.tool_delay_true_s
        )
        # 2. Record edge arrival and unlock child node iff join semantics are satisfied
        should_submit, finished_wf = self._dag_manager.on_tool_call_complete(
            self.time, self._unlock
        )
        if finished_wf is not None:
            self._obs_wrapper.on_workflow_completed(finished_wf)
        if not should_submit:
            return []

        # 3. Create native Vidur Request and submit via native RequestArrivalEvent
        req = Request(
            arrived_at=self.time,
            num_prefill_tokens=self._unlock.prompt_tokens,
            num_decode_tokens=self._unlock.output_tokens_true,
        )
        self._dag_manager.register_vidur_request(
            vidur_request_id=req.id,
            workflow_id=self._unlock.workflow_id,
            node_id=self._unlock.node_id,
            attempt=self._unlock.attempt,
        )
        return [RequestArrivalEvent(self.time, req)]

    def to_dict(self) -> dict:
        return {
            "time": self.time,
            "event_type": "TOOL_CALL_COMPLETE",
            "workflow_id": self._unlock.workflow_id,
            "node_id": self._unlock.node_id,
            "tool_type": self._unlock.tool_type,
            "tool_delay_true_s": self._unlock.tool_delay_true_s,
        }
