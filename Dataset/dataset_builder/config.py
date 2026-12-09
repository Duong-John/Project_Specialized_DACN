"""Centralized configuration and immutable methodology constants (Phase 3.1).

All constants strictly adhere to:
- Dataset_Benchmark_Resolution.md (B1-B6)
- Simulator_Resolution.md (S1-S7)
- Respone_Self_Review_2.md (R1-R6)
- Limitation.md (L1-L4)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple


# Default repository root inferred from Dataset/dataset_builder/config.py
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Provenance URLs / release tags recorded in dataset_manifest.json (Dataset_Benchmark_Resolution §4)
RAW_SOURCE_PROVENANCE: Dict[str, Dict[str, str]] = {
    "burstgpt": {
        "name": "BurstGPT (v2.0 / BurstGPT_3.csv)",
        "url": "https://github.com/HPMLL/BurstGPT",
        "release_tag": "v2.0",
    },
    "wfinstances": {
        "name": "WfCommons WfInstances (WfFormat 1.6)",
        "url": "https://github.com/wfcommons/WfInstances",
        "release_tag": "main",
    },
    "vidur": {
        "name": "Microsoft Vidur (MLSys '24)",
        "url": "https://github.com/microsoft/vidur",
        "release_tag": "main",
    },
}


@dataclass(frozen=True)
class ToolProfile:
    """Empirical heavy-tailed tool latency statistics (seconds)."""

    name: str
    mean_s: float
    std_s: float
    source: str

    @property
    def cv(self) -> float:
        return self.std_s / self.mean_s if self.mean_s > 0 else 0.0


# Empirical tool latency profiles from Continuum (PVLDB '27, Table 2 & Fig. 5)
CONTINUUM_TOOL_PROFILES: Dict[str, ToolProfile] = {
    "swe_bench": ToolProfile(
        name="swe_bench",
        mean_s=0.925,
        std_s=3.550,
        source="Continuum PVLDB '27 Table 2 (SWE-Bench: 925 +/- 3550 ms, CV=3.84)",
    ),
    "bfcl_v4": ToolProfile(
        name="bfcl_v4",
        mean_s=1.923,
        std_s=2.133,
        source="Continuum PVLDB '27 Table 2 (BFCL v4 Web Search: 1923 +/- 2133 ms, CV=1.11)",
    ),
}


# Six target WfInstances families grouped into 3 contrasting topology classes (FATE Table 8)
WFINSTANCES_FAMILIES: Dict[str, Tuple[str, str]] = {
    # family_key: (relative_subpath_under_WfInstances, topology_group)
    "montage": ("pegasus/montage", "deep"),
    "soykb": ("pegasus/soykb", "deep"),
    "blast": ("makeflow/blast", "wide"),
    "bwa": ("makeflow/bwa", "wide"),
    "1000genome": ("pegasus/1000genome", "intermediate"),
    "cycles": ("pegasus/cycles", "intermediate"),
}


# Vidur Meta-Llama-3-8B (A100, TP=1) hardware/model constants verified from vidur/config/model_config.py
VIDUR_LLAMA3_8B_SPECS: Dict[str, object] = {
    "device": "a100",
    "model_name": "meta-llama/Meta-Llama-3-8B",
    "tensor_parallel_size": 1,
    "num_layers": 32,
    "num_q_heads": 32,
    "num_kv_heads": 8,
    "embedding_dim": 4096,
    "mlp_hidden_dim": 14336,
    "use_gated_mlp": True,
    "vocab_size": 128256,
    "block_size": 16,
    "max_position_embeddings": 4096,  # Exact Vidur Llama3_8BModelConfig limit
}


@dataclass
class DatasetConfig:
    """Master configuration for Phase 3.1 dataset generation & parameter preparation."""

    # Input raw paths
    wfinstances_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / "Dataset" / "WfInstances"
    )
    burstgpt_csv: Path = field(
        default_factory=lambda: PROJECT_ROOT / "Dataset" / "BurstGPT" / "BurstGPT_3.csv"
    )
    vidur_profiling_dir: Path = field(
        default_factory=lambda: (
            PROJECT_ROOT
            / "Simulator"
            / "vidur"
            / "data"
            / "profiling"
            / "compute"
            / "a100"
            / "meta-llama"
            / "Meta-Llama-3-8B"
        )
    )

    # Output directory
    output_dir: Path = field(
        default_factory=lambda: PROJECT_ROOT / "Dataset" / "processed"
    )

    # Locked methodology & simulator boundaries (R1-R6, B5, S4)
    max_context_len: int = 4096  # Vidur Llama3_8BModelConfig.max_position_embeddings
    min_prompt_tokens: int = 16
    min_output_tokens: int = 8
    max_wf_nodes: int = 64       # Upper node bound for WfInstances subgraph extraction
    tool_timeout_s: float = 60.0 # R5 / L3 hard cap on heavy-tailed tool calls
    kappa_ref: int = 4           # R6 Normalized_Batch_Pressure reference chunk cycles
    epsilon_0: float = 0.05      # Positivity guard baseline constant (Methodology §4.2)

    # Disjoint seed bases for Calibration vs. Unseen Test (B5)
    calib_seed_base: int = 1000
    test_seed_base: int = 2000

    # Default workflow count per scenario (can be overridden by CLI)
    workflows_per_scenario: int = 200

    # Target system load levels (Plan110 §9)
    load_levels: Tuple[float, ...] = (0.4, 0.7, 0.9)

    # Tier 1 default anchor parameters (OFAT sweeps vary one axis around this anchor)
    tier1_anchor: Dict[str, object] = field(
        default_factory=lambda: {
            "num_nodes": 16,
            "alpha": 1.0,
            "out_degree": 2,
            "ccr_tool": 1.0,
            "cv": 1.0,
            "retry_prob": 0.15,
            "load_rho": 0.7,
            "arrival_mode": "poisson",
        }
    )

    # Tier 1 OFAT parameter grids (Dataset_Benchmark_Resolution §3.1)
    tier1_ofat_axes: Dict[str, List[object]] = field(
        default_factory=lambda: {
            "num_nodes": [4, 8, 16, 32],
            "alpha": [0.5, 1.0, 2.0],
            "out_degree": [1, 2, 3, 5],
            "ccr_tool": [0.1, 0.5, 1.0, 3.0],
            "cv": [0.5, 1.0, 2.0, 3.0],
            "retry_prob": [0.0, 0.15, 0.30],
            "arrival_mode": ["poisson", "bursty"],
        }
    )

    # Tier 1 compact core grid for Calibration (RART) & primary Test evaluation
    tier1_core_alphas: Tuple[float, ...] = (0.5, 2.0)
    tier1_core_cvs: Tuple[float, ...] = (0.5, 2.0)

    def seed_for(self, split: str, offset: int) -> int:
        """Return a deterministic, split-disjoint integer seed."""
        if not (0 <= offset < 1000):
            raise ValueError(
                f"Seed offset {offset} out of disjoint range [0, 1000) "
                f"(calib_base={self.calib_seed_base}, test_base={self.test_seed_base})."
            )
        if split == "calibration":
            return self.calib_seed_base + offset
        if split == "test":
            return self.test_seed_base + offset
        raise ValueError(f"Unsupported split '{split}'. Expected 'calibration' or 'test'.")
