"""Standardized WorkflowIR data structures and static DAG validation.

Matches Dataset_Benchmark_Resolution.md §2.2 and R1 (OR branch vs. AND fork semantics).
Note: Ground-truth fields (`output_tokens_true`, `tool_delay_true_s`) are stored strictly
for the Simulator Engine; the Scheduler will only observe noisy/filtered views through
the ObservationWrapper in Phase 3.2 (Zero Oracle Leakage).
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class NodeIR:
    """Single LLM inference step inside an agentic workflow DAG."""

    node_id: str
    role: str
    parents: List[str]
    children: List[str]
    join_semantics: str  # "AND" (all parents required) or "OR" (any parent unlocks)
    prompt_tokens: int
    output_tokens_true: int
    retry_prob: float = 0.0
    max_retries: int = 0
    # Proxy isolated runtime (seconds) cached purely for offline manifest sanity stats
    proxy_llm_time_s: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class EdgeIR:
    """Directed dependency edge (possibly carrying an external tool call delay)."""

    src: str
    dst: str
    branch_prob: float = 1.0
    # "AND" for parallel fork edges (all triggered), or "OR" for mutually exclusive routing
    branch_semantics: str = "AND"
    tool_type: str = "none"
    tool_delay_true_s: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class WorkflowIR:
    """Scheduler-independent Intermediate Representation for one agentic workflow."""

    workflow_id: str
    split: str           # "calibration" | "test"
    tier: str            # "tier1_parametric" | "tier2_real_lifted" | "tier3_dynamic_agentic"
    scenario_id: str
    source_family: str
    arrival_time_s: float
    dag_mode: str        # "static" | "dynamic_revealed"
    nodes: List[NodeIR]
    edges: List[EdgeIR]
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "split": self.split,
            "tier": self.tier,
            "scenario_id": self.scenario_id,
            "source_family": self.source_family,
            "arrival_time_s": round(float(self.arrival_time_s), 6),
            "dag_mode": self.dag_mode,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "metadata": self.metadata,
        }

    def validate(
        self,
        max_context_len: int = 4096,
        tool_timeout_s: float = 60.0,
    ) -> None:
        """Perform strict structural and physical validation on this WorkflowIR.

        Raises ValueError immediately if any invariant is violated:
        1. Non-empty node list with unique node_ids.
        2. All parents/children and edge endpoints exist and match symmetrically.
        3. Graph is a valid DAG (verified via Kahn topological sort).
        4. Token lengths satisfy 1 <= prompt_tokens, 1 <= output_tokens_true,
           and prompt_tokens + output_tokens_true <= max_context_len.
        5. Tool delays satisfy 0.0 <= tool_delay_true_s <= tool_timeout_s.
        6. For every node with OR outgoing edges, sum(branch_prob) == 1.0 (within 1e-5).
        """
        if not self.nodes:
            raise ValueError(f"{self.workflow_id}: empty node list")

        node_map: Dict[str, NodeIR] = {}
        for node in self.nodes:
            if node.node_id in node_map:
                raise ValueError(f"{self.workflow_id}: duplicate node_id '{node.node_id}'")
            if node.join_semantics not in ("AND", "OR"):
                raise ValueError(
                    f"{self.workflow_id}/{node.node_id}: invalid join_semantics '{node.join_semantics}'"
                )
            if node.prompt_tokens < 1 or node.output_tokens_true < 1:
                raise ValueError(
                    f"{self.workflow_id}/{node.node_id}: non-positive token counts "
                    f"({node.prompt_tokens}, {node.output_tokens_true})"
                )
            if node.prompt_tokens + node.output_tokens_true > max_context_len:
                raise ValueError(
                    f"{self.workflow_id}/{node.node_id}: total tokens "
                    f"{node.prompt_tokens + node.output_tokens_true} > {max_context_len}"
                )
            if not (0.0 <= node.retry_prob <= 1.0):
                raise ValueError(
                    f"{self.workflow_id}/{node.node_id}: retry_prob={node.retry_prob} out of [0,1]"
                )
            node_map[node.node_id] = node

        edge_pairs = set()
        or_prob_sums: Dict[str, float] = {}
        for edge in self.edges:
            if edge.src not in node_map or edge.dst not in node_map:
                raise ValueError(
                    f"{self.workflow_id}: edge ({edge.src} -> {edge.dst}) references unknown node"
                )
            if edge.src == edge.dst:
                raise ValueError(f"{self.workflow_id}: self-loop on '{edge.src}'")
            pair = (edge.src, edge.dst)
            if pair in edge_pairs:
                raise ValueError(f"{self.workflow_id}: duplicate edge {pair}")
            edge_pairs.add(pair)

            if edge.branch_semantics not in ("AND", "OR"):
                raise ValueError(
                    f"{self.workflow_id}: invalid branch_semantics '{edge.branch_semantics}'"
                )
            if not (0.0 <= edge.branch_prob <= 1.0):
                raise ValueError(
                    f"{self.workflow_id}: edge {pair} branch_prob={edge.branch_prob} out of [0,1]"
                )
            if not (0.0 <= edge.tool_delay_true_s <= tool_timeout_s + 1e-9):
                raise ValueError(
                    f"{self.workflow_id}: edge {pair} tool_delay_true_s={edge.tool_delay_true_s} "
                    f"exceeds tool_timeout_s={tool_timeout_s}"
                )
            if edge.branch_semantics == "OR":
                or_prob_sums[edge.src] = or_prob_sums.get(edge.src, 0.0) + edge.branch_prob

        for src_id, prob_sum in or_prob_sums.items():
            if abs(prob_sum - 1.0) > 1e-4:
                raise ValueError(
                    f"{self.workflow_id}/{src_id}: OR outgoing branch_probs sum to {prob_sum:.6f} != 1.0"
                )

        # Verify adjacency consistency with edge set
        for node in self.nodes:
            for c in node.children:
                if (node.node_id, c) not in edge_pairs:
                    raise ValueError(
                        f"{self.workflow_id}: child '{c}' of '{node.node_id}' missing from edges"
                    )
            for p in node.parents:
                if (p, node.node_id) not in edge_pairs:
                    raise ValueError(
                        f"{self.workflow_id}: parent '{p}' of '{node.node_id}' missing from edges"
                    )

        # Verify acyclicity via Kahn's algorithm
        in_deg: Dict[str, int] = {nid: 0 for nid in node_map}
        adj: Dict[str, List[str]] = {nid: [] for nid in node_map}
        for edge in self.edges:
            adj[edge.src].append(edge.dst)
            in_deg[edge.dst] += 1

        q: deque[str] = deque(nid for nid, d in in_deg.items() if d == 0)
        visited = 0
        while q:
            u = q.popleft()
            visited += 1
            for v in adj[u]:
                in_deg[v] -= 1
                if in_deg[v] == 0:
                    q.append(v)

        if visited != len(node_map):
            raise ValueError(
                f"{self.workflow_id}: graph contains a cycle (visited {visited}/{len(node_map)})"
            )

    def isolated_critical_path_s(self) -> float:
        """Compute isolated makespan (seconds) using proxy_llm_time_s + tool_delay_true_s.

        Used offline to compute H_age (median isolated WCT on Calibration Set) and
        manifest sanity statistics.
        """
        node_map = {n.node_id: n for n in self.nodes}
        in_deg = {n.node_id: len(n.parents) for n in self.nodes}
        edge_delay = {(e.src, e.dst): e.tool_delay_true_s for e in self.edges}
        earliest_finish: Dict[str, float] = {}

        q: deque[str] = deque(nid for nid, d in in_deg.items() if d == 0)
        while q:
            u = q.popleft()
            node = node_map[u]
            es = 0.0
            if node.parents:
                parent_ready = [
                    earliest_finish[p] + edge_delay.get((p, u), 0.0) for p in node.parents
                ]
                es = max(parent_ready) if node.join_semantics == "AND" else min(parent_ready)
            earliest_finish[u] = es + node.proxy_llm_time_s
            for v in node.children:
                in_deg[v] -= 1
                if in_deg[v] == 0:
                    q.append(v)

        return max(earliest_finish.values()) if earliest_finish else 0.0

    def total_proxy_gpu_work_s(self) -> float:
        """Return total proxy GPU compute time across all nodes (seconds)."""
        return float(sum(n.proxy_llm_time_s for n in self.nodes))
