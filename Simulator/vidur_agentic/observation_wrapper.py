"""Hook 1 (Scheduler-Facing Boundary): ObservationWrapper with Zero Oracle Leakage.

Strictly enforces Methodology_Resolution.md (§3.2, §3.2.1, §3.3),
Dataset_Benchmark_Resolution.md (§2.3, §2.4), and Respone_Self_Review_2.md (R1-R6):

1. ZERO ORACLE LEAKAGE:
   - Never accesses `output_tokens_true` or `tool_delay_true_s`.
   - Filters visible nodes/edges strictly by observation mode I_t:
       * `full`: full declared DAG
       * `partial_h1` / `partial_h2`: revealed nodes + up to H=1 or H=2 downstream hops
       * `frontier_only`: revealed nodes only (future unrevealed nodes hidden)
2. ONLINE NON-PARAMETRIC STATISTICS (updated strictly AFTER events finish):
   - Per-tool_type Empirical CDF (cold-start K=30 fallback to global pool) -> d_hat_tool & CV_emp.
   - Empirical workflow size distribution N -> Frontier-only U_struct = P(N > k | N >= k)
     with small-tail guard: count(N >= k) < 5 => 1.0 (Decision R1).
   - Per-family empirical memoryfulness eta_hat = -Corr(k, N-k) with dead-zone:
     flip P_eta = 1 - P iff count >= 30 and eta_hat < -0.05 (Decision R4).
3. FAST O(1) LATENCY PROXY:
   - Converts (L_in, L_out_hat) -> w_hat via SimulatorParams.predict_llm_time_s (< 1 us).
"""

from __future__ import annotations

import math
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

from .config import ObservationMode, PolicyConfig, SimulatorParams
from .workflow_manager import WorkflowDAGManager, WorkflowRuntimeState


@dataclass(slots=True)
class CandidateFeatures:
    """Sanitized feature bundle passed to any Policy (contains ZERO ground-truth fields)."""

    request_id: int
    workflow_id: str
    node_id: str
    source_family: str
    arrived_at_s: float
    workflow_arrival_s: float

    # Single-call & workflow core signals
    w_hat_s: float                 # O(1) proxy latency of this node (for SJF / Req-Priority)
    criticality: float             # C (canonical weighted rank_u, or depth/float in Swap Test)
    downstream_impact: float       # D (immediate unlockable fan-out, TOPAS Eq. 11)
    progress: float                # P (S_w / (S_w + R_w) in Full, or S_w in Partial/Frontier)
    remaining_work: float          # R (sum of w_hat over pending visible nodes)
    waiting_time: float            # W = (t - a_w) / H_age (or call_wait in Swap Test)
    uncertainty: float             # U = max(U_time, U_struct) in [0, 1]
    u_time: float
    u_struct: float
    flip_p_eta: bool               # True iff Decision R4 dead-zone condition triggered

    # Autellix baseline signals (past-only, zero oracle)
    autellix_attained_s: float
    call_wait_s: float


class OnlineToolStats:
    """Online empirical mean & CV tracker per tool_type using exact O(1) Welford updates."""

    def __init__(self, cold_start_k: int = 30) -> None:
        self._k = cold_start_k
        # Welford accumulators: (count, mean, m2) matching np.mean / np.std(ddof=0) algebraically
        self._global_welford: Tuple[int, float, float] = (0, 0.0, 0.0)
        self._type_welford: Dict[str, Tuple[int, float, float]] = {}
        # Cached (mean, cv) invalidated on update; version tracks changes for DAG state memoization
        self._global_cache: Tuple[float, float] = (0.0, 0.0)
        self._type_cache: Dict[str, Tuple[float, float]] = {}
        self.version: int = 0

    @staticmethod
    def _welford_update(
        state: Tuple[int, float, float], x: float
    ) -> Tuple[int, float, float]:
        n, mean, m2 = state
        n += 1
        delta = x - mean
        mean += delta / n
        delta2 = x - mean
        m2 += delta * delta2
        return n, mean, m2

    @staticmethod
    def _mean_cv_from_welford(state: Tuple[int, float, float]) -> Tuple[float, float]:
        n, mu, m2 = state
        if n <= 0:
            return 0.0, 0.0
        if mu <= 1e-12 or n < 2:
            return mu, 0.0
        var = max(0.0, m2 / n)
        return mu, math.sqrt(var) / mu

    def record(self, tool_type: str, delay_s: float) -> None:
        if tool_type == "none" or delay_s <= 0.0:
            return
        self._global_welford = self._welford_update(self._global_welford, delay_s)
        self._global_cache = self._mean_cv_from_welford(self._global_welford)

        prev_t = self._type_welford.get(tool_type, (0, 0.0, 0.0))
        new_t = self._welford_update(prev_t, delay_s)
        self._type_welford[tool_type] = new_t
        self._type_cache[tool_type] = self._mean_cv_from_welford(new_t)
        self.version += 1

    def has_observations(self) -> bool:
        return self._global_welford[0] > 0

    def estimate_mean_s(self, tool_type: str) -> float:
        if tool_type == "none":
            return 0.0
        t_state = self._type_welford.get(tool_type)
        if t_state is not None and t_state[0] >= self._k:
            return self._type_cache[tool_type][0]
        if self._global_welford[0] > 0:
            return self._global_cache[0]
        return 0.0

    def estimate_cv(self, tool_type: str) -> float:
        if tool_type == "none":
            return 0.0
        t_state = self._type_welford.get(tool_type)
        if t_state is not None and t_state[0] >= self._k:
            return self._type_cache[tool_type][1]
        if self._global_welford[0] > 0:
            return self._global_cache[1]
        return 0.0

    def global_cv(self) -> float:
        return self._global_cache[1]


class OnlineWorkflowHistory:
    """Tracks completed workflow sizes N for Frontier-only survival & per-family eta (R1 & R4)."""

    def __init__(
        self,
        min_tail_count: int = 5,
        eta_min_samples: int = 30,
        eta_deadzone: float = -0.05,
    ) -> None:
        self._min_tail_count = min_tail_count
        self._eta_min_samples = eta_min_samples
        self._eta_deadzone = eta_deadzone

        self._all_completed_sizes: List[int] = []
        self._family_sizes: Dict[str, List[int]] = defaultdict(list)
        self._family_eta_cache: Dict[str, Optional[float]] = {}
        self.version: int = 0

    def record_completed_workflow(self, source_family: str, num_completed_nodes: int) -> None:
        n = max(1, int(num_completed_nodes))
        self._all_completed_sizes.append(n)
        fam_list = self._family_sizes[source_family]
        fam_list.append(n)
        self.version += 1
        # Recompute per-family eta once cold-start threshold reached (every 5 completions to stay O(1) amortized)
        if len(fam_list) >= self._eta_min_samples and (
            len(fam_list) == self._eta_min_samples or len(fam_list) % 5 == 0
        ):
            self._family_eta_cache[source_family] = self._compute_eta(fam_list)

    @staticmethod
    def _compute_eta(sizes: List[int]) -> Optional[float]:
        ks: List[int] = []
        rems: List[int] = []
        for n in sizes:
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
        return (-corr) if math.isfinite(corr) else None

    def frontier_survival_prob(self, observed_k: int) -> float:
        """Compute empirical P(N > k | N >= k) with small-tail guard (< 5 => 1.0, Decision R1)."""
        ge_count = 0
        gt_count = 0
        for n in self._all_completed_sizes:
            if n >= observed_k:
                ge_count += 1
                if n > observed_k:
                    gt_count += 1
        if ge_count < self._min_tail_count:
            return 1.0
        return float(gt_count / ge_count)

    def should_flip_progress(self, source_family: str) -> bool:
        """Decision R4 dead-zone check: flip P_eta = 1 - P iff count >= 30 and eta < -0.05."""
        if len(self._family_sizes.get(source_family, ())) < self._eta_min_samples:
            return False
        eta = self._family_eta_cache.get(source_family)
        if eta is None:
            return False
        return eta < self._eta_deadzone


def _binary_entropy(p: float) -> float:
    """Bernoulli Shannon entropy H_2(p) in [0, 1] (Decision R1)."""
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))


class ObservationWrapper:
    """Strict Zero-Oracle-Leakage feature extractor for Hook 1 & Hook 3."""

    FORBIDDEN_ORACLE_FIELDS = frozenset(
        {"output_tokens_true", "tool_delay_true_s", "retry_targets", "chosen_or_child"}
    )

    def __init__(
        self,
        dag_manager: WorkflowDAGManager,
        sim_params: SimulatorParams,
        obs_mode: ObservationMode,
        use_event_cache: bool = True,
    ) -> None:
        self._dag_manager = dag_manager
        self._sim_params = sim_params
        self._obs_mode = obs_mode
        self._use_event_cache = use_event_cache
        self.tool_stats = OnlineToolStats(cold_start_k=30)
        self.wf_history = OnlineWorkflowHistory(
            min_tail_count=sim_params.u_struct_frontier_min_tail_count,
            eta_min_samples=sim_params.eta_min_completed_workflows,
            eta_deadzone=sim_params.eta_deadzone_threshold,
        )
        # Event-driven per-workflow DAG snapshot cache:
        # wf_id -> (state_signature, rem_w, crit_map, down_map, u_map)
        # Strictly invalidated on any state change affecting the active feature subset.
        # Time-varying W(w, t), call_wait_s, and attained_service-based P are NEVER cached.
        self._wf_snapshot_cache: Dict[
            str,
            Tuple[
                Tuple[int, int, int, int, int, str, int],
                float,
                Dict[str, float],
                Dict[str, float],
                Dict[str, Tuple[float, float, float]],
            ],
        ] = {}

    def clear_cache(self) -> None:
        """Clear memoized event-driven DAG snapshots (used by RQ6 uncached microbenchmark)."""
        self._wf_snapshot_cache.clear()

    def on_tool_observed(self, tool_type: str, observed_delay_s: float) -> None:
        self.tool_stats.record(tool_type, observed_delay_s)

    def on_workflow_completed(self, wf: WorkflowRuntimeState) -> None:
        self.wf_history.record_completed_workflow(wf.source_family, len(wf.completed_nodes))

    def _visible_nodes(self, wf: WorkflowRuntimeState) -> Set[str]:
        """Project DAG onto observation window I_t (full, partial_h1, partial_h2, frontier_only)."""
        if self._obs_mode.mode == "full":
            return set(wf.nodes.keys()) - wf.pruned_nodes

        vis: Set[str] = set(wf.revealed_nodes)
        hops = self._obs_mode.horizon_hops
        if not hops or hops <= 0:
            return vis

        frontier: Set[str] = set(wf.revealed_nodes - wf.completed_nodes)
        for _ in range(hops):
            next_layer: Set[str] = set()
            for u in frontier:
                for e in wf.outgoing_edges.get(u, ()):
                    dst = str(e["dst"])
                    if dst not in vis and dst not in wf.pruned_nodes:
                        vis.add(dst)
                        next_layer.add(dst)
            if not next_layer:
                break
            frontier = next_layer
        return vis

    def _node_proxy_w_hat(self, wf: WorkflowRuntimeState, node_id: str) -> float:
        """O(1) estimated LLM latency using noisy L_out_hat (NEVER output_tokens_true)."""
        node = wf.nodes[node_id]
        l_in = int(node["prompt_tokens"])
        l_out_hat = int(wf.noisy_output_tokens[node_id])
        return self._sim_params.predict_llm_time_s(l_in, l_out_hat)

    def _compute_downstream_impact(
        self,
        wf: WorkflowRuntimeState,
        node_id: str,
        vis_nodes: Set[str],
    ) -> float:
        """Immediate unlockable fan-out D(v, t | I_t) (TOPAS Eq. 11)."""
        if self._obs_mode.mode == "frontier_only":
            return 0.0
        count = 0
        for e in wf.outgoing_edges.get(node_id, ()):
            dst = str(e["dst"])
            if dst not in vis_nodes or dst in wf.completed_nodes:
                continue
            dst_node = wf.nodes[dst]
            if dst_node.get("join_semantics", "AND") == "OR":
                count += 1
            else:
                other_parents = [p for p in dst_node.get("parents", []) if p != node_id]
                if all(p in wf.completed_nodes for p in other_parents):
                    count += 1
        return float(count)

    def _compute_uncertainty(
        self,
        wf: WorkflowRuntimeState,
        node_id: str,
        vis_nodes: Set[str],
    ) -> Tuple[float, float, float]:
        """Compute U(r, t) = max(U_time, U_struct) in [0, 1] per Methodology §3.2.1 & R1/R6."""
        # 1. U_time from online empirical CV (max over visible outgoing edges, fallback global)
        if not self.tool_stats.has_observations():
            cv_emp = 0.0
        elif self._obs_mode.mode == "frontier_only":
            cv_emp = self.tool_stats.global_cv()
        else:
            vis_out = [
                e for e in wf.outgoing_edges.get(node_id, ())
                if str(e["dst"]) in vis_nodes and str(e.get("tool_type", "none")) != "none"
            ]
            if vis_out:
                cv_emp = max(self.tool_stats.estimate_cv(str(e["tool_type"])) for e in vis_out)
            else:
                # Sink node or no outgoing tool call -> fallback to global empirical CV
                cv_emp = self.tool_stats.global_cv()

        u_time = cv_emp / (1.0 + cv_emp) if cv_emp > 0.0 else 0.0

        # 2. U_struct (Decision R1: 0% oracle leakage + valid Shannon entropy domain)
        if self._obs_mode.mode == "frontier_only":
            observed_k = max(1, len(wf.revealed_nodes))
            u_struct = self.wf_history.frontier_survival_prob(observed_k)
        else:
            node = wf.nodes[node_id]
            h_retry = _binary_entropy(float(node.get("retry_prob", 0.0)))

            or_edges = [
                e for e in wf.outgoing_edges.get(node_id, ())
                if e.get("branch_semantics", "AND") == "OR" and str(e["dst"]) in vis_nodes
            ]
            h_or_norm = 0.0
            if len(or_edges) >= 2:
                probs = [float(e["branch_prob"]) for e in or_edges]
                p_sum = sum(probs)
                if p_sum > 0.0:
                    norm_p = [p / p_sum for p in probs if p > 0.0]
                    h_or = -sum(p * math.log2(p) for p in norm_p)
                    h_or_norm = min(1.0, h_or / math.log2(max(2, len(or_edges))))

            u_struct = max(h_or_norm, h_retry)

        u_total = max(u_time, u_struct)
        return u_total, u_time, u_struct

    def _compute_workflow_dag_snapshot(
        self,
        wf: WorkflowRuntimeState,
        c_variant: str,
        need_c: bool = True,
        need_d: bool = True,
        need_u: bool = True,
        need_rem_w: bool = True,
    ) -> Tuple[
        float,
        Dict[str, float],
        Dict[str, float],
        Dict[str, Tuple[float, float, float]],
    ]:
        """Compute requested subset of (rem_w, crit_map, down_map, u_map) in one pass for wf."""
        vis_nodes = self._visible_nodes(wf)
        pending = vis_nodes - wf.completed_nodes

        crit_map: Dict[str, float] = {}
        down_map: Dict[str, float] = {}
        u_map: Dict[str, Tuple[float, float, float]] = {}

        if not pending:
            return 0.0, crit_map, down_map, u_map

        need_w_hat = need_rem_w or (need_c and c_variant != "depth")
        w_hat: Dict[str, float] = (
            {u: self._node_proxy_w_hat(wf, u) for u in pending} if need_w_hat else {}
        )
        rem_w = sum(w_hat.values()) if need_rem_w else 0.0

        # 1. Criticality C across all pending nodes in one topological sweep (only when needed)
        if need_c:
            if self._obs_mode.mode == "frontier_only":
                for u in pending:
                    crit_map[u] = 1.0 if c_variant == "depth" else w_hat[u]
            else:
                succs: Dict[str, List[Tuple[str, str]]] = {u: [] for u in pending}
                preds: Dict[str, List[Tuple[str, str]]] = {u: [] for u in pending}
                in_deg: Dict[str, int] = {u: 0 for u in pending}

                for u in pending:
                    for e in wf.outgoing_edges.get(u, ()):
                        v = str(e["dst"])
                        if v in pending:
                            t_type = str(e.get("tool_type", "none"))
                            succs[u].append((v, t_type))
                            preds[v].append((u, t_type))
                            in_deg[v] += 1

                topo: List[str] = []
                q = deque(u for u, d in in_deg.items() if d == 0)
                while q:
                    u = q.popleft()
                    topo.append(u)
                    for v, _ in succs[u]:
                        in_deg[v] -= 1
                        if in_deg[v] == 0:
                            q.append(v)

                if c_variant == "depth":
                    for u in reversed(topo):
                        crit_map[u] = 1.0 + max((crit_map[v] for v, _ in succs[u]), default=0.0)
                else:
                    rank_u: Dict[str, float] = {}
                    for u in reversed(topo):
                        best_child = 0.0
                        for v, t_type in succs[u]:
                            cand = self.tool_stats.estimate_mean_s(t_type) + rank_u[v]
                            if cand > best_child:
                                best_child = cand
                        rank_u[u] = w_hat[u] + best_child

                    if c_variant == "canonical":
                        crit_map = rank_u
                    else:
                        # c_variant == "float": CPM (1959) normalized 1 - TotalFloat / L_max
                        es: Dict[str, float] = {}
                        for u in topo:
                            es[u] = max(
                                (
                                    es[p] + w_hat[p] + self.tool_stats.estimate_mean_s(t_type)
                                    for p, t_type in preds[u]
                                ),
                                default=0.0,
                            )
                        l_max = max((es[u] + w_hat[u] for u in topo), default=1e-6)
                        l_max = max(l_max, 1e-6)
                        for u in topo:
                            ls_u = l_max - rank_u[u]
                            tf_u = max(0.0, ls_u - es[u])
                            crit_map[u] = max(0.0, 1.0 - (tf_u / l_max))

        # 2. Downstream Impact D and Uncertainty U for pending nodes currently in runnable frontier
        if need_d or need_u:
            runnable_pending = pending & wf.revealed_nodes
            if need_d:
                for u in runnable_pending:
                    down_map[u] = self._compute_downstream_impact(wf, u, vis_nodes)
            if need_u:
                for u in runnable_pending:
                    u_map[u] = self._compute_uncertainty(wf, u, vis_nodes)

        return rem_w, crit_map, down_map, u_map

    def extract_batch_features(
        self,
        requests: List[Any],
        current_time: float,
        policy_cfg: PolicyConfig,
    ) -> List[CandidateFeatures]:
        """Extract sanitized CandidateFeatures for all waiting requests in R_t.

        Applies strictly bit-exact lazy feature extraction (skipping C/D/U/R computation
        when unused by `policy_cfg`, while preserving full extraction for `fifo` Phase-A
        characterization and `rem_w` whenever `P` is active in `full` mode) and event-driven
        memoization while ALWAYS computing time-varying `W(w, t)`, `call_wait_s`, and `P` live.
        """
        feats: List[CandidateFeatures] = []
        h_age = max(self._sim_params.h_age_s, 1e-6)
        c_var = policy_cfg.c_variant
        t_ver = self.tool_stats.version
        h_ver = self.wf_history.version
        pname = policy_cfg.policy_name
        is_frontier = self._obs_mode.mode == "frontier_only"
        is_full = self._obs_mode.mode == "full"

        # Determine exact bit-invariant feature requirements per policy
        if pname == "fifo":
            # Invoked solely by Step 1.5 characterization callback -> must extract ALL 6 features
            need_c, need_d, need_u, need_rem_w = True, True, True, True
            need_prog_meta = True
        elif pname in ("sjf", "req_priority", "autellix"):
            need_c, need_d, need_u, need_rem_w = False, False, False, False
            need_prog_meta = False
        elif pname == "heft":
            need_c, need_d, need_u, need_rem_w = True, False, False, False
            need_prog_meta = False
        else:
            # family2 / tiny_mlp
            active = policy_cfg.feature_set
            need_c = "C" in active
            need_d = "D" in active
            need_u = bool(policy_cfg.use_u_gating)
            # Trap guard: in `full` mode, Progress P = S_w / (S_w + rem_w) requires rem_w
            need_rem_w = ("R" in active) or ("P" in active and is_full)
            need_prog_meta = "P" in active

        need_snapshot = need_c or need_d or need_u or need_rem_w
        feat_mask = (
            (int(need_c) << 3)
            | (int(need_d) << 2)
            | (int(need_u) << 1)
            | int(need_rem_w)
        )
        # wf_history (h_ver) affects DAG snapshot ONLY via frontier_survival_prob in frontier_only + U
        h_key = h_ver if (need_u and is_frontier) else 0
        c_uses_tool_stats = need_c and (not is_frontier) and (c_var != "depth")

        # Local per-call map used when event cache is disabled (RQ6 uncached microbenchmark)
        local_snaps: Dict[
            str,
            Tuple[
                float,
                Dict[str, float],
                Dict[str, float],
                Dict[str, Tuple[float, float, float]],
            ],
        ] = {}

        for req in requests:
            wf_id, node_id, _ = self._dag_manager.lookup_request(req.id)
            wf = self._dag_manager.get_workflow_state(wf_id)
            w_hat_v = self._node_proxy_w_hat(wf, node_id)

            if need_snapshot:
                uses_tool = (c_uses_tool_stats and bool(wf.edges)) or need_u
                t_key = t_ver if uses_tool else 0
                sig = (
                    len(wf.completed_nodes),
                    len(wf.revealed_nodes),
                    len(wf.pruned_nodes),
                    t_key,
                    h_key,
                    c_var,
                    feat_mask,
                )
                if self._use_event_cache:
                    cached = self._wf_snapshot_cache.get(wf_id)
                    if cached is not None and cached[0] == sig:
                        _, rem_w, crit_map, down_map, u_map = cached
                    else:
                        rem_w, crit_map, down_map, u_map = self._compute_workflow_dag_snapshot(
                            wf, c_var, need_c, need_d, need_u, need_rem_w
                        )
                        self._wf_snapshot_cache[wf_id] = (sig, rem_w, crit_map, down_map, u_map)
                else:
                    if wf_id not in local_snaps:
                        local_snaps[wf_id] = self._compute_workflow_dag_snapshot(
                            wf, c_var, need_c, need_d, need_u, need_rem_w
                        )
                    rem_w, crit_map, down_map, u_map = local_snaps[wf_id]

                crit = crit_map.get(node_id, w_hat_v) if need_c else w_hat_v
                down = down_map.get(node_id, 0.0) if need_d else 0.0
                u_total, u_time, u_struct = (
                    u_map.get(node_id, (0.0, 0.0, 0.0)) if need_u else (0.0, 0.0, 0.0)
                )
            else:
                rem_w = 0.0
                crit = w_hat_v
                down = 0.0
                u_total, u_time, u_struct = 0.0, 0.0, 0.0

            # Progress P (NEVER cached: depends on attained_service_s which updates on retries too)
            if need_prog_meta:
                if is_full:
                    denom = wf.attained_service_s + rem_w
                    prog = (wf.attained_service_s / denom) if denom > 1e-9 else 0.0
                else:
                    prog = wf.attained_service_s
                flip_p = (
                    policy_cfg.use_p_eta_flip
                    and self.wf_history.should_flip_progress(wf.source_family)
                )
            else:
                prog = 0.0
                flip_p = False

            # Waiting Time W (NEVER cached: strictly live function of current_time t)
            call_wait_s = max(0.0, current_time - float(req.arrived_at))
            if policy_cfg.w_variant == "call_wait":
                w_norm = call_wait_s / h_age
            else:
                w_norm = max(0.0, current_time - wf.arrival_time_s) / h_age

            # Autellix critical-path attained service (past-only, including own prior retries)
            parent_att = max(
                (wf.node_cp_attained_s.get(p, 0.0) for p in wf.nodes[node_id].get("parents", [])),
                default=0.0,
            )
            autellix_att = max(parent_att, wf.node_cp_attained_s.get(node_id, 0.0))

            feats.append(
                CandidateFeatures(
                    request_id=int(req.id),
                    workflow_id=wf_id,
                    node_id=node_id,
                    source_family=wf.source_family,
                    arrived_at_s=float(req.arrived_at),
                    workflow_arrival_s=wf.arrival_time_s,
                    w_hat_s=w_hat_v,
                    criticality=crit,
                    downstream_impact=down,
                    progress=prog,
                    remaining_work=rem_w,
                    waiting_time=w_norm,
                    uncertainty=u_total,
                    u_time=u_time,
                    u_struct=u_struct,
                    flip_p_eta=flip_p,
                    autellix_attained_s=autellix_att,
                    call_wait_s=call_wait_s,
                )
            )

        return feats

    def verify_zero_oracle_leakage(self) -> Dict[str, Any]:
        """Static structural audit verifying CandidateFeatures exposes ZERO oracle fields."""
        exposed_fields = set(CandidateFeatures.__slots__)
        leaked = sorted(exposed_fields & self.FORBIDDEN_ORACLE_FIELDS)
        return {
            "passed": len(leaked) == 0,
            "exposed_fields": sorted(exposed_fields),
            "forbidden_oracle_fields": sorted(self.FORBIDDEN_ORACLE_FIELDS),
            "leaked_fields": leaked,
        }
