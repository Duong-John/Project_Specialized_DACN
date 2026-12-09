"""Tier 1: Parametric Agentic DAG Generator (adapted from HEFT §5.2.1 + SAGA/Continuum).

Implements Dataset_Benchmark_Resolution.md (§3.1) and R5:
- 6 independent control axes:
    1. num_nodes (v) in {4, 8, 16, 32}
    2. shape parameter (alpha) in {0.5 (deep), 1.0 (balanced), 2.0 (wide)}
    3. out_degree in {1, 2, 3, 5}
    4. ccr_tool = T_tool_mean / T_LLM_mean in {0.1, 0.5, 1.0, 3.0}
    5. uncertainty: CV in {0.5, 1.0, 2.0, 3.0}, retry_prob in {0.0, 0.15, 0.30}
    6. load & arrival: rho in {0.4, 0.7, 0.9}, Poisson vs. Bursty
- Produces:
    - `tier1_core_grid` (12 scenarios: alpha in {0.5, 2.0} x CV in {0.5, 2.0} x rho in {0.4, 0.7, 0.9})
      generated for both Calibration (RART) and Unseen Test.
    - `tier1_ofat_sweeps` (~19 non-redundant OFAT sensitivity scenarios around the default anchor)
      generated for Unseen Test sensitivity plots.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

import numpy as np

from .burstgpt_loader import BurstGPTStore
from .config import DatasetConfig
from .proxy_calibrator import QuadraticProxyModel
from .schema import EdgeIR, NodeIR, WorkflowIR


TOOL_TYPES_TIER1: Tuple[str, ...] = ("code_exec", "web_api", "file_io", "db_query")


def sample_lognormal_tool_delay(
    mean_s: float,
    cv: float,
    tool_timeout_s: float,
    rng: np.random.Generator,
    size: int = 1,
) -> np.ndarray:
    """Sample heavy-tailed Log-normal tool delays with exact target (mean_s, cv), capped at timeout.

    Exact Log-normal parameterization:
        sigma_ln = sqrt(ln(1 + CV^2))
        mu_ln    = ln(mean_s) - 0.5 * sigma_ln^2
    Hard-capped at tool_timeout_s (Decision R5 / Limitation L3).
    """
    if size <= 0:
        return np.array([], dtype=np.float64)
    if mean_s <= 0.0:
        return np.zeros(size, dtype=np.float64)
    if cv <= 0.0:
        return np.full(size, min(mean_s, tool_timeout_s), dtype=np.float64)

    sigma_ln = math.sqrt(math.log(1.0 + cv * cv))
    mu_ln = math.log(mean_s) - 0.5 * sigma_ln * sigma_ln
    samples = rng.lognormal(mean=mu_ln, sigma=sigma_ln, size=size)
    return np.minimum(samples, tool_timeout_s)


def _generate_heft_dag_topology(
    num_nodes: int,
    alpha: float,
    target_out_degree: int,
    rng: np.random.Generator,
) -> Tuple[List[List[int]], List[Tuple[int, int]]]:
    """Generate a connected single-entry, single-exit layered DAG following HEFT §5.2.1.

    - Height h ~ round(sqrt(v) / alpha), clamped to [2, v] (or 1 if v == 1).
    - Level 0 has entry node 0; level h-1 has exit node v-1.
    - Remaining v-2 nodes are partitioned across intermediate levels 1..h-2.
    - Every non-entry node has >= 1 parent from an earlier level; every non-exit node
      has >= 1 child in a later level; extra forward edges are added up to target_out_degree.
    """
    if num_nodes <= 1:
        return [[0]], []
    if num_nodes == 2:
        return [[0], [1]], [(0, 1)]

    # Depth governed by HEFT shape parameter alpha (small alpha -> deep; large alpha -> wide)
    raw_height = int(round(math.sqrt(num_nodes) / max(alpha, 0.1)))
    height = max(3, min(num_nodes, raw_height)) if num_nodes >= 3 else 2
    if alpha >= 1.8 and num_nodes >= 4:
        # Ensure genuinely wide fork-join structure (entry -> wide parallel layer(s) -> exit)
        height = min(height, max(3, int(round(math.sqrt(num_nodes) / alpha)) + 1))
    height = max(2, min(num_nodes, height))

    levels: List[List[int]] = [[] for _ in range(height)]
    levels[0].append(0)
    levels[height - 1].append(num_nodes - 1)

    middle_nodes = list(range(1, num_nodes - 1))
    n_mid_levels = height - 2
    if n_mid_levels == 0:
        # Height == 2 (only happens if num_nodes == 2, already handled above)
        levels[0].extend(middle_nodes)
    else:
        # Guarantee at least 1 node per intermediate level, then distribute remaining with mild jitter
        for i in range(n_mid_levels):
            levels[1 + i].append(middle_nodes[i])
        leftover = middle_nodes[n_mid_levels:]
        if leftover:
            weights = rng.uniform(0.6, 1.4, size=n_mid_levels)
            probs = weights / np.sum(weights)
            chosen_lvls = rng.choice(n_mid_levels, size=len(leftover), p=probs)
            for nid, rel_lvl in zip(leftover, chosen_lvls):
                levels[1 + int(rel_lvl)].append(nid)

    node_level: Dict[int, int] = {}
    for lvl_idx, lvl_nodes in enumerate(levels):
        for u in lvl_nodes:
            node_level[u] = lvl_idx

    edge_set = set()

    # Step 1: Every non-entry node gets at least 1 parent from strictly previous level (preferring lvl-1)
    for lvl_idx in range(1, height):
        prev_nodes = levels[lvl_idx - 1]
        for v in levels[lvl_idx]:
            p = int(rng.choice(prev_nodes))
            edge_set.add((p, v))

    # Step 2: Every non-exit node gets at least 1 child in strictly next level
    for lvl_idx in range(0, height - 1):
        next_nodes = levels[lvl_idx + 1]
        for u in levels[lvl_idx]:
            has_child = any((u, w) in edge_set for w in range(num_nodes) if node_level[w] > lvl_idx)
            if not has_child:
                c = int(rng.choice(next_nodes))
                edge_set.add((u, c))

    # Step 3: Add extra forward edges to approach target_out_degree
    if target_out_degree > 1:
        for lvl_idx in range(0, height - 1):
            later_nodes = [w for l in range(lvl_idx + 1, height) for w in levels[l]]
            for u in levels[lvl_idx]:
                current_out = sum(1 for (src, _) in edge_set if src == u)
                # Desired out-degree sampled near target_out_degree
                desired = max(1, int(rng.integers(max(1, target_out_degree - 1), target_out_degree + 2)))
                needed = min(desired - current_out, len(later_nodes))
                if needed > 0:
                    candidates = [w for w in later_nodes if (u, w) not in edge_set]
                    if candidates:
                        # Prefer adjacent level slightly to keep realistic DAG sparsity
                        pick_k = min(needed, len(candidates))
                        chosen = rng.choice(candidates, size=pick_k, replace=False)
                        for w in chosen:
                            edge_set.add((u, int(w)))

    edges = sorted(edge_set)
    return levels, edges


def build_tier1_scenario_specs(config: DatasetConfig, split: str) -> List[Dict[str, Any]]:
    """Build deterministic list of Tier 1 scenario specifications for `split`.

    - Calibration: 12 Core Grid scenarios (alpha x CV x load_rho) for RART parameter tuning.
    - Test: 12 Core Grid scenarios + non-duplicate OFAT sweep scenarios around the default anchor.
    """
    specs: List[Dict[str, Any]] = []
    seen_keys = set()
    anchor = dict(config.tier1_anchor)

    def _spec_key(s: Dict[str, Any]) -> Tuple[Any, ...]:
        return (
            s["num_nodes"],
            float(s["alpha"]),
            int(s["out_degree"]),
            float(s["ccr_tool"]),
            float(s["cv"]),
            float(s["retry_prob"]),
            float(s["load_rho"]),
            str(s["arrival_mode"]),
        )

    # 1. Core Grid (both Calibration and Test): 2 alphas x 2 CVs x 3 loads = 12 scenarios
    for alpha in config.tier1_core_alphas:
        for cv in config.tier1_core_cvs:
            for rho in config.load_levels:
                s = dict(anchor)
                s["alpha"] = float(alpha)
                s["cv"] = float(cv)
                s["load_rho"] = float(rho)
                s["group"] = "core_grid"
                s["scenario_id"] = f"t1_core_a{alpha}_cv{cv}_rho{rho}".replace(".", "p")
                key = _spec_key(s)
                if key not in seen_keys:
                    seen_keys.add(key)
                    specs.append(s)

    # 2. OFAT Sensitivity Sweeps (on Test split)
    if split == "test":
        for axis_name, values in config.tier1_ofat_axes.items():
            for val in values:
                s = dict(anchor)
                s[axis_name] = val
                s["group"] = f"ofat_{axis_name}"
                val_str = str(val).replace(".", "p")
                s["scenario_id"] = f"t1_ofat_{axis_name}_{val_str}"
                key = _spec_key(s)
                if key not in seen_keys:
                    seen_keys.add(key)
                    specs.append(s)

    return specs


def generate_tier1_workflows(
    config: DatasetConfig,
    split: str,
    burstgpt: BurstGPTStore,
    proxy: QuadraticProxyModel,
) -> Dict[str, List[WorkflowIR]]:
    """Generate all Tier 1 Parametric Agentic DAG scenarios for `split`."""
    specs = build_tier1_scenario_specs(config, split)
    mean_llm_s = burstgpt.mean_call_proxy_time_s(
        split=split, proxy=proxy, seed=config.seed_for(split, 1)
    )
    results: Dict[str, List[WorkflowIR]] = {}

    for spec_idx, spec in enumerate(specs):
        scenario_id = str(spec["scenario_id"])
        scenario_seed = config.seed_for(split, 100 + spec_idx)
        rng = np.random.default_rng(scenario_seed)

        num_nodes = int(spec["num_nodes"])
        alpha = float(spec["alpha"])
        out_degree = int(spec["out_degree"])
        ccr_tool = float(spec["ccr_tool"])
        cv = float(spec["cv"])
        retry_prob = float(spec["retry_prob"])
        load_rho = float(spec["load_rho"])
        arrival_mode = str(spec["arrival_mode"])
        n_wf = config.workflows_per_scenario

        target_tool_mean_s = ccr_tool * mean_llm_s

        # Build workflows first to get exact empirical avg_wf_gpu_work_s for arrival rate scaling
        wf_list: List[WorkflowIR] = []
        for w_idx in range(n_wf):
            levels, edge_pairs = _generate_heft_dag_topology(
                num_nodes=num_nodes,
                alpha=alpha,
                target_out_degree=out_degree,
                rng=rng,
            )
            prompts, outputs = burstgpt.sample_token_pairs(split, num_nodes, rng)
            proxy_times = proxy.predict_array_s(prompts, outputs)

            parents_map: Dict[int, List[int]] = {i: [] for i in range(num_nodes)}
            children_map: Dict[int, List[int]] = {i: [] for i in range(num_nodes)}
            for u, v in edge_pairs:
                children_map[u].append(v)
                parents_map[v].append(u)

            nodes_ir: List[NodeIR] = []
            for i in range(num_nodes):
                if i == 0:
                    role = "planner"
                elif i == num_nodes - 1:
                    role = "synthesizer"
                else:
                    role = f"worker_l{next(li for li, ln in enumerate(levels) if i in ln)}"

                # Apply retry_prob on non-entry intermediate nodes (realistic tool/verify steps)
                node_retry = retry_prob if (0 < i < num_nodes - 1) else 0.0
                nodes_ir.append(
                    NodeIR(
                        node_id=f"n{i}",
                        role=role,
                        parents=[f"n{p}" for p in parents_map[i]],
                        children=[f"n{c}" for c in children_map[i]],
                        join_semantics="AND",
                        prompt_tokens=int(prompts[i]),
                        output_tokens_true=int(outputs[i]),
                        retry_prob=node_retry,
                        max_retries=2 if node_retry > 0.0 else 0,
                        proxy_llm_time_s=round(float(proxy_times[i]), 6),
                    )
                )

            delays = sample_lognormal_tool_delay(
                mean_s=target_tool_mean_s,
                cv=cv,
                tool_timeout_s=config.tool_timeout_s,
                rng=rng,
                size=len(edge_pairs),
            )
            edges_ir: List[EdgeIR] = []
            for e_idx, (u, v) in enumerate(edge_pairs):
                t_type = TOOL_TYPES_TIER1[(u + v + w_idx) % len(TOOL_TYPES_TIER1)]
                edges_ir.append(
                    EdgeIR(
                        src=f"n{u}",
                        dst=f"n{v}",
                        branch_prob=1.0,
                        branch_semantics="AND",
                        tool_type=t_type,
                        tool_delay_true_s=round(float(delays[e_idx]), 6),
                    )
                )

            dag_mode = "dynamic_revealed" if retry_prob > 0.0 else "static"
            wf = WorkflowIR(
                workflow_id=f"{scenario_id}_{split[:3]}_{w_idx:04d}",
                split=split,
                tier="tier1_parametric",
                scenario_id=scenario_id,
                source_family=f"parametric_a{alpha}_d{out_degree}",
                arrival_time_s=0.0,
                dag_mode=dag_mode,
                nodes=nodes_ir,
                edges=edges_ir,
                metadata={
                    "group": spec["group"],
                    "scenario_seed": scenario_seed,
                    "num_nodes_target": num_nodes,
                    "alpha": alpha,
                    "out_degree": out_degree,
                    "ccr_tool_target": ccr_tool,
                    "cv_target": cv,
                    "retry_prob_target": retry_prob,
                    "load_rho_target": load_rho,
                    "arrival_mode": arrival_mode,
                },
            )
            wf_list.append(wf)

        avg_gpu_work = float(np.mean([wf.expected_proxy_gpu_work_s() for wf in wf_list]))
        arrivals = burstgpt.generate_arrival_times(
            split=split,
            num_workflows=n_wf,
            target_load_rho=load_rho,
            avg_wf_gpu_work_s=avg_gpu_work,
            arrival_mode=arrival_mode,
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
