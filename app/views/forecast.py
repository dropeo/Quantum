import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import AXIS, SERIES, change, chart, eur, load, page_header, pct, require_warehouse

require_warehouse()
page_header(
    "Previsão de receita",
    "Receita diária prevista para os próximos 90 dias, com intervalo de 80 %.",
)

history = load("SELECT date, sum(net_amount) AS net FROM mart_daily_sales GROUP BY date")
history["date"] = pd.to_datetime(history["date"])
history = history.set_index("date")["net"].sort_index()
fc = load("SELECT * FROM ml_forecast ORDER BY date")
fc["date"] = pd.to_datetime(fc["date"])
metrics = load("SELECT * FROM ml_forecast_metrics")
backtest = load("SELECT * FROM ml_forecast_backtest ORDER BY date")
backtest["date"] = pd.to_datetime(backtest["date"])


def window(days: int) -> tuple[float, float, float, float]:
    part = fc.head(days)
    start, end = part["date"].min(), part["date"].max()
    last_year = history[start - pd.Timedelta(days=364) : end - pd.Timedelta(days=364)].sum()
    return part["forecast"].sum(), part["lower"].sum(), part["upper"].sum(), last_year


cols = st.columns(3)
for col, days in zip(cols[:2], (30, 90), strict=True):
    total, lo, hi, last_year = window(days)
    col.metric(
        f"Próximos {days} dias",
        eur(total),
        pct(change(total, last_year), signed=True),
        border=True,
        help=f"Intervalo: {eur(lo)} a {eur(hi)}. Variação face aos mesmos dias do ano anterior.",
    )
model_wape = metrics.loc[metrics["method"] == "Modelo", "wape"].iat[0]
best_ref = metrics.loc[metrics["method"] != "Modelo", "wape"].min()
cols[2].metric(
    "Erro no período de teste",
    pct(model_wape),
    f"{(model_wape - best_ref) * 100:+.1f}".replace(".", ",") + " p.p. face à melhor referência",
    delta_color="inverse",
    border=True,
    help="WAPE: soma dos erros absolutos a dividir pela receita total do período.",
)

recent = history[history.index >= history.index.max() - pd.Timedelta(days=270)]
fig = go.Figure()
fig.add_scatter(
    x=pd.concat([fc["date"], fc["date"][::-1]]),
    y=pd.concat([fc["upper"], fc["lower"][::-1]]),
    fill="toself",
    fillcolor="rgba(37,125,224,0.15)",
    line=dict(width=0),
    name="Intervalo de 80 %",
    hoverinfo="skip",
)
fig.add_scatter(
    x=recent.index,
    y=recent.values,
    name="Real",
    mode="lines",
    line=dict(color=AXIS, width=1.5),
    hovertemplate="%{y:,.0f} €<extra>Real</extra>",
)
fig.add_scatter(
    x=fc["date"],
    y=fc["forecast"],
    name="Previsão",
    mode="lines",
    line=dict(color=SERIES[0], width=2),
    customdata=fc[["lower", "upper"]],
    hovertemplate="%{y:,.0f} € (%{customdata[0]:,.0f} a %{customdata[1]:,.0f})"
    "<extra>Previsão</extra>",
)
fig.update_layout(title="Receita diária: últimos meses e previsão", hovermode="x unified")
fig.update_yaxes(ticksuffix=" €", tickformat=",.0f")
fig.update_xaxes(tickformat="%d/%m/%Y")
chart(fig, 400)

st.subheader("Avaliação")
left, right = st.columns([2, 3])
with left:
    st.markdown(
        f"""
O modelo foi treinado sem os últimos {len(backtest)} dias e depois comparado com o que
realmente aconteceu nesse período, ao lado de duas previsões ingénuas que qualquer pessoa
faria numa folha de cálculo. Um modelo só vale a pena se bater estas referências.
        """
    )
    table = metrics.assign(wape=metrics["wape"] * 100, bias=metrics["bias"] * 100).rename(
        columns={"method": "Método", "wape": "Erro (WAPE)", "bias": "Enviesamento"}
    )
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "Erro (WAPE)": st.column_config.NumberColumn(format="%.1f %%"),
            "Enviesamento": st.column_config.NumberColumn(
                format="%+.1f %%", help="Positivo: a previsão ficou acima do real."
            ),
        },
    )
    st.caption(
        "Tendência linear em escala logarítmica + gradient boosting sobre os resíduos, com dia "
        "da semana, sazonalidade anual, feriados, saldos, Black Friday e aproximação do Natal."
    )
with right:
    fig = go.Figure()
    fig.add_scatter(
        x=backtest["date"],
        y=backtest["actual"],
        name="Real",
        mode="lines",
        line=dict(color=AXIS, width=1.5),
        hovertemplate="%{y:,.0f} €<extra>Real</extra>",
    )
    fig.add_scatter(
        x=backtest["date"],
        y=backtest["Modelo"],
        name="Modelo",
        mode="lines",
        line=dict(color=SERIES[0], width=2),
        hovertemplate="%{y:,.0f} €<extra>Modelo</extra>",
    )
    fig.add_scatter(
        x=backtest["date"],
        y=backtest["Mesmo dia há 52 semanas"],
        name="Mesmo dia há 52 semanas",
        mode="lines",
        line=dict(color=SERIES[1], width=1.5, dash="dot"),
        hovertemplate="%{y:,.0f} €<extra>Há 52 semanas</extra>",
    )
    fig.update_layout(title="Período de teste", hovermode="x unified")
    fig.update_yaxes(ticksuffix=" €", tickformat=",.0f")
    fig.update_xaxes(tickformat="%d/%m")
    chart(fig, 340)
