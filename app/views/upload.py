import plotly.graph_objects as go
import streamlit as st

from common import SERIES, chart, num, page_header, pct
from quantum.profiling import UploadError, numeric_values, profile, read_csv

page_header(
    "Analisar ficheiro",
    "Carrega um CSV para ver a estrutura, os tipos de cada coluna e os problemas mais comuns.",
)
st.caption(
    "O ficheiro é processado em memória e não é guardado. Separador detetado automaticamente; "
    "aceita UTF-8 e Latin-1, decimais com vírgula e datas em AAAA-MM-DD ou DD/MM/AAAA."
)


@st.cache_data(show_spinner="A ler o ficheiro…", max_entries=4)
def analyse(data: bytes):
    """Lê e perfila o CSV uma vez por ficheiro; mudar a coluna do histograma já não relê tudo."""
    frame = read_csv(data)
    return frame, *profile(frame)


uploaded = st.file_uploader("Ficheiro CSV", type=["csv"])
if uploaded is None:
    st.info(
        "Experimenta com um dos ficheiros de origem do projeto, por exemplo "
        "`data/raw/order_items.csv`."
    )
    st.stop()

try:
    frame, summary, columns = analyse(uploaded.getvalue())
except UploadError as exc:
    st.error(str(exc))
    st.stop()

cols = st.columns(4)
cols[0].metric("Linhas", num(summary["rows"]), border=True)
cols[1].metric("Colunas", summary["columns"], border=True)
cols[2].metric("Linhas duplicadas", num(summary["duplicate_rows"]), border=True)
cells = summary["rows"] * summary["columns"]
cols[3].metric("Células vazias", pct(summary["missing_cells"] / cells), border=True)

st.subheader("Colunas")
st.dataframe(
    columns,
    hide_index=True,
    width="stretch",
    column_config={
        "coluna": "Coluna",
        "tipo": "Tipo",
        "em_falta": st.column_config.NumberColumn("Vazias", format="localized"),
        "em_falta_pct": st.column_config.ProgressColumn(
            "% vazias", format="percent", min_value=0, max_value=1
        ),
        "distintos": st.column_config.NumberColumn("Valores distintos", format="localized"),
        "exemplo": "Exemplo",
        "mínimo": "Mínimo",
        "máximo": "Máximo",
    },
)

numeric = columns.loc[columns["tipo"] == "número", "coluna"].tolist()
if numeric:
    st.subheader("Distribuição")
    column = st.selectbox("Coluna numérica", numeric)
    values = numeric_values(frame, column)
    fig = go.Figure(
        go.Histogram(
            x=values,
            nbinsx=40,
            marker=dict(color=SERIES[0], line=dict(color="#ffffff", width=1)),
            hovertemplate="%{x}<br>%{y} linhas<extra></extra>",
        )
    )
    fig.update_layout(title=column, showlegend=False, bargap=0.02)
    fig.update_yaxes(title="Linhas")
    chart(fig, 300)

st.subheader("Primeiras linhas")
st.dataframe(frame.head(50), width="stretch", hide_index=True)
