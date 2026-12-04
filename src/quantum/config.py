from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = PROJECT_ROOT / "sql"


@dataclass(frozen=True)
class Paths:
    root: Path

    @property
    def raw(self) -> Path:
        return self.root / "raw"

    @property
    def warehouse(self) -> Path:
        return self.root / "warehouse" / "quantum.duckdb"

    @property
    def powerbi(self) -> Path:
        return self.root / "exports" / "powerbi"

    def ensure(self) -> Paths:
        for directory in (self.raw, self.warehouse.parent, self.powerbi):
            directory.mkdir(parents=True, exist_ok=True)
        return self


def data_paths() -> Paths:
    return Paths(Path(os.environ.get("QUANTUM_DATA_DIR", PROJECT_ROOT / "data")))


# Janela simulada. Fixa para que o resultado seja reproduzível.
START_DATE = date(2023, 1, 1)
END_DATE = date(2026, 11, 30)
SEED = 42

FORECAST_HORIZON_DAYS = 90
