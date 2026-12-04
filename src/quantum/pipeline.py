"""Orquestra as etapas: gerar, limpar, carregar, modelar, exportar."""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager

import pandas as pd

from quantum import clean, export, generate, warehouse
from quantum.config import FORECAST_HORIZON_DAYS, Paths
from quantum.ml import anomalies, forecast, segmentation

log = logging.getLogger("quantum")


@contextmanager
def step(name: str) -> Iterator[None]:
    started = time.perf_counter()
    log.info("%s...", name)
    yield
    log.info("%s concluído em %.1fs", name, time.perf_counter() - started)


def generate_raw(paths: Paths) -> None:
    with step("Gerar dados de origem"):
        generate.write_raw(generate.generate(), paths.raw)


def train_models(con, horizon: int = FORECAST_HORIZON_DAYS) -> None:
    with step("Previsão de receita"):
        daily = warehouse.query(
            con, "SELECT date, sum(net_amount) AS net_amount FROM mart_daily_sales GROUP BY date"
        )
        series = daily.set_index(pd.to_datetime(daily["date"]))["net_amount"].sort_index()
        result = forecast.run(series, horizon)
        warehouse.write_table(con, "ml_forecast", result.forecast)
        warehouse.write_table(con, "ml_forecast_backtest", result.backtest)
        warehouse.write_table(con, "ml_forecast_metrics", result.metrics)

    with step("Segmentação de clientes"):
        rfm = warehouse.query(con, "SELECT * FROM mart_customer_rfm")
        seg = segmentation.run(rfm)
        warehouse.write_table(con, "ml_customer_segments", seg.customers)
        warehouse.write_table(con, "ml_segment_profile", seg.profile)
        warehouse.write_table(con, "ml_segment_k", seg.k_scores)

    with step("Deteção de anomalias"):
        daily_store = warehouse.query(
            con,
            """
            SELECT f.order_date AS date, f.store_id, s.channel,
                   count(DISTINCT f.order_id) AS orders,
                   sum(f.net_amount)          AS net_amount
            FROM fct_sales f
            JOIN dim_store s USING (store_id)
            GROUP BY ALL
            """,
        )
        daily_store["date"] = pd.to_datetime(daily_store["date"])
        cal = warehouse.query(
            con,
            """
            SELECT date, is_holiday, is_black_friday_week,
                   (month = 12 AND extract(day FROM date) = 25)
                   OR (month = 1 AND extract(day FROM date) = 1) AS is_store_closed,
                   date_diff('day', date, make_date(year, 12, 25)) AS days_to_christmas
            FROM dim_date
            """,
        )
        cal["date"] = pd.to_datetime(cal["date"])
        warehouse.write_table(con, "ml_anomalies", anomalies.detect(daily_store, cal))


def run(paths: Paths, regenerate: bool = False) -> None:
    paths.ensure()
    if regenerate or not (paths.raw / "orders.csv").exists():
        generate_raw(paths)

    with step("Ler e limpar"):
        data = clean.clean_all(clean.read_raw(paths.raw))

    # tudo é construído num ficheiro temporário e só substitui o atual no fim,
    # para o dashboard nunca ler um warehouse incompleto
    building = paths.warehouse.with_suffix(".building")
    with step("Carregar warehouse e correr modelos SQL"):
        models = warehouse.build(data, building)
        log.info("Modelos SQL: %s", ", ".join(models))

    with warehouse.connect(building) as con:
        train_models(con)
        with step("Exportar para Power BI"):
            export.export_powerbi(con, paths.powerbi)

    building.replace(paths.warehouse)
    log.info("Warehouse pronto em %s", paths.warehouse)
