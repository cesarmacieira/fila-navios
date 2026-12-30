"""O que foi medido: erro da previsão e efeito da ordem sugerida."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from comum import NATUREZAS, n, pct, relatorio, tabela
from estilo import AZUL, LINHA, MAGENTA, grafico, nota, numeros, topo

av, sim = relatorio("avaliacao")["teste"], relatorio("simulacao")
g, ic, s = av["geral"], av["ic95"], sim["geral"]
topo("Resultados", f"Tudo foi medido em {n(g['escalas'])} navios que atracaram de janeiro de 2024 a maio de 2025, depois do período usado para treinar o modelo.")
numeros([
    ("Erro do tempo de berço previsto", pct(g["modelo"]["erro"], 1), f"intervalo de 95%: {pct(ic['modelo'][0], 1)} a {pct(ic['modelo'][1], 1)}", True),
    ("Erro da conta de toneladas pelo ritmo habitual", pct(g["regra_ritmo"]["erro"], 1), "a melhor das duas regras simples"),
    ("Navios dentro da faixa provável", pct(g["faixa"]), "a faixa foi feita para conter 80%"),
    ("Queda da espera média na simulação", pct(s["ganho"]["queda"]), f"intervalo de 95%: {pct(s['ganho']['ic95'][0])} a {pct(s['ganho']['ic95'][1])}"),
])
aba1, aba2 = st.tabs(["Tempo de berço", "Fila simulada"])
with aba1:
    st.subheader("Erro por tipo de carga")
    st.write("O erro é a soma das diferenças entre o previsto e o ocorrido, dividida pelo total de horas ocorridas. Quanto menor, melhor.")
    x = av["por_natureza"]
    fig = go.Figure()
    for nome, k, cor in (("Modelo", "modelo", MAGENTA), ("Toneladas pelo ritmo habitual", "regra_ritmo", AZUL), ("Tempo habitual", "regra_tempo", "#b7791f")):
        v = [100 * z[k]["erro"] for z in x.values()]
        fig.add_bar(x=[NATUREZAS[c] for c in x], y=v, name=nome, marker=dict(color=cor, line=dict(color="#fff", width=2)), text=[n(i, 0) for i in v], textposition="outside", hovertemplate="%{x}<br>" + nome + ": %{y:.1f}%<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.3)
    fig.update_yaxes(title="erro (%)", range=[0, 1.15 * max(100 * z["regra_tempo"]["erro"] for z in x.values())])
    fig.update_xaxes(showgrid=False)
    grafico(fig, 370, "natureza")
    e, d = st.columns(2, gap="medium")
    with e.container(border=True, height="stretch"):
        st.subheader("Previsto e ocorrido")
        a = tabela("amostra_teste")
        fig = go.Figure(go.Scattergl(x=a.centro, y=a.horas_berco, mode="markers", marker=dict(size=5, color=MAGENTA, opacity=0.22), hovertemplate="Previsto: %{x:.0f} h<br>Ocorrido: %{y:.0f} h<extra></extra>", showlegend=False))
        fig.add_scatter(x=[3, 720], y=[3, 720], mode="lines", line=dict(color="#1b2a33", width=1.5, dash="dash"), hoverinfo="skip", showlegend=False)
        marcas = dict(type="log", tickvals=[5, 10, 20, 50, 100, 200, 500], range=[np.log10(3), np.log10(720)])
        fig.update_xaxes(title="horas previstas", **marcas)
        fig.update_yaxes(title="horas ocorridas", **marcas)
        grafico(fig, 430, "dispersao")
        st.caption("Amostra de 4.000 navios do teste, em escala logarítmica. Na linha tracejada, a previsão é exata.")
    with d.container(border=True, height="stretch"):
        st.subheader("Erro por porto")
        t = pd.DataFrame([{"Porto": k, "Navios": z["escalas"], "Modelo (%)": round(100 * z["modelo"]["erro"], 1), "Ritmo habitual (%)": round(100 * z["regra_ritmo"]["erro"], 1), "Tempo habitual (%)": round(100 * z["regra_tempo"]["erro"], 1)} for k, z in av["por_porto"].items()])
        um = st.column_config.NumberColumn(format="localized", step=0.1)
        st.dataframe(t, hide_index=True, width="stretch", height=430, column_config={c: um for c in t.columns if "%" in c} | {"Navios": st.column_config.NumberColumn(format="localized")})
        st.caption(f"{len(t)} portos e terminais com pelo menos 200 navios no teste. Clique no título de uma coluna para ordenar.")
with aba2:
    st.subheader("Espera média por porto na simulação")
    st.write(f"A fila de 12 portos foi refeita com {n(s['navios'])} navios, fora os de contêiner, que têm janela marcada. As duas ordens receberam os mesmos navios, na mesma hora.")
    r = sorted(sim["portos"].items(), key=lambda z: z[1]["chegada"]["media"])
    fig = go.Figure()
    for k, z in r:
        fig.add_scatter(x=[z["chegada"]["media"], z["sugerida"]["media"]], y=[k, k], mode="lines", line=dict(color=LINHA, width=4), hoverinfo="skip", showlegend=False)
    for nome, c, cor, simb in (("Ordem de chegada", "chegada", AZUL, "diamond"), ("Ordem sugerida", "sugerida", MAGENTA, "circle")):
        fig.add_scatter(x=[z[c]["media"] for _, z in r], y=[k for k, _ in r], mode="markers", name=nome, marker=dict(size=13, color=cor, symbol=simb, line=dict(color="#fff", width=2)), hovertemplate="%{y}<br>" + nome + ": %{x:.0f} h<extra></extra>")
    fig.update_xaxes(title="espera média (h)", rangemode="tozero")
    fig.update_yaxes(showgrid=False)
    grafico(fig, 480, "portos")
    st.subheader("Mês a mês")
    m = tabela("simulacao_mensal")
    porto = st.selectbox("Porto", [k for k, _ in reversed(r)], key="mes_porto", width=320)
    x = m[m.porto == porto]
    fig = go.Figure()
    for nome, c, cor, tr in (("Ordem de chegada", "chegada", AZUL, "dot"), ("Ordem sugerida", "sugerida", MAGENTA, "solid")):
        fig.add_scatter(x=pd.to_datetime(x.mes, format="%Y-%m"), y=x[c], mode="lines+markers", name=nome, line=dict(color=cor, width=2.5, dash=tr), marker=dict(size=8, line=dict(color="#fff", width=2)), hovertemplate=nome + ": %{y:.0f} h<extra></extra>")
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(tickformat="%m/%Y", hoverformat="%m/%Y", showgrid=False)
    fig.update_yaxes(title="espera média (h)", rangemode="tozero")
    grafico(fig, 330, "meses")
    with st.expander("Ver os números em tabela"):
        st.dataframe(pd.DataFrame([{"Porto": k, "Navios": z["navios"], "Chegada (h)": z["chegada"]["media"], "Sugerida (h)": z["sugerida"]["media"], "Queda (%)": 100 * z["ganho"]["queda"], "Meses melhores (%)": 100 * z["ganho"]["meses_melhores"],
                                    "Maior espera, chegada (h)": z["chegada"]["maior"], "Maior espera, sugerida (h)": z["sugerida"]["maior"]} for k, z in reversed(r)]), hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="%.0f") for c in ("Chegada (h)", "Sugerida (h)", "Queda (%)", "Meses melhores (%)", "Maior espera, chegada (h)", "Maior espera, sugerida (h)")})
    nota("Leia com cuidado.", f"O ganho é de simulação. A espera registrada nos portos é bem maior que a simulada, porque também depende de carga pronta, maré, contrato e prioridade, que não estão nos dados. "
         f"Na ordem sugerida, {pct(s['esperam_mais'])} dos navios esperam mais do que na ordem de chegada, e {pct(s['esperam_mais_de_5_dias_a_mais'])} esperam mais de 5 dias a mais.")
