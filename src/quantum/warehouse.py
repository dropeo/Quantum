"""Carrega os dados limpos no DuckDB e corre os modelos SQL por ordem."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pandas as pd

from quantum.calendar import calendar_frame
from quantum.clean import CleanData
from quantum.config import SQL_DIR


def connect(path: Path, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(path), read_only=read_only)


def write_table(con: duckdb.DuckDBPyConnection, name: str, frame: pd.DataFrame) -> None:
    con.register("_incoming", frame)
    con.execute(f'CREATE OR REPLACE TABLE "{name}" AS SELECT * FROM _incoming')
    con.unregister("_incoming")


def run_models(con: duckdb.DuckDBPyConnection, sql_dir: Path = SQL_DIR) -> list[str]:
    executed = []
    for script in sorted(sql_dir.glob("*.sql")):
        con.execute(script.read_text(encoding="utf-8"))
        executed.append(script.stem)
    return executed


def build(clean: CleanData, path: Path) -> list[str]:
    """Cria o warehouse do zero a partir dos dados limpos."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    start = clean.orders["order_date"].min().date()
    end = clean.orders["order_date"].max().date()

    with connect(path) as con:
        write_table(con, "stg_stores", clean.stores)
        write_table(con, "stg_products", clean.products)
        write_table(con, "stg_customers", clean.customers)
        write_table(con, "stg_orders", clean.orders)
        write_table(con, "stg_order_items", clean.items)
        write_table(con, "stg_calendar", calendar_frame(start, end))
        models = run_models(con)
        write_table(con, "dq_checks", clean.report.checks_frame())
        write_table(con, "dq_row_counts", clean.report.counts_frame())
        write_table(
            con,
            "pipeline_runs",
            pd.DataFrame(
                [{"finished_at": datetime.now(UTC).replace(tzinfo=None), "models": len(models)}]
            ),
        )
    return models


def query(con: duckdb.DuckDBPyConnection, sql: str, params: list | None = None) -> pd.DataFrame:
    return con.execute(sql, params or []).df()
