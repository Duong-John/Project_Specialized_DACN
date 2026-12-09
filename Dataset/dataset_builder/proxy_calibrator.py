"""Offline O(1) quadratic latency proxy calibration from Microsoft Vidur tables.

Implements Simulator_Resolution.md §3.1 (adapted from Continuum §5.2):
    w_hat(L_in, L_out) = c0 + c1 * L_in + c2 * L_in^2 + c3 * L_out   (seconds)

Reads raw hardware profiling CSVs directly from Vidur:
    Simulator/vidur/data/profiling/compute/a100/meta-llama/Meta-Llama-3-8B/{mlp.csv, attention.csv}
and mirrors Vidur's exact layer aggregation in vidur/entities/execution_time.py
(num_layers = 32, TP = 1, median timings in ms -> converted to seconds).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from .config import VIDUR_LLAMA3_8B_SPECS


MLP_MEDIAN_COLUMNS: List[str] = [
    "time_stats.attn_pre_proj.median",
    "time_stats.attn_post_proj.median",
    "time_stats.attn_rope.median",
    "time_stats.input_layernorm.median",
    "time_stats.post_attention_layernorm.median",
    "time_stats.mlp_up_proj.median",
    "time_stats.mlp_down_proj.median",
    "time_stats.mlp_act.median",
    "time_stats.add.median",
]


@dataclass
class QuadraticProxyModel:
    """O(1) analytical proxy model for isolated LLM call latency (seconds)."""

    c0: float
    c1: float
    c2: float
    c3: float
    r2_score: float
    mape_pct: float
    max_context_len: int
    device: str
    model_name: str
    tensor_parallel_size: int
    num_layers: int
    calibration_grid_size: int

    def predict_s(self, prompt_tokens: int, output_tokens: int) -> float:
        """Predict isolated LLM inference latency in seconds in O(1) time."""
        l_in = float(prompt_tokens)
        l_out = float(output_tokens)
        val = self.c0 + self.c1 * l_in + self.c2 * (l_in ** 2) + self.c3 * l_out
        return max(val, 1e-6)

    def predict_array_s(
        self, prompt_tokens: np.ndarray, output_tokens: np.ndarray
    ) -> np.ndarray:
        """Vectorized O(1)-per-item latency prediction (seconds)."""
        l_in = prompt_tokens.astype(np.float64)
        l_out = output_tokens.astype(np.float64)
        val = self.c0 + self.c1 * l_in + self.c2 * (l_in ** 2) + self.c3 * l_out
        return np.maximum(val, 1e-6)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _load_vidur_mlp_table(mlp_csv: Path) -> Tuple[np.ndarray, np.ndarray]:
    """Load per-layer MLP + projection + norm + add median time (ms) indexed by num_tokens."""
    df = pd.read_csv(mlp_csv).drop_duplicates()
    specs = VIDUR_LLAMA3_8B_SPECS
    df = df[
        (df["n_head"] == specs["num_q_heads"])
        & (df["n_kv_head"] == specs["num_kv_heads"])
        & (df["n_embd"] == specs["embedding_dim"])
        & (df["n_expanded_embd"] == specs["mlp_hidden_dim"])
        & (df["use_gated_mlp"] == specs["use_gated_mlp"])
        & (df["vocab_size"] == specs["vocab_size"])
        & (df["num_tensor_parallel_workers"] == specs["tensor_parallel_size"])
    ].copy()

    if df.empty:
        raise ValueError(f"No matching Meta-Llama-3-8B TP=1 rows found in {mlp_csv}")

    present_cols = [c for c in MLP_MEDIAN_COLUMNS if c in df.columns]
    if not present_cols:
        raise ValueError(f"None of expected MLP columns found in {mlp_csv}")
    # Preserve NaN semantics: compute per-column median by num_tokens ignoring missing values,
    # then sum across operators (matches Vidur ExecutionTime._get_block_execution_time: 1x add_time)
    grouped_cols = df.groupby("num_tokens", as_index=False)[present_cols].median()
    grouped_cols = grouped_cols.dropna(subset=present_cols, how="all").sort_values("num_tokens")
    layer_mlp_ms = grouped_cols[present_cols].fillna(0.0).sum(axis=1)
    return (
        grouped_cols["num_tokens"].to_numpy(dtype=np.float64),
        layer_mlp_ms.to_numpy(dtype=np.float64),
    )


def _load_vidur_attention_tables(
    attn_csv: Path,
) -> Tuple[
    Tuple[np.ndarray, np.ndarray],
    Tuple[np.ndarray, np.ndarray],
    Tuple[np.ndarray, np.ndarray],
]:
    """Load per-layer attention median times (ms) for isolated batch_size=1 execution.

    Returns:
      - prefill_table: (prefill_chunk_size_arr, attn_prefill_ms_arr) for batch=1, kv=0
      - kv_save_table: (num_tokens_arr, attn_kv_cache_save_ms_arr)
      - decode_table:  (kv_cache_size_arr, attn_decode_ms_arr) for batch=1, is_prefill=False
    """
    df = pd.read_csv(attn_csv).drop_duplicates()
    specs = VIDUR_LLAMA3_8B_SPECS
    df = df[
        (df["n_embd"] == specs["embedding_dim"])
        & (df["n_q_head"] == specs["num_q_heads"])
        & (df["n_kv_head"] == specs["num_kv_heads"])
        & (df["block_size"] == specs["block_size"])
        & (df["num_tensor_parallel_workers"] == specs["tensor_parallel_size"])
    ].copy()

    if df.empty:
        raise ValueError(f"No matching Meta-Llama-3-8B TP=1 rows found in {attn_csv}")

    if "attention_backend" in df.columns:
        backends = df["attention_backend"].dropna().unique().tolist()
        if "FLASHINFER" in backends:
            df = df[df["attention_backend"] == "FLASHINFER"].copy()
        elif "FLASHATTENTION" in backends:
            df = df[df["attention_backend"] == "FLASHATTENTION"].copy()

    # 1. Isolated prefill attention: is_prefill=True, batch_size=1, kv_cache_size=0 (drop NaNs, never fill 0)
    prefill_df = df[
        (df["is_prefill"] == True)  # noqa: E712
        & (df["batch_size"] == 1)
        & (df["kv_cache_size"] == 0)
        & (df["prefill_chunk_size"] > 0)
    ].dropna(subset=["time_stats.attn_prefill.median"])
    prefill_grp = (
        prefill_df.groupby("prefill_chunk_size", as_index=False)[
            "time_stats.attn_prefill.median"
        ]
        .median()
        .sort_values("prefill_chunk_size")
    )

    # 2. Isolated KV cache save time (batch_size == 1, indexed by num_tokens)
    kv_df = df[df["batch_size"] == 1].dropna(subset=["time_stats.attn_kv_cache_save.median"]).copy()
    kv_df["num_tokens"] = kv_df[["prefill_chunk_size", "batch_size"]].max(axis=1)
    kv_save_grp = (
        kv_df.groupby("num_tokens", as_index=False)[
            "time_stats.attn_kv_cache_save.median"
        ]
        .median()
        .sort_values("num_tokens")
    )

    # 3. Isolated decode attention: is_prefill=False, batch_size=1
    decode_df = df[
        (df["is_prefill"] == False)  # noqa: E712
        & (df["batch_size"] == 1)
    ].dropna(subset=["time_stats.attn_decode.median"])
    decode_grp = (
        decode_df.groupby("kv_cache_size", as_index=False)[
            "time_stats.attn_decode.median"
        ]
        .median()
        .sort_values("kv_cache_size")
    )

    if prefill_grp.empty or kv_save_grp.empty or decode_grp.empty:
        raise ValueError(
            f"Incomplete isolated prefill/decode rows in {attn_csv} "
            f"(prefill={len(prefill_grp)}, kv_save={len(kv_save_grp)}, decode={len(decode_grp)})"
        )

    return (
        (
            prefill_grp["prefill_chunk_size"].to_numpy(dtype=np.float64),
            prefill_grp["time_stats.attn_prefill.median"].to_numpy(dtype=np.float64),
        ),
        (
            kv_save_grp["num_tokens"].to_numpy(dtype=np.float64),
            kv_save_grp["time_stats.attn_kv_cache_save.median"].to_numpy(dtype=np.float64),
        ),
        (
            decode_grp["kv_cache_size"].to_numpy(dtype=np.float64),
            decode_grp["time_stats.attn_decode.median"].to_numpy(dtype=np.float64),
        ),
    )


def calibrate_quadratic_proxy(
    vidur_profiling_dir: Path,
    max_context_len: int = 4096,
) -> QuadraticProxyModel:
    """Fit O(1) quadratic latency proxy directly on Vidur's A100/Meta-Llama-3-8B tables.

    Mirrors Vidur ExecutionTime.model_time:
        iteration_time_s = num_layers * (mlp_block_ms + attn_ms + kv_save_ms) * 1e-3

    For each isolated request (L_in, L_out) with L_in + L_out <= max_context_len:
      - Prefill takes 1 iteration processing L_in tokens at kv_cache_size=0.
      - Decode takes L_out iterations, each processing 1 token with kv_cache_size = L_in + step.
    """
    mlp_csv = vidur_profiling_dir / "mlp.csv"
    attn_csv = vidur_profiling_dir / "attention.csv"
    if not mlp_csv.exists() or not attn_csv.exists():
        raise FileNotFoundError(
            f"Expected mlp.csv and attention.csv in {vidur_profiling_dir}"
        )

    mlp_x, mlp_y = _load_vidur_mlp_table(mlp_csv)
    (pref_x, pref_y), (kv_x, kv_y), (dec_x, dec_y) = _load_vidur_attention_tables(
        attn_csv
    )

    specs = VIDUR_LLAMA3_8B_SPECS
    num_layers = int(specs["num_layers"])

    # Dense, physically representative calibration grid within [1, max_context_len]
    prompt_grid = [
        32, 64, 128, 256, 384, 512, 768, 1024, 1536, 2048, 2560, 3072, 3584, 3840
    ]
    output_grid = [16, 32, 64, 128, 256, 512, 768, 1024, 1536, 2048]

    mlp_decode_1_ms = float(np.interp(1.0, mlp_x, mlp_y))
    kv_save_1_ms = float(np.interp(1.0, kv_x, kv_y))

    rows_X: List[List[float]] = []
    rows_y: List[float] = []

    for l_in in prompt_grid:
        if l_in >= max_context_len:
            continue
        prefill_layer_ms = (
            float(np.interp(float(l_in), mlp_x, mlp_y))
            + float(np.interp(float(l_in), kv_x, kv_y))
            + float(np.interp(float(l_in), pref_x, pref_y))
        )
        t_prefill_s = (num_layers * prefill_layer_ms) * 1e-3

        for l_out in output_grid:
            if l_in + l_out > max_context_len:
                continue
            # Vectorized decode steps across kv_cache_size = l_in, l_in+1, ..., l_in+l_out-1
            kv_steps = np.arange(l_in, l_in + l_out, dtype=np.float64)
            dec_attn_ms = np.interp(kv_steps, dec_x, dec_y)
            decode_layers_ms = np.sum(mlp_decode_1_ms + kv_save_1_ms + dec_attn_ms)
            t_decode_s = float(num_layers * decode_layers_ms) * 1e-3

            t_total_s = t_prefill_s + t_decode_s
            rows_X.append([1.0, float(l_in), float(l_in ** 2), float(l_out)])
            rows_y.append(t_total_s)

    X = np.asarray(rows_X, dtype=np.float64)
    y = np.asarray(rows_y, dtype=np.float64)

    # Ordinary least squares regression for [c0, c1, c2, c3]
    coeffs, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    c0, c1, c2, c3 = (float(v) for v in coeffs)

    # Guard against tiny negative quadratic artifact if prefill is nearly linear at <= 4096
    if c2 < 0.0:
        X_lin = X[:, [0, 1, 3]]
        c_lin, _, _, _ = np.linalg.lstsq(X_lin, y, rcond=None)
        c0, c1, c2, c3 = float(c_lin[0]), float(c_lin[1]), 0.0, float(c_lin[2])

    # Enforce physical monotonicity (non-negative marginal latency per prompt/output token)
    c1 = max(c1, 0.0)
    c2 = max(c2, 0.0)
    c3 = max(c3, 1e-9)

    y_pred = X @ np.array([c0, c1, c2, c3], dtype=np.float64)
    ss_res = float(np.sum((y - y_pred) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0
    mape_pct = float(np.mean(np.abs((y - y_pred) / np.maximum(y, 1e-9))) * 100.0)

    return QuadraticProxyModel(
        c0=c0,
        c1=c1,
        c2=c2,
        c3=c3,
        r2_score=r2,
        mape_pct=mape_pct,
        max_context_len=max_context_len,
        device=str(specs["device"]),
        model_name=str(specs["model_name"]),
        tensor_parallel_size=int(specs["tensor_parallel_size"]),
        num_layers=num_layers,
        calibration_grid_size=len(rows_y),
    )
