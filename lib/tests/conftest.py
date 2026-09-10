"""Make the samlkit package importable when the lib folder is used
standalone (copied into another project) or in-place, without installing."""
import sys
from pathlib import Path

LIB_DIR = str(Path(__file__).resolve().parents[1])
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)
