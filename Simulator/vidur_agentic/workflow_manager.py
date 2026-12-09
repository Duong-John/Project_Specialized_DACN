"""Hook 1 (Ground Truth Engine Side): WorkflowDAGManager.

Maintains private ground-truth WorkflowIR graphs, deterministic runtime realizations
(OR-branch picks, retries, controlled L_out estimation noise), dependency unlocking
(AND/OR semantics), and per-workflow completion / Autellix critical-path service tracking.

STRICT ISOLATION:
  Ground-truth attributes (`output_tokens_true`, `tool_delay_true_s`, unrevealed retries
  and unchosen/unrevealed future nodes) NEVER cross into ObservationWrapper or any Policy.
"""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

from .config import ObservationMode, SimulatorParams


@dataclass
class ToolCallUnlock:
    """Instruction emitted when a node completes and triggers a downstream tool/node."""

    ready_time_s: float
    workflow_id: str
    node_id: str
    attempt: int
    prompt_tokens: int
    output_tokens_true: int
    tool_type: str
    tool_delay_true_s: float
    src_node_id: Optional[str] = None


@dataclass
class WorkflowRuntimeState:
    """Private runtime bookkeeping for one workflow instance inside WorkflowDAGManager."""

    workflow_id: str
    source_family: str
    tier: str
    scenario_id: str
    dag_mode: str
    arrival_time_s: float

    # Graph specification (from WorkflowIR JSONL)
    nodes: Dict[str, Dict[str, Any]]
    edges: Dict[Tuple[str, str], Dict[str, Any]]
    outgoing_edges: Dict[str, List[Dict[str, Any]]]
    incoming_edges: Dict[str, List[Dict[str, Any]]]

    # Deterministic per-run realizations (shared across all policies for fairness)
    retry_targets: Dict[str, int]           # node_id -> number of retries (0..max_retries)
    chosen_or_child: Dict[str, str]         # src_id -> single selected OR child (if OR fork)
    noisy_output_tokens: Dict[str, int]     # node_id -> L_out_hat seen by ObservationWrapper

    # Dynamic execution progress
    completed_nodes: Set[str] = field(default_factory=set)
    triggered_nodes: Set[str] = field(default_factory=set)
    revealed_nodes: Set[str] = field(default_factory=set)
    active_nodes: Set[str] = field(default_factory=set)
    pruned_nodes: Set[str] = field(default_factory=set)
    arrived_edges: Dict[str, Set[str]] = field(default_factory=dict)
    attempts_done: Dict[str, int] = field(default_factory=dict)
    in_flight_requests: int = 0
    pending_tool_calls: int = 0

    # Service & timing metrics
    attained_service_s: float = 0.0
    node_cp_attained_s: Dict[str, float] = field(default_factory=dict)
    completed_at_s: Optional[float] = None
    isolated_wct_proxy_s: float = 0.0
    total_preemptions: int = 0
    request_queue_delays_s: List[float] = field(default_factory=list)


def load_workflows_jsonl(jsonl_path: Path) -> List[Dict[str, Any]]:
    """Read a Phase 3.1 WorkflowIR .jsonl scenario file."""
    workflows: List[Dict[str, Any]] = []
    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                workflows.append(json.loads(line))
    return workflows


class WorkflowDAGManager:
    """Ground-truth DAG execution manager for Hook 1 and Hook 2."""

    def __init__(
        self,
        raw_workflows: List[Dict[str, Any]],
        sim_params: SimulatorParams,
        obs_mode: ObservationMode,
        realization_seed: int = 2026,
        arrival_rate_scale: float = 1.0,
    ) -> None:
        self._sim_params = sim_params
        self._obs_mode = obs_mode
        self._realization_seed = realization_seed
        self._arrival_rate_scale = max(float(arrival_rate_scale), 1e-6)

        self._workflows: Dict[str, WorkflowRuntimeState] = {}
        self._request_to_node: Dict[int, Tuple[str, str, int]] = {}
        self._completed_workflow_ids: List[str] = []

        self._build_workflow_states(raw_workflows)

    def _build_workflow_states(self, raw_workflows: List[Dict[str, Any]]) -> None:
        # Strictly separate RNG streams so changing noise_mode/noise_level in Step 3 NEVER
        # alters realized retries or OR-branch selections (guarantees controlled comparison)
        rng_struct = np.random.default_rng(self._realization_seed)
        rng_noise = np.random.default_rng(self._realization_seed + 1_000_003)

        for raw in raw_workflows:
            wf_id = str(raw["workflow_id"])
            nodes_dict: Dict[str, Dict[str, Any]] = {}
            for n in raw["nodes"]:
                nodes_dict[str(n["node_id"])] = dict(n)

            edges_dict: Dict[Tuple[str, str], Dict[str, Any]] = {}
            outgoing: Dict[str, List[Dict[str, Any]]] = {nid: [] for nid in nodes_dict}
            incoming: Dict[str, List[Dict[str, Any]]] = {nid: [] for nid in nodes_dict}
            for e in raw["edges"]:
                src, dst = str(e["src"]), str(e["dst"])
                edges_dict[(src, dst)] = dict(e)
                outgoing[src].append(dict(e))
                incoming[dst].append(dict(e))

            # Deterministic runtime realizations (identical across every policy & noise regime)
            retry_targets: Dict[str, int] = {}
            noisy_out: Dict[str, int] = {}
            for nid in sorted(nodes_dict.keys()):
                node = nodes_dict[nid]
                # 1. Retry count realization (rng_struct ONLY)
                rp = float(node.get("retry_prob", 0.0))
                max_r = int(node.get("max_retries", 0))
                retries = 0
                while retries < max_r and rp > 0.0 and float(rng_struct.random()) < rp:
                    retries += 1
                retry_targets[nid] = retries

                # 2. Controlled L_out estimation noise (rng_noise ONLY; HexAGenT Table 5)
                l_in = int(node["prompt_tokens"])
                l_out_true = int(node["output_tokens_true"])
                max_allowed_out = max(1, self._sim_params.max_context_len - l_in)
                if self._obs_mode.noise_mode == "none" or (
                    self._obs_mode.noise_mode == "multiplicative"
                    and self._obs_mode.noise_level == 0.0
                ):
                    est_out = l_out_true
                elif self._obs_mode.noise_mode == "multiplicative":
                    delta = float(
                        rng_noise.uniform(-self._obs_mode.noise_level, self._obs_mode.noise_level)
                    )
                    est_out = int(round(l_out_true * (1.0 + delta)))
                elif self._obs_mode.noise_mode == "extreme_half":
                    est_out = int(round(l_out_true * 0.5))
                elif self._obs_mode.noise_mode == "extreme_double":
                    est_out = int(round(l_out_true * 2.0))
                else:
                    est_out = l_out_true
                noisy_out[nid] = max(1, min(max_allowed_out, est_out))

            # 3. Deterministic OR branch choice per OR-forking parent (rng_struct ONLY)
            chosen_or: Dict[str, str] = {}
            for src in sorted(nodes_dict.keys()):
                or_edges = [e for e in outgoing[src] if e.get("branch_semantics", "AND") == "OR"]
                if or_edges:
                    probs = np.array([float(e["branch_prob"]) for e in or_edges], dtype=np.float64)
                    probs = probs / max(float(np.sum(probs)), 1e-12)
                    pick_idx = int(rng_struct.choice(len(or_edges), p=probs))
                    chosen_or[src] = str(or_edges[pick_idx]["dst"])

            # Scale arrival timestamps by 1 / arrival_rate_scale (for Multi-GPU Step 4.5: 1x/2x/4x)
            scaled_arrival = float(raw["arrival_time_s"]) / self._arrival_rate_scale

            # Compute isolated critical path on realized graph (for SLR & Scaled-SLO metrics)
            iso_wct = self._compute_realized_isolated_wct(
                nodes_dict, edges_dict, outgoing, retry_targets, chosen_or
            )

            entry_nodes = {nid for nid, n in nodes_dict.items() if not n.get("parents")}
            wf_state = WorkflowRuntimeState(
                workflow_id=wf_id,
                source_family=str(raw.get("source_family", "unknown")),
                tier=str(raw.get("tier", "unknown")),
                scenario_id=str(raw.get("scenario_id", "unknown")),
                dag_mode=str(raw.get("dag_mode", "static")),
                arrival_time_s=scaled_arrival,
                nodes=nodes_dict,
                edges=edges_dict,
                outgoing_edges=outgoing,
                incoming_edges=incoming,
                retry_targets=retry_targets,
                chosen_or_child=chosen_or,
                noisy_output_tokens=noisy_out,
                revealed_nodes=set(entry_nodes),
                active_nodes=set(entry_nodes),
                isolated_wct_proxy_s=iso_wct,
            )
            self._workflows[wf_id] = wf_state

    def _compute_realized_isolated_wct(
        self,
        nodes_dict: Dict[str, Dict[str, Any]],
        edges_dict: Dict[Tuple[str, str], Dict[str, Any]],
        outgoing: Dict[str, List[Dict[str, Any]]],
        retry_targets: Dict[str, int],
        chosen_or: Dict[str, str],
    ) -> float:
        """Compute isolated critical path of the realized execution (for SLR / Scaled-SLO)."""
        # Find reachable active nodes under chosen_or
        entry = [nid for nid, n in nodes_dict.items() if not n.get("parents")]
        reachable: Set[str] = set(entry)
        q: deque[str] = deque(entry)
        while q:
            u = q.popleft()
            for e in outgoing[u]:
                dst = str(e["dst"])
                if e.get("branch_semantics", "AND") == "OR" and chosen_or.get(u) != dst:
                    continue
                if dst not in reachable:
                    reachable.add(dst)
                    q.append(dst)

        in_deg: Dict[str, int] = {u: 0 for u in reachable}
        act_parents: Dict[str, List[str]] = {u: [] for u in reachable}
        act_children: Dict[str, List[str]] = {u: [] for u in reachable}
        for u in reachable:
            for e in outgoing[u]:
                dst = str(e["dst"])
                if dst not in reachable:
                    continue
                if e.get("branch_semantics", "AND") == "OR" and chosen_or.get(u) != dst:
                    continue
                act_children[u].append(dst)
                act_parents[dst].append(u)
                in_deg[dst] += 1

        ef: Dict[str, float] = {}
        tq: deque[str] = deque(u for u, d in in_deg.items() if d == 0)
        while tq:
            u = tq.popleft()
            node = nodes_dict[u]
            es = 0.0
            if act_parents[u]:
                p_times = [
                    ef[p] + float(edges_dict[(p, u)].get("tool_delay_true_s", 0.0))
                    for p in act_parents[u]
                ]
                es = max(p_times) if node.get("join_semantics", "AND") == "AND" else min(p_times)
            runs = 1 + retry_targets.get(u, 0)
            llm_t = self._sim_params.predict_llm_time_s(
                int(node["prompt_tokens"]), int(node["output_tokens_true"])
            )
            ef[u] = es + runs * llm_t
            for v in act_children[u]:
                in_deg[v] -= 1
                if in_deg[v] == 0:
                    tq.append(v)

        return max(ef.values()) if ef else 1e-6

    def get_initial_unlocks(self) -> List[ToolCallUnlock]:
        """Emit entry nodes of every workflow at their workflow arrival_time_s."""
        unlocks: List[ToolCallUnlock] = []
        for wf in self._workflows.values():
            for nid in sorted(wf.active_nodes):
                node = wf.nodes[nid]
                wf.triggered_nodes.add(nid)
                wf.in_flight_requests += 1
                unlocks.append(
                    ToolCallUnlock(
                        ready_time_s=wf.arrival_time_s,
                        workflow_id=wf.workflow_id,
                        node_id=nid,
                        attempt=0,
                        prompt_tokens=int(node["prompt_tokens"]),
                        output_tokens_true=int(node["output_tokens_true"]),
                        tool_type="none",
                        tool_delay_true_s=0.0,
                    )
                )
        return unlocks

    def register_vidur_request(
        self,
        vidur_request_id: int,
        workflow_id: str,
        node_id: str,
        attempt: int,
    ) -> None:
        self._request_to_node[vidur_request_id] = (workflow_id, node_id, attempt)

    def lookup_request(self, vidur_request_id: int) -> Tuple[str, str, int]:
        return self._request_to_node[vidur_request_id]

    def _is_incoming_edge_pruned(
        self, wf: WorkflowRuntimeState, edge: Dict[str, Any]
    ) -> bool:
        """Return True iff edge (src -> dst) is known dead strictly from completed past events."""
        src = str(edge["src"])
        dst = str(edge["dst"])
        if src in wf.pruned_nodes:
            return True
        if (
            src in wf.completed_nodes
            and edge.get("branch_semantics", "AND") == "OR"
            and wf.chosen_or_child.get(src) != dst
        ):
            return True
        return False

    def _propagate_or_pruning(self, wf: WorkflowRuntimeState, completed_or_src: str) -> None:
        """Prune unchosen OR branches & unreachable descendants AFTER parent completes (0% Oracle)."""
        chosen = wf.chosen_or_child.get(completed_or_src)
        q: deque[str] = deque()
        for e in wf.outgoing_edges[completed_or_src]:
            dst = str(e["dst"])
            if e.get("branch_semantics", "AND") == "OR" and dst != chosen:
                q.append(dst)

        while q:
            u = q.popleft()
            if u in wf.pruned_nodes or u in wf.completed_nodes or u in wf.triggered_nodes:
                continue
            inc = wf.incoming_edges.get(u, ())
            if inc and all(self._is_incoming_edge_pruned(wf, ie) for ie in inc):
                wf.pruned_nodes.add(u)
                for oe in wf.outgoing_edges.get(u, ()):
                    q.append(str(oe["dst"]))

    def on_tool_call_complete(
        self,
        current_time: float,
        unlock: ToolCallUnlock,
    ) -> Tuple[bool, Optional[WorkflowRuntimeState]]:
        """Handle completion of one edge's tool call (or retry); unlock child only on join readiness.

        Returns (should_submit_request, finished_workflow_or_none):
          - Guarantees every executed parent edge of an AND-join waits its full T_tool and
            records its sample in OnlineToolStats.
          - Reveals `dst` in `wf.revealed_nodes` ONLY when join + tool wait actually finish
            (zero premature reveal under Frontier-only).
        """
        wf = self._workflows[unlock.workflow_id]
        wf.pending_tool_calls = max(0, wf.pending_tool_calls - 1)
        dst = unlock.node_id

        # Retry unlock (src_node_id is None): submit immediately
        if unlock.src_node_id is None:
            wf.in_flight_requests += 1
            wf.revealed_nodes.add(dst)
            return True, None

        # Edge completion (src -> dst): record arrived parent edge
        wf.arrived_edges.setdefault(dst, set()).add(unlock.src_node_id)

        if dst not in wf.triggered_nodes:
            dst_node = wf.nodes[dst]
            if dst_node.get("join_semantics", "AND") == "OR":
                ready = True
            else:
                req_parents = [
                    str(e["src"])
                    for e in wf.incoming_edges[dst]
                    if not self._is_incoming_edge_pruned(wf, e)
                ]
                arrived = wf.arrived_edges[dst]
                ready = all(p in arrived for p in req_parents)

            if ready:
                wf.triggered_nodes.add(dst)
                wf.revealed_nodes.add(dst)
                wf.in_flight_requests += 1
                return True, None

        # Edge arrived without triggering a new request (non-final AND parent or trailing OR edge):
        # check workflow completion in case this was the final lingering tool edge.
        finished_wf: Optional[WorkflowRuntimeState] = None
        if (
            wf.in_flight_requests == 0
            and wf.pending_tool_calls == 0
            and wf.completed_at_s is None
        ):
            wf.completed_at_s = current_time
            self._completed_workflow_ids.append(unlock.workflow_id)
            finished_wf = wf
        return False, finished_wf

    def on_request_completed(
        self,
        current_time: float,
        vidur_request: Any,
    ) -> Tuple[List[ToolCallUnlock], Optional[WorkflowRuntimeState]]:
        """Update DAG state on LLM call completion; return per-edge tool unlocks & finished wf."""
        wf_id, node_id, attempt = self._request_to_node[vidur_request.id]
        wf = self._workflows[wf_id]
        wf.in_flight_requests = max(0, wf.in_flight_requests - 1)

        # Record request-level execution service & queueing delay via Vidur public properties
        exec_time = float(vidur_request.execution_time)
        q_delay = float(vidur_request.scheduling_delay)
        num_restarts = int(vidur_request.num_restarts)
        wf.attained_service_s += exec_time
        wf.total_preemptions += num_restarts
        wf.request_queue_delays_s.append(q_delay)

        # Update critical-path attained service (for Autellix DAG baseline)
        parent_cp = 0.0
        for p in wf.nodes[node_id].get("parents", []):
            if p in wf.node_cp_attained_s:
                parent_cp = max(parent_cp, wf.node_cp_attained_s[p])
        prev_attempt_cp = wf.node_cp_attained_s.get(node_id, parent_cp)
        wf.node_cp_attained_s[node_id] = prev_attempt_cp + exec_time

        # 1. Check if this node triggers a realized retry
        wf.attempts_done[node_id] = attempt + 1
        if attempt < wf.retry_targets.get(node_id, 0):
            node = wf.nodes[node_id]
            wf.pending_tool_calls += 1
            retry_unlock = ToolCallUnlock(
                ready_time_s=current_time,
                workflow_id=wf_id,
                node_id=node_id,
                attempt=attempt + 1,
                prompt_tokens=int(node["prompt_tokens"]),
                output_tokens_true=int(node["output_tokens_true"]),
                tool_type="none",
                tool_delay_true_s=0.0,
                src_node_id=None,
            )
            return [retry_unlock], None

        # 2. Node fully completed: mark in C_t, prune unchosen OR branches, emit per-edge tool waits
        wf.completed_nodes.add(node_id)
        if node_id in wf.chosen_or_child:
            self._propagate_or_pruning(wf, node_id)

        unlocks: List[ToolCallUnlock] = []
        for edge in wf.outgoing_edges[node_id]:
            dst = str(edge["dst"])
            if edge.get("branch_semantics", "AND") == "OR":
                if wf.chosen_or_child.get(node_id) != dst:
                    continue

            dst_node = wf.nodes[dst]
            wf.active_nodes.add(dst)
            wf.pending_tool_calls += 1
            t_delay = float(edge.get("tool_delay_true_s", 0.0))
            t_type = str(edge.get("tool_type", "none"))
            unlocks.append(
                ToolCallUnlock(
                    ready_time_s=current_time + t_delay,
                    workflow_id=wf_id,
                    node_id=dst,
                    attempt=0,
                    prompt_tokens=int(dst_node["prompt_tokens"]),
                    output_tokens_true=int(dst_node["output_tokens_true"]),
                    tool_type=t_type,
                    tool_delay_true_s=t_delay,
                    src_node_id=node_id,
                )
            )

        # 3. Check if entire workflow is now finished
        finished_wf: Optional[WorkflowRuntimeState] = None
        if (
            wf.in_flight_requests == 0
            and wf.pending_tool_calls == 0
            and wf.completed_at_s is None
        ):
            wf.completed_at_s = current_time
            self._completed_workflow_ids.append(wf_id)
            finished_wf = wf

        return unlocks, finished_wf

    # --- Controlled read-only accessors used ONLY by ObservationWrapper & MetricsCollector ---

    def get_workflow_state(self, workflow_id: str) -> WorkflowRuntimeState:
        return self._workflows[workflow_id]

    @property
    def all_workflows(self) -> List[WorkflowRuntimeState]:
        return list(self._workflows.values())

    @property
    def num_workflows(self) -> int:
        return len(self._workflows)

    @property
    def num_completed_workflows(self) -> int:
        return len(self._completed_workflow_ids)
