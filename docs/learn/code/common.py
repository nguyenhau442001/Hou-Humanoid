"""Shared helper for the lesson scripts: the model path, so every script runs with no arguments from any folder."""
import sys
from pathlib import Path

MUJOCO_DIR = Path(__file__).resolve().parents[3] / "software" / "ai" / "sim" / "mujoco"
FULL = MUJOCO_DIR / "yuhou01c2.xml"
LOCO = MUJOCO_DIR / "yuhou01c2_loco.xml"


def model_path(default=FULL):
    """The model given on the command line, else the default YuHou-01 twin."""
    return str(Path(sys.argv[1]).resolve()) if len(sys.argv) > 1 else str(default)
