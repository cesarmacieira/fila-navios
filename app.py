"""App do piloto: tempo de berço previsto e ordem de atracação sugerida.

Rodar:  streamlit run app.py
"""
import streamlit as st

from estilo import CSS, MARCA, SIMBOLO, rodape

st.set_page_config(page_title="Fila de navios", page_icon=SIMBOLO, layout="wide")
st.html(CSS)
st.logo(MARCA, size="large")
paginas = [
    st.Page("paginas/fila_do_porto.py", title="Fila do porto", default=True),
    st.Page("paginas/prever_navio.py", title="Prever um navio"),
    st.Page("paginas/resultados.py", title="Resultados"),
    st.Page("paginas/como_funciona.py", title="Como funciona"),
    st.Page("paginas/documentacao.py", title="Documentação"),
]
st.navigation(paginas, position="top").run()
rodape()
