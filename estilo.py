"""Identidade visual do aplicativo, inspirada nas cartas náuticas: água clara, terra em amarelo e anotações em magenta."""
import base64
from html import escape

import streamlit as st

MAGENTA, AZUL, OCRE, TINTA, SUAVE = "#a3195b", "#2a7da6", "#b7791f", "#1b2a33", "#4a5f6b"
RASO, FUNDO, TERRA, TERRA2, LINHA = "#d3e8f1", "#eef6fa", "#f5e6b8", "#e3cd8b", "#b9ccd6"
_svg = lambda s: "data:image/svg+xml;base64," + base64.b64encode(s.encode()).decode()
_NAVIO = '<path d="M3 21h26l-4 7H8z" fill="{0}"/><path d="M8 13h5v7H8zM14.500 13h5v7h-5zM21 9h5v11h-5z" fill="{1}"/>'
SIMBOLO = _svg(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">{_NAVIO.format(TINTA, MAGENTA)}</svg>')
MARCA = _svg(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 186 32">{_NAVIO.format(TINTA, MAGENTA)}'
             f'<text x="40" y="23" font-family="Arial Narrow, Arial, sans-serif" font-size="20" font-weight="700" fill="{TINTA}">Fila de navios</text></svg>')

CSS = f"""<style>
:root {{ --mag:{MAGENTA}; --azul:{AZUL}; --tinta:{TINTA}; --suave:{SUAVE}; --raso:{RASO}; --fundo:{FUNDO}; --terra:{TERRA}; --terra2:{TERRA2}; --linha:{LINHA}; --cond:"Sofia Sans Condensed","Arial Narrow",sans-serif; }}
[data-testid="stHeader"] {{ background:var(--terra); border-bottom:1px solid var(--tinta); }}
/* moldura graduada das cartas náuticas */
[data-testid="stHeader"]::after {{ content:""; position:absolute; left:0; right:0; top:calc(100% + 1px); height:9px; border-bottom:1px solid var(--tinta);
  background:repeating-linear-gradient(90deg,var(--tinta) 0 40px,#fff 40px 80px) 0 2px/80px 5px repeat-x #fff; }}
[data-testid="stMainBlockContainer"] {{ max-width:1320px; padding:6rem 2rem 2rem; }}
h1, h2, h3, h4 {{ letter-spacing:0; text-wrap:balance; }}
h2, h3 {{ padding-top:.4rem !important; }}
.topo h1 {{ font:700 2.35rem/1.08 var(--cond); margin:0; padding:0; color:var(--tinta); }}
.topo p {{ margin:.4rem 0 0; max-width:74ch; font-size:1.06rem; line-height:1.5; color:var(--suave); }}
.stMarkdown p, .stMarkdown li {{ max-width:78ch; }}

/* blocos na mesma linha têm sempre a mesma altura */
[data-testid="stHorizontalBlock"] {{ align-items:stretch; }}
[data-testid="stNumberInputContainer"], [data-testid="stDateInputField"], [data-testid="stSelectbox"] > div:last-of-type, [data-testid="stSelectbox"] > div:last-of-type > div {{ height:42px; min-height:42px; box-sizing:border-box; }}
[data-testid="stWidgetLabel"] {{ min-height:24px; align-items:center; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ opacity:1; color:var(--suave); }}
.grade {{ display:grid; gap:12px; grid-auto-rows:1fr; }}
.g4 {{ grid-template-columns:repeat(4,minmax(0,1fr)); }} .g3 {{ grid-template-columns:repeat(3,minmax(0,1fr)); }} .g2 {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
.num {{ display:flex; flex-direction:column; border:1px solid var(--linha); background:#fff; padding:.8rem 1rem .85rem; }}
.num .r {{ font-size:.95rem; line-height:1.3; color:var(--suave); min-height:2.6em; margin-bottom:.35rem; }}
.num .v {{ font:700 2.05rem/1.1 var(--cond); color:var(--tinta); font-variant-numeric:tabular-nums; }}
.num .o {{ font-size:.92rem; line-height:1.35; color:var(--suave); margin-top:.3rem; }}
.num.d {{ background:var(--mag); border-color:var(--mag); }} .num.d .r, .num.d .v, .num.d .o {{ color:#fff; }}

/* cais: um berço por coluna, terra embaixo e fila na água */
.cais-rolagem {{ overflow-x:auto; border:1px solid var(--tinta); background:var(--raso); }}
.cais {{ display:grid; width:100%; }}
.cais > div {{ min-width:0; border-right:1px dashed #9dbccb; }}
.agua {{ grid-row:1; display:flex; flex-direction:column; justify-content:flex-end; gap:8px; padding:14px 9px 12px; background:linear-gradient(#fff,var(--fundo) 45%,var(--raso)); }}
.atracado {{ grid-row:2; padding:8px 9px 0; background:var(--raso); display:flex; flex-direction:column; justify-content:flex-end; }}
.terra {{ grid-row:3; background:var(--terra); border-top:5px solid var(--tinta); padding:7px 9px 9px; font-size:.86rem; line-height:1.3; }}
.terra b {{ display:block; font:700 1.02rem/1.2 var(--cond); }}
.barco {{ position:relative; min-height:62px; padding:7px 24px 6px 9px; clip-path:polygon(0 0,calc(100% - 17px) 0,100% 50%,calc(100% - 17px) 100%,0 100%); font-size:.83rem; line-height:1.25; color:#fff; background:var(--azul); }}
.barco b {{ display:block; font:700 1rem/1.15 var(--cond); }}
.barco span {{ display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.barco.sug {{ background:var(--mag); }} .barco.ocup {{ background:#3b4f5a; }}
.vazio {{ min-height:62px; display:flex; align-items:center; font-style:italic; font-size:.88rem; color:var(--suave); }}
.depois {{ font-size:.86rem; color:var(--tinta); border-bottom:1px dashed var(--mag); padding:0 0 5px; }}
.legenda {{ display:flex; flex-wrap:wrap; gap:6px 20px; font-size:.92rem; color:var(--suave); margin:0 0 8px; }}
.legenda i {{ display:inline-block; width:20px; height:11px; margin-right:7px; clip-path:polygon(0 0,70% 0,100% 50%,70% 100%,0 100%); }}

ol.rota {{ list-style:none; margin:0 0 0 9px !important; padding:0 !important; border-left:2px dashed var(--mag); }}
.rota li {{ position:relative; margin:0 !important; padding:0 0 1.15rem 1.5rem; max-width:78ch; line-height:1.5; }}
.rota li::before {{ content:""; position:absolute; left:-9px; top:.25rem; width:12px; height:12px; border:2px solid var(--mag); border-radius:50%; background:#fff; }}
.rota li:last-child {{ padding-bottom:0; }} .rota b {{ display:block; font:700 1.12rem/1.3 var(--cond); }}
.nota {{ border:1px solid var(--mag); padding:.75rem 1rem; color:var(--tinta); line-height:1.5; }} .nota b {{ color:var(--mag); }}
.rodape {{ border-top:1px solid var(--tinta); margin-top:2rem; padding-top:.7rem; font-size:.9rem; line-height:1.5; color:var(--suave); }}
.st-key-leitura [data-testid="stTable"] {{ overflow-x:auto; }}
@media (max-width:900px) {{ .g4 {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} .g3 {{ grid-template-columns:1fr; grid-auto-rows:auto; }} }}
@media (max-width:640px) {{ [data-testid="stMainBlockContainer"] {{ padding:5.4rem 1rem 2rem; }} .topo h1 {{ font-size:1.9rem; }} .num {{ padding:.65rem .7rem; }} .num .v {{ font-size:1.6rem; }} .g2 {{ grid-template-columns:1fr; grid-auto-rows:auto; }} }}
</style>"""


def topo(titulo: str, texto: str) -> None:
    st.html(f'<div class="topo"><h1>{escape(titulo)}</h1><p>{escape(texto)}</p></div>')


def numeros(itens: list[tuple]) -> None:
    """Quadros de números lado a lado: (rótulo, valor, observação, destaque)."""
    st.html(f'<div class="grade g{len(itens)}">' + "".join(
        f'<div class="num{" d" if x[3:] and x[3] else ""}"><div class="r">{escape(x[0])}</div><div class="v">{escape(x[1])}</div><div class="o">{escape(x[2])}</div></div>' for x in itens) + "</div>")


def passos(itens: list[tuple[str, str]]) -> None:
    st.html('<ol class="rota">' + "".join(f"<li><b>{escape(a)}</b>{escape(b)}</li>" for a, b in itens) + "</ol>")


def nota(titulo: str, texto: str) -> None:
    st.html(f'<div class="nota"><b>{escape(titulo)}</b> {escape(texto)}</div>')


def rodape() -> None:
    st.html('<div class="rodape">César Macieira. Dados: Estatístico Aquaviário da ANTAQ, de 2018 a maio de 2025, sob a licença ODbL. '
            "Piloto de apoio à decisão: não substitui as regras do porto, a praticagem nem os contratos.</div>")


def grafico(fig, altura: int, chave: str) -> None:
    fig.update_layout(height=altura, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="#fff", plot_bgcolor="#fff", font=dict(family="Sofia Sans, Arial, sans-serif", size=14, color=TINTA),
                      hoverlabel=dict(bgcolor="#fff", bordercolor=LINHA, font=dict(size=14, color=TINTA)), legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, title=None), separators=",.")
    fig.update_xaxes(gridcolor="#e4edf1", zeroline=False, automargin=True)
    fig.update_yaxes(gridcolor="#e4edf1", zeroline=False, automargin=True)
    st.plotly_chart(fig, width="stretch", key=chave, config={"displayModeBar": False, "locale": "pt-BR"})
