"""Streaming loader and strict chronological splitter for BurstGPT_3.csv.

Implements Dataset_Benchmark_Resolution.md (§1.2, §3.2, §4) and R5 / L3:
- Filters strictly to:
    Request tokens >= min_prompt_tokens (or >= 1),
    Response tokens >= min_output_tokens (or >= 1),
    Request tokens + Response tokens <= max_context_len (4096 for Vidur Llama-3-8B)
- Splits chronologically at the midpoint timestamp (first ~55 days = Calibration,
  last ~55 days = Unseen Test) for 0% temporal/data leakage.
- Preserves production inter-arrival burstiness when scaling arrival rates to
  target system loads rho in {0.4, 0.7, 0.9}.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from .proxy_calibrator import QuadraticProxyModel


@dataclass
class BurstGPTStats:
    """Audit statistics recorded in dataset_manifest.json."""

    source_csv: str
    max_context_len: int
    total_raw_rows: int
    dropped_invalid_rows: int
    dropped_over_context_rows: int
    kept_rows: int
    filtered_out_ratio: float
    timestamp_min: float
    timestamp_mid: float
    timestamp_max: float
    calibration_rows: int
    test_rows: int
    calibration_prompt_median: float
    calibration_output_median: float
    test_prompt_median: float
    test_output_median: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class BurstGPTStore:
    """In-memory split-isolated store for filtered BurstGPT tokens & inter-arrivals."""

    def __init__(
        self,
        calib_prompts: np.ndarray,
        calib_outputs: np.ndarray,
        calib_iats: np.ndarray,
        test_prompts: np.ndarray,
        test_outputs: np.ndarray,
        test_iats: np.ndarray,
        stats: BurstGPTStats,
    ) -> None:
        self._data: Dict[str, Tuple[np.ndarray, np.ndarray, np.ndarray]] = {
            "calibration": (calib_prompts, calib_outputs, calib_iats),
            "test": (test_prompts, test_outputs, test_iats),
        }
        self.stats = stats

    @classmethod
    def from_csv(
        cls,
        csv_path: Path,
        max_context_len: int = 4096,
        min_prompt_tokens: int = 16,
        min_output_tokens: int = 8,
        chunksize: int = 250_000,
    ) -> "BurstGPTStore":
        """Load BurstGPT_3.csv in streaming chunks, filter, and split chronologically."""
        if not csv_path.exists():
            raise FileNotFoundError(f"BurstGPT CSV not found at {csv_path}")

        ts_chunks: List[np.ndarray] = []
        req_chunks: List[np.ndarray] = []
        resp_chunks: List[np.ndarray] = []

        total_raw = 0
        dropped_invalid = 0
        dropped_over_ctx = 0

        usecols = ["Timestamp", "Request tokens", "Response tokens"]
        for chunk in pd.read_csv(
            csv_path,
            usecols=usecols,
            chunksize=chunksize,
            low_memory=False,
        ):
            n_chunk = len(chunk)
            total_raw += n_chunk

            ts = pd.to_numeric(chunk["Timestamp"], errors="coerce").to_numpy(dtype=np.float64)
            req = pd.to_numeric(chunk["Request tokens"], errors="coerce").to_numpy(dtype=np.float64)
            resp = pd.to_numeric(chunk["Response tokens"], errors="coerce").to_numpy(dtype=np.float64)

            valid_mask = (
                np.isfinite(ts)
                & np.isfinite(req)
                & np.isfinite(resp)
                & (req >= min_prompt_tokens)
                & (resp >= min_output_tokens)
            )
            dropped_invalid += int(n_chunk - np.sum(valid_mask))

            ts = ts[valid_mask]
            req_f = req[valid_mask]
            resp_f = resp[valid_mask]

            # Check context window on float64 before narrowing to int32 to avoid overflow
            ctx_mask = (req_f + resp_f) <= float(max_context_len)
            dropped_over_ctx += int(len(req_f) - np.sum(ctx_mask))

            if np.any(ctx_mask):
                ts_chunks.append(ts[ctx_mask])
                req_chunks.append(req_f[ctx_mask].astype(np.int32))
                resp_chunks.append(resp_f[ctx_mask].astype(np.int32))

        if not ts_chunks:
            raise ValueError(f"No valid rows remained after filtering {csv_path}")

        all_ts = np.concatenate(ts_chunks)
        all_req = np.concatenate(req_chunks)
        all_resp = np.concatenate(resp_chunks)

        # Ensure chronological order before splitting and computing inter-arrivals
        order = np.argsort(all_ts, kind="mergesort")
        all_ts = all_ts[order]
        all_req = all_req[order]
        all_resp = all_resp[order]

        ts_min = float(all_ts[0])
        ts_max = float(all_ts[-1])
        ts_mid = ts_min + 0.5 * (ts_max - ts_min)

        calib_mask = all_ts < ts_mid
        test_mask = ~calib_mask

        c_ts, c_req, c_resp = all_ts[calib_mask], all_req[calib_mask], all_resp[calib_mask]
        t_ts, t_req, t_resp = all_ts[test_mask], all_req[test_mask], all_resp[test_mask]

        if len(c_req) == 0 or len(t_req) == 0:
            raise ValueError(
                f"Chronological midpoint split produced empty partition: "
                f"calib={len(c_req)}, test={len(t_req)}"
            )

        c_iats = np.maximum(np.diff(c_ts), 0.0)
        t_iats = np.maximum(np.diff(t_ts), 0.0)

        kept_rows = len(all_req)
        filtered_out_ratio = float((total_raw - kept_rows) / max(total_raw, 1))

        stats = BurstGPTStats(
            source_csv=str(csv_path),
            max_context_len=max_context_len,
            total_raw_rows=total_raw,
            dropped_invalid_rows=dropped_invalid,
            dropped_over_context_rows=dropped_over_ctx,
            kept_rows=kept_rows,
            filtered_out_ratio=round(filtered_out_ratio, 6),
            timestamp_min=ts_min,
            timestamp_mid=ts_mid,
            timestamp_max=ts_max,
            calibration_rows=len(c_req),
            test_rows=len(t_req),
            calibration_prompt_median=float(np.median(c_req)),
            calibration_output_median=float(np.median(c_resp)),
            test_prompt_median=float(np.median(t_req)),
            test_output_median=float(np.median(t_resp)),
        )
        return cls(c_req, c_resp, c_iats, t_req, t_resp, t_iats, stats)

    def sample_token_pairs(
        self,
        split: str,
        n: int,
        rng: np.random.Generator,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Sample n (prompt_tokens, output_tokens) pairs strictly from `split`."""
        prompts, outputs, _ = self._data[split]
        idx = rng.integers(0, len(prompts), size=n)
        return prompts[idx].copy(), outputs[idx].copy()

    def sample_rank_ordered_tokens(
        self,
        split: str,
        n: int,
        proxy: QuadraticProxyModel,
        rng: np.random.Generator,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Sample n token pairs from `split` and sort ascending by proxy GPU time.

        Used for Deterministic Rank-Preserving Lifting (Decision B4) on WfInstances.
        Returns (prompts_sorted, outputs_sorted, proxy_times_sorted).
        """
        prompts, outputs = self.sample_token_pairs(split, n, rng)
        est_times = proxy.predict_array_s(prompts, outputs)
        order = np.argsort(est_times, kind="mergesort")
        return prompts[order], outputs[order], est_times[order]

    def mean_call_proxy_time_s(
        self,
        split: str,
        proxy: QuadraticProxyModel,
        sample_size: int = 20_000,
        seed: int = 42,
    ) -> float:
        """Estimate mean single-call isolated LLM execution time (seconds) on `split`."""
        rng = np.random.default_rng(seed)
        prompts, outputs = self.sample_token_pairs(split, sample_size, rng)
        return float(np.mean(proxy.predict_array_s(prompts, outputs)))

    def generate_arrival_times(
        self,
        split: str,
        num_workflows: int,
        target_load_rho: float,
        avg_wf_gpu_work_s: float,
        arrival_mode: str,
        rng: np.random.Generator,
    ) -> np.ndarray:
        """Generate workflow arrival timestamps (seconds) calibrated to target load rho.

        Under a single GPU with mean workflow GPU compute demand W_bar = avg_wf_gpu_work_s,
        target utilization rho corresponds to mean inter-arrival time:
            mean_iat = W_bar / rho
        - `poisson`: Exponential inter-arrivals with mean = mean_iat.
        - `bursty`: Contiguous slice of real BurstGPT inter-arrivals from `split`, linearly
          rescaled so its empirical mean equals mean_iat while preserving exact burstiness.
        """
        if num_workflows <= 0:
            return np.array([], dtype=np.float64)
        if num_workflows == 1:
            return np.array([0.0], dtype=np.float64)

        mean_iat = max(avg_wf_gpu_work_s / max(target_load_rho, 1e-3), 1e-3)
        n_gaps = num_workflows - 1

        if arrival_mode == "poisson":
            iats = rng.exponential(scale=mean_iat, size=n_gaps)
            return np.concatenate(([0.0], np.cumsum(iats)))

        if arrival_mode == "bursty":
            _, _, real_iats = self._data[split]
            if len(real_iats) == 0:
                iats = rng.exponential(scale=mean_iat, size=n_gaps)
                return np.concatenate(([0.0], np.cumsum(iats)))

            # Cap extreme multi-hour logging outages at P99.5 so a single outage gap does not
            # compress the other N-1 workflows into an artificial instantaneous spike
            outage_cap = float(np.percentile(real_iats, 99.5))
            if outage_cap > 0.0:
                capped_pool = np.minimum(real_iats.astype(np.float64), outage_cap)
            else:
                capped_pool = real_iats.astype(np.float64)

            if len(capped_pool) >= n_gaps:
                max_start = max(len(capped_pool) - n_gaps, 1)
                for _ in range(20):
                    start = int(rng.integers(0, max_start)) if max_start > 1 else 0
                    window = capped_pool[start : start + n_gaps]
                    win_mean = float(np.mean(window))
                    if win_mean > 0.0:
                        scaled = window * (mean_iat / win_mean)
                        return np.concatenate(([0.0], np.cumsum(scaled)))

            # Fallback (or short pool < n_gaps): sample exact n_gaps with replacement
            idx = rng.integers(0, len(capped_pool), size=n_gaps)
            window = capped_pool[idx]
            win_mean = float(np.mean(window))
            if win_mean > 0.0:
                scaled = window * (mean_iat / win_mean)
            else:
                scaled = rng.exponential(scale=mean_iat, size=n_gaps)
            return np.concatenate(([0.0], np.cumsum(scaled)))

        raise ValueError(f"Unsupported arrival_mode '{arrival_mode}'. Expected 'poisson' or 'bursty'.")
