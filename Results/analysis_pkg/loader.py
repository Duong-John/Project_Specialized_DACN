"""Auto-detecting data loader & scenario metadata joiner for Phase 3.3.

Strictly read-only with respect to `Dataset/processed/` and `Results/vidur/`.
Gracefully handles partial progress (e.g., Step 2 without k=2,3 yet, or Step 4 still running).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from .config import AnalysisPaths


def _read_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _read_csv(path: Path) -> Optional[pd.DataFrame]:
    if not path.exists() or path.stat().st_size <= 1:
        return None
    return pd.read_csv(path)


def _parse_scenario_metadata_row(rec: Dict[str, Any]) -> Dict[str, Any]:
    """Extract rich stratification attributes (tier, rho, group, OFAT axis, family) per scenario."""
    sid = str(rec["scenario_id"])
    tier = str(rec["tier"])
    fam = str(rec["source_family"])

    # Parse rho target: explicit suffix `_rho0p4` / `_rho0p7` / `_rho0p9`, else OFAT anchor 0.7
    rho_match = re.search(r"_rho(\d+p\d+)$", sid)
    if rho_match:
        rho_target = float(rho_match.group(1).replace("p", "."))
    else:
        rho_target = 0.7  # Tier-1 OFAT sweeps anchor at rho=0.7 per Dataset_Benchmark_Resolution

    # Classify detailed subgroup and OFAT axis
    ofat_axis = "none"
    ofat_value = ""
    subgroup = fam

    if tier == "tier1_parametric":
        if sid.startswith("t1_core_"):
            subgroup = "t1_core_grid"
        elif sid.startswith("t1_ofat_"):
            subgroup = "t1_ofat"
            rest = sid[len("t1_ofat_") :]
            for prefix in (
                "num_nodes",
                "alpha",
                "out_degree",
                "ccr_tool",
                "cv",
                "retry_prob",
                "arrival_mode",
            ):
                if rest.startswith(prefix + "_"):
                    ofat_axis = prefix
                    ofat_value = rest[len(prefix) + 1 :].replace("p", ".")
                    break
    elif tier == "tier2_real_lifted":
        if "_deep_" in sid:
            subgroup = "t2_deep"
        elif "_wide_" in sid:
            subgroup = "t2_wide"
        else:
            subgroup = "t2_intermediate"
    elif tier == "tier3_dynamic_agentic":
        if fam.startswith("helium_"):
            subgroup = "t3_helium"
        elif fam == "react_memoryful":
            subgroup = "t3_react_memoryful"
        elif fam == "react_memoryless":
            subgroup = "t3_react_memoryless"
        elif fam == "lats_tree":
            subgroup = "t3_lats_tree"

    return {
        "scenario_id": sid,
        "split": str(rec["split"]),
        "tier": tier,
        "source_family": fam,
        "dag_mode": str(rec.get("dag_mode", "static")),
        "rho_target": rho_target,
        "subgroup": subgroup,
        "ofat_axis": ofat_axis,
        "ofat_value": ofat_value,
        "nodes_median": float(rec.get("nodes_median", 0.0)),
        "actual_tool_cv": float(rec.get("actual_tool_cv", 0.0)),
        "actual_ccr_tool": float(rec.get("actual_ccr_tool", 0.0)),
        "empirical_eta": rec.get("empirical_eta"),
        "mean_isolated_wct_s": float(rec.get("mean_isolated_wct_s", 0.0)),
        "max_total_tokens_observed": int(rec.get("max_total_tokens_observed", 0)),
    }


def build_scenario_metadata_df(manifest: Optional[Dict[str, Any]]) -> pd.DataFrame:
    """Build DataFrame of Test-split scenario metadata for joining with metrics CSVs."""
    if not manifest:
        return pd.DataFrame(columns=["scenario_id", "tier", "source_family", "rho_target", "subgroup"])
    rows = [
        _parse_scenario_metadata_row(rec)
        for rec in manifest.get("scenarios", [])
        if rec.get("split") == "test"
    ]
    return pd.DataFrame(rows)


def enrich_with_metadata(df: Optional[pd.DataFrame], meta_df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """Left-join any `metrics_per_scenario.csv` with Test scenario metadata."""
    if df is None or df.empty:
        return df
    if meta_df is None or meta_df.empty:
        return df.copy()
    cols_to_add = [c for c in meta_df.columns if c == "scenario_id" or c not in df.columns]
    return df.merge(meta_df[cols_to_add], on="scenario_id", how="left")


@dataclass
class StageStatus:
    """Availability status of one experimental stage."""

    stage_key: str
    title: str
    available: bool
    note: str = ""
    primary_file: Optional[Path] = None


@dataclass
class ExperimentDataBundle:
    """Complete read-only container of all detected Dataset & Vidur Simulator artifacts."""

    paths: AnalysisPaths
    statuses: Dict[str, StageStatus] = field(default_factory=dict)

    # Dataset & Equivalence
    dataset_manifest: Optional[Dict[str, Any]] = None
    simulator_params: Optional[Dict[str, Any]] = None
    scenario_meta_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    equivalence_json: Optional[Dict[str, Any]] = None

    # Step 1
    step1_summary: Optional[Dict[str, Any]] = None
    step1_tuned: Optional[Dict[str, Any]] = None
    step1_df: Optional[pd.DataFrame] = None

    # Step 1.5
    step1_5_corr: Optional[Dict[str, Any]] = None
    step1_5_samples_df: Optional[pd.DataFrame] = None

    # Step 2 (Full DAG Ablation)
    step2_json: Optional[Dict[str, Any]] = None
    step2_df: Optional[pd.DataFrame] = None
    step2_overhead_json: Optional[Dict[str, Any]] = None
    step2_has_k23: bool = False

    # Step 3 (Partial Stress-Test: Full Adaptive vs 7 Baselines)
    step3_json: Optional[Dict[str, Any]] = None
    step3_df: Optional[pd.DataFrame] = None

    # Step 4 (Partial Adaptive RART Ablation)
    step4_json: Optional[Dict[str, Any]] = None
    step4_df: Optional[pd.DataFrame] = None
    step4_has_k23: bool = False

    # Step 4.1 (2x2 Factorial U & rho_t)
    step4_1_json: Optional[Dict[str, Any]] = None
    step4_1_df: Optional[pd.DataFrame] = None

    # Step 4.5 (Multi-GPU HPC Scalability)
    step4_5_json: Optional[Dict[str, Any]] = None
    step4_5_df: Optional[pd.DataFrame] = None

    # Extensions
    extensions_json: Optional[Dict[str, Any]] = None


def _ablation_k_presence(ablation_json: Optional[Dict[str, Any]]) -> Tuple[bool, List[int]]:
    if not ablation_json:
        return False, []
    ks = sorted({len(r.get("features", [])) for r in ablation_json.get("ablation_records", []) if r.get("features")})
    return (2 in ks and 3 in ks), ks


def discover_available_stages(paths: AnalysisPaths) -> Dict[str, StageStatus]:
    """Quickly probe which experimental stages are present on disk."""
    full_dir = paths.results_dir / "Full_DAG"
    part_dir = paths.results_dir / "Partial_DAG"

    checks = [
        ("dataset", "Dataset & Proxy Calibration", paths.dataset_dir / "dataset_manifest.json"),
        ("equivalence", "Chặng 1 — Equivalence & Load Probe", full_dir / "equivalence_check.json"),
        ("step1", "Bước 1 — 6 Baselines (Full DAG)", full_dir / "step1_baselines" / "summary.json"),
        ("step1_5", "Bước 1.5 — Phase A Characterization", full_dir / "step1_5_characterization" / "correlations_summary.json"),
        ("step2", "Bước 2 — Full DAG RART Ablation", full_dir / "step2_ablation_rart" / "s_min_full.json"),
        ("step3", "Bước 3 — Full Adaptive Partial Stress-Test", part_dir / "step3_partial_stress" / "full_adaptive_stress.json"),
        ("step4", "Bước 4 — Partial DAG Adaptive RART Ablation", part_dir / "step4_partial_ablation" / "s_min_partial.json"),
        ("step4_1", "Bước 4.1 — 2x2 Factorial (U & ρ_t)", part_dir / "step4_1_factorial_2x2" / "factorial_2x2_summary.json"),
        ("step4_5", "Bước 4.5 — HPC Multi-GPU Scalability", part_dir / "step4_5_hpc_scalability" / "summary.json"),
        ("extensions", "Extensions — Pareto (c), Layer-2 Tiny MLP, 70B", part_dir / "extensions" / "extensions_summary.json"),
    ]
    out: Dict[str, StageStatus] = {}
    for key, title, fpath in checks:
        exists = fpath.exists()
        note = "READY" if exists else "PENDING"
        out[key] = StageStatus(key, title, exists, note, fpath)
    return out


def load_all_available_data(paths: AnalysisPaths) -> ExperimentDataBundle:
    """Load every available experimental stage and enrich CSVs with scenario metadata."""
    bundle = ExperimentDataBundle(paths=paths, statuses=discover_available_stages(paths))
    full_dir = paths.results_dir / "Full_DAG"
    part_dir = paths.results_dir / "Partial_DAG"

    # Dataset & Equivalence
    bundle.dataset_manifest = _read_json(paths.dataset_dir / "dataset_manifest.json")
    bundle.simulator_params = _read_json(paths.dataset_dir / "simulator_params.json")
    bundle.scenario_meta_df = build_scenario_metadata_df(bundle.dataset_manifest)
    bundle.equivalence_json = _read_json(full_dir / "equivalence_check.json")

    # Step 1
    s1_dir = full_dir / "step1_baselines"
    bundle.step1_summary = _read_json(s1_dir / "summary.json")
    bundle.step1_tuned = _read_json(s1_dir / "tuned_baselines.json")
    bundle.step1_df = enrich_with_metadata(_read_csv(s1_dir / "metrics_per_scenario.csv"), bundle.scenario_meta_df)

    # Step 1.5
    s15_dir = full_dir / "step1_5_characterization"
    bundle.step1_5_corr = _read_json(s15_dir / "correlations_summary.json")
    bundle.step1_5_samples_df = _read_csv(s15_dir / "workflow_feature_samples.csv")

    # Step 2
    s2_dir = full_dir / "step2_ablation_rart"
    bundle.step2_json = _read_json(s2_dir / "s_min_full.json")
    bundle.step2_df = enrich_with_metadata(_read_csv(s2_dir / "metrics_per_scenario.csv"), bundle.scenario_meta_df)
    bundle.step2_overhead_json = _read_json(s2_dir / "overhead_microbenchmark.json")
    has_k23_s2, ks_s2 = _ablation_k_presence(bundle.step2_json)
    bundle.step2_has_k23 = has_k23_s2
    if bundle.statuses["step2"].available:
        bundle.statuses["step2"].note = (
            f"READY (k={ks_s2})" if has_k23_s2 else f"READY (partial curve k={ks_s2}; missing k=2,3 supplement)"
        )

    # Step 3
    s3_dir = part_dir / "step3_partial_stress"
    bundle.step3_json = _read_json(s3_dir / "full_adaptive_stress.json")
    bundle.step3_df = enrich_with_metadata(_read_csv(s3_dir / "metrics_per_scenario.csv"), bundle.scenario_meta_df)

    # Step 4
    s4_dir = part_dir / "step4_partial_ablation"
    bundle.step4_json = _read_json(s4_dir / "s_min_partial.json")
    bundle.step4_df = enrich_with_metadata(_read_csv(s4_dir / "metrics_per_scenario.csv"), bundle.scenario_meta_df)
    has_k23_s4, ks_s4 = _ablation_k_presence(bundle.step4_json)
    bundle.step4_has_k23 = has_k23_s4
    if bundle.statuses["step4"].available:
        bundle.statuses["step4"].note = (
            f"READY (k={ks_s4})" if has_k23_s4 else f"READY (partial curve k={ks_s4}; optional k=2,3 supplement)"
        )

    # Step 4.1
    s41_dir = part_dir / "step4_1_factorial_2x2"
    bundle.step4_1_json = _read_json(s41_dir / "factorial_2x2_summary.json")
    bundle.step4_1_df = enrich_with_metadata(_read_csv(s41_dir / "metrics_per_scenario.csv"), bundle.scenario_meta_df)

    # Step 4.5
    s45_dir = part_dir / "step4_5_hpc_scalability"
    bundle.step4_5_json = _read_json(s45_dir / "summary.json")
    bundle.step4_5_df = enrich_with_metadata(_read_csv(s45_dir / "metrics_per_scenario.csv"), bundle.scenario_meta_df)

    # Extensions
    ext_dir = part_dir / "extensions"
    bundle.extensions_json = _read_json(ext_dir / "extensions_summary.json")

    return bundle
