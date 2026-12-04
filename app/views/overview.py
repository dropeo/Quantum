import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import (
    AXIS,
    CATEGORY_COLORS,
    INK_2,
    MONTHS,
    SEQUENTIAL,
    SERIES,
    WEEKDAYS,
    change,
    chart,
    eur,
    filters_row,
    load,
    num,
    page_header,
    pct,
    previous_year,
    require_warehouse,
)

require_warehouse()
page_header("Visão geral", "Vendas, margem e clientes de todas as lojas e da loja online.")
f = filters_row("overview")
prev_start, prev_end = previous_year(f["start"], f["end"])

KPI_SQL = """
SELECT
    coalesce(sum(s.net_amount), 0)                     AS net,
    coalesce(sum(s.margin_amount), 0)                  AS margin,
    count(DISTINCT s.order_id)                         AS orders,
    coalesce(sum(s.quantity), 0)                       AS units,
    count(DISTINCT s.customer_id)                      AS customers
FROM fct_sales s
JOIN dim_product p USING (product_id)
WHERE s.order_date BETWEEN ? AND ?
  AND list_contains(?, s.store_id)
  AND list_contains(?, p.category)
"""


def kpis(start, end) -> pd.Series:
    params = (start, end, tuple(f["stores"]), tuple(f["categories"]))
    return load(KPI_SQL, params).iloc[0]


now, before = kpis(f["start"], f["end"]), kpis(prev_start, prev_end)
ticket_now = now["net"] / now["orders"] if now["orders"] else 0
ticket_before = before["net"] / before["orders"] if before["orders"] else 0
margin_now = now["margin"] / now["net"] if now["net"] else 0
margin_before = before["margin"] / before["net"] if before["net"] else 0
has_previous = before["orders"] > 0


def delta(cur, prev):
    if not has_previous:
        return None
    value = change(cur, prev)
    return None if value is None else pct(value, signed=True)


cols = st.columns(5)
cols[0].metric("Receita líquida", eur(now["net"]), delta(now["net"], before["net"]), border=True)
cols[1].metric(
    "Margem bruta",
    pct(margin_now),
    f"{(margin_now - margin_before) * 100:+.1f}".replace(".", ",") + " p.p."
    if has_previous
    else None,
    border=True,
)
cols[2].metric(
    "Encomendas", num(now["orders"]), delta(now["orders"], before["orders"]), border=True
)
cols[3].metric("Ticket médio", eur(ticket_now, 2), delta(ticket_now, ticket_before), border=True)
cols[4].metric(
    "Clientes identificados",
    num(now["customers"]),
    delta(now["customers"], before["customers"]),
    border=True,
)
st.caption(
    f"{f['start']:%d/%m/%Y} a {f['end']:%d/%m/%Y}. "
    + (
        "Variação face ao mesmo período do ano anterior."
        if has_previous
        else "Sem período anterior comparável."
    )
)

daily = load(
    """
    SELECT m.date, m.store_id, m.category, m.net_amount, m.margin_amount, m.orders
    FROM mart_daily_sales m
    """
)
daily["date"] = pd.to_datetime(daily["date"])
mask = daily["store_id"].isin(f["stores"]) & daily["category"].isin(f["categories"])
sel = daily[mask]
in_period = sel[(sel["date"] >= pd.Timestamp(f["start"])) & (sel["date"] <= pd.Timestamp(f["end"]))]

# ------------------------------------------------------------------ evolução mensal
left, right = st.columns([3, 2])
with left:
    monthly = sel.set_index("date")["net_amount"].resample("MS").sum()
    last_month = pd.Timestamp(f["end"]).to_period("M").to_timestamp()
    first_month = pd.Timestamp(f["start"]).to_period("M").to_timestamp()
    current = monthly[first_month:last_month]
    shifted = monthly.copy()
    shifted.index = shifted.index + pd.DateOffset(years=1)
    previous = shifted.reindex(current.index)

    fig = go.Figure()
    fig.add_scatter(
        x=previous.index,
        y=previous.values,
        name="Ano anterior",
        mode="lines",
        line=dict(color=AXIS, width=2, dash="dot"),
        hovertemplate="%{y:,.0f} €<extra>Ano anterior</extra>",
    )
    fig.add_scatter(
        x=current.index,
        y=current.values,
        name="Período",
        mode="lines+markers",
        line=dict(color=SERIES[0], width=2),
        marker=dict(size=8),
        hovertemplate="%{y:,.0f} €<extra>Período</extra>",
    )
    fig.update_layout(title="Receita mensal", hovermode="x unified")
    fig.update_xaxes(tickformat="%m/%Y")
    fig.update_yaxes(ticksuffix=" €", tickformat=",.0f")
    chart(fig)

with right:
    by_cat = in_period.groupby("category")[["net_amount", "margin_amount"]].sum()
    by_cat = by_cat.sort_values("net_amount")
    by_cat["margin_pct"] = by_cat["margin_amount"] / by_cat["net_amount"]
    fig = go.Figure(
        go.Bar(
            x=by_cat["net_amount"],
            y=by_cat.index,
            orientation="h",
            marker=dict(
                color=[CATEGORY_COLORS[c] for c in by_cat.index],
                cornerradius=4,
                line=dict(color="#ffffff", width=2),
            ),
            text=[eur(v) for v in by_cat["net_amount"]],
            textposition="outside",
            textfont=dict(color=INK_2),
            cliponaxis=False,
            customdata=by_cat["margin_pct"],
            hovertemplate="%{y}<br>%{x:,.0f} €<br>Margem %{customdata:.1%}<extra></extra>",
        )
    )
    fig.update_layout(title="Receita por categoria", showlegend=False)
    fig.update_xaxes(visible=False, range=[0, by_cat["net_amount"].max() * 1.25])
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
    chart(fig)

# ------------------------------------------------------------------ lojas e padrão semanal
left, right = st.columns([2, 3])
with left:
    stores = load("SELECT store_id, name, channel FROM dim_store")
    by_store = (
        in_period.groupby("store_id")["net_amount"]
        .sum()
        .rename("net")
        .reset_index()
        .merge(stores, on="store_id")
        .sort_values("net")
    )
    fig = go.Figure(
        go.Bar(
            x=by_store["net"],
            y=by_store["name"],
            orientation="h",
            marker=dict(color=SERIES[0], cornerradius=4),
            text=[eur(v) for v in by_store["net"]],
            textposition="outside",
            textfont=dict(color=INK_2),
            cliponaxis=False,
            hovertemplate="%{y}<br>%{x:,.0f} €<extra></extra>",
        )
    )
    fig.update_layout(title="Receita por loja", showlegend=False)
    fig.update_xaxes(visible=False, range=[0, by_store["net"].max() * 1.3 if len(by_store) else 1])
    chart(fig)

with right:
    per_day = in_period.groupby("date")["net_amount"].sum().reset_index()
    per_day["weekday"] = per_day["date"].dt.day_of_week
    per_day["month"] = per_day["date"].dt.month
    grid = per_day.pivot_table(
        index="weekday", columns="month", values="net_amount", aggfunc="mean"
    )
    grid = grid.reindex(index=range(7), columns=range(1, 13))
    fig = go.Figure(
        go.Heatmap(
            z=grid.values,
            x=MONTHS,
            y=WEEKDAYS,
            colorscale=[[i / (len(SEQUENTIAL) - 1), c] for i, c in enumerate(SEQUENTIAL)],
            xgap=2,
            ygap=2,
            colorbar=dict(title="", ticksuffix=" €", thickness=10),
            hovertemplate="%{y}, %{x}<br>Média %{z:,.0f} € por dia<extra></extra>",
        )
    )
    fig.update_layout(title="Receita média por dia da semana e mês")
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    chart(fig)

# ------------------------------------------------------------------ produtos
st.subheader("Produtos com mais receita no período")
top = load(
    """
    SELECT p.name AS produto, p.category AS categoria,
           sum(s.quantity) AS unidades,
           sum(s.net_amount) AS receita,
           100 * sum(s.margin_amount) / sum(s.net_amount) AS margem,
           avg(s.discount_pct) AS desconto_medio
    FROM fct_sales s JOIN dim_product p USING (product_id)
    WHERE s.order_date BETWEEN ? AND ?
      AND list_contains(?, s.store_id) AND list_contains(?, p.category)
    GROUP BY ALL ORDER BY receita DESC LIMIT 10
    """,
    (f["start"], f["end"], tuple(f["stores"]), tuple(f["categories"])),
)
st.dataframe(
    top,
    hide_index=True,
    width="stretch",
    column_config={
        "produto": "Produto",
        "categoria": "Categoria",
        "unidades": st.column_config.NumberColumn("Unidades", format="localized"),
        "receita": st.column_config.ProgressColumn(
            "Receita", format="euro", min_value=0, max_value=float(top["receita"].max() or 1)
        ),
        "margem": st.column_config.NumberColumn("Margem", format="%.1f %%"),
        "desconto_medio": st.column_config.NumberColumn("Desconto médio", format="%.1f %%"),
    },
)
