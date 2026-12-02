import sys
from pathlib import Path

# make `datagen` (pipeline/datagen) importable in tests; `cherenkov` is installed by uv
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
