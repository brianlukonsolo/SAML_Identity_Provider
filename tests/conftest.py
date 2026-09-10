"""Ensure the bundled samlkit library (lib/) is importable in app tests."""
import sys
from pathlib import Path

LIB_DIR = str(Path(__file__).resolve().parents[1] / "lib")
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)
