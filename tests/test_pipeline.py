import duckdb
import pandas as pd

from quantum.export import POWERBI_TABLES


def test_pipeline_writes_warehouse_and_exports(pipeline_paths):
    assert pipeline_paths.warehouse.exists()
    assert not pipeline_paths.warehouse.with_suffix(".building").exists()
    for table in POWERBI_TABLES:
        exported = pipeline_paths.powerbi / f"{table}.parquet"
        assert exported.exists(), table
        assert len(pd.read_parquet(exported)) > 0


def test_model_outputs_present(pipeline_paths):
    con = duckdb.connect(str(pipeline_paths.warehouse), read_only=True)
    try:
        for table in [
            "ml_forecast",
            "ml_forecast_backtest",
            "ml_forecast_metrics",
            "ml_customer_segments",
            "ml_segment_profile",
            "ml_anomalies",
        ]:
            assert con.execute(f"SELECT count(*) FROM {table}").fetchone()[0] > 0, table
        wape = dict(con.execute("SELECT method, wape FROM ml_forecast_metrics").fetchall())
        assert wape["Modelo"] < min(v for k, v in wape.items() if k != "Modelo")
    finally:
        con.close()


def test_fact_export_has_star_schema_keys(pipeline_paths):
    fact = pd.read_parquet(pipeline_paths.powerbi / "fct_sales.parquet")
    dates = pd.read_parquet(pipeline_paths.powerbi / "dim_date.parquet")
    products = pd.read_parquet(pipeline_paths.powerbi / "dim_product.parquet")
    assert fact["date_key"].isin(dates["date_key"]).all()
    assert fact["product_id"].isin(products["product_id"]).all()
