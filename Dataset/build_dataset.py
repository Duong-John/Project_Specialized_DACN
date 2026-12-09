#!/usr/bin/env python3
"""Manual CLI entrypoint for Phase 3.1: Dataset & Simulator Parameter Preparation.

Located at `Dataset/build_dataset.py` (sibling to `WfInstances/` and `BurstGPT/`
per PLAN.md §3.1).

Usage examples (run manually from project root):
  1. Calibrate O(1) quadratic proxy only (quick check):
       python3 Dataset/build_dataset.py --only-proxy
  2. Build full 3-tier Calibration & Test benchmarks + manifest:
       python3 Dataset/build_dataset.py --tiers all --splits all
  3. Build a specific tier or custom workflow count:
       python3 Dataset/build_dataset.py --tiers 1 3 --splits calibration --workflows-per-scenario 150
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List

# Allow invoking from either project root or Dataset/ directory
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from dataset_builder.burstgpt_loader import BurstGPTStore
from dataset_builder.config import DatasetConfig
from dataset_builder.manifest import (
    compute_scenario_stats,
    write_dataset_manifest,
    write_scenario_jsonl,
    write_simulator_params,
)
from dataset_builder.proxy_calibrator import calibrate_quadratic_proxy
from dataset_builder.schema import WorkflowIR
from dataset_builder.tier1_parametric import generate_tier1_workflows
from dataset_builder.tier2_real_lifted import generate_tier2_workflows
from dataset_builder.tier3_dynamic_agentic import generate_tier3_workflows
from dataset_builder.wfinstances_loader import WfInstancesStore


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Build 3-Tier WorkflowIR benchmarks (Calibration & Unseen Test), "
            "offline O(1) Vidur proxy parameters, and auditable dataset_manifest.json."
        )
    )
    parser.add_argument(
        "--only-proxy",
        action="store_true",
        help="Only calibrate the O(1) quadratic proxy from Vidur A100/Llama-3-8B CSVs and exit.",
    )
    parser.add_argument(
        "--tiers",
        nargs="+",
        default=["all"],
        choices=["all", "1", "2", "3"],
        help="Which benchmark tiers to build (default: all).",
    )
    parser.add_argument(
        "--splits",
        nargs="+",
        default=["all"],
        choices=["all", "calibration", "test"],
        help="Which splits to generate (default: all).",
    )
    parser.add_argument(
        "--workflows-per-scenario",
        type=int,
        default=200,
        help="Number of workflows generated per scenario (default: 200).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Override output directory (default: Dataset/processed).",
    )
    return parser.parse_args()


def _resolve_selection(raw_values: List[str], all_values: List[str]) -> List[str]:
    if "all" in raw_values:
        return list(all_values)
    # Preserve order while deduplicating
    seen = set()
    ordered = []
    for v in raw_values:
        if v not in seen:
            seen.add(v)
            ordered.append(v)
    return ordered


def main() -> int:
    args = parse_args()
    if args.workflows_per_scenario <= 0:
        raise ValueError(
            f"--workflows-per-scenario must be positive (got {args.workflows_per_scenario})"
        )
    config = DatasetConfig(workflows_per_scenario=args.workflows_per_scenario)
    if args.out_dir is not None:
        config.output_dir = args.out_dir.resolve()

    tiers = _resolve_selection(args.tiers, ["1", "2", "3"])
    splits = _resolve_selection(args.splits, ["calibration", "test"])

    print("=" * 76)
    print("[Phase 3.1] Step 1: Calibrating O(1) Quadratic Proxy from Vidur Profiling CSVs")
    print(f"  Source: {config.vidur_profiling_dir}")
    proxy = calibrate_quadratic_proxy(
        vidur_profiling_dir=config.vidur_profiling_dir,
        max_context_len=config.max_context_len,
    )
    print(
        f"  Fitted: w_hat(L_in, L_out) = {proxy.c0:.6e} + {proxy.c1:.6e}*L_in "
        f"+ {proxy.c2:.6e}*L_in^2 + {proxy.c3:.6e}*L_out  (seconds)"
    )
    print(
        f"  Fit Quality: R^2 = {proxy.r2_score:.6f}, MAPE = {proxy.mape_pct:.3f}% "
        f"(grid={proxy.calibration_grid_size} points, max_context_len={proxy.max_context_len})"
    )

    if args.only_proxy:
        params_path = write_simulator_params(config=config, proxy=proxy)
        print(f"  Saved proxy & simulator constants to: {params_path}")
        print("=" * 76)
        return 0

    print("\n[Phase 3.1] Step 2: Loading & Filtering BurstGPT_3.csv (<= 4096 tokens, 50/50 time split)")
    burstgpt = BurstGPTStore.from_csv(
        csv_path=config.burstgpt_csv,
        max_context_len=config.max_context_len,
        min_prompt_tokens=config.min_prompt_tokens,
        min_output_tokens=config.min_output_tokens,
    )
    bs = burstgpt.stats
    print(
        f"  Raw rows: {bs.total_raw_rows:,} | Kept: {bs.kept_rows:,} "
        f"(filtered out: {bs.filtered_out_ratio * 100:.2f}%, over-4096: {bs.dropped_over_context_rows:,})"
    )
    print(
        f"  Chronological split -> Calibration: {bs.calibration_rows:,} rows | "
        f"Test: {bs.test_rows:,} rows (0% temporal overlap)"
    )

    wf_store = None
    wf_audit = None
    if "2" in tiers:
        print("\n[Phase 3.1] Step 3: Loading WfInstances (6 families, 50/50 file split, <= 64 nodes)")
        wf_store = WfInstancesStore.load_all(
            wfinstances_dir=config.wfinstances_dir,
            max_wf_nodes=config.max_wf_nodes,
        )
        wf_audit = wf_store.manifest_split_audit()
        print(
            f"  Loaded 6 families | Cross-split file overlap: {wf_audit['overlap_count']} "
            f"| Skipped oversized (>2000 tasks): {len(wf_audit['skipped_oversized'])}"
        )

    scenario_records: List[Dict[str, object]] = []
    calib_isolated_wcts: List[float] = []

    def _export_tier_map(
        tier_folder: str,
        split_name: str,
        wf_map: Dict[str, List[WorkflowIR]],
    ) -> None:
        for scen_id, wfs in wf_map.items():
            rel_path = f"{split_name}/{tier_folder}/{scen_id}.jsonl"
            out_file = config.output_dir / rel_path
            write_scenario_jsonl(wfs, out_file)
            rec = compute_scenario_stats(wfs, output_rel_path=rel_path)
            scenario_records.append(rec)
            if split_name == "calibration":
                calib_isolated_wcts.extend(wf.isolated_critical_path_s() for wf in wfs)

    print("\n[Phase 3.1] Step 4: Generating WorkflowIR Benchmarks")
    for split_name in splits:
        if "1" in tiers:
            print(f"  -> Generating Tier 1 (Parametric HEFT) [{split_name}]...")
            t1_map = generate_tier1_workflows(config, split_name, burstgpt, proxy)
            _export_tier_map("tier1_parametric", split_name, t1_map)
            print(f"     Done: {len(t1_map)} scenarios")

        if "2" in tiers:
            assert wf_store is not None
            print(f"  -> Generating Tier 2 (Real-Lifted WfInstances) [{split_name}]...")
            t2_map = generate_tier2_workflows(config, split_name, wf_store, burstgpt, proxy)
            _export_tier_map("tier2_real_lifted", split_name, t2_map)
            print(f"     Done: {len(t2_map)} scenarios")

        if "3" in tiers:
            print(f"  -> Generating Tier 3 (Dynamic Agentic Suite) [{split_name}]...")
            t3_map = generate_tier3_workflows(config, split_name, burstgpt, proxy)
            _export_tier_map("tier3_dynamic_agentic", split_name, t3_map)
            print(f"     Done: {len(t3_map)} scenarios")

    is_partial_run = (set(splits) != {"calibration", "test"}) or (set(tiers) != {"1", "2", "3"})
    params_path = write_simulator_params(
        config=config,
        proxy=proxy,
        calib_isolated_wcts=calib_isolated_wcts if calib_isolated_wcts else None,
    )
    manifest_path = write_dataset_manifest(
        config=config,
        proxy=proxy,
        burstgpt_stats=bs,
        wfinstances_audit=wf_audit,
        scenario_records=scenario_records,
        merge_existing=is_partial_run,
    )

    print("\n" + "=" * 76)
    print("[Phase 3.1] Completed Successfully!")
    print(f"  Total scenarios written : {len(scenario_records)}")
    print(f"  Total workflows written : {sum(int(r['num_workflows']) for r in scenario_records):,}")
    print(f"  Simulator params JSON   : {params_path}")
    print(f"  Dataset manifest JSON   : {manifest_path}")

    # Quick ReAct eta verification summary
    react_recs = [
        r for r in scenario_records
        if r["source_family"] in ("react_memoryful", "react_memoryless")
    ]
    if react_recs:
        print("  ReAct empirical memoryfulness (eta = -Corr(k, N-k)) check:")
        for r in react_recs[:6]:
            print(
                f"    - {r['scenario_id']} [{r['split']}]: "
                f"eta = {r['empirical_eta']}, nodes = [{r['nodes_min']}..{r['nodes_max']}]"
            )
    print("=" * 76)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
