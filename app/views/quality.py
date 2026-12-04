import pandas as pd
import streamlit as st

from common import load, num, page_header, require_warehouse

require_warehouse()
page_header(
    "Qualidade dos dados",
    "O que foi encontrado e corrigido nos ficheiros de origem na última execução do pipeline.",
)

counts = load("SELECT * FROM dq_row_counts")
checks = load("SELECT * FROM dq_checks")
run = load("SELECT * FROM pipeline_runs")
fixed = checks[checks["rows"] > 0]

TABLES = {
    "stores": "Lojas",
    "products": "Produtos",
    "customers": "Clientes",
    "orders": "Encomendas",
    "order_items": "Linhas de encomenda",
}

cols = st.columns(4)
cols[0].metric("Linhas lidas", num(counts["raw"].sum()), border=True)
cols[1].metric("Linhas válidas", num(counts["clean"].sum()), border=True)
cols[2].metric("Regras verificadas", len(checks), border=True)
cols[3].metric(
    "Problemas corrigidos",
    num(fixed["rows"].sum()),
    border=True,
    help="Soma das linhas afetadas por cada regra. Uma linha pode contar em mais de uma regra.",
)
finished = pd.Timestamp(run["finished_at"].iat[0])
st.caption(f"Última execução: {finished:%d/%m/%Y %H:%M} UTC.")

st.subheader("Linhas por tabela")
left, right = st.columns([3, 2])
with left:
    view = counts.assign(
        tabela=counts["table"].map(TABLES),
        removidas=counts["raw"] - counts["clean"],
    )[["tabela", "raw", "clean", "removidas"]]
    st.dataframe(
        view,
        hide_index=True,
        width="stretch",
        column_config={
            "tabela": "Tabela",
            "raw": st.column_config.NumberColumn("Origem", format="localized"),
            "clean": st.column_config.NumberColumn("Depois da limpeza", format="localized"),
            "removidas": st.column_config.NumberColumn("Removidas", format="localized"),
        },
    )
with right:
    st.markdown(
        """
Nada é corrigido em silêncio: cada regra de limpeza regista quantas linhas afetou e o que
fez. Linhas que não se podem corrigir com segurança (quantidades impossíveis, encomendas que
não existem) são removidas; as restantes são corrigidas e mantidas.
        """
    )

st.subheader("Regras aplicadas")
show_all = st.toggle("Mostrar também regras sem ocorrências")
data = checks if show_all else fixed
data = data.assign(table=data["table"].map(TABLES)).sort_values("rows", ascending=False)
st.dataframe(
    data[["rule", "table", "rows", "action"]],
    hide_index=True,
    width="stretch",
    height=(len(data) + 1) * 35 + 3,
    column_config={
        "rule": "Problema",
        "table": "Tabela",
        "rows": st.column_config.NumberColumn("Linhas", format="localized"),
        "action": "O que foi feito",
    },
)
