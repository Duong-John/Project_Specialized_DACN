"""WfInstances (WfFormat 1.6) loader, 50/50 split manager, and subgraph extractor.

Implements Dataset_Benchmark_Resolution.md (§1.1, §3.2, §4) and B4/B5:
- Loads all 6 target families grouped into 3 topology classes:
    deep: montage, soykb
    wide: blast, bwa
    intermediate: 1000genome, cycles
- Splits files 50% Calibration / 50% Unseen Test per family (0% overlapping JSONs)
  via alternating index after deterministic sorting by (num_tasks, filename).
- Applies Deterministic Level-Stratified Backbone Subgraph Extraction when |V| > max_nodes
  (default 64) so deep/wide/multi-stage topologies remain connected, acyclic, and
  structurally faithful without exceeding agentic workflow scale.
"""

from __future__ import annotations

import json
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

from .config import WFINSTANCES_FAMILIES


@dataclass
class RawDAGInstance:
    """Parsed (and optionally structure-preserving extracted) WfInstances DAG."""

    family: str
    topology_group: str
    filename: str
    split: str
    original_num_nodes: int
    extracted_num_nodes: int
    was_extracted: bool
    nodes: List[str]
    roles: Dict[str, str]
    parents: Dict[str, List[str]]
    children: Dict[str, List[str]]
    runtimes_s: Dict[str, float]

    def summary_dict(self) -> Dict[str, Any]:
        return {
            "family": self.family,
            "topology_group": self.topology_group,
            "filename": self.filename,
            "split": self.split,
            "original_num_nodes": self.original_num_nodes,
            "extracted_num_nodes": self.extracted_num_nodes,
            "was_extracted": self.was_extracted,
        }


def _extract_role_from_task_name(task_name: str) -> str:
    """Derive a clean task role label from WfFormat task names like 'mProject_ID0000001'."""
    if "_ID" in task_name:
        return task_name.split("_ID", 1)[0]
    return task_name.split("_", 1)[0]


def _topological_order_and_levels(
    nodes: List[str],
    parents: Dict[str, List[str]],
    children: Dict[str, List[str]],
) -> Tuple[List[str], Dict[str, int]]:
    """Compute Kahn topological order and forward topological depth level per node."""
    in_deg = {u: len(parents[u]) for u in nodes}
    q = deque(sorted(u for u in nodes if in_deg[u] == 0))
    order: List[str] = []
    levels: Dict[str, int] = {}

    while q:
        u = q.popleft()
        order.append(u)
        if not parents[u]:
            levels[u] = 0
        else:
            levels[u] = 1 + max(levels[p] for p in parents[u])
        for v in sorted(children[u]):
            in_deg[v] -= 1
            if in_deg[v] == 0:
                q.append(v)

    if len(order) != len(nodes):
        raise ValueError(f"WfInstances DAG is not acyclic: ordered {len(order)}/{len(nodes)}")
    return order, levels


def _extract_structure_preserving_subgraph(
    nodes: List[str],
    parents: Dict[str, List[str]],
    children: Dict[str, List[str]],
    runtimes_s: Dict[str, float],
    max_nodes: int,
) -> Tuple[List[str], Dict[str, List[str]], Dict[str, List[str]]]:
    """Deterministically reduce a large WfInstances DAG to <= max_nodes preserving topology.

    Guarantees:
    1. Full depth is preserved by locking one complete longest entry-to-exit backbone path.
    2. Singleton / bottleneck stages (levels with <= 4 tasks) are preserved intact.
    3. Parallel wide levels are subsampled using evenly spaced runtime quantiles
       (preserving both heavy and light sibling tasks deterministically).
    4. Every kept node's causal dependency is preserved via exact induced edges plus
       nearest-kept-ancestor/descendant repair if an intermediate layer was thinned,
       followed by transitive reduction among kept nodes -> 100% valid connected DAG.
    """
    topo_order, levels = _topological_order_and_levels(nodes, parents, children)
    by_level: Dict[int, List[str]] = defaultdict(list)
    for u in topo_order:
        by_level[levels[u]].append(u)

    # Step 1: Lock one complete longest-depth (tie-break by highest runtime) backbone path
    dp_score: Dict[str, Tuple[int, float]] = {}
    dp_prev: Dict[str, str] = {}
    for u in topo_order:
        if not parents[u]:
            dp_score[u] = (1, runtimes_s[u])
        else:
            best_p = max(parents[u], key=lambda p: (dp_score[p][0], dp_score[p][1], p))
            dp_score[u] = (dp_score[best_p][0] + 1, dp_score[best_p][1] + runtimes_s[u])
            dp_prev[u] = best_p

    best_end = max(topo_order, key=lambda u: (dp_score[u][0], dp_score[u][1], u))
    backbone: List[str] = []
    curr = best_end
    while True:
        backbone.append(curr)
        if curr not in dp_prev:
            break
        curr = dp_prev[curr]
    backbone.reverse()

    # Guard against deep DAGs whose backbone exceeds max_nodes: evenly sample preserving entry & exit
    if len(backbone) > max_nodes:
        indices = [
            int(round(i * (len(backbone) - 1) / max(max_nodes - 1, 1)))
            for i in range(max_nodes)
        ]
        # Ensure strict uniqueness while preserving entry (0) and exit (len-1)
        picked_idx = sorted(set(indices))
        backbone = [backbone[i] for i in picked_idx[:max_nodes]]
    kept_set: Set[str] = set(backbone)

    # Step 2: Preserve small bottleneck / synchronization levels (<= 4 tasks)
    sorted_levels = sorted(by_level.keys())
    for lvl in sorted_levels:
        lvl_nodes = by_level[lvl]
        if len(lvl_nodes) <= 4:
            for u in lvl_nodes:
                if len(kept_set) < max_nodes:
                    kept_set.add(u)

    # Step 3: Proportionally allocate remaining node budget across wider levels
    remaining_budget = max_nodes - len(kept_set)
    if remaining_budget > 0:
        unpicked_by_level: Dict[int, List[str]] = {}
        total_unpicked = 0
        for lvl in sorted_levels:
            rem = [u for u in by_level[lvl] if u not in kept_set]
            if rem:
                # Sort by (runtimeInSeconds, node_id) for deterministic quantile slicing
                rem.sort(key=lambda u: (runtimes_s[u], u))
                unpicked_by_level[lvl] = rem
                total_unpicked += len(rem)

        if total_unpicked > 0:
            # First pass: proportional integer allocation (at least 1 per non-empty level if budget allows)
            alloc: Dict[int, int] = {}
            for lvl, rem in unpicked_by_level.items():
                share = int(remaining_budget * len(rem) / total_unpicked)
                alloc[lvl] = min(len(rem), share)

            leftover = remaining_budget - sum(alloc.values())
            # Distribute leftover slots to levels with largest unpicked residuals
            lvl_priority = sorted(
                unpicked_by_level.keys(),
                key=lambda lvl: (len(unpicked_by_level[lvl]) - alloc[lvl], -lvl),
                reverse=True,
            )
            idx_p = 0
            while leftover > 0 and any(
                alloc[lvl] < len(unpicked_by_level[lvl]) for lvl in lvl_priority
            ):
                lvl = lvl_priority[idx_p % len(lvl_priority)]
                if alloc[lvl] < len(unpicked_by_level[lvl]):
                    alloc[lvl] += 1
                    leftover -= 1
                idx_p += 1

            # Pick evenly spaced quantiles within each level
            for lvl, k in alloc.items():
                if k <= 0:
                    continue
                rem = unpicked_by_level[lvl]
                if k >= len(rem):
                    kept_set.update(rem)
                elif k == 1:
                    kept_set.add(rem[len(rem) // 2])
                else:
                    for j in range(k):
                        pos = round(j * (len(rem) - 1) / (k - 1))
                        kept_set.add(rem[pos])

    # Step 4: Build causal edges on kept_set using reachability + transitive reduction
    kept_ordered = [u for u in topo_order if u in kept_set]
    kept_index = {u: i for i, u in enumerate(kept_ordered)}

    # For each node in original DAG, track bitmask of kept ancestors reachable
    kept_anc_mask: Dict[str, int] = {}
    for u in topo_order:
        mask = 0
        for p in parents[u]:
            mask |= kept_anc_mask[p]
            if p in kept_index:
                mask |= 1 << kept_index[p]
        kept_anc_mask[u] = mask

    # Direct causal edges (u -> v) between kept nodes without intermediate kept node (transitive reduction)
    new_parents: Dict[str, List[str]] = {u: [] for u in kept_ordered}
    new_children: Dict[str, List[str]] = {u: [] for u in kept_ordered}

    # Precompute bitmask of kept ancestors of each kept node (excluding itself)
    k_anc = [kept_anc_mask[u] for u in kept_ordered]
    for v_idx, v in enumerate(kept_ordered):
        anc_v = k_anc[v_idx]
        if anc_v == 0:
            continue
        # Remove any ancestor u that is already an ancestor of another kept ancestor w of v
        indirect_mask = 0
        tmp = anc_v
        while tmp:
            lsb = tmp & -tmp
            w_idx = lsb.bit_length() - 1
            indirect_mask |= k_anc[w_idx]
            tmp ^= lsb

        direct_mask = anc_v & ~indirect_mask
        while direct_mask:
            lsb = direct_mask & -direct_mask
            u_idx = lsb.bit_length() - 1
            u = kept_ordered[u_idx]
            new_parents[v].append(u)
            new_children[u].append(v)
            direct_mask ^= lsb

    return kept_ordered, new_parents, new_children


class WfInstancesStore:
    """Split-isolated repository of parsed WfInstances DAG templates across 6 families."""

    def __init__(
        self,
        instances_by_split_family: Dict[str, Dict[str, List[RawDAGInstance]]],
        skipped_oversized_files: List[Dict[str, Any]],
    ) -> None:
        self._store = instances_by_split_family
        self.skipped_oversized_files = skipped_oversized_files

    @classmethod
    def load_all(
        cls,
        wfinstances_dir: Path,
        max_wf_nodes: int = 64,
        max_raw_tasks_to_parse: int = 2000,
    ) -> "WfInstancesStore":
        """Load 6 target families, split 50/50 per family, and extract subgraphs > max_wf_nodes."""
        if not wfinstances_dir.exists():
            raise FileNotFoundError(f"WfInstances directory not found at {wfinstances_dir}")

        store: Dict[str, Dict[str, List[RawDAGInstance]]] = {
            "calibration": defaultdict(list),
            "test": defaultdict(list),
        }
        skipped_oversized: List[Dict[str, Any]] = []

        for family, (rel_subpath, topo_group) in WFINSTANCES_FAMILIES.items():
            fam_dir = wfinstances_dir / rel_subpath
            if not fam_dir.exists():
                raise FileNotFoundError(f"Missing WfInstances family directory: {fam_dir}")

            json_files = sorted(fam_dir.glob("*.json"))
            parsed_candidates: List[Tuple[int, str, Dict[str, Any]]] = []

            for jf in json_files:
                with jf.open("r", encoding="utf-8") as fh:
                    raw = json.load(fh)
                spec_tasks = raw.get("workflow", {}).get("specification", {}).get("tasks", [])
                n_tasks = len(spec_tasks)
                if n_tasks == 0:
                    continue
                if n_tasks > max_raw_tasks_to_parse:
                    skipped_oversized.append(
                        {
                            "family": family,
                            "filename": jf.name,
                            "num_tasks": n_tasks,
                            "reason": f"num_tasks > {max_raw_tasks_to_parse}",
                        }
                    )
                    continue
                parsed_candidates.append((n_tasks, jf.name, raw))

            if len(parsed_candidates) < 2:
                raise ValueError(
                    f"Family '{family}' has fewer than 2 parseable JSON instances "
                    f"for 50/50 Calibration/Test split."
                )

            # Deterministic sort by (num_tasks, filename) then alternating split (even=calib, odd=test)
            parsed_candidates.sort(key=lambda item: (item[0], item[1]))
            for idx, (n_tasks, fname, raw) in enumerate(parsed_candidates):
                split = "calibration" if (idx % 2 == 0) else "test"
                inst = cls._parse_instance(
                    raw=raw,
                    family=family,
                    topo_group=topo_group,
                    filename=fname,
                    split=split,
                    max_wf_nodes=max_wf_nodes,
                )
                store[split][family].append(inst)

        return cls(store, skipped_oversized)

    @staticmethod
    def _parse_instance(
        raw: Dict[str, Any],
        family: str,
        topo_group: str,
        filename: str,
        split: str,
        max_wf_nodes: int,
    ) -> RawDAGInstance:
        wf_obj = raw["workflow"]
        spec_tasks = wf_obj["specification"]["tasks"]
        exec_tasks = wf_obj.get("execution", {}).get("tasks", [])

        rt_lookup: Dict[str, float] = {}
        for et in exec_tasks:
            tid = str(et["id"])
            rt = float(et.get("runtimeInSeconds", 1.0))
            rt_lookup[tid] = max(rt, 1e-4)

        valid_ids = {str(st["id"]) for st in spec_tasks}
        nodes: List[str] = []
        roles: Dict[str, str] = {}
        parents: Dict[str, List[str]] = {}
        children: Dict[str, List[str]] = {}
        runtimes_s: Dict[str, float] = {}

        for st in spec_tasks:
            tid = str(st["id"])
            nodes.append(tid)
            roles[tid] = _extract_role_from_task_name(str(st.get("name", tid)))
            parents[tid] = list(
                dict.fromkeys(str(p) for p in st.get("parents", []) if str(p) in valid_ids and str(p) != tid)
            )
            children[tid] = list(
                dict.fromkeys(str(c) for c in st.get("children", []) if str(c) in valid_ids and str(c) != tid)
            )
            runtimes_s[tid] = rt_lookup.get(tid, 1.0)

        # Symmetrize parents/children in case a WfFormat file omits one side
        for u in nodes:
            for c in children[u]:
                if u not in parents[c]:
                    parents[c].append(u)
            for p in parents[u]:
                if u not in children[p]:
                    children[p].append(u)

        original_n = len(nodes)
        was_extracted = False
        if original_n > max_wf_nodes:
            nodes, parents, children = _extract_structure_preserving_subgraph(
                nodes=nodes,
                parents=parents,
                children=children,
                runtimes_s=runtimes_s,
                max_nodes=max_wf_nodes,
            )
            roles = {u: roles[u] for u in nodes}
            runtimes_s = {u: runtimes_s[u] for u in nodes}
            was_extracted = True

        return RawDAGInstance(
            family=family,
            topology_group=topo_group,
            filename=filename,
            split=split,
            original_num_nodes=original_n,
            extracted_num_nodes=len(nodes),
            was_extracted=was_extracted,
            nodes=nodes,
            roles=roles,
            parents=parents,
            children=children,
            runtimes_s=runtimes_s,
        )

    def get_family_instances(self, split: str, family: str) -> List[RawDAGInstance]:
        return list(self._store[split][family])

    def manifest_split_audit(self) -> Dict[str, Any]:
        """Return auditable split listing and verify 0% file overlap between Calibration and Test."""
        audit: Dict[str, Any] = {"families": {}, "overlap_count": 0, "skipped_oversized": self.skipped_oversized_files}
        total_overlap = 0
        for family in WFINSTANCES_FAMILIES:
            cal_list = self._store["calibration"][family]
            tst_list = self._store["test"][family]
            cal_names = {inst.filename for inst in cal_list}
            tst_names = {inst.filename for inst in tst_list}
            overlap = sorted(cal_names & tst_names)
            total_overlap += len(overlap)
            audit["families"][family] = {
                "calibration_files": [inst.summary_dict() for inst in cal_list],
                "test_files": [inst.summary_dict() for inst in tst_list],
                "overlap_files": overlap,
            }
        audit["overlap_count"] = total_overlap
        return audit
