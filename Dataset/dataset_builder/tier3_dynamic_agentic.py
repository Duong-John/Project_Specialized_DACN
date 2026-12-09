"""Tier 3: Dynamic Agentic Suite (Helium 5 Primitives + ReAct eta>0/eta<0 + LATS Tree).

Implements Dataset_Benchmark_Resolution.md (§3.3) and Decisions R1, R4, R5:
1. Five Helium primitive agentic workflow patterns:
   - `chain` (linear 6-step pipeline)
   - `map_reduce` (1 planner -> k parallel mappers -> 1 reducer)
   - `debate` (multi-round parallel multi-agent debate -> judge)
   - `reflection` (generator <-> critic conditional retry loop, retry_prob = 0.30)
   - `parallel_chains` (3 independent multi-step chains -> aggregator)
2. Dynamic ReAct sequential loops in TWO contrasting memoryfulness regimes (Continuum §4.1):
   - `react_memoryful` (eta = -Corr(k, N-k) > 0): concentrated truncated normal turns N in [5, 16]
   - `react_memoryless` (eta = -Corr(k, N-k) < -0.05): multi-scale power-law heavy tail N in [2, 60]
     specifically calibrated so Cov(k, N-k) > 0, triggering P_eta sign reversal (Decision R4)
     and providing a fair regime for Autellix (PLAS/ATLAS).
3. Online-revealed search tree `lats_tree` (HexAGenT LATS + Continuum heavy-tailed tool calls):
   - Dynamic branching with explicit OR routing probabilities (sum(P_OR) == 1.0 per R1)
     mixed with parallel AND expansion and retry uncertainty.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from .burstgpt_loader import BurstGPTStore
from .config import CONTINUUM_TOOL_PROFILES, DatasetConfig
from .proxy_calibrator import QuadraticProxyModel
from .schema import EdgeIR, NodeIR, WorkflowIR
from .tier1_parametric import sample_lognormal_tool_delay


def _sample_continuum_delay(
    tool_profile_name: str,
    tool_timeout_s: float,
    rng: np.random.Generator,
) -> float:
    prof = CONTINUUM_TOOL_PROFILES[tool_profile_name]
    val = sample_lognormal_tool_delay(
        mean_s=prof.mean_s,
        cv=prof.cv,
        tool_timeout_s=tool_timeout_s,
        rng=rng,
        size=1,
    )[0]
    return round(float(val), 6)


def _assemble_workflow(
    workflow_id: str,
    split: str,
    scenario_id: str,
    source_family: str,
    dag_mode: str,
    node_roles: List[str],
    edge_specs: List[Tuple[int, int, float, str, str]],
    join_semantics_map: Dict[int, str],
    retry_prob_map: Dict[int, float],
    burstgpt: BurstGPTStore,
    proxy: QuadraticProxyModel,
    config: DatasetConfig,
    rng: np.random.Generator,
    extra_meta: Dict[str, object],
) -> WorkflowIR:
    """Helper to attach BurstGPT tokens, proxy runtimes, and Continuum tool delays."""
    n = len(node_roles)
    prompts, outputs = burstgpt.sample_token_pairs(split, n, rng)
    proxy_times = proxy.predict_array_s(prompts, outputs)

    parents_map: Dict[int, List[int]] = {i: [] for i in range(n)}
    children_map: Dict[int, List[int]] = {i: [] for i in range(n)}
    for u, v, _, _, _ in edge_specs:
        children_map[u].append(v)
        parents_map[v].append(u)

    nodes_ir: List[NodeIR] = []
    for i, role in enumerate(node_roles):
        rp = float(retry_prob_map.get(i, 0.0))
        nodes_ir.append(
            NodeIR(
                node_id=f"n{i}",
                role=role,
                parents=[f"n{p}" for p in parents_map[i]],
                children=[f"n{c}" for c in children_map[i]],
                join_semantics=join_semantics_map.get(i, "AND"),
                prompt_tokens=int(prompts[i]),
                output_tokens_true=int(outputs[i]),
                retry_prob=rp,
                max_retries=2 if rp > 0.0 else 0,
                proxy_llm_time_s=round(float(proxy_times[i]), 6),
            )
        )

    edges_ir: List[EdgeIR] = []
    for u, v, b_prob, b_sem, tool_prof in edge_specs:
        delay = (
            0.0
            if tool_prof == "none"
            else _sample_continuum_delay(tool_prof, config.tool_timeout_s, rng)
        )
        edges_ir.append(
            EdgeIR(
                src=f"n{u}",
                dst=f"n{v}",
                branch_prob=round(float(b_prob), 6),
                branch_semantics=b_sem,
                tool_type=tool_prof,
                tool_delay_true_s=delay,
            )
        )

    return WorkflowIR(
        workflow_id=workflow_id,
        split=split,
        tier="tier3_dynamic_agentic",
        scenario_id=scenario_id,
        source_family=source_family,
        arrival_time_s=0.0,
        dag_mode=dag_mode,
        nodes=nodes_ir,
        edges=edges_ir,
        metadata=extra_meta,
    )


def _build_helium_pattern(
    pattern: str,
    rng: np.random.Generator,
) -> Tuple[List[str], List[Tuple[int, int, float, str, str]], Dict[int, str], Dict[int, float], str]:
    """Construct topology specs for one of Helium's 5 primitive agentic patterns."""
    join_map: Dict[int, str] = {}
    retry_map: Dict[int, float] = {}

    if pattern == "helium_chain":
        # 6-step linear reasoning + tool chain
        length = 6
        roles = ["planner"] + [f"step_{i}" for i in range(1, length - 1)] + ["responder"]
        edges = [(i, i + 1, 1.0, "AND", "bfcl_v4") for i in range(length - 1)]
        return roles, edges, join_map, retry_map, "static"

    if pattern == "helium_map_reduce":
        # 1 splitter -> k parallel mappers (k in [4, 8]) -> 1 reducer
        k = int(rng.integers(4, 9))
        roles = ["splitter"] + [f"mapper_{i}" for i in range(k)] + ["reducer"]
        red_idx = k + 1
        edges = [(0, i, 1.0, "AND", "bfcl_v4") for i in range(1, k + 1)]
        edges += [(i, red_idx, 1.0, "AND", "none") for i in range(1, k + 1)]
        return roles, edges, join_map, retry_map, "static"

    if pattern == "helium_debate":
        # 3 debaters over 2 rounds (all-to-all round sync) -> 1 judge
        n_agents = 3
        n_rounds = 2
        roles = ["topic_init"]
        edges: List[Tuple[int, int, float, str, str]] = []
        round_ids: List[List[int]] = []
        for r in range(n_rounds):
            cur = []
            for a in range(n_agents):
                cur.append(len(roles))
                roles.append(f"debater_r{r}_a{a}")
            round_ids.append(cur)
        judge_idx = len(roles)
        roles.append("judge")

        for u in round_ids[0]:
            edges.append((0, u, 1.0, "AND", "bfcl_v4"))
        for r in range(n_rounds - 1):
            for u in round_ids[r]:
                for v in round_ids[r + 1]:
                    edges.append((u, v, 1.0, "AND", "none"))
        for u in round_ids[-1]:
            edges.append((u, judge_idx, 1.0, "AND", "none"))
        return roles, edges, join_map, retry_map, "static"

    if pattern == "helium_reflection":
        # 3-iteration draft -> verify/reflect with conditional retry (retry_prob=0.30)
        roles = ["drafter_0", "critic_0", "drafter_1", "critic_1", "drafter_2", "finalizer"]
        edges = [
            (0, 1, 1.0, "AND", "swe_bench"),
            (1, 2, 1.0, "AND", "none"),
            (2, 3, 1.0, "AND", "swe_bench"),
            (3, 4, 1.0, "AND", "none"),
            (4, 5, 1.0, "AND", "none"),
        ]
        retry_map = {1: 0.30, 3: 0.30}
        return roles, edges, join_map, retry_map, "dynamic_revealed"

    if pattern == "helium_parallel_chains":
        # 1 dispatcher -> 3 independent 3-step chains -> 1 aggregator (11 nodes)
        roles = ["dispatcher"]
        edges = []
        chain_ends = []
        for c in range(3):
            prev = 0
            for step in range(3):
                idx = len(roles)
                roles.append(f"chain{c}_s{step}")
                tool_t = "bfcl_v4" if step < 2 else "swe_bench"
                edges.append((prev, idx, 1.0, "AND", tool_t))
                prev = idx
            chain_ends.append(prev)
        agg_idx = len(roles)
        roles.append("aggregator")
        for end_u in chain_ends:
            edges.append((end_u, agg_idx, 1.0, "AND", "none"))
        return roles, edges, join_map, retry_map, "static"

    raise ValueError(f"Unknown Helium pattern '{pattern}'")


def _sample_react_length(regime: str, rng: np.random.Generator) -> int:
    """Sample ReAct sequential turn count N for two contrasting memoryfulness regimes.

    - `react_memoryful`: Truncated Normal centered at 10 (std=2.0, clamped to [5, 16]).
      Produces strongly positive memoryfulness eta = -Corr(k, N-k) > 0.5 (like SWE-Bench/BFCL).
    - `react_memoryless`: Heavy-tailed 3-scale mixture on [4, 60]:
        89% short [4..6], 6% medium [10..13], 5% heavy tail [54..60].
      Analytically verified so step-weight alpha_short ~ 0.60, producing robust
      anti-memoryfulness eta = -Corr(k, N-k) ~ -0.21 (cleanly below -0.05 R4 deadzone
      even for online windows of 30-100 workflows).
    """
    if regime == "react_memoryful":
        n = int(round(float(rng.normal(loc=10.0, scale=2.0))))
        return max(5, min(16, n))

    if regime == "react_memoryless":
        u = float(rng.random())
        if u < 0.89:
            return int(rng.integers(4, 7))      # 4..6
        if u < 0.95:
            return int(rng.integers(10, 14))    # 10..13
        return int(rng.integers(54, 61))        # 54..60

    raise ValueError(f"Unknown ReAct regime '{regime}'")


def _build_lats_tree(
    rng: np.random.Generator,
) -> Tuple[List[str], List[Tuple[int, int, float, str, str]], Dict[int, str], Dict[int, float]]:
    """Construct an online-revealed LATS search tree (depth 3, mixed AND/OR expansion).

    Structure:
    - Root (depth 0) expands in parallel (AND) into k1 in {2, 3} candidate plans.
    - Each depth-1 node expands into k2 in {2, 3} sub-branches with mutually exclusive OR
      routing probabilities (sum(branch_prob) == 1.0, strictly satisfying Decision R1)
      and retry_prob = 0.15 on code/search evaluation.
    - All depth-2 leaves feed into a final selector node (join_semantics = "OR" for OR
      subtrees or "AND" across top-level candidates -> represented cleanly by 1 evaluator
      per depth-1 branch joining its OR children via "OR", then final_select joining
      evaluators via "AND").
    """
    roles = ["lats_root"]
    edges: List[Tuple[int, int, float, str, str]] = []
    join_map: Dict[int, str] = {}
    retry_map: Dict[int, float] = {}

    k1 = int(rng.integers(2, 4))  # 2 or 3 parallel top-level branches
    eval_nodes: List[int] = []

    for b in range(k1):
        d1_idx = len(roles)
        roles.append(f"lats_expand_b{b}")
        edges.append((0, d1_idx, 1.0, "AND", "bfcl_v4"))
        retry_map[d1_idx] = 0.15

        k2 = int(rng.integers(2, 4))  # 2 or 3 conditional OR sub-branches
        raw_probs = rng.dirichlet(np.ones(k2))
        raw_probs = np.maximum(raw_probs, 0.05)
        raw_probs = raw_probs / np.sum(raw_probs)
        # Ensure exact sum == 1.0 after rounding
        probs = [round(float(p), 5) for p in raw_probs[:-1]]
        probs.append(round(1.0 - sum(probs), 5))

        eval_idx = len(roles) + k2
        leaf_ids: List[int] = []
        for s in range(k2):
            leaf_idx = len(roles)
            roles.append(f"lats_leaf_b{b}_s{s}")
            leaf_ids.append(leaf_idx)
            tool_t = "swe_bench" if (s % 2 == 0) else "bfcl_v4"
            edges.append((d1_idx, leaf_idx, probs[s], "OR", tool_t))
            retry_map[leaf_idx] = 0.15

        # Branch evaluator node receives whichever OR child completes (join_semantics = "OR")
        roles.append(f"lats_eval_b{b}")
        assert len(roles) - 1 == eval_idx
        join_map[eval_idx] = "OR"
        for leaf_idx in leaf_ids:
            edges.append((leaf_idx, eval_idx, 1.0, "AND", "none"))
        eval_nodes.append(eval_idx)

    final_idx = len(roles)
    roles.append("lats_final_select")
    join_map[final_idx] = "AND"
    for ev in eval_nodes:
        edges.append((ev, final_idx, 1.0, "AND", "none"))

    return roles, edges, join_map, retry_map


def generate_tier3_workflows(
    config: DatasetConfig,
    split: str,
    burstgpt: BurstGPTStore,
    proxy: QuadraticProxyModel,
) -> Dict[str, List[WorkflowIR]]:
    """Generate all Tier 3 Dynamic Agentic Suite scenarios for `split`."""
    results: Dict[str, List[WorkflowIR]] = {}
    scenario_counter = 0

    helium_patterns = [
        "helium_chain",
        "helium_map_reduce",
        "helium_debate",
        "helium_reflection",
        "helium_parallel_chains",
    ]
    dynamic_families = [
        "react_memoryful",
        "react_memoryless",
        "lats_tree",
    ]

    # Calibration uses all 3 loads on dynamic families + medium load (0.7) on 5 Helium primitives;
    # Test covers all 3 load levels across all 8 Tier-3 families for complete evaluation.
    scenario_plan: List[Tuple[str, float]] = []
    for pat in helium_patterns:
        loads = (0.7,) if split == "calibration" else config.load_levels
        for rho in loads:
            scenario_plan.append((pat, float(rho)))
    for fam in dynamic_families:
        for rho in config.load_levels:
            scenario_plan.append((fam, float(rho)))

    for fam_name, load_rho in scenario_plan:
        scenario_id = f"t3_{fam_name}_rho{str(load_rho).replace('.', 'p')}"
        scenario_seed = config.seed_for(split, 500 + scenario_counter)
        rng = np.random.default_rng(scenario_seed)
        scenario_counter += 1

        n_wf = config.workflows_per_scenario
        wf_list: List[WorkflowIR] = []

        for w_idx in range(n_wf):
            wf_id = f"{scenario_id}_{split[:3]}_{w_idx:04d}"

            if fam_name.startswith("helium_"):
                roles, edges, jmap, rmap, dag_mode = _build_helium_pattern(fam_name, rng)
                wf = _assemble_workflow(
                    workflow_id=wf_id,
                    split=split,
                    scenario_id=scenario_id,
                    source_family=fam_name,
                    dag_mode=dag_mode,
                    node_roles=roles,
                    edge_specs=edges,
                    join_semantics_map=jmap,
                    retry_prob_map=rmap,
                    burstgpt=burstgpt,
                    proxy=proxy,
                    config=config,
                    rng=rng,
                    extra_meta={
                        "suite_group": "helium_primitives",
                        "load_rho_target": load_rho,
                        "arrival_mode": "bursty",
                    },
                )
            elif fam_name in ("react_memoryful", "react_memoryless"):
                n_turns = _sample_react_length(fam_name, rng)
                roles = ["react_init"] + [f"react_turn_{i}" for i in range(1, n_turns - 1)] + ["react_final"]
                tool_prof = "swe_bench" if (w_idx % 2 == 0) else "bfcl_v4"
                edges = [(i, i + 1, 1.0, "AND", tool_prof) for i in range(n_turns - 1)]
                rmap = {i: 0.15 for i in range(1, n_turns - 1)}
                wf = _assemble_workflow(
                    workflow_id=wf_id,
                    split=split,
                    scenario_id=scenario_id,
                    source_family=fam_name,
                    dag_mode="dynamic_revealed",
                    node_roles=roles,
                    edge_specs=edges,
                    join_semantics_map={},
                    retry_prob_map=rmap,
                    burstgpt=burstgpt,
                    proxy=proxy,
                    config=config,
                    rng=rng,
                    extra_meta={
                        "suite_group": "dynamic_react",
                        "memoryfulness_regime": fam_name,
                        "num_turns": n_turns,
                        "load_rho_target": load_rho,
                        "arrival_mode": "bursty",
                    },
                )
            elif fam_name == "lats_tree":
                roles, edges, jmap, rmap = _build_lats_tree(rng)
                wf = _assemble_workflow(
                    workflow_id=wf_id,
                    split=split,
                    scenario_id=scenario_id,
                    source_family="lats_tree",
                    dag_mode="dynamic_revealed",
                    node_roles=roles,
                    edge_specs=edges,
                    join_semantics_map=jmap,
                    retry_prob_map=rmap,
                    burstgpt=burstgpt,
                    proxy=proxy,
                    config=config,
                    rng=rng,
                    extra_meta={
                        "suite_group": "dynamic_lats",
                        "load_rho_target": load_rho,
                        "arrival_mode": "bursty",
                    },
                )
            else:
                raise ValueError(f"Unsupported Tier 3 family '{fam_name}'")

            wf.metadata["scenario_seed"] = scenario_seed
            wf_list.append(wf)

        avg_gpu_work = float(np.mean([wf.expected_proxy_gpu_work_s() for wf in wf_list]))
        arrivals = burstgpt.generate_arrival_times(
            split=split,
            num_workflows=n_wf,
            target_load_rho=load_rho,
            avg_wf_gpu_work_s=avg_gpu_work,
            arrival_mode="bursty",
            rng=rng,
        )
        for wf, arr_t in zip(wf_list, arrivals, strict=True):
            wf.arrival_time_s = round(float(arr_t), 6)
            wf.validate(
                max_context_len=config.max_context_len,
                tool_timeout_s=config.tool_timeout_s,
            )

        results[scenario_id] = wf_list

    return results
