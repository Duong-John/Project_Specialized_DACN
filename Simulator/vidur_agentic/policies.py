"""Scheduling priority policies for Phase 3.2 (6 Baselines + Family 2 Adaptive + Layer 2 MLP).

Implements Methodology_Resolution.md (§3.3, §4.2, §5) and Respone_Self_Review_2.md (R1-R6):
  - Baseline 1: `fifo`         (arrival order)
  - Baseline 2: `sjf`          (shortest estimated call work w_hat)
  - Baseline 3: `req_priority` (SJF + 1 RART-tuned request-level aging parameter, R6)
  - Baseline 4: `autellix`     (PLAS/ATLAS critical-path attained service + anti-starvation)
  - Baseline 5: `heft`         (highest visible weighted upward rank C)
  - Baseline 6 & Proposed: `family2`
      Score(r, t) = g_W(W(w, t)) * Phi_+(r, t; U, rho_t)
      * Convex load interpolation: w_{k,0}(rho_t) = (1 - rho_t)*w_low + rho_t*w_high >= 0 (R4)
      * Risk-Averse Discounting:   w_k(U, rho_t) = w_{k,0}(rho_t) * exp(-lambda_k * U) (R3/L1)
      * Progress flip P_eta with dead-zone (R4)
      * Positivity guard Phi_+ = epsilon_0 + Phi > 0 (Methodology §4.2)
      * Layer-1 Swap Tests (C: canonical/depth/float; W: wf_log/call_wait/linear_add)
  - Defense Layer 2: `tiny_mlp` (lightweight 2-layer numpy MLP tuned via CMA-ES)
"""

from __future__ import annotations

import math
from typing import List

import numpy as np

from .config import PolicyConfig, SimulatorParams
from .observation_wrapper import CandidateFeatures


def _minmax_normalize(values: List[float]) -> List[float]:
    """Intra-queue min-max normalization onto [0, 1] (Methodology §3.3)."""
    n = len(values)
    if n == 0:
        return []
    vmin = min(values)
    vmax = max(values)
    span = vmax - vmin
    if span < 1e-12:
        return [0.5] * n
    denom = span + 1e-9
    return [(v - vmin) / denom for v in values]


def tiny_mlp_param_count(input_dim: int = 7, hidden_dim: int = 8) -> int:
    """Return total flattened parameter count for a 2-layer MLP (in -> hidden -> 1)."""
    return input_dim * hidden_dim + hidden_dim + hidden_dim * 1 + 1


def score_candidates(
    candidates: List[CandidateFeatures],
    rho_t: float,
    policy_cfg: PolicyConfig,
    sim_params: SimulatorParams,
) -> List[float]:
    """Return priority scores (higher = scheduled earlier) aligned with `candidates`."""
    n = len(candidates)
    if n == 0:
        return []

    pname = policy_cfg.policy_name

    # Baseline 1: FIFO
    if pname == "fifo":
        return [-c.arrived_at_s for c in candidates]

    # Baseline 2: SJF (request-level, shortest estimated execution time w_hat)
    if pname == "sjf":
        return [-c.w_hat_s for c in candidates]

    # Baseline 3: Req-Priority (SJF + 1 RART-tuned request-level aging param, Decision R6)
    if pname == "req_priority":
        h_age = max(sim_params.h_age_s, 1e-6)
        theta_r = max(0.0, float(policy_cfg.theta_req))
        return [
            (1.0 + theta_r * math.log1p(c.call_wait_s / h_age)) / max(c.w_hat_s, 1e-6)
            for c in candidates
        ]

    # Baseline 4: Autellix (PLAS/ATLAS, arXiv:2502.13965)
    # Anti-starvation override: wait / attained >= beta applies ONLY to threads with attained > 0;
    # fresh entry nodes (attained == 0) already lead the normal LAS tier (-0.0) without crushing
    # genuinely starving mid-workflow requests.
    if pname == "autellix":
        beta = max(1e-3, float(policy_cfg.autellix_beta))
        scores: List[float] = []
        for c in candidates:
            if c.autellix_attained_s > 0.0:
                ratio = c.call_wait_s / c.autellix_attained_s
                if ratio >= beta:
                    # Starving tier: strictly above normal LAS jobs (normal jobs have score <= 0)
                    scores.append(1e6 + ratio)
                    continue
            # Normal LAS tier: lower critical-path attained service gets higher score
            scores.append(-c.autellix_attained_s)
        return scores

    # Baseline 5: HEFT Upward Rank (highest visible criticality C first)
    if pname == "heft":
        return [c.criticality for c in candidates]

    # Intra-queue normalized features for Family-2 & Layer-2 Tiny MLP
    c_norm = _minmax_normalize([c.criticality for c in candidates])
    d_norm = _minmax_normalize([c.downstream_impact for c in candidates])
    p_norm = _minmax_normalize([c.progress for c in candidates])
    r_norm = _minmax_normalize([c.remaining_work for c in candidates])

    active = policy_cfg.feature_set
    rho = min(1.0, max(0.0, float(rho_t)))

    # Defense Layer 2: Tiny 2-layer MLP (pure numpy forward pass)
    if pname == "tiny_mlp":
        return _score_tiny_mlp(
            candidates, c_norm, d_norm, p_norm, r_norm, rho, policy_cfg
        )

    # Family 2: Structured Multiplicative-Additive Adaptive Scheduler (Baseline 6 & Proposed)
    if pname == "family2":
        def _base_weight(feat_key: str) -> float:
            if feat_key not in active:
                return 0.0
            w_lo = float(policy_cfg.w_low.get(feat_key, 0.0))
            if not policy_cfg.use_load_adaptation:
                return w_lo
            w_hi = float(policy_cfg.w_high.get(feat_key, w_lo))
            # Convex interpolation (Decision R4: guaranteed non-negative for w_lo, w_hi >= 0)
            return (1.0 - rho) * w_lo + rho * w_hi

        w_c0 = _base_weight("C")
        w_d0 = _base_weight("D")
        w_p0 = _base_weight("P")
        w_r0 = _base_weight("R")

        use_u = policy_cfg.use_u_gating
        lam_c = max(0.0, float(policy_cfg.lambda_u.get("C", 0.0))) if use_u else 0.0
        lam_d = max(0.0, float(policy_cfg.lambda_u.get("D", 0.0))) if use_u else 0.0
        lam_r = max(0.0, float(policy_cfg.lambda_u.get("R", 0.0))) if use_u else 0.0

        use_w = "W" in active
        theta_w = max(0.0, float(policy_cfg.theta_w)) if use_w else 0.0
        eps0 = float(sim_params.epsilon_0)

        phi_vals: List[float] = []
        for idx, cand in enumerate(candidates):
            u_val = cand.uncertainty
            # Risk-Averse Discounting on forward-looking variables {C, D, R} (Decision R3 / L1)
            w_c = w_c0 * math.exp(-lam_c * u_val) if (use_u and w_c0 != 0.0) else w_c0
            w_d = w_d0 * math.exp(-lam_d * u_val) if (use_u and w_d0 != 0.0) else w_d0
            w_r = w_r0 * math.exp(-lam_r * u_val) if (use_u and w_r0 != 0.0) else w_r0

            # Oriented progress P_eta (Decision R4) & SRPT-oriented remaining work R_short
            p_eff = (1.0 - p_norm[idx]) if cand.flip_p_eta else p_norm[idx]
            r_short = 1.0 - r_norm[idx]

            phi = (
                w_c * c_norm[idx]
                + w_d * d_norm[idx]
                + w_p0 * p_eff
                + w_r * r_short
            )
            phi_vals.append(phi)

        # Positivity Guard (Methodology §4.2): guarantees d(Score)/dW > 0 strictly
        if policy_cfg.allow_negative_weights:
            min_phi = min(phi_vals)
            phi_plus = [(p - min_phi) + eps0 for p in phi_vals]
        else:
            phi_plus = [eps0 + max(0.0, p) for p in phi_vals]

        # Combine with Waiting/Aging term (default multiplicative log-aging; Swap Test supports linear_add)
        final_scores: List[float] = []
        if policy_cfg.w_variant == "linear_add":
            for idx, cand in enumerate(candidates):
                final_scores.append(phi_plus[idx] + theta_w * max(0.0, cand.waiting_time))
        else:
            for idx, cand in enumerate(candidates):
                g_w = 1.0 + theta_w * math.log1p(max(0.0, cand.waiting_time))
                final_scores.append(g_w * phi_plus[idx])

        return final_scores

    raise ValueError(f"Unsupported policy '{pname}'")


def _score_tiny_mlp(
    candidates: List[CandidateFeatures],
    c_norm: List[float],
    d_norm: List[float],
    p_norm: List[float],
    r_norm: List[float],
    rho: float,
    policy_cfg: PolicyConfig,
) -> List[float]:
    """Forward pass of Defense Layer 2 Tiny 2-Layer MLP (7 -> H -> 1, tanh)."""
    in_dim = 7
    h_dim = int(policy_cfg.mlp_hidden_dim)
    expected = tiny_mlp_param_count(in_dim, h_dim)
    if not policy_cfg.mlp_weights or len(policy_cfg.mlp_weights) != expected:
        raise ValueError(
            f"tiny_mlp requires {expected} weights (got "
            f"{0 if not policy_cfg.mlp_weights else len(policy_cfg.mlp_weights)})"
        )

    w_vec = np.asarray(policy_cfg.mlp_weights, dtype=np.float64)
    idx1 = in_dim * h_dim
    idx2 = idx1 + h_dim
    idx3 = idx2 + h_dim

    W1 = w_vec[:idx1].reshape(in_dim, h_dim)
    b1 = w_vec[idx1:idx2]
    W2 = w_vec[idx2:idx3].reshape(h_dim, 1)
    b2 = w_vec[idx3]

    active = policy_cfg.feature_set
    rows = []
    for i, cand in enumerate(candidates):
        p_eff = (1.0 - p_norm[i]) if cand.flip_p_eta else p_norm[i]
        r_short = 1.0 - r_norm[i]
        rows.append(
            [
                c_norm[i] if "C" in active else 0.0,
                d_norm[i] if "D" in active else 0.0,
                p_eff if "P" in active else 0.0,
                r_short if "R" in active else 0.0,
                math.log1p(max(0.0, cand.waiting_time)) if "W" in active else 0.0,
                cand.uncertainty if policy_cfg.use_u_gating else 0.0,
                rho if policy_cfg.use_load_adaptation else 0.0,
            ]
        )

    X = np.asarray(rows, dtype=np.float64)
    hidden = np.tanh(X @ W1 + b1)
    out = (hidden @ W2).ravel() + b2
    return [float(v) for v in out]
