"""Exporta o modelo em estrela para Parquet, pronto a importar no Power BI."""

from __future__ import annotations

from pathlib import Path

import duckdb

POWERBI_TABLES = [
    "dim_date",
    "dim_store",
    "dim_product",
    "dim_customer",
    "fct_sales",
    "ml_customer_segments",
    "ml_forecast",
]


def export_powerbi(con: duckdb.DuckDBPyConnection, directory: Path) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for table in POWERBI_TABLES:
        target = directory / f"{table}.parquet"
        con.execute(f"COPY {table} TO '{target.as_posix()}' (FORMAT parquet)")
        written.append(target)
    return written
