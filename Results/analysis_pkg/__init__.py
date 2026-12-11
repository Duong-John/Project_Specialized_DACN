"""Phase 3.3 Holistic Experimental Results Analysis & Visualization Suite.

Read-only analytical pipeline consuming `Dataset/processed/` and `Results/vidur/`
and writing publication-grade figures (300 DPI PNG + optional vector PDF),
auditable summary CSV tables, and a master Markdown synthesis report (`REPORT_SUMMARY.md`)
to `Results/analysis_outputs/`.
"""

from .config import AnalysisPaths, configure_matplotlib_style
from .loader import ExperimentDataBundle, discover_available_stages, load_all_available_data

__all__ = [
    "AnalysisPaths",
    "configure_matplotlib_style",
    "ExperimentDataBundle",
    "discover_available_stages",
    "load_all_available_data",
]
