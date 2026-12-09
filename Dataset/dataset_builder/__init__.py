"""Dataset preparation and offline simulator parameter calibration package.

Implements Phase 3.1 of the research plan:
- Offline O(1) quadratic latency proxy calibration from Microsoft Vidur A100/Llama-3-8B tables
- Strict Calibration/Test splitting for BurstGPT_3.csv and WfInstances (WfFormat 1.6)
- 3-Tier WorkflowIR benchmark generation (Parametric HEFT, Real-Lifted, Dynamic Agentic)
- Reproducible dataset_manifest.json and simulator_params.json generation
"""

from .config import DatasetConfig
from .schema import EdgeIR, NodeIR, WorkflowIR

__all__ = ["DatasetConfig", "EdgeIR", "NodeIR", "WorkflowIR"]
