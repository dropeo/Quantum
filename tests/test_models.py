from datetime import date

import numpy as np
import pandas as pd
import pytest

from quantum.calendar import calendar_frame
from quantum.ml import anomalies, forecast, segmentation

# --------------------------------------------------------------------------- previsão


def synthetic_revenue(days: int = 1100, seed: int = 1) -> pd.Series:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2022-01-01", periods=days, freq="D")
    t = np.arange(days) / 365.25
    weekly = np.array([0.85, 0.9, 0.95, 1.0, 1.1, 1.35, 0.85])[idx.day_of_week]
    yearly = 1 + 0.25 * np.sin(2 * np.pi * (idx.day_of_year - 80) / 365.25)
    values = 10_000 * (1.15**t) * weekly * yearly * rng.lognormal(0, 0.08, days)
    return pd.Series(values, index=idx)


def test_wape():
    assert forecast.wape(np.array([100.0, 100.0]), np.array([90.0, 120.0])) == pytest.approx(0.15)


def test_forecast_beats_naive_baselines():
    result = forecast.run(synthetic_revenue(), horizon=90)
    wape = result.metrics.set_index("method")["wape"]
    assert wape["Modelo"] < wape.drop("Modelo").min()
    assert wape["Modelo"] < 0.12


def test_forecast_shape_and_interval():
    series = synthetic_revenue()
    result = forecast.run(series, horizon=60)
    fc = result.forecast
    assert len(fc) == 60
    assert fc["date"].min() == series.index.max() + pd.Timedelta(days=1)
    assert (fc["lower"] <= fc["forecast"]).all()
    assert (fc["forecast"] <= fc["upper"]).all()
    assert (fc["lower"] >= 0).all()


def test_forecast_extrapolates_growth():
    series = synthetic_revenue()
    result = forecast.run(series, horizon=90)
    last_year = series.iloc[-365:-275].sum()
    assert result.forecast["forecast"].sum() > last_year


# --------------------------------------------------------------------------- segmentação


def synthetic_rfm(seed: int = 3) -> tuple[pd.DataFrame, dict[str, str]]:
    rng = np.random.default_rng(seed)
    groups = {
        # recência, frequência, valor por compra
        "Campeões": (10, 40, 110),
        "Leais": (120, 12, 95),
        "Ocasionais": (15, 3, 80),
        "Inativos": (400, 2, 70),
    }
    rows, truth = [], {}
    n = 0
    for name, (rec, freq, value) in groups.items():
        for _ in range(250):
            n += 1
            cid = f"C{n:05d}"
            f = max(1, int(rng.normal(freq, freq * 0.15)))
            rows.append(
                {
                    "customer_id": cid,
                    "recency_days": max(0, int(rng.normal(rec, rec * 0.2))),
                    "frequency": f,
                    "monetary": f * rng.normal(value, 8),
                }
            )
            truth[cid] = name
    return pd.DataFrame(rows), truth


def test_segments_are_named_by_profile():
    rfm, truth = synthetic_rfm()
    result = segmentation.run(rfm)
    predicted = dict(zip(result.customers["customer_id"], result.customers["segment"], strict=True))
    accuracy = np.mean([predicted[c] == truth[c] for c in truth])
    assert accuracy > 0.95


def test_segment_profile_is_complete():
    rfm, _ = synthetic_rfm()
    result = segmentation.run(rfm)
    assert result.profile["segment"].tolist() == segmentation.SEGMENT_ORDER
    assert result.profile["customer_share"].sum() == pytest.approx(1.0)
    assert result.profile["revenue_share"].sum() == pytest.approx(1.0)
    assert result.k_scores["k"].tolist() == list(range(2, 8))


# --------------------------------------------------------------------------- anomalias


def store_days(seed: int = 5, lam: float = 40.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2025-01-06", "2025-06-29", freq="D")
    orders = rng.poisson(lam, len(idx)).astype(float)
    revenue = orders * rng.normal(80, 5, len(idx))
    frame = pd.DataFrame(
        {"date": idx, "store_id": "S01", "channel": "Loja", "orders": orders, "net_amount": revenue}
    )
    cal = calendar_frame(idx.min().date(), idx.max().date())
    return frame, cal


def test_detects_outage_and_spike_only():
    frame, cal = store_days()
    outage, spike = pd.Timestamp("2025-03-12"), pd.Timestamp("2025-05-07")
    frame.loc[frame["date"] == outage, ["orders", "net_amount"]] = [3, 240.0]
    frame.loc[frame["date"] == spike, "net_amount"] += 20_000
    found = anomalies.detect(frame, cal)
    assert set(found["date"]) == {outage, spike}
    assert found.set_index("date").loc[outage, "direction"] == "Abaixo"
    assert found.set_index("date").loc[spike, "direction"] == "Acima"


def test_closed_days_are_detected_as_anomalies():
    frame, cal = store_days()
    closed = pd.date_range("2025-04-07", "2025-04-13")
    frame = frame[~frame["date"].isin(closed)]  # loja sem vendas: dias em falta
    found = anomalies.detect(frame, cal)
    assert set(closed) <= set(found["date"])


def test_holidays_are_ignored():
    frame, cal = store_days()
    holiday = pd.Timestamp("2025-04-25")
    frame.loc[frame["date"] == holiday, ["orders", "net_amount"]] = [2, 150.0]
    assert anomalies.detect(frame, cal).empty


def test_quiet_store_produces_no_alerts():
    frame, cal = store_days(seed=11)
    assert anomalies.detect(frame, cal).empty


def test_real_events_are_found(pipeline_paths):
    import duckdb

    con = duckdb.connect(str(pipeline_paths.warehouse), read_only=True)
    found = con.execute("SELECT date, store_id FROM ml_anomalies").df()
    con.close()
    braga = found[(found["store_id"] == "S03")]["date"].dt.date
    closure = pd.date_range("2025-02-10", "2025-03-02").date
    assert set(closure) <= set(braga)
    assert ((found["store_id"] == "S05") & (found["date"].dt.date == date(2024, 8, 14))).any()
    # na janela de teste há 22 dias de eventos reais; tolera-se muito pouco ruído
    assert len(found) <= 25
