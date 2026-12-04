"""Deteção de dias anómalos por loja.

Cada dia é comparado com o mesmo dia da semana nas seis semanas anteriores.
Para quedas usa-se o número de encomendas e a probabilidade de Poisson de
observar tão poucas; para picos usa-se a receita, que é onde uma venda
invulgar aparece. Feriados e épocas de pico conhecidas (Black Friday, Natal)
ficam de fora: são diferentes, mas não são surpresa.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import poisson

WINDOW_WEEKS = 6
MIN_HISTORY_WEEKS = 4
MIN_EXPECTED_ORDERS = 12
P_LOW = 1e-6
MAX_DROP_RATIO = 0.35
SPIKE_RATIO = 4.0


def _expected(values: pd.Series) -> pd.Series:
    """Mediana do mesmo dia da semana nas semanas anteriores (sem o próprio dia)."""
    lagged = pd.concat([values.shift(7 * w) for w in range(1, WINDOW_WEEKS + 1)], axis=1)
    enough = lagged.notna().sum(axis=1) >= MIN_HISTORY_WEEKS
    return lagged.median(axis=1).where(enough)


def detect(daily: pd.DataFrame, calendar: pd.DataFrame) -> pd.DataFrame:
    """daily: date, store_id, channel, orders, net_amount (uma linha por loja e dia com vendas).
    calendar: date, is_holiday, is_store_closed, is_black_friday_week, days_to_christmas."""
    cal = calendar.set_index("date")
    found = []
    for store_id, frame in daily.groupby("store_id"):
        channel = frame["channel"].iat[0]
        frame = frame.set_index("date").sort_index()
        idx = pd.date_range(frame.index.min(), frame.index.max(), freq="D")
        s = frame.reindex(idx)[["orders", "net_amount"]].fillna(0.0)
        c = cal.reindex(idx)

        skip = c["is_holiday"].to_numpy(dtype=bool)
        if channel == "Loja":
            skip = skip | c["is_store_closed"].to_numpy(dtype=bool)
        peak = c["is_black_friday_week"].to_numpy(dtype=bool) | (
            c["days_to_christmas"].between(0, 21).to_numpy()
        )
        # feriados, picos sazonais e dias sem vendas não servem de referência
        not_reference = pd.Series(skip | peak, index=idx) | (s["orders"] == 0)
        s_hist = s.mask(not_reference, np.nan)

        exp_orders = _expected(s_hist["orders"])
        exp_revenue = _expected(s_hist["net_amount"])

        p_low = poisson.cdf(s["orders"], exp_orders.fillna(0))
        low = (
            (exp_orders >= MIN_EXPECTED_ORDERS)
            & (p_low < P_LOW)
            & (s["orders"] <= MAX_DROP_RATIO * exp_orders)
        )
        high = (
            (s["net_amount"] >= SPIKE_RATIO * exp_revenue)
            & (exp_orders >= MIN_EXPECTED_ORDERS)
            & ~peak
        )
        flagged = (low | high) & ~skip

        for day in idx[flagged.to_numpy()]:
            actual = float(s.at[day, "net_amount"])
            expected = float(exp_revenue.at[day])
            found.append(
                {
                    "date": day,
                    "store_id": store_id,
                    "direction": "Abaixo" if bool(low.at[day]) else "Acima",
                    "orders": int(s.at[day, "orders"]),
                    "expected_orders": float(exp_orders.at[day]),
                    "net_amount": actual,
                    "expected_net_amount": expected,
                    "deviation_pct": actual / expected - 1 if expected else np.nan,
                }
            )
    columns = [
        "date",
        "store_id",
        "direction",
        "orders",
        "expected_orders",
        "net_amount",
        "expected_net_amount",
        "deviation_pct",
    ]
    return pd.DataFrame(found, columns=columns).sort_values(["date", "store_id"], ignore_index=True)
