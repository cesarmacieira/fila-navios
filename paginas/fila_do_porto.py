"""Fila de um porto em um dia: quem está no berço, quem espera e em que ordem vale atracar."""
from datetime import date, time
from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from comum import NATUREZAS, n, pct, relatorio, tabela, tempo
from estilo import AZUL, MAGENTA, grafico, numeros, topo
from fila.painel import horas_por_berco, plano, situacao

navios, pares = tabela("fila_navios"), tabela("fila_pares")
sim = relatorio("simulacao")
PREPARO = sim["preparo_h"]
EXEMPLOS = {"Soja em Paranaguá": ("Paranaguá", date(2025, 3, 15)), "Fila longa em Itaqui": ("Itaqui", date(2024, 7, 10)), "Porto grande: Santos": ("Santos", date(2024, 9, 5)), "Porto menor: Imbituba": ("Imbituba", date(2024, 10, 20))}

topo("Fila de atracação", "Escolha um porto e um dia. O aplicativo mostra os navios que estavam esperando, prevê quanto tempo cada um vai ocupar o berço e sugere a ordem de entrada com menos espera.")

st.session_state.setdefault("porto", "Paranaguá")
st.session_state.setdefault("dia", date(2025, 3, 15))


def abrir_exemplo() -> None:
    if st.session_state.exemplo:
        st.session_state.porto, st.session_state.dia = EXEMPLOS[st.session_state.exemplo]


st.pills("Exemplos para começar", list(EXEMPLOS), key="exemplo", on_change=abrir_exemplo)
c = st.columns([2, 1.4, 1.2, 1.5, 1.7], vertical_alignment="bottom")
porto = c[0].selectbox("Porto", sorted(navios.porto.unique()), key="porto")
dia = c[1].date_input("Dia", key="dia", min_value=date(2024, 2, 1), max_value=date(2025, 5, 20), format="DD/MM/YYYY")
hora = c[2].selectbox("Hora", range(24), index=8, format_func=lambda h: f"{h:02d}h", key="hora")
teto = c[3].number_input("Espera máxima (dias)", 5, 60, sim["teto"] // 24, key="teto", help="Quem já espera mais do que isso passa para o começo da fila, por ordem de chegada.")
diaria = c[4].number_input("Dia de navio parado (US$ mil)", 0, 200, 20, key="diaria", help="Valor de partida, só para comparar as ordens. Use o do seu contrato. Dá para mudar por navio na aba “Editar a fila”.")
agora = pd.Timestamp.combine(dia, time(hora))

no_berco, fila = situacao(navios, porto, agora)
if fila.empty:
    st.info("Não havia navio esperando nesse porto, nesse dia e nessa hora. Escolha outro dia ou um dos exemplos.", icon=":material/anchor:")
    st.stop()
horas = horas_por_berco(pares, fila.id.tolist())
nomes = navios[navios.porto == porto].drop_duplicates("berco").set_index("berco").nome_berco
fila["carga"] = fila.nome_merc.astype(str)
fila["melhor"] = horas.min(axis=1).to_numpy()

resumo, mapa = st.container(), st.container()
aba_ordem, aba_tempo, aba_editar, aba_bercos = st.tabs(["Ordem sugerida", "Linha do tempo", "Editar a fila", "Berços ocupados"])

with aba_editar:
    st.write("Tire um navio que ainda não pode atracar, corrija as horas previstas, marque quem tem janela contratada ou mude o custo do dia parado. O plano muda na hora.")
    base = pd.DataFrame({"usar": True, "navio": fila.navio, "carga": fila.carga, "t": fila.t.round(), "chegou": fila.quando, "horas": fila.melhor.round(), "janela": fila.janela, "custo_dia": float(diaria)}).reset_index(drop=True)
    ed = st.data_editor(base, hide_index=True, width="stretch", height=min(38 + 35 * len(base), 460), key=f"ed_{porto}_{agora}_{diaria}", disabled=["navio", "carga", "t", "chegou"], column_config={
        "usar": st.column_config.CheckboxColumn("Na fila", width="small"), "navio": st.column_config.TextColumn("Navio", width="small"), "carga": "Carga principal",
        "t": st.column_config.NumberColumn("Toneladas", format="localized"), "chegou": st.column_config.DatetimeColumn("Chegou em", format="DD/MM/YYYY HH:mm"),
        "horas": st.column_config.NumberColumn("Horas no berço", min_value=2, max_value=720, step=1, required=True, help="Previsão no berço mais rápido para esse navio. Nos outros berços, a previsão muda na mesma proporção."),
        "janela": st.column_config.CheckboxColumn("Janela marcada", help="Entra na frente dos demais, como os navios de contêiner."),
        "custo_dia": st.column_config.NumberColumn("US$ mil por dia", min_value=0, max_value=500, step=1, required=True)})
usa = ed.usar.to_numpy(bool)
if not usa.any():
    resumo.warning("Deixe pelo menos um navio na fila, na aba “Editar a fila”.")
    st.stop()
f = fila[usa].assign(janela=ed.janela[usa].to_numpy(), custo_dia=ed.custo_dia[usa].to_numpy(float))
fator = np.where(ed.horas[usa] == base.horas[usa], 1.0, ed.horas[usa] / f.melhor.to_numpy())
h = horas[usa].mul(fator, axis=0).dropna(axis=1, how="all")


@st.cache_data(show_spinner=False, max_entries=200)
def planos(f: pd.DataFrame, h: pd.DataFrame, ocupados: pd.DataFrame, agora: pd.Timestamp, teto: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    return tuple(plano(f, h, ocupados, agora, ordem, teto, PREPARO) for ordem in ("chegada", "sugerida"))


chegada, sugerida = planos(f[["id", "navio", "quando", "janela", "custo_dia"]], h, no_berco[["berco", "saida_prevista"]], agora, teto)
ganho_h, ganho_usd = chegada.espera_h.sum() - sugerida.espera_h.sum(), chegada.custo.sum() - sugerida.custo.sum()
with resumo:
    muda = ganho_usd > 0.5 or ganho_h > 1
    numeros([
        (f"Navios esperando em {agora:%d/%m/%Y}, às {hora}h", n(len(f)), f"{n(f.t.sum() / 1e6, 1)} milhões de toneladas" if f.t.sum() >= 2e6 else f"{n(f.t.sum() / 1000)} mil toneladas"),
        ("Espera média, por ordem de chegada", tempo(chegada.espera_h.mean()), "a partir deste momento"),
        ("Espera média, na ordem sugerida", tempo(sugerida.espera_h.mean()), f"{pct(max(ganho_h, 0) / max(chegada.espera_h.sum(), 1e-9))} a menos" if ganho_h > 1 else "a ordem de chegada já é boa", True),
        ("Custo de espera evitado (previsto)", f"US$ {n(max(ganho_usd, 0))} mil", f"{n(max(ganho_h, 0) / 24, 1)} dias parados a menos"),
    ])


def cais() -> str:
    """Um berço por coluna: a terra embaixo, o navio atracado e, na água, os próximos na ordem sugerida."""
    info = f.set_index("id")
    ocup = no_berco.sort_values("saida_prevista").groupby(no_berco.berco.astype(str)).tail(1).set_index("berco")
    usados = sugerida.groupby("berco").espera_h.min().sort_values()
    ordem_bercos = sorted(usados.index, key=lambda b: str(nomes.get(b, b)))
    agua, meio, terra = [], [], []
    for b in ordem_bercos:
        proximos = sugerida[sugerida.berco == b].sort_values("espera_h", ascending=False)
        resto = proximos.iloc[:-4]                       # a tabela traz todos; o desenho mostra os quatro primeiros de cada berço
        barcos = [f'<div class="depois" title="{", ".join(resto.navio[::-1])}">e mais {len(resto)} depois</div>'] if len(resto) else []
        for r in proximos.iloc[-4:].itertuples():
            x = info.loc[r.id]
            dica = f"{r.navio}: {x.carga}, {n(x.t)} t. Chegou em {x.quando:%d/%m %H:%M}. Entra em {r.entra:%d/%m às %Hh} e ocupa o berço por {n(r.horas)} h."
            barcos.append(f'<div class="barco sug" title="{escape(dica)}"><b>{r.posicao}º · {r.navio}</b><span>{escape(x.carga)}</span><span>entra {r.entra:%d/%m} {r.entra.hour}h</span></div>')
        agua.append(f'<div class="agua">{"".join(barcos)}</div>')
        if b in ocup.index:
            o = ocup.loc[b]
            dica = f"{o.nome_merc}, {n(o.t)} t. Atracou em {o.atracacao:%d/%m %H:%M}. Saída prevista: {o.saida_prevista:%d/%m às %Hh}."
            meio.append(f'<div class="atracado"><div class="barco ocup" title="{escape(dica)}"><b>Atracado</b><span>{escape(str(o.nome_merc))}</span><span>sai {o.saida_prevista:%d/%m} {o.saida_prevista.hour}h</span></div></div>')
        else:
            meio.append('<div class="atracado"><div class="vazio">livre</div></div>')
        terra.append(f'<div class="terra"><b>{escape(str(nomes.get(b, b)))}</b>{len(proximos)} na fila</div>')
    return f'<div class="cais-rolagem" tabindex="0" role="region" aria-label="Berços e fila sugerida"><div class="cais" style="grid-template-columns:repeat({len(agua)},minmax(148px,1fr))">{"".join(agua + meio + terra)}</div></div>'


with mapa:
    st.subheader("O cais e a ordem sugerida")
    st.html(f'<div class="legenda"><span><i style="background:{MAGENTA}"></i>Esperando, com a posição na ordem sugerida</span><span><i style="background:#3b4f5a"></i>Atracado, com a saída prevista</span><span>Cada coluna é um berço. Quem está mais perto do cais entra primeiro.</span></div>' + cais())

junto = sugerida.merge(chegada[["id", "posicao", "entra", "espera_h", "berco"]], on="id", suffixes=("", "_c")).merge(f[["id", "carga", "t", "quando", "janela"]], on="id")
with aba_ordem:
    t = pd.DataFrame({"Posição": junto.posicao, "Navio": junto.navio, "Carga principal": junto.carga, "Toneladas": junto.t.round(), "Chegou em": junto.quando, "Berço": junto.berco.map(nomes), "Entra em": junto.entra,
                      "Horas no berço": junto.horas.round(), "Sai em": junto.sai, "Posição por chegada": junto.posicao_c, "Espera a mais ou a menos (h)": (junto.espera_h - junto.espera_h_c).round()})
    data = st.column_config.DatetimeColumn(format="DD/MM HH:mm")
    st.dataframe(t, hide_index=True, width="stretch", height=min(38 + 35 * len(t), 460), column_config={"Toneladas": st.column_config.NumberColumn(format="localized"), "Chegou em": data, "Entra em": data, "Sai em": data,
                 "Espera a mais ou a menos (h)": st.column_config.NumberColumn(format="%+d", help="Diferença para a ordem de chegada. Número negativo: o navio espera menos.")})
    piores = (junto.espera_h - junto.espera_h_c > 1).sum()
    st.write(f"Nesta ordem, {n((junto.espera_h - junto.espera_h_c < -1).sum())} navios esperam menos e {n(piores)} esperam mais do que na ordem de chegada. "
             "Se esperar mais não for aceitável para um deles, marque a janela ou diminua a espera máxima.")
    st.download_button("Baixar o plano em planilha (CSV)", t.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), f"plano_{porto.lower().replace(' ', '_')}_{agora:%Y%m%d_%H}h.csv", "text/csv", icon=":material/download:")

with aba_tempo:
    ver = st.segmented_control("Ordem mostrada", ["Ordem sugerida", "Ordem de chegada"], default="Ordem sugerida", key="ver") or "Ordem sugerida"
    p, cor = (sugerida, MAGENTA) if ver == "Ordem sugerida" else (chegada, AZUL)
    ordem_b = sorted(set(sugerida.berco) | set(chegada.berco), key=lambda b: str(nomes.get(b, b)), reverse=True)
    rot = {b: str(nomes.get(b, b)) for b in ordem_b}
    ms = lambda s: s.dt.total_seconds() * 1000
    fig = go.Figure()
    oc = no_berco[no_berco.berco.isin(ordem_b)]
    fig.add_bar(y=oc.berco.map(rot), x=ms(oc.saida_prevista - agora), base=[agora] * len(oc), orientation="h", width=0.62, name="Já atracado", marker=dict(color="#8a9aa3", line=dict(color="#fff", width=2)),
                customdata=np.c_[oc.nome_merc, oc.saida_prevista.dt.strftime("%d/%m às %Hh")], hovertemplate="%{customdata[0]}<br>Sai em %{customdata[1]}<extra>Já atracado</extra>")
    q = p.merge(f[["id", "carga", "t"]], on="id")
    fig.add_bar(y=q.berco.map(rot), x=ms(q.sai - q.entra), base=q.entra, orientation="h", width=0.62, name=ver, marker=dict(color=cor, line=dict(color="#fff", width=2)), text=q.navio, textposition="inside", insidetextanchor="middle",
                textangle=0, textfont=dict(color="#fff", size=12), constraintext="inside", customdata=np.c_[q.carga, q.t.map(n), q.entra.dt.strftime("%d/%m às %Hh"), q.sai.dt.strftime("%d/%m às %Hh")],
                hovertemplate="<b>%{text}</b> %{customdata[0]}, %{customdata[1]} t<br>Entra em %{customdata[2]}<br>Sai em %{customdata[3]}<extra></extra>")
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(type="date", tickformat="%d/%m", range=[agora, max(sugerida.sai.max(), chegada.sai.max())])
    fig.update_yaxes(categoryorder="array", categoryarray=[rot[b] for b in ordem_b], showgrid=False, type="category")
    grafico(fig, 110 + 30 * len(ordem_b), "gantt")
    st.caption("A escala de datas é a mesma nas duas ordens, para comparar. Passe o mouse ou toque em uma barra para ver o navio.")

with aba_bercos:
    if no_berco.empty:
        st.write("Todos os berços estavam livres nesse momento.")
    else:
        erro = (no_berco.saida_prevista - no_berco.desatracacao).dt.total_seconds() / 3600
        t = pd.DataFrame({"Berço": no_berco.nome_berco, "Carga principal": no_berco.nome_merc, "Tipo": no_berco.natureza.map(NATUREZAS), "Toneladas": no_berco.t.round(), "Atracou em": no_berco.atracacao, "Saída prevista": no_berco.saida_prevista,
                          "Saída registrada": no_berco.desatracacao, "Diferença (h)": erro.round()}).sort_values("Berço")
        st.dataframe(t, hide_index=True, width="stretch", height=min(38 + 35 * len(t), 460), column_config={"Toneladas": st.column_config.NumberColumn(format="localized"), "Atracou em": data, "Saída prevista": data, "Saída registrada": data, "Diferença (h)": st.column_config.NumberColumn(format="%+d")})
        st.write("A saída registrada é o que aconteceu depois. Ela aparece só para conferir a previsão e não entra no plano. Diferença positiva: o navio saiu antes do previsto.")
st.write("Os navios aparecem por número, na ordem em que chegaram. O registro público não diz se a carga estava pronta, se havia maré ou contrato de prioridade: por isso, a fila real pode ter navios que ainda não podiam atracar.")
