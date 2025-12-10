from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parents[1]
PHASES_DIR = BASE_DIR / "Phases"
DATA_DIR = BASE_DIR / "Final Data"

# Phase-organized outputs (primary entrypoints)
STRATEGY_RESULTS_DIR = PHASES_DIR / "03_Strategy" / "results"
STRATEGY_VISUALS_DIR = PHASES_DIR / "03_Strategy" / "visualizations"
LIQUIDITY_RESULTS_DIR = PHASES_DIR / "02_Liquidity" / "results"
LIQUIDITY_VISUALS_DIR = PHASES_DIR / "02_Liquidity" / "visualizations"
VALIDATION_RESULTS_DIR = PHASES_DIR / "04_Validation" / "results"
BSM_VISUALS_DIR = PHASES_DIR / "04_Validation" / "visualizations"
VOL_INDEX_RESULTS_DIR = PHASES_DIR / "01_Vol_Index" / "results"
VOL_INDEX_VISUALS_DIR = PHASES_DIR / "01_Vol_Index" / "visualizations"

# Default write targets for scripts (strategy-focused)
RESULTS_DIR = STRATEGY_RESULTS_DIR
VISUALS_DIR = STRATEGY_VISUALS_DIR
REPORTS_DIR = BASE_DIR / "reports"
VOL_INDEX_DIR = VOL_INDEX_RESULTS_DIR

for _p in (
    PHASES_DIR,
    RESULTS_DIR,
    VISUALS_DIR,
    REPORTS_DIR,
    VOL_INDEX_RESULTS_DIR,
    VOL_INDEX_VISUALS_DIR,
    STRATEGY_RESULTS_DIR,
    STRATEGY_VISUALS_DIR,
    VALIDATION_RESULTS_DIR,
    BSM_VISUALS_DIR,
    LIQUIDITY_RESULTS_DIR,
    LIQUIDITY_VISUALS_DIR,
):
    _p.mkdir(parents=True, exist_ok=True)


# Trading / modeling defaults
INITIAL_CAPITAL = 1_000_000.0
START_DATE = "2019-01-01"
END_DATE = "2025-12-09"
# Corridor-aligned defaults; secondary corridor still within MAX_DTE.
MIN_DTE = 21
MAX_DTE = 45
DEFAULT_DTE = 30
MIN_MONEYNESS = 0.85
MAX_MONEYNESS = 1.20

# Meta overlay / regime defaults (can be tuned)
META_OVERLAY_WEIGHT = 0.80
PANIC_THRESHOLD = 0.30
CHEAP_THRESHOLD = -0.05
PANIC_EXIT_THRESHOLD = 0.20
CHEAP_EXIT_THRESHOLD = 0.00
VOL_GAP_EMA = 5
IV_RANK_SELL_MIN = 30.0
IV_RANK_BUY_MAX = 50.0

# Execution toggle
USE_ZERO_SPREAD = False

# File names
IBIT_OPTIONS_FILE = DATA_DIR / "IBIT_options_master.csv"
IBIT_SPOT_FILE = DATA_DIR / "IBIT_spot.csv"
BTC_FILE = DATA_DIR / "BTC_spot.csv"
DVOL_FILE = DATA_DIR / "DVOL.csv"
IRX_FILE = DATA_DIR / "ust_curve.csv"

# DVOL buckets (initial; recalibrate from new data)
# Calibrated from IBIT_options_master.csv with corridor filters (2019-01-01 to 2025-12-09, monthlies only).
# High bucket keeps the prior global average due to sparse high-DVOL overlap with live options.
DVOL_BUCKETS = [
    {"name": "low", "max": 0.50, "skew_put_90": 0.03633, "spread_atm": 0.02410, "spread_otm": 0.03593},
    {"name": "mid", "max": 0.70, "skew_put_90": 0.01774, "spread_atm": 0.02899, "spread_otm": 0.04082},
    {"name": "high", "max": None, "skew_put_90": 0.02870, "spread_atm": 0.02980, "spread_otm": 0.05220},
]

# Weeklies/monthlies flag — we’ll label and optionally exclude weeklies
EXCLUDE_WEEKLIES = True
