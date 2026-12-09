"""Peças partilhadas pelas páginas: dados, tema dos gráficos e formatação."""

from __future__ import annotations

from datetime import date, timedelta

import duckdb
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from quantum.config import data_paths

# Paleta categórica validada para daltonismo (ordem fixa; nunca reciclada).
SERIES = ["#14284b", "#a8844b", "#5f7f6e", "#8a94a6", "#7a4f5a", "#2f7d5b", "#4a6fa5", "#b4453a"]
SEQUENTIAL = ["#e8ecf3", "#c5cfdf", "#9cacc6", "#7389ab", "#4c668f", "#2c4570", "#14284b"]
CRITICAL = "#b4453a"
GOOD = "#2f7d5b"
INK = "#1b2433"
INK_2 = "#6b7280"
GRID = "#ebe6dc"
AXIS = "#d6cfc1"

CATEGORY_COLORS = {
    "Eletrónica": SERIES[0],
    "Casa": SERIES[1],
    "Desporto": SERIES[2],
    "Moda": SERIES[3],
    "Livros": SERIES[4],
    "Beleza": SERIES[5],
}

pio.templates["quantum"] = go.layout.Template(
    layout=go.Layout(
        font=dict(family='system-ui, -apple-system, "Segoe UI", sans-serif', size=13, color=INK),
        colorway=SERIES,
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        margin=dict(l=8, r=8, t=36, b=8),
        title=dict(font=dict(size=15, color=INK), x=0, xanchor="left", y=0.98),
        xaxis=dict(
            showgrid=False,
            linecolor=AXIS,
            ticks="outside",
            tickcolor=AXIS,
            tickfont=dict(color=INK_2),
            title=dict(font=dict(color=INK_2)),
        ),
        yaxis=dict(
            gridcolor=GRID,
            zeroline=False,
            linecolor=AXIS,
            tickfont=dict(color=INK_2),
            title=dict(font=dict(color=INK_2)),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.0,
            xanchor="right",
            x=1,
            font=dict(color=INK_2),
            title=dict(text=""),
        ),
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=GRID, font=dict(color=INK)),
        separators=", ",
        bargap=0.3,
    )
)
pio.templates.default = "quantum"

PLOTLY_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}

WEEKDAYS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


# --------------------------------------------------------------------------- dados


def warehouse_path():
    return data_paths().warehouse


def warehouse_version() -> float:
    path = warehouse_path()
    return path.stat().st_mtime if path.exists() else 0.0


@st.cache_resource
def _connection(version: float) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(warehouse_path()), read_only=True)


def query(sql: str, params: list | None = None) -> pd.DataFrame:
    """Cada consulta usa o seu cursor; o cache muda quando o warehouse é reconstruído."""
    values = [list(p) if isinstance(p, tuple) else p for p in (params or [])]
    cursor = _connection(warehouse_version()).cursor()
    try:
        return cursor.execute(sql, values).df()
    finally:
        cursor.close()


# max_entries limita a memória: cada combinação de filtros gera uma entrada nova no cache
@st.cache_data(show_spinner=False, max_entries=256)
def cached(sql: str, version: float, params: tuple = ()) -> pd.DataFrame:
    return query(sql, list(params))


def load(sql: str, params: tuple = ()) -> pd.DataFrame:
    return cached(sql, warehouse_version(), params)


def date_bounds() -> tuple[date, date]:
    row = load("SELECT min(order_date) AS lo, max(order_date) AS hi FROM fct_sales")
    return row["lo"].iat[0].date(), row["hi"].iat[0].date()


# --------------------------------------------------------------------------- filtros

PERIODS = ["Últimos 12 meses", "Ano até à data", "Últimos 90 dias", "Todo o histórico"]


def period_range(choice: str, first: date, last: date) -> tuple[date, date]:
    if choice == "Últimos 12 meses":
        return max(first, last - timedelta(days=364)), last
    if choice == "Ano até à data":
        return date(last.year, 1, 1), last
    if choice == "Últimos 90 dias":
        return last - timedelta(days=89), last
    return first, last


def previous_year(start: date, end: date) -> tuple[date, date]:
    return start - timedelta(days=364), end - timedelta(days=364)


def filters_row(key: str = "f") -> dict:
    first, last = date_bounds()
    stores = load("SELECT store_id, name FROM dim_store ORDER BY store_id")
    categories = load("SELECT DISTINCT category FROM dim_product ORDER BY category")["category"]

    c1, c2, c3 = st.columns([1, 2, 2])
    period = c1.selectbox("Período", PERIODS, key=f"{key}_period")
    chosen_stores = c2.multiselect(
        "Lojas", stores["name"].tolist(), placeholder="Todas as lojas", key=f"{key}_stores"
    )
    chosen_cats = c3.multiselect(
        "Categorias", categories.tolist(), placeholder="Todas as categorias", key=f"{key}_cats"
    )
    start, end = period_range(period, first, last)
    store_ids = stores.loc[stores["name"].isin(chosen_stores), "store_id"].tolist()
    return {
        "period": period,
        "start": start,
        "end": end,
        "stores": store_ids or stores["store_id"].tolist(),
        "categories": chosen_cats or categories.tolist(),
        "first": first,
        "last": last,
    }


# --------------------------------------------------------------------------- formatação


def _group(value: float, decimals: int) -> str:
    text = f"{value:,.{decimals}f}"
    return text.replace(",", " ").replace(".", ",")


def eur(value: float, decimals: int = 0) -> str:
    if value is None or pd.isna(value):
        return "–"
    if abs(value) >= 1_000_000:
        return f"{_group(value / 1_000_000, 2)} M€"
    return f"{_group(value, decimals)} €"


def num(value: float, decimals: int = 0) -> str:
    return "–" if value is None or pd.isna(value) else _group(value, decimals)


def pct(value: float, decimals: int = 1, signed: bool = False) -> str:
    if value is None or pd.isna(value):
        return "–"
    sign = "+" if signed and value > 0 else ""
    return f"{sign}{_group(value * 100, decimals)} %"


def change(current: float, previous: float) -> float | None:
    if previous in (0, None) or pd.isna(previous):
        return None
    return current / previous - 1


def page_header(title: str, subtitle: str) -> None:
    st.title(title)
    st.caption(subtitle)


def chart(fig: go.Figure, height: int = 340) -> None:
    fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)


def require_warehouse() -> None:
    if not warehouse_path().exists():
        st.warning(
            "Ainda não há dados. Corre o pipeline com `python -m quantum run` "
            "(ou `docker compose up`, que o corre automaticamente)."
        )
        st.stop()
