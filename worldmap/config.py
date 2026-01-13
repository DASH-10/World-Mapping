"""Project configuration constants.

I keep all settings here so I can tweak paths and thresholds without editing
the rest of the code. Think of it as the control panel for the project.
"""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "World.csv"
OUTPUT_HTML = PROJECT_ROOT / "World.html"

K_RANGE = (2, 8)
POPULARITY_QUANTILE = 0.80
VISITOR_QUANTILE = 0.80

DEFAULT_TILES = "CartoDB Positron"
