"""Tempo de berço de um navio que ainda vai chegar, em cada berço do porto."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from comum import NATUREZAS, modelo, n, pct, relatorio, tabela, tempo
from estilo import AZUL, MAGENTA, grafico, numeros, topo
from fila.consulta import CONTEINER, completar_com_estado, montar, opcoes
from fila.modelo import prever

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
p, med = tabela("perfil"), relatorio("consulta")
estado = {k: tabela(f"estado_{k}") for k in ("berco_merc", "porto_merc", "berco_nat", "porto_nat", "merc", "nat")}

topo("Prever um navio", "Diga o porto, a carga e a quantidade. O aplicativo prevê quantas horas o navio vai ocupar cada berço que já recebeu essa carga.")

portos = p.groupby("cod_porto").agg(porto=("porto", "first"), uf=("uf", "first"), n=("n", "sum")).sort_values("porto")
rotulo = {c: f"{x.porto} ({x.uf})" for c, x in portos.iterrows()}
a = st.columns([1.5, 1.4, 1.6], vertical_alignment="bottom")
cod = a[0].selectbox("Porto ou terminal", list(portos.index), index=list(portos.index).index("BRPNG"), format_func=rotulo.get, key="pv_porto")
do_porto = p[p.cod_porto == cod]
nats = do_porto.groupby("natureza").n.sum().sort_values(ascending=False).index.tolist()
nat = a[1].selectbox("Tipo de carga", nats, format_func=NATUREZAS.get, key="pv_nat")
mercs = do_porto[do_porto.natureza == nat].groupby("nome_merc").n.sum().sort_values(ascending=False).index.tolist()
merc = a[2].selectbox("Mercadoria", mercs, key="pv_merc")
x = do_porto[(do_porto.natureza == nat) & (do_porto.nome_merc == merc)]
b = st.columns([1.5, 1.4, 1.6], vertical_alignment="bottom")
sentidos = x.groupby("sentido").n.sum().sort_values(ascending=False).index.tolist()
sentido = b[0].selectbox("Operação principal", sentidos, format_func={"embarque": "Embarque", "desembarque": "Desembarque"}.get, key="pv_sentido")
ops = opcoes(p, cod, nat, merc, sentido)
caixa = nat == CONTEINER
usual = float(np.average(ops.caixas_mediana.fillna(0) if caixa else ops.t_mediana, weights=ops.n))
passo = 50 if caixa else 500
q = b[1].number_input("Contêineres (unidades)" if caixa else "Toneladas", passo, 500_000, max(passo, int(round(usual / passo) * passo)), step=passo, key=f"pv_q_{cod}_{nat}_{merc}_{sentido}")
mes = b[2].selectbox("Mês da chegada", range(1, 13), index=5, format_func=lambda m: MESES[m - 1].capitalize(), key="pv_mes")

lim = ops.caixas_max.fillna(0) if caixa else ops.t_max
grande = ops[q > 1.1 * lim]
ops = ops[q <= 1.1 * lim]
if ops.empty:
    st.warning(f"Nenhum berço desse porto recebeu tanto dessa carga de uma vez. O maior registro é de {n(lim.max())} {'contêineres' if caixa else 'toneladas'}. Diminua a quantidade.", icon=":material/scale:")
    st.stop()
d = completar_com_estado(estado, montar(ops, q, pd.Timestamp(2025 if mes >= 6 else 2026, mes, 15, 12)))
r = pd.concat([d[["berco", "nome_berco", "terminal", "n", "regra_tempo"]], prever(modelo(), d)], axis=1).sort_values("centro").reset_index(drop=True)
m = r.iloc[0]
unid = "contêineres" if caixa else "toneladas"
numeros([
    ("Berço mais rápido para essa carga", str(m.nome_berco), str(m.terminal)),
    ("Tempo previsto no berço", tempo(m.centro), f"{n(q / m.centro)} {unid} por hora, em média", True),
    ("Faixa provável", f"{n(m.baixo)} a {n(m.alto)} h", "8 em cada 10 navios ficam dentro da faixa"),
])
st.subheader("Previsão em cada berço")
v = r.head(20).iloc[::-1]
nomes = [f"{a} · {b[:28]}{'…' if len(b) > 28 else ''}" for a, b in zip(v.nome_berco.astype(str), v.terminal.astype(str))]
fig = go.Figure()
fig.add_scatter(x=v.centro, y=nomes, mode="markers", name="Previsão e faixa de 80%", marker=dict(size=13, color=MAGENTA, line=dict(color="#fff", width=2)),
                error_x=dict(type="data", symmetric=False, array=v.alto - v.centro, arrayminus=v.centro - v.baixo, color=MAGENTA, thickness=2.5, width=0), customdata=np.c_[v.baixo, v.alto, v.n],
                hovertemplate="<b>%{y}</b><br>Previsão: %{x:.0f} h<br>Faixa: %{customdata[0]:.0f} a %{customdata[1]:.0f} h<br>Navios parecidos desde dez. 2022: %{customdata[2]:.0f}<extra></extra>")
fig.add_scatter(x=v.regra_tempo, y=nomes, mode="markers", name="Tempo habitual, sem olhar a quantidade", marker=dict(size=11, color=AZUL, symbol="diamond", line=dict(color="#fff", width=2)), hovertemplate="Tempo habitual: %{x:.0f} h<extra></extra>")
fig.update_xaxes(title="horas no berço", rangemode="tozero")
fig.update_yaxes(showgrid=False, type="category")
grafico(fig, 130 + 38 * len(v), "bercos")
with st.expander("Ver os números em tabela"):
    st.dataframe(pd.DataFrame({"Berço": r.nome_berco, "Terminal": r.terminal, "Previsão (h)": r.centro.round(), "Mínimo provável (h)": r.baixo.round(), "Máximo provável (h)": r.alto.round(), "Tempo habitual (h)": r.regra_tempo.round(), "Navios parecidos": r.n}), hide_index=True, width="stretch")
if len(grande):
    st.write("Ficaram de fora, por nunca terem recebido tanto dessa carga de uma vez: " + ", ".join(grande.nome_berco.astype(str)) + ".")
st.write(f"Com só esses dados, o erro medido em {n(med['escalas'])} navios foi de {pct(med['erro'], 1)}, contra {pct(med['erro_regra'], 1)} da conta de toneladas pelo ritmo habitual. "
         "O aplicativo não verifica calado, comprimento do navio nem equipamento: confirme se o berço serve.")
