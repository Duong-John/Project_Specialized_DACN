"""Configuration dataclasses and Vidur SimulationConfig factory (Phase 3.2).

Strictly adheres to:
- Methodology_Resolution.md (D1-D10)
- Simulator_Resolution.md (S1-S7)
- Respone_Self_Review_2.md (R1-R6)
- Limitation.md (L1-L4)
"""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
VIDUR_ROOT = PROJECT_ROOT / "Simulator" / "vidur"
DATASET_PROCESSED_DIR = PROJECT_ROOT / "Dataset" / "processed"
RESULTS_VIDUR_DIR = PROJECT_ROOT / "Results" / "vidur"
VIDUR_CACHE_DIR = PROJECT_ROOT / "Simulator" / "vidur_cache"


VALID_OBS_MODES = ("full", "partial_h1", "partial_h2", "frontier_only")
VALID_POLICIES = (
    "fifo",
    "sjf",
    "req_priority",
    "autellix",
    "heft",
    "family2",
    "tiny_mlp",
)
VALID_C_VARIANTS = ("canonical", "depth", "float")
VALID_W_VARIANTS = ("wf_log", "call_wait", "linear_add")
VALID_NOISE_MODES = ("none", "multiplicative", "extreme_half", "extreme_double")


@dataclass
class ObservationMode:
    """Controls graph visibility I_t and output length estimation noise."""

    mode: str = "full"  # "full" | "partial_h1" | "partial_h2" | "frontier_only"
    noise_mode: str = "none"  # "none" | "multiplicative" | "extreme_half" | "extreme_double"
    noise_level: float = 0.0  # e.g., 0.10 or 0.30 for multiplicative noise

    def __post_init__(self) -> None:
        if self.mode not in VALID_OBS_MODES:
            raise ValueError(f"Invalid observation mode '{self.mode}'. Expected {VALID_OBS_MODES}")
        if self.noise_mode not in VALID_NOISE_MODES:
            raise ValueError(f"Invalid noise_mode '{self.noise_mode}'. Expected {VALID_NOISE_MODES}")

    @property
    def horizon_hops(self) -> Optional[int]:
        if self.mode == "full":
            return None
        if self.mode == "partial_h1":
            return 1
        if self.mode == "partial_h2":
            return 2
        return 0  # frontier_only


@dataclass
class PolicyConfig:
    """Unified specification for all 6 Baselines, Family-2 Adaptive Scheduler, and Layer-2 MLP."""

    policy_name: str = "fifo"
    active_features: Tuple[str, ...] = ("C", "D", "P", "R", "W")

    # Family-2 convex load-interpolated weights (Decision R4: w_low, w_high >= 0)
    w_low: Dict[str, float] = field(
        default_factory=lambda: {"C": 1.0, "D": 0.5, "P": 0.5, "R": 1.0}
    )
    w_high: Dict[str, float] = field(
        default_factory=lambda: {"C": 1.0, "D": 0.5, "P": 0.5, "R": 1.0}
    )

    # Risk-Averse Uncertainty Gating exponents lambda_k >= 0 for k in {C, D, R} (Decision R3 / L1)
    lambda_u: Dict[str, float] = field(
        default_factory=lambda: {"C": 0.0, "D": 0.0, "R": 0.0}
    )

    # Workflow-level multiplicative log-aging weight theta_W >= 0 (TOPAS Eq. 12)
    theta_w: float = 0.5

    # Baseline 3 (Req-Priority) single RART-tuned request-level aging weight (Decision R6)
    theta_req: float = 0.5

    # Baseline 4 (Autellix PLAS/ATLAS) anti-starvation threshold wait/service >= beta
    autellix_beta: float = 2.0

    # Feature toggles
    use_u_gating: bool = False
    use_load_adaptation: bool = False
    use_p_eta_flip: bool = True
    allow_negative_weights: bool = False

    # Defense Layer 1: Targeted Swap Test variants (Methodology §5)
    c_variant: str = "canonical"  # "canonical" | "depth" | "float"
    w_variant: str = "wf_log"     # "wf_log" | "call_wait" | "linear_add"

    # Defense Layer 2: Tiny MLP flattened parameter vector (optional)
    mlp_weights: Optional[List[float]] = None
    mlp_hidden_dim: int = 8

    def __post_init__(self) -> None:
        if self.policy_name not in VALID_POLICIES:
            raise ValueError(f"Invalid policy_name '{self.policy_name}'. Expected {VALID_POLICIES}")
        if self.c_variant not in VALID_C_VARIANTS:
            raise ValueError(f"Invalid c_variant '{self.c_variant}'. Expected {VALID_C_VARIANTS}")
        if self.w_variant not in VALID_W_VARIANTS:
            raise ValueError(f"Invalid w_variant '{self.w_variant}'. Expected {VALID_W_VARIANTS}")

    @property
    def feature_set(self) -> Set[str]:
        return set(self.active_features)

    def observability_footprint(self) -> int:
        """Return number of distinct workflow state signals queried by this policy (RQ6)."""
        if self.policy_name == "fifo":
            return 0
        if self.policy_name == "sjf":
            return 1
        if self.policy_name == "req_priority":
            return 2
        if self.policy_name == "autellix":
            return 2
        if self.policy_name == "heft":
            return 1
        count = len(self.feature_set)
        if self.use_u_gating:
            count += 1
        if self.use_load_adaptation:
            count += 1
        return count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "policy_name": self.policy_name,
            "active_features": list(self.active_features),
            "w_low": dict(self.w_low),
            "w_high": dict(self.w_high),
            "lambda_u": dict(self.lambda_u),
            "theta_w": self.theta_w,
            "theta_req": self.theta_req,
            "autellix_beta": self.autellix_beta,
            "use_u_gating": self.use_u_gating,
            "use_load_adaptation": self.use_load_adaptation,
            "use_p_eta_flip": self.use_p_eta_flip,
            "c_variant": self.c_variant,
            "w_variant": self.w_variant,
            "mlp_hidden_dim": self.mlp_hidden_dim,
            "has_mlp_weights": self.mlp_weights is not None,
        }


@dataclass
class SimulatorParams:
    """Loaded from Dataset/processed/simulator_params.json (Phase 3.1)."""

    c0: float
    c1: float
    c2: float
    c3: float
    h_age_s: float
    kappa_ref: int
    epsilon_0: float
    tool_timeout_s: float
    max_context_len: int
    eta_min_completed_workflows: int
    eta_deadzone_threshold: float
    u_struct_frontier_min_tail_count: int

    @classmethod
    def from_json(cls, path: Path) -> "SimulatorParams":
        with path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
        qp = raw["quadratic_proxy"]
        sc = raw["scheduler_constants"]
        return cls(
            c0=float(qp["c0"]),
            c1=float(qp["c1"]),
            c2=float(qp["c2"]),
            c3=float(qp["c3"]),
            h_age_s=float(sc["H_age_s"]),
            kappa_ref=int(sc["kappa_ref"]),
            epsilon_0=float(sc["epsilon_0"]),
            tool_timeout_s=float(sc["tool_timeout_s"]),
            max_context_len=int(sc["max_context_len"]),
            eta_min_completed_workflows=int(sc["eta_min_completed_workflows"]),
            eta_deadzone_threshold=float(sc["eta_deadzone_threshold"]),
            u_struct_frontier_min_tail_count=int(sc["u_struct_frontier_min_tail_count"]),
        )

    def predict_llm_time_s(self, prompt_tokens: int, output_tokens: int) -> float:
        """O(1) quadratic latency estimate (< 1 us/node, Simulator_Resolution §3.1)."""
        l_in = float(prompt_tokens)
        l_out = float(output_tokens)
        val = self.c0 + self.c1 * l_in + self.c2 * (l_in * l_in) + self.c3 * l_out
        return val if val > 1e-6 else 1e-6


@dataclass
class VidurRuntimeConfig:
    """Hardware & Vidur engine configuration (default: 1x A100 80GB, Meta-Llama-3-8B)."""

    device: str = "a100"
    network_device: str = "a100_pairwise_nvlink"
    model_name: str = "meta-llama/Meta-Llama-3-8B"
    num_replicas: int = 1
    tensor_parallel_size: int = 1
    num_pipeline_stages: int = 1
    chunk_size: int = 512
    batch_size_cap: int = 128
    block_size: int = 16
    watermark_blocks_fraction: float = 0.01
    max_tokens: int = 4096
    seed: int = 42
    vidur_root: Path = field(default_factory=lambda: VIDUR_ROOT)
    cache_dir: Path = field(default_factory=lambda: VIDUR_CACHE_DIR)

    def build_vidur_simulation_config(self, scratch_output_dir: str) -> Any:
        """Instantiate an official Vidur SimulationConfig with absolute profiling paths."""
        from vidur.config import (
            ClusterConfig,
            LORGlobalSchedulerConfig,
            MetricsConfig,
            RandomForrestExecutionTimePredictorConfig,
            ReplicaConfig,
            SarathiSchedulerConfig,
            SimulationConfig,
            TraceRequestGeneratorConfig,
        )

        self.cache_dir.mkdir(parents=True, exist_ok=True)
        prof_root = str((self.vidur_root / "data" / "profiling").resolve())

        replica_config = ReplicaConfig(
            model_name=self.model_name,
            num_pipeline_stages=self.num_pipeline_stages,
            tensor_parallel_size=self.tensor_parallel_size,
            device=self.device,
            network_device=self.network_device,
        )
        cluster_config = ClusterConfig(
            num_replicas=self.num_replicas,
            replica_config=replica_config,
            global_scheduler_config=LORGlobalSchedulerConfig(),
            replica_scheduler_config=SarathiSchedulerConfig(
                chunk_size=self.chunk_size,
                batch_size_cap=self.batch_size_cap,
                block_size=self.block_size,
                watermark_blocks_fraction=self.watermark_blocks_fraction,
            ),
        )
        predictor_config = RandomForrestExecutionTimePredictorConfig(
            compute_input_file=f"{prof_root}/compute/{{DEVICE}}/{{MODEL}}/mlp.csv",
            attention_input_file=f"{prof_root}/compute/{{DEVICE}}/{{MODEL}}/attention.csv",
            all_reduce_input_file=f"{prof_root}/network/{{NETWORK_DEVICE}}/all_reduce.csv",
            send_recv_input_file=f"{prof_root}/network/{{NETWORK_DEVICE}}/send_recv.csv",
            cpu_overhead_input_file=f"{prof_root}/cpu_overhead/{{NETWORK_DEVICE}}/{{MODEL}}/cpu_overheads.csv",
            prediction_max_tokens_per_request=self.max_tokens,
            prediction_max_prefill_chunk_size=self.max_tokens,
            skip_cpu_overhead_modeling=True,
        )
        # Dummy TraceRequestGeneratorConfig solely to pass max_tokens=4096 to MemoryPlanner
        req_gen_config = TraceRequestGeneratorConfig(
            trace_file="",
            max_tokens=self.max_tokens,
        )
        metrics_config = MetricsConfig(
            write_metrics=False,
            write_json_trace=False,
            enable_chrome_trace=False,
            store_plots=False,
            store_operation_metrics=False,
            store_token_completion_metrics=False,
            store_request_metrics=False,
            store_batch_metrics=False,
            store_utilization_metrics=False,
            output_dir=scratch_output_dir,
            cache_dir=str(self.cache_dir.resolve()),
        )
        return SimulationConfig(
            seed=self.seed,
            log_level="warning",
            time_limit=0,
            cluster_config=cluster_config,
            request_generator_config=req_gen_config,
            execution_time_predictor_config=predictor_config,
            metrics_config=metrics_config,
        )

    def predictor_cache_key(self) -> Tuple[Any, ...]:
        return (
            self.device,
            self.network_device,
            self.model_name,
            self.tensor_parallel_size,
            self.num_pipeline_stages,
            self.chunk_size,
            self.batch_size_cap,
            self.block_size,
            self.max_tokens,
        )


class SimulationClock:
    """Lightweight shared simulation clock updated by AgenticSimulator before each event."""

    __slots__ = ("now",)

    def __init__(self, initial_time: float = 0.0) -> None:
        self.now: float = initial_time
