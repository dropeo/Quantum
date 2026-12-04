"""Previsão da receita diária.

Dois passos: uma tendência linear em escala logarítmica (as árvores não
extrapolam crescimento) e um gradient boosting sobre os resíduos com
variáveis de calendário. O modelo é avaliado num período de teste contra
duas referências simples; se não as bater, não vale a pena usá-lo.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

from quantum.calendar import calendar_frame

FEATURES = [
    "weekday",
    "month",
    "day_of_year",
    "sin1",
    "cos1",
    "sin2",
    "cos2",
    "is_holiday",
    "is_store_closed",
    "is_sales_season",
    "is_black_friday_week",
    "is_black_friday",
    "christmas_ramp",
]


def features(dates: pd.DatetimeIndex) -> pd.DataFrame:
    cal = calendar_frame(dates.min().date(), dates.max().date()).set_index("date")
    cal = cal.reindex(dates)
    doy = dates.day_of_year.to_numpy()
    angle = 2 * np.pi * doy / 365.25
    bf = cal["is_black_friday_week"].to_numpy() & (dates.day_of_week == 4) & (dates.month == 11)
    dtc = cal["days_to_christmas"].to_numpy()
    return pd.DataFrame(
        {
            "weekday": dates.day_of_week,
            "month": dates.month,
            "day_of_year": doy,
            "sin1": np.sin(angle),
            "cos1": np.cos(angle),
            "sin2": np.sin(2 * angle),
            "cos2": np.cos(2 * angle),
            "is_holiday": cal["is_holiday"].to_numpy().astype(int),
            "is_store_closed": cal["is_store_closed"].to_numpy().astype(int),
            "is_sales_season": cal["is_sales_season"].to_numpy().astype(int),
            "is_black_friday_week": cal["is_black_friday_week"].to_numpy().astype(int),
            "is_black_friday": bf.astype(int),
            "christmas_ramp": np.where((dtc >= 0) & (dtc <= 21), 21 - dtc, 0),
        },
        index=dates,
    )


@dataclass
class RevenueForecaster:
    seed: int = 0

    def fit(self, series: pd.Series) -> RevenueForecaster:
        series = series.asfreq("D", fill_value=0.0)
        self.origin_ = series.index.min()
        y = np.log1p(series.to_numpy())
        t = self._t(series.index)
        X = features(series.index)
        normal = X["is_store_closed"].to_numpy() == 0
        self.trend_ = LinearRegression().fit(t[normal], y[normal])
        resid = y - self.trend_.predict(t)
        self.model_ = HistGradientBoostingRegressor(
            max_iter=400,
            learning_rate=0.05,
            max_leaf_nodes=15,
            l2_regularization=1.0,
            random_state=self.seed,
        ).fit(X[FEATURES], resid)
        return self

    def predict_log(self, dates: pd.DatetimeIndex) -> np.ndarray:
        return self.trend_.predict(self._t(dates)) + self.model_.predict(features(dates)[FEATURES])

    def predict(self, dates: pd.DatetimeIndex) -> np.ndarray:
        return np.expm1(self.predict_log(dates)).clip(min=0)

    def _t(self, dates: pd.DatetimeIndex) -> np.ndarray:
        return ((dates - self.origin_).days.to_numpy() / 365.25).reshape(-1, 1)


def wape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Erro absoluto em percentagem do total. Não explode em dias de receita zero."""
    return float(np.abs(actual - predicted).sum() / np.abs(actual).sum())


def baselines(history: pd.Series, dates: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    full = history.asfreq("D", fill_value=0.0)
    last_year = full.reindex(dates - pd.Timedelta(days=364)).to_numpy()
    recent = full.iloc[-28:]
    by_weekday = recent.groupby(recent.index.day_of_week).mean()
    last_weeks = by_weekday.reindex(dates.day_of_week).to_numpy()
    return {"Mesmo dia há 52 semanas": last_year, "Média das últimas 4 semanas": last_weeks}


@dataclass
class ForecastResult:
    forecast: pd.DataFrame  # date, forecast, lower, upper
    backtest: pd.DataFrame  # date, actual, model + baselines
    metrics: pd.DataFrame  # method, wape, bias


def run(series: pd.Series, horizon: int, seed: int = 0) -> ForecastResult:
    series = series.asfreq("D", fill_value=0.0)
    train, test = series.iloc[:-horizon], series.iloc[-horizon:]

    model = RevenueForecaster(seed).fit(train)
    test_pred = model.predict(test.index)
    refs = baselines(train, test.index)

    backtest = pd.DataFrame({"date": test.index, "actual": test.to_numpy(), "Modelo": test_pred})
    for name, values in refs.items():
        backtest[name] = values

    metrics = pd.DataFrame(
        [
            {
                "method": name,
                "wape": wape(test.to_numpy(), backtest[name].to_numpy()),
                "bias": float(backtest[name].sum() / test.sum() - 1),
            }
            for name in ["Modelo", *refs]
        ]
    )

    # intervalo de 80%: quantis do erro (em escala log) observado no período de teste,
    # ignorando os dias em que as lojas estão fechadas
    open_days = features(test.index)["is_store_closed"].to_numpy() == 0
    log_err = np.log1p(test.to_numpy()) - model.predict_log(test.index)
    lo, hi = np.quantile(log_err[open_days], [0.1, 0.9])

    final = RevenueForecaster(seed).fit(series)
    future = pd.date_range(series.index.max() + pd.Timedelta(days=1), periods=horizon, freq="D")
    centre = final.predict_log(future)
    forecast = pd.DataFrame(
        {
            "date": future,
            "forecast": np.expm1(centre).clip(min=0),
            "lower": np.expm1(centre + lo).clip(min=0),
            "upper": np.expm1(centre + hi).clip(min=0),
        }
    )
    return ForecastResult(forecast, backtest, metrics)
