"""Standardized WorkflowIR data structures and static DAG validation.

Matches Dataset_Benchmark_Resolution.md §2.2 and R1 (OR branch vs. AND fork semantics).
Note: Ground-truth fields (`output_tokens_true`, `tool_delay_true_s`) are stored strictly
for the Simulator Engine; the Scheduler will only observe noisy/filtered views through
the ObservationWrapper in Phase 3.2 (Zero Oracle Leakage).
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List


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
        if self.split not in ("calibration", "test"):
            raise ValueError(f"{self.workflow_id}: invalid split '{self.split}'")
        if self.dag_mode not in ("static", "dynamic_revealed"):
            raise ValueError(f"{self.workflow_id}: invalid dag_mode '{self.dag_mode}'")
        if self.arrival_time_s < 0.0:
            raise ValueError(
                f"{self.workflow_id}: negative arrival_time_s={self.arrival_time_s}"
            )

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
            if node.max_retries < 0:
                raise ValueError(
                    f"{self.workflow_id}/{node.node_id}: negative max_retries={node.max_retries}"
                )
            if len(set(node.parents)) != len(node.parents):
                raise ValueError(f"{self.workflow_id}/{node.node_id}: duplicate entries in parents")
            if len(set(node.children)) != len(node.children):
                raise ValueError(f"{self.workflow_id}/{node.node_id}: duplicate entries in children")
            node_map[node.node_id] = node

        edge_pairs = set()
        or_prob_sums: Dict[str, float] = {}
        out_semantics: Dict[str, set[str]] = {}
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
            if edge.branch_semantics == "AND" and abs(edge.branch_prob - 1.0) > 1e-6:
                raise ValueError(
                    f"{self.workflow_id}: AND edge {pair} has branch_prob={edge.branch_prob} != 1.0"
                )
            if not (0.0 <= edge.tool_delay_true_s <= tool_timeout_s + 1e-9):
                raise ValueError(
                    f"{self.workflow_id}: edge {pair} tool_delay_true_s={edge.tool_delay_true_s} "
                    f"exceeds tool_timeout_s={tool_timeout_s}"
                )
            out_semantics.setdefault(edge.src, set()).add(edge.branch_semantics)
            if edge.branch_semantics == "OR":
                or_prob_sums[edge.src] = or_prob_sums.get(edge.src, 0.0) + edge.branch_prob

        for src_id, sems in out_semantics.items():
            if len(sems) > 1:
                raise ValueError(
                    f"{self.workflow_id}/{src_id}: mixed AND/OR outgoing branch_semantics {sems}"
                )

        for src_id, prob_sum in or_prob_sums.items():
            if abs(prob_sum - 1.0) > 1e-4:
                raise ValueError(
                    f"{self.workflow_id}/{src_id}: OR outgoing branch_probs sum to {prob_sum:.6f} != 1.0"
                )

        # Verify 2-way adjacency symmetry with edge set
        parent_pairs = set()
        child_pairs = set()
        for node in self.nodes:
            for c in node.children:
                if (node.node_id, c) not in edge_pairs:
                    raise ValueError(
                        f"{self.workflow_id}: child '{c}' of '{node.node_id}' missing from edges"
                    )
                child_pairs.add((node.node_id, c))
            for p in node.parents:
                if (p, node.node_id) not in edge_pairs:
                    raise ValueError(
                        f"{self.workflow_id}: parent '{p}' of '{node.node_id}' missing from edges"
                    )
                parent_pairs.add((p, node.node_id))

        if edge_pairs != child_pairs or edge_pairs != parent_pairs:
            raise ValueError(
                f"{self.workflow_id}: asymmetric adjacency lists vs edges "
                f"(edges={len(edge_pairs)}, children={len(child_pairs)}, parents={len(parent_pairs)})"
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

    @staticmethod
    def _expected_attempts(node: NodeIR) -> float:
        """Expected LLM call attempts E[runs] = sum_{j=0}^{max_retries} retry_prob^j."""
        p = float(node.retry_prob)
        m = int(node.max_retries)
        if p <= 0.0 or m <= 0:
            return 1.0
        return float(sum(p ** j for j in range(m + 1)))

    def isolated_critical_path_s(self) -> float:
        """Compute expected isolated makespan (seconds) accounting for OR branches & retries.

        At OR-join nodes, computes probability-weighted expected arrival time across incoming
        OR paths rather than min(), and takes max strictly over sink nodes (`not n.children`)
        so unchosen slow OR leaves do not artificially dominate makespan.
        """
        node_map = {n.node_id: n for n in self.nodes}
        in_deg = {n.node_id: len(n.parents) for n in self.nodes}
        edge_map = {(e.src, e.dst): e for e in self.edges}
        earliest_finish: Dict[str, float] = {}
        exec_prob: Dict[str, float] = {}

        q: deque[str] = deque(nid for nid, d in in_deg.items() if d == 0)
        while q:
            u = q.popleft()
            node = node_map[u]
            if not node.parents:
                exec_prob[u] = 1.0
                es = 0.0
            else:
                parent_infos = []
                for p in node.parents:
                    e = edge_map[(p, u)]
                    w_p = exec_prob[p] * (e.branch_prob if e.branch_semantics == "OR" else 1.0)
                    t_p = earliest_finish[p] + e.tool_delay_true_s
                    parent_infos.append((w_p, t_p))

                if node.join_semantics == "OR":
                    w_sum = sum(w for w, _ in parent_infos)
                    exec_prob[u] = min(1.0, w_sum)
                    es = (
                        sum(w * t for w, t in parent_infos) / w_sum
                        if w_sum > 1e-12
                        else min(t for _, t in parent_infos)
                    )
                else:
                    # AND-join: triggered when all required parents execute
                    exec_prob[u] = min(w for w, _ in parent_infos)
                    es = max(t for _, t in parent_infos)

            earliest_finish[u] = es + self._expected_attempts(node) * node.proxy_llm_time_s
            for v in node.children:
                in_deg[v] -= 1
                if in_deg[v] == 0:
                    q.append(v)

        sinks = [n.node_id for n in self.nodes if not n.children]
        if sinks:
            return max(earliest_finish[s] for s in sinks)
        return max(earliest_finish.values()) if earliest_finish else 0.0

    def expected_proxy_gpu_work_s(self) -> float:
        """Expected total proxy GPU compute time (seconds) weighted by OR branch prob & retries."""
        node_map = {n.node_id: n for n in self.nodes}
        in_deg = {n.node_id: len(n.parents) for n in self.nodes}
        edge_map = {(e.src, e.dst): e for e in self.edges}
        exec_prob: Dict[str, float] = {}

        q: deque[str] = deque(nid for nid, d in in_deg.items() if d == 0)
        while q:
            u = q.popleft()
            node = node_map[u]
            if not node.parents:
                exec_prob[u] = 1.0
            else:
                incoming_probs = [
                    exec_prob[p]
                    * (edge_map[(p, u)].branch_prob if edge_map[(p, u)].branch_semantics == "OR" else 1.0)
                    for p in node.parents
                ]
                if node.join_semantics == "OR":
                    exec_prob[u] = min(1.0, sum(incoming_probs))
                else:
                    exec_prob[u] = min(incoming_probs)
            for v in node.children:
                in_deg[v] -= 1
                if in_deg[v] == 0:
                    q.append(v)

        return float(
            sum(
                exec_prob.get(n.node_id, 1.0)
                * self._expected_attempts(n)
                * n.proxy_llm_time_s
                for n in self.nodes
            )
        )

    def total_proxy_gpu_work_s(self) -> float:
        """Return total proxy GPU compute time across all nodes (seconds)."""
        return float(sum(n.proxy_llm_time_s for n in self.nodes))
