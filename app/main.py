import sys
from pathlib import Path

import streamlit as st

# permite correr com `streamlit run app/main.py` sem instalar o pacote
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

st.set_page_config(page_title="Quantum", page_icon=":material/insights:", layout="wide")

st.logo(str(Path(__file__).parent / "logo.svg"), size="large")

pages = {
    "Negócio": [
        st.Page(
            "views/overview.py", title="Visão geral", icon=":material/dashboard:", default=True
        ),
        st.Page("views/customers.py", title="Clientes", icon=":material/group:"),
        st.Page("views/forecast.py", title="Previsão", icon=":material/trending_up:"),
        st.Page("views/anomalies.py", title="Anomalias", icon=":material/warning:"),
    ],
    "Dados": [
        st.Page("views/quality.py", title="Qualidade dos dados", icon=":material/fact_check:"),
        st.Page("views/upload.py", title="Analisar ficheiro", icon=":material/upload_file:"),
    ],
}

st.navigation(pages).run()
