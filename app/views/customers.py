import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import (
    INK_2,
    SEQUENTIAL,
    SERIES,
    chart,
    eur,
    load,
    num,
    page_header,
    pct,
    require_warehouse,
)

require_warehouse()
page_header(
    "Clientes",
    "Segmentação por recência, frequência e valor (RFM) e retenção por coorte.",
)

profile = load("SELECT * FROM ml_segment_profile")
rfm = load("SELECT recency_days, frequency, monetary FROM mart_customer_rfm")
share_identified = load(
    """
    SELECT sum(net_amount) FILTER (WHERE customer_id IS NOT NULL) / sum(net_amount) AS s
    FROM fct_sales
    """
)["s"].iat[0]

cols = st.columns(4)
cols[0].metric("Clientes com compras", num(len(rfm)), border=True)
cols[1].metric("Compraram nos últimos 90 dias", num((rfm["recency_days"] <= 90).sum()), border=True)
cols[2].metric("Compraram mais de uma vez", pct((rfm["frequency"] > 1).mean()), border=True)
cols[3].metric(
    "Receita de clientes identificados",
    pct(share_identified),
    border=True,
    help="O resto são vendas em loja sem cartão de cliente.",
)

st.subheader("Segmentos")
cards = st.columns(len(profile))
for col, (_, seg) in zip(cards, profile.iterrows(), strict=True):
    with col.container(border=True):
        st.markdown(f"**{seg['segment']}**")
        st.markdown(
            f"<span style='font-size:1.6rem;font-weight:600'>{num(seg['customers'])}</span>"
            f"<span style='color:{INK_2}'> clientes</span>",
            unsafe_allow_html=True,
        )
        st.caption(
            f"{pct(seg['revenue_share'])} da receita de clientes · "
            f"última compra há {num(seg['median_recency_days'])} dias (mediana) · "
            f"{num(seg['median_frequency'])} compras · {eur(seg['avg_monetary'])} em média"
        )
        st.write(seg["description"])
        st.markdown(
            f"<span style='color:{INK_2}'>Ação sugerida: {seg['action']}</span>",
            unsafe_allow_html=True,
        )

left, right = st.columns([2, 3])
with left:
    fig = go.Figure()
    fig.add_bar(
        name="Clientes",
        x=profile["segment"],
        y=profile["customer_share"],
        marker=dict(color=SERIES[0], cornerradius=4),
        text=[pct(v, 0) for v in profile["customer_share"]],
        textposition="outside",
        textfont=dict(color=INK_2),
        hovertemplate="%{x}: %{y:.1%} dos clientes<extra></extra>",
    )
    fig.add_bar(
        name="Receita",
        x=profile["segment"],
        y=profile["revenue_share"],
        marker=dict(color=SERIES[1], cornerradius=4),
        text=[pct(v, 0) for v in profile["revenue_share"]],
        textposition="outside",
        textfont=dict(color=INK_2),
        hovertemplate="%{x}: %{y:.1%} da receita<extra></extra>",
    )
    fig.update_layout(title="Peso de cada segmento", barmode="group", bargroupgap=0.08)
    fig.update_yaxes(
        tickformat=".0%",
        range=[0, max(profile["revenue_share"].max(), profile["customer_share"].max()) * 1.2],
    )
    chart(fig, 360)

with right:
    cohorts = load("SELECT * FROM mart_cohorts WHERE months_since_first <= 12")
    cohorts["cohort_month"] = pd.to_datetime(cohorts["cohort_month"])
    recent = sorted(cohorts["cohort_month"].unique())[-18:]
    grid = (
        cohorts[cohorts["cohort_month"].isin(recent)]
        .pivot_table(index="cohort_month", columns="months_since_first", values="retention")
        .reindex(columns=range(1, 13))
    )
    sizes = (
        cohorts[cohorts["cohort_month"].isin(recent)].groupby("cohort_month")["cohort_size"].first()
    )
    labels = [f"{d:%m/%Y} ({sizes[d]})" for d in grid.index]
    fig = go.Figure(
        go.Heatmap(
            z=grid.values,
            x=[f"M{m}" for m in grid.columns],
            y=labels,
            colorscale=[[i / (len(SEQUENTIAL) - 1), c] for i, c in enumerate(SEQUENTIAL)],
            zmin=0,
            xgap=2,
            ygap=2,
            colorbar=dict(tickformat=".0%", thickness=10),
            hovertemplate="Coorte %{y}<br>%{x}: %{z:.1%} voltaram a comprar<extra></extra>",
        )
    )
    fig.update_layout(title="Retenção por coorte (mês da primeira compra)")
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    chart(fig, 360)
st.caption(
    "Cada linha é o grupo de clientes que comprou pela primeira vez nesse mês (entre parêntesis, "
    "quantos eram). M1 é a percentagem que voltou a comprar no mês seguinte, M2 dois meses "
    "depois, e assim por diante."
)

with st.expander("Como os segmentos foram calculados"):
    st.markdown(
        """
Para cada cliente calcula-se a **recência** (dias desde a última compra), a **frequência**
(número de encomendas) e o **valor** (total gasto). As três variáveis passam por logaritmo,
porque são muito assimétricas, e são normalizadas antes do k-means.

O número de grupos foi fixado em quatro: é o que dá segmentos com leitura de negócio e tem
uma silhueta próxima da melhor (dois grupos separam melhor, mas só dizem "bons" e "maus"
clientes). Os nomes são atribuídos pelo perfil de cada grupo, não pela ordem do algoritmo.
        """
    )
    k = load("SELECT * FROM ml_segment_k ORDER BY k")
    fig = go.Figure(
        go.Scatter(
            x=k["k"],
            y=k["silhouette"],
            mode="lines+markers",
            line=dict(color=SERIES[0], width=2),
            marker=dict(size=9),
            hovertemplate="k = %{x}<br>Silhueta %{y:.3f}<extra></extra>",
        )
    )
    chosen = k[k["k"] == 4]
    fig.add_scatter(
        x=chosen["k"],
        y=chosen["silhouette"],
        mode="markers+text",
        text=["escolhido"],
        textposition="top center",
        textfont=dict(color=INK_2),
        marker=dict(size=14, color="rgba(0,0,0,0)", line=dict(color=SERIES[0], width=2)),
        hoverinfo="skip",
        showlegend=False,
    )
    fig.update_layout(title="Silhueta por número de grupos", showlegend=False)
    fig.update_xaxes(title="Número de grupos (k)", dtick=1)
    fig.update_yaxes(title="Silhueta")
    chart(fig, 280)
