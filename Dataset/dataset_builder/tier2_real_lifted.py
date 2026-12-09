"""Tier 2: Real-Lifted Workflows (WfInstances x BurstGPT x Continuum Table 2).

Implements Dataset_Benchmark_Resolution.md (§3.2) and Decisions B3, B4, B5, R5:
- 6 real scientific DAG families separated into 3 contrasting topology groups:
    deep:         montage, soykb
    wide:         blast, bwa
    intermediate: 1000genome, cycles
- Deterministic Rank-Preserving Lifting (B4):
    Ranks each task i in the original WfInstances DAG by `runtimeInSeconds`, samples n
    token pairs from the matching split of BurstGPT, sorts them by proxy LLM compute time,
    and pairs 1-1 by exact rank to preserve the natural critical path of the real DAG.
- Heavy-tailed tool delays calibrated from Continuum (PVLDB '27, Table 2):
    `swe_bench` (mean=0.925s, CV=3.84) and `bfcl_v4` (mean=1.923s, CV=1.11),
    hard-capped at `tool_timeout_s = 60.0s` (R5 / L3).
- Bursty inter-arrival timestamps taken directly from the matching BurstGPT split and
  rescaled to target system loads rho in {0.4, 0.7, 0.9}.
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np

from .burstgpt_loader import BurstGPTStore
from .config import CONTINUUM_TOOL_PROFILES, WFINSTANCES_FAMILIES, DatasetConfig
from .proxy_calibrator import QuadraticProxyModel
from .schema import EdgeIR, NodeIR, WorkflowIR
from .tier1_parametric import sample_lognormal_tool_delay
from .wfinstances_loader import RawDAGInstance, WfInstancesStore


def _lift_single_wfinstance(
    inst: RawDAGInstance,
    workflow_id: str,
    split: str,
    scenario_id: str,
    load_rho: float,
    burstgpt: BurstGPTStore,
    proxy: QuadraticProxyModel,
    config: DatasetConfig,
    rng: np.random.Generator,
) -> WorkflowIR:
    """Apply Deterministic Rank-Preserving Lifting to one parsed WfInstances DAG."""
    n = len(inst.nodes)
    # Assign compact sequential IDs n0..n_{n-1} in topological order
    orig_to_compact = {orig_id: f"n{idx}" for idx, orig_id in enumerate(inst.nodes)}

    # Rank-Preserving Lifting: sort original nodes ascending by (runtimeInSeconds, orig_id)
    ranked_orig_nodes = sorted(inst.nodes, key=lambda u: (inst.runtimes_s[u], u))
    prompts_sorted, outputs_sorted, proxy_times_sorted = burstgpt.sample_rank_ordered_tokens(
        split=split, n=n, proxy=proxy, rng=rng
    )

    token_assignment: Dict[str, tuple[int, int, float]] = {}
    for rank_idx, orig_id in enumerate(ranked_orig_nodes):
        token_assignment[orig_id] = (
            int(prompts_sorted[rank_idx]),
            int(outputs_sorted[rank_idx]),
            float(proxy_times_sorted[rank_idx]),
        )

    nodes_ir: List[NodeIR] = []
    for orig_id in inst.nodes:
        p_tok, o_tok, p_time = token_assignment[orig_id]
        nodes_ir.append(
            NodeIR(
                node_id=orig_to_compact[orig_id],
                role=inst.roles[orig_id],
                parents=[orig_to_compact[p] for p in inst.parents[orig_id]],
                children=[orig_to_compact[c] for c in inst.children[orig_id]],
                join_semantics="AND",
                prompt_tokens=p_tok,
                output_tokens_true=o_tok,
                retry_prob=0.0,
                max_retries=0,
                proxy_llm_time_s=round(p_time, 6),
            )
        )

    # Assign heterogeneous Continuum tool profiles (swe_bench CV=3.84 vs bfcl_v4 CV=1.11)
    # consistently PER SOURCE NODE so all outgoing edges of one node share the same tool
    # uncertainty regime (preserves crisp U_time contrast under R6 max-CV aggregation).
    swe_prof = CONTINUUM_TOOL_PROFILES["swe_bench"]
    bfcl_prof = CONTINUUM_TOOL_PROFILES["bfcl_v4"]

    edges_ir: List[EdgeIR] = []
    for src_idx, orig_src in enumerate(inst.nodes):
        src_cid = orig_to_compact[orig_src]
        role_checksum = sum(ord(ch) for ch in inst.roles[orig_src])
        use_swe = ((role_checksum + src_idx) % 2) == 0
        prof = swe_prof if use_swe else bfcl_prof
        for orig_dst in inst.children[orig_src]:
            dst_cid = orig_to_compact[orig_dst]
            delay = float(
                sample_lognormal_tool_delay(
                    mean_s=prof.mean_s,
                    cv=prof.cv,
                    tool_timeout_s=config.tool_timeout_s,
                    rng=rng,
                    size=1,
                )[0]
            )
            edges_ir.append(
                EdgeIR(
                    src=src_cid,
                    dst=dst_cid,
                    branch_prob=1.0,
                    branch_semantics="AND",
                    tool_type=prof.name,
                    tool_delay_true_s=round(delay, 6),
                )
            )

    return WorkflowIR(
        workflow_id=workflow_id,
        split=split,
        tier="tier2_real_lifted",
        scenario_id=scenario_id,
        source_family=f"wfcommons_{inst.family}_{inst.topology_group}",
        arrival_time_s=0.0,
        dag_mode="static",
        nodes=nodes_ir,
        edges=edges_ir,
        metadata={
            "wfinstances_family": inst.family,
            "topology_group": inst.topology_group,
            "source_file": inst.filename,
            "original_num_nodes": inst.original_num_nodes,
            "extracted_num_nodes": inst.extracted_num_nodes,
            "was_extracted": inst.was_extracted,
            "load_rho_target": load_rho,
            "arrival_mode": "bursty",
            "tool_profiles": ["swe_bench", "bfcl_v4"],
        },
    )


def generate_tier2_workflows(
    config: DatasetConfig,
    split: str,
    wf_store: WfInstancesStore,
    burstgpt: BurstGPTStore,
    proxy: QuadraticProxyModel,
) -> Dict[str, List[WorkflowIR]]:
    """Generate all Tier 2 Real-Lifted scenarios (6 families x 3 load levels = 18 scenarios)."""
    results: Dict[str, List[WorkflowIR]] = {}
    scenario_counter = 0

    for family, (_, topo_group) in WFINSTANCES_FAMILIES.items():
        templates = wf_store.get_family_instances(split, family)
        if not templates:
            raise ValueError(f"No WfInstances templates loaded for split='{split}', family='{family}'")

        for load_rho in config.load_levels:
            scenario_id = f"t2_{topo_group}_{family}_rho{str(load_rho).replace('.', 'p')}"
            scenario_seed = config.seed_for(split, 300 + scenario_counter)
            rng = np.random.default_rng(scenario_seed)
            scenario_counter += 1

            n_wf = config.workflows_per_scenario
            wf_list: List[WorkflowIR] = []
            for w_idx in range(n_wf):
                # Round-robin deterministically over the split's disjoint WfInstances templates
                template = templates[w_idx % len(templates)]
                wf = _lift_single_wfinstance(
                    inst=template,
                    workflow_id=f"{scenario_id}_{split[:3]}_{w_idx:04d}",
                    split=split,
                    scenario_id=scenario_id,
                    load_rho=load_rho,
                    burstgpt=burstgpt,
                    proxy=proxy,
                    config=config,
                    rng=rng,
                )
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
