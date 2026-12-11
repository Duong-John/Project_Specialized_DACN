#!/usr/bin/env python3
"""Unified CLI for Phase 3.3: Holistic Results Analysis & Publication-Grade Visualization.

Strictly read-only with respect to `Dataset/processed/` and `Results/vidur/`.
Auto-detects all available experimental stages (skipping any pending stage gracefully)
and writes 300-DPI PNG figures (+ optional vector PDF), auditable CSV tables, and a
master Markdown report (`REPORT_SUMMARY.md`) to `Results/analysis_outputs/`.

Usage (inside `Results/analysis_venv`):
  python Results/analyze_results.py
  python Results/analyze_results.py --pdf
  python Results/analyze_results.py --modules step1 step2 step3 report
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from analysis_pkg.config import (
    DEFAULT_DATASET_DIR,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_RESULTS_DIR,
    AnalysisPaths,
    configure_matplotlib_style,
)
from analysis_pkg.loader import ExperimentDataBundle, load_all_available_data
from analysis_pkg.mod0_dataset_equiv import run_mod0_dataset_equiv
from analysis_pkg.mod1_step1_baselines import run_mod1_step1_baselines
from analysis_pkg.mod2_step1_5_char import run_mod2_step1_5_char
from analysis_pkg.mod3_step2_ablation import run_mod3_step2_ablation
from analysis_pkg.mod4_step3_partial import run_mod4_step3_partial
from analysis_pkg.mod5_step4_ablation import run_mod5_step4_ablation
from analysis_pkg.mod6_step4_1_factorial import run_mod6_step4_1_factorial
from analysis_pkg.mod7_step4_5_hpc import run_mod7_step4_5_hpc
from analysis_pkg.mod8_extensions import run_mod8_extensions
from analysis_pkg.report_builder import build_holistic_report

ALL_MODULES: List[str] = [
    "dataset",
    "step1",
    "step1_5",
    "step2",
    "step3",
    "step4",
    "step4_1",
    "step4_5",
    "extensions",
    "report",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Phase 3.3 Holistic Results Analysis & Visualization Suite."
    )
    parser.add_argument(
        "--modules",
        nargs="+",
        default=["all"],
        choices=["all"] + ALL_MODULES,
        help="Which analysis modules to run (default: all available).",
    )
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=DEFAULT_DATASET_DIR,
        help="Read-only path to Phase 3.1 Dataset/processed directory.",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=DEFAULT_RESULTS_DIR,
        help="Read-only path to Phase 3.2 Results/vidur directory.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Writable output directory (default: Results/analysis_outputs).",
    )
    parser.add_argument(
        "--pdf",
        action="store_true",
        help="Export vector PDF copies alongside 300-DPI PNG figures.",
    )
    return parser.parse_args()


def main() -> int:
    t0 = time.perf_counter()
    args = parse_args()
    configure_matplotlib_style()

    paths = AnalysisPaths(
        dataset_dir=args.dataset_dir,
        results_dir=args.results_dir,
        out_dir=args.out_dir,
        export_pdf=bool(args.pdf),
    )
    paths.ensure_output_dirs()

    print("[Phase 3.3] Scanning & loading available experimental outputs...", flush=True)
    bundle = load_all_available_data(paths)
    for key, st in bundle.statuses.items():
        tag = "READY  " if st.available else "PENDING"
        print(f"  [{tag}] {key:11s} — {st.title} ({st.note})", flush=True)

    selected = ALL_MODULES if "all" in args.modules else list(args.modules)
    runners: Dict[str, Callable[[ExperimentDataBundle], Dict[str, Any]]] = {
        "dataset": run_mod0_dataset_equiv,
        "step1": run_mod1_step1_baselines,
        "step1_5": run_mod2_step1_5_char,
        "step2": run_mod3_step2_ablation,
        "step3": run_mod4_step3_partial,
        "step4": run_mod5_step4_ablation,
        "step4_1": run_mod6_step4_1_factorial,
        "step4_5": run_mod7_step4_5_hpc,
        "extensions": run_mod8_extensions,
    }

    module_outputs: Dict[str, Dict[str, Any]] = {}
    total_figs = 0
    total_tabs = 0

    for mod_name in selected:
        if mod_name == "report":
            continue
        fn = runners[mod_name]
        res = fn(bundle)
        module_outputs[mod_name] = res
        n_f = len(res.get("figures", []))
        n_t = len(res.get("tables", []))
        total_figs += n_f
        total_tabs += n_t
        if n_f > 0 or n_t > 0:
            print(f"  -> Module '{mod_name:10s}': generated {n_f:2d} figure file(s), {n_t:2d} CSV table(s).", flush=True)
        else:
            print(f"  -> Module '{mod_name:10s}': skipped (data pending).", flush=True)

    if "report" in selected:
        report_path = build_holistic_report(bundle, module_outputs)
        print(f"  -> Master Report written to: {report_path}", flush=True)

    dt = time.perf_counter() - t0
    print(
        f"[Phase 3.3] Done in {dt:.2f}s! Total: {total_figs} figure file(s), {total_tabs} CSV table(s) "
        f"in {paths.out_dir}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
