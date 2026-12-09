"""Agentic workflow scheduling plugin for Microsoft Vidur (MLSys '24).

Implements Phase 3.2 of the research plan via 3 clean hooks without modifying
any original source file inside `Simulator/vidur/`:
  - Hook 1: WorkflowDAGManager + ObservationWrapper (Zero Oracle Leakage)
  - Hook 2: AgenticSimulator + ToolCallCompleteEvent
  - Hook 3: WorkflowPriorityReplicaScheduler (subclass of SarathiReplicaScheduler)
"""

import sys
from pathlib import Path

# Ensure Simulator/vidur precedes Simulator/ in sys.path (prevents namespace shadowing
# in both main process and ProcessPoolExecutor worker processes).
_SIM_DIR = Path(__file__).resolve().parents[1]
_VIDUR_REPO_DIR = str(_SIM_DIR / "vidur")
if _VIDUR_REPO_DIR not in sys.path or sys.path.index(_VIDUR_REPO_DIR) > 0:
    if _VIDUR_REPO_DIR in sys.path:
        sys.path.remove(_VIDUR_REPO_DIR)
    sys.path.insert(0, _VIDUR_REPO_DIR)

from .config import ObservationMode, PolicyConfig, VidurRuntimeConfig
from .simulator_engine import AgenticSimulator, SimulationResult

__all__ = [
    "AgenticSimulator",
    "ObservationMode",
    "PolicyConfig",
    "SimulationResult",
    "VidurRuntimeConfig",
]
