"""Central paths, publication styling, colorblind-safe palettes, and display labels."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence

import matplotlib as mpl
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATASET_DIR = PROJECT_ROOT / "Dataset" / "processed"
DEFAULT_RESULTS_DIR = PROJECT_ROOT / "Results" / "vidur"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "Results" / "analysis_outputs"


@dataclass
class AnalysisPaths:
    """Resolved read-only input paths and writable output directories."""

    dataset_dir: Path = DEFAULT_DATASET_DIR
    results_dir: Path = DEFAULT_RESULTS_DIR
    out_dir: Path = DEFAULT_OUTPUT_DIR
    export_pdf: bool = False

    @property
    def figures_dir(self) -> Path:
        return self.out_dir / "figures"

    @property
    def tables_dir(self) -> Path:
        return self.out_dir / "tables"

    def ensure_output_dirs(self) -> None:
        self.figures_dir.mkdir(parents=True, exist_ok=True)
        self.tables_dir.mkdir(parents=True, exist_ok=True)


# Okabe-Ito colorblind-safe palette with consistent semantic mapping across all figures
POLICY_COLORS: Dict[str, str] = {
    "fifo": "#7F7F7F",                     # Neutral grey reference
    "sjf": "#56B4E9",                      # Sky blue
    "req_priority": "#0072B2",             # Deep blue
    "autellix": "#E69F00",                 # Amber / orange
    "heft": "#D55E00",                     # Vermilion / brick red
    "full_state_rart": "#009E73",          # Bluish green
    "full_state_static": "#009E73",
    "full_state_static_full": "#2B8CBE",   # Steel blue
    "full_state_static_partial": "#009E73",
    "s_min_full_static": "#1B9E77",
    "s_min_partial_static": "#66A61E",
    "static": "#7570B3",                   # Muted purple (2x2 base)
    "only_u": "#E7298A",                   # Magenta (+U)
    "only_rho": "#E6AB02",                 # Mustard (+rho_t)
    "both_u_rho": "#009E73",               # Emerald (+U+rho_t)
    "proposed_full_adaptive": "#CC79A7",   # Distinct purple-magenta
    "proposed_adaptive": "#CC79A7",
}

POLICY_LABELS: Dict[str, str] = {
    "fifo": "FIFO",
    "sjf": "SJF",
    "req_priority": "Req-Priority",
    "autellix": "Autellix (PLAS)",
    "heft": "HEFT (rank_u)",
    "full_state_rart": "Full-State RART",
    "full_state_static": "Full-State Static",
    "full_state_static_full": "Full-5 Static (Full)",
    "full_state_static_partial": "Full-5 Static (Partial)",
    "s_min_full_static": "S_min^Full Static",
    "s_min_partial_static": "S_min^Partial Static",
    "static": "Static (No U, No ρ_t)",
    "only_u": "+U Only (U-Gating)",
    "only_rho": "+ρ_t Only (Load Adapt.)",
    "both_u_rho": "+U + ρ_t (Full Adaptive)",
    "proposed_full_adaptive": "Proposed Full Adaptive",
    "proposed_adaptive": "Proposed Adaptive",
}

REGIME_ORDER: List[str] = [
    "full_clean",
    "partial_h2_n10",
    "partial_h1_n30",
    "frontier_n30",
    "partial_h1_half",
    "partial_h1_double",
]

REGIME_LABELS: Dict[str, str] = {
    "full_clean": "Full DAG\n(0% noise)",
    "partial_h2_n10": "Partial H=2\n(±10% noise)",
    "partial_h1_n30": "Partial H=1\n(±30% noise)",
    "frontier_n30": "Frontier-only\n(±30% noise)",
    "partial_h1_half": "Partial H=1\n(×0.5 bias)",
    "partial_h1_double": "Partial H=1\n(×2.0 bias)",
}

TIER_LABELS: Dict[str, str] = {
    "tier1_parametric": "Tier 1: Parametric",
    "tier2_real_lifted": "Tier 2: Real-Lifted",
    "tier3_dynamic_agentic": "Tier 3: Dynamic Agentic",
}

TIER_ORDER: List[str] = [
    "tier1_parametric",
    "tier2_real_lifted",
    "tier3_dynamic_agentic",
]


def policy_label(key: str) -> str:
    return POLICY_LABELS.get(key, key)


def policy_color(key: str, fallback: str = "#4C72B0") -> str:
    return POLICY_COLORS.get(key, fallback)


def configure_matplotlib_style() -> None:
    """Apply clean, publication-ready matplotlib styling (headless Agg backend)."""
    mpl.use("Agg", force=False)
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "font.size": 10,
            "axes.titlesize": 11.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 8.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.28,
            "grid.linestyle": "--",
            "axes.axisbelow": True,
        }
    )


def save_figure(fig: plt.Figure, paths: AnalysisPaths, stem: str) -> List[Path]:
    """Save figure as 300 DPI PNG (and optional vector PDF), then close cleanly."""
    paths.ensure_output_dirs()
    saved: List[Path] = []
    png_path = paths.figures_dir / f"{stem}.png"
    fig.savefig(png_path, dpi=300, bbox_inches="tight", facecolor="white")
    saved.append(png_path)
    if paths.export_pdf:
        pdf_path = paths.figures_dir / f"{stem}.pdf"
        fig.savefig(pdf_path, bbox_inches="tight", facecolor="white")
        saved.append(pdf_path)
    plt.close(fig)
    return saved


def save_table(df, paths: AnalysisPaths, stem: str) -> Path:
    """Save auditable DataFrame as UTF-8 CSV into `analysis_outputs/tables/`."""
    paths.ensure_output_dirs()
    out_path = paths.tables_dir / f"{stem}.csv"
    df.to_csv(out_path, index=False)
    return out_path


def ordered_subset(present: Sequence[str], preferred_order: Sequence[str]) -> List[str]:
    """Return elements in `present` sorted by `preferred_order` with any extras appended."""
    present_set = set(present)
    ordered = [x for x in preferred_order if x in present_set]
    extras = [x for x in present if x not in set(ordered)]
    return ordered + extras
