from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_PATH = DATA_DIR / "trust_balance.db"


def database_path() -> Path:
    configured = os.getenv("TRUST_BALANCE_DB")
    return Path(configured).resolve() if configured else DEFAULT_DB_PATH


def allowed_origins() -> list[str]:
    configured = os.getenv("TRUST_BALANCE_CORS_ORIGINS", "*")
    return [origin.strip() for origin in configured.split(",") if origin.strip()]


def trust_weight_step() -> int:
    return int(os.getenv("TRUST_BALANCE_WEIGHT_STEP", "20"))
