import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import (
    AXIS,
    CRITICAL,
    INK_2,
    SERIES,
    WEEKDAYS,
    chart,
    load,
    page_header,
    require_warehouse,
)

require_warehouse()
page_header(
    "Anomalias",
    "Dias em que uma loja vendeu muito menos ou muito mais do que o habitual.",
)

found = load(
    """
    SELECT a.*, s.name AS store
    FROM ml_anomalies a JOIN dim_store s USING (store_id)
    ORDER BY a.date DESC
    """
)
found["date"] = pd.to_datetime(found["date"])

if found.empty:
    st.success("Nenhum dia anómalo encontrado.")
    st.stop()

# dias seguidos na mesma loja contam como um só episódio
ordered = found.sort_values(["store_id", "date"])
new_episode = (ordered["store_id"] != ordered["store_id"].shift()) | (
    ordered["date"].diff() != pd.Timedelta(days=1)
)
episodes = (
    ordered.assign(episode=new_episode.cumsum())
    .groupby("episode")
    .agg(
        store=("store", "first"),
        start=("date", "min"),
        end=("date", "max"),
        direction=("direction", "first"),
        days=("date", "size"),
    )
)

cols = st.columns(3)
cols[0].metric("Dias assinalados", len(found), border=True)
cols[1].metric(
    "Episódios",
    len(episodes),
    border=True,
    help="Dias seguidos na mesma loja contam como um episódio.",
)
cols[2].metric("Lojas afetadas", found["store"].nunique(), border=True)

stores = found["store"].value_counts().index.tolist()  # mais dias assinalados primeiro
store = st.selectbox("Loja", stores)
store_id = found.loc[found["store"] == store, "store_id"].iat[0]
series = load(
    "SELECT order_date AS date, sum(net_amount) AS net FROM fct_sales "
    "WHERE store_id = ? GROUP BY 1 ORDER BY 1",
    (store_id,),
)
series["date"] = pd.to_datetime(series["date"])
marks = found[found["store_id"] == store_id]

# janela de 120 dias à volta do episódio mais recente desta loja
centre = marks["date"].max()
lo, hi = centre - pd.Timedelta(days=75), centre + pd.Timedelta(days=45)
series = series.set_index("date").reindex(pd.date_range(lo, hi), fill_value=0)["net"]
series = series[
    series.index <= pd.Timestamp(load("SELECT max(order_date) d FROM fct_sales")["d"].iat[0])
]
marks = marks[(marks["date"] >= lo) & (marks["date"] <= hi)]

fig = go.Figure()
fig.add_scatter(
    x=series.index,
    y=series.values,
    name="Receita diária",
    mode="lines",
    line=dict(color=SERIES[0], width=1.5),
    hovertemplate="%{x|%d/%m/%Y}<br>%{y:,.0f} €<extra></extra>",
)
fig.add_scatter(
    x=marks["date"],
    y=marks["expected_net_amount"],
    name="Esperado",
    mode="markers",
    marker=dict(symbol="line-ew", size=14, line=dict(color=INK_2, width=2)),
    hovertemplate="Esperado %{y:,.0f} €<extra></extra>",
)
fig.add_scatter(
    x=marks["date"],
    y=marks["net_amount"],
    name="Anomalia",
    mode="markers",
    marker=dict(size=10, color=CRITICAL, symbol="diamond", line=dict(color="#ffffff", width=2)),
    hovertemplate="%{x|%d/%m/%Y}<br>Real %{y:,.0f} €<extra>Anomalia</extra>",
)
fig.update_layout(title=f"{store}: receita diária", hovermode="closest")
fig.update_yaxes(ticksuffix=" €", tickformat=",.0f", rangemode="tozero")
fig.update_xaxes(tickformat="%d/%m/%Y", linecolor=AXIS)
chart(fig, 360)

table = found.assign(
    dia=found["date"].dt.day_of_week.map(dict(enumerate(WEEKDAYS))),
    data=found["date"].dt.date,
)[
    [
        "data",
        "dia",
        "store",
        "direction",
        "orders",
        "expected_orders",
        "net_amount",
        "expected_net_amount",
        "deviation_pct",
    ]
]
table["deviation_pct"] = table["deviation_pct"] * 100
st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    column_config={
        "data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
        "dia": "Dia",
        "store": "Loja",
        "direction": "Sentido",
        "orders": st.column_config.NumberColumn("Encomendas"),
        "expected_orders": st.column_config.NumberColumn("Esperadas", format="%.0f"),
        "net_amount": st.column_config.NumberColumn("Receita", format="euro"),
        "expected_net_amount": st.column_config.NumberColumn("Receita esperada", format="euro"),
        "deviation_pct": st.column_config.NumberColumn("Desvio", format="%+.0f %%"),
    },
)

with st.expander("Como funciona a deteção"):
    st.markdown(
        """
Cada dia é comparado com a mediana do mesmo dia da semana nas seis semanas anteriores.

- **Quedas:** com base no número de encomendas. Se a probabilidade de Poisson de ver tão
  poucas encomendas for inferior a uma em um milhão, e o valor ficar abaixo de 35 % do
  esperado, o dia é assinalado.
- **Picos:** com base na receita, porque é aí que aparece uma venda invulgar. O dia é
  assinalado quando a receita é mais de quatro vezes a esperada.

Feriados, a semana da Black Friday e as três semanas antes do Natal ficam de fora: são dias
diferentes, mas não são surpresa. Também não contam como referência, para não inflacionar
o valor esperado dos dias seguintes.
        """
    )
