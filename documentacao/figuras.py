"""Figuras do relatório técnico, salvas em documentacao/figuras. A página do aplicativo usa os mesmos arquivos."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from documentacao.conteudo import FIGURAS, NAT, SECOES, av, sim

MAGENTA, AZUL, OCRE, CINZA, TINTA = "#a3195b", "#2a7da6", "#b7791f", "#b9ccd6", "#1b2a33"
plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999999", "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e6e6e6",
                     "axes.axisbelow": True, "text.color": TINTA, "axes.labelcolor": TINTA, "xtick.color": TINTA, "ytick.color": TINTA, "legend.frameon": False})


def salvar(fig, nome: str) -> None:
    fig.savefig(FIGURAS / nome, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def caixa(ax, x, y, l, a, titulo, linhas, cor=AZUL) -> None:
    ax.add_patch(FancyBboxPatch((x, y), l, a, boxstyle="square,pad=0", fc="white", ec=cor, lw=1.4))
    ax.text(x + l / 2, y + a - 0.16, titulo, ha="center", va="top", weight="bold", fontsize=8.5)
    ax.text(x + l / 2, y + a - 0.45, linhas, ha="center", va="top", fontsize=7.8, linespacing=1.3)


def fluxo() -> None:
    fig, ax = plt.subplots(figsize=(6.3, 3.9))
    ax.set(xlim=(0, 9), ylim=(0, 5.6)); ax.axis("off")
    caixa(ax, 0, 4.3, 2.7, 1.2, "Registros da ANTAQ", "atracações, cargas e\nparalisações, 2018 a 2025")
    caixa(ax, 3.15, 4.3, 2.7, 1.2, "Uma linha por escala", "seleção, horas de berço\ne resumo da carga")
    caixa(ax, 6.3, 4.3, 2.7, 1.2, "Ritmo recente", "medianas das escalas\njá encerradas")
    caixa(ax, 6.3, 2.2, 2.7, 1.2, "Previsão na chegada", "horas em cada berço\ne faixa de 80%", MAGENTA)
    caixa(ax, 3.15, 2.2, 2.7, 1.2, "Medição do erro", "jan. 2024 a maio 2025,\ncontra duas regras")
    caixa(ax, 6.3, 0.1, 2.7, 1.2, "Ordem sugerida", "menor espera, com\nlimite por navio", MAGENTA)
    caixa(ax, 3.15, 0.1, 2.7, 1.2, "Simulação da fila", "12 portos, contra a\nordem de chegada")
    caixa(ax, 0, 1.15, 2.7, 1.2, "Aplicativo", "fila do porto, previsão\nde um navio e resultados", MAGENTA)
    for a, b in [((2.7, 4.9), (3.15, 4.9)), ((5.85, 4.9), (6.3, 4.9)), ((7.65, 4.3), (7.65, 3.4)), ((6.3, 2.8), (5.85, 2.8)), ((7.65, 2.2), (7.65, 1.3)), ((6.3, 0.7), (5.85, 0.7)), ((3.15, 2.6), (2.7, 2.0)), ((3.15, 0.9), (2.7, 1.5))]:
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, color="#555555", lw=1.1, shrinkA=1, shrinkB=1))
    salvar(fig, "fluxo.png")


def erro_natureza() -> None:
    x = av["teste"]["por_natureza"]
    fig, ax = plt.subplots(figsize=(6.3, 3.1))
    for i, (nome, k, cor) in enumerate((("Modelo", "modelo", MAGENTA), ("Ritmo habitual", "regra_ritmo", AZUL), ("Tempo habitual", "regra_tempo", OCRE))):
        b = ax.bar(np.arange(len(x)) + (i - 1) * 0.27, [100 * z[k]["erro"] for z in x.values()], 0.25, color=cor, label=nome)
        ax.bar_label(b, [f"{100 * z[k]['erro']:.0f}" for z in x.values()], fontsize=8, padding=2)
    ax.set_xticks(range(len(x)), [NAT[k] for k in x])
    ax.set_ylabel("erro (% das horas de berço)")
    ax.tick_params(length=0)
    ax.legend(ncols=3, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    salvar(fig, "erro_natureza.png")


def simulacao() -> None:
    p = sorted(sim["portos"].items(), key=lambda z: z[1]["chegada"]["media"])
    fig, ax = plt.subplots(figsize=(6.3, 3.7))
    y = np.arange(len(p))
    a, b = [z["chegada"]["media"] for _, z in p], [z["sugerida"]["media"] for _, z in p]
    ax.hlines(y, b, a, color=CINZA, lw=3)
    ax.plot(a, y, "D", color=AZUL, ms=6.5, label="Ordem de chegada", mec="white")
    ax.plot(b, y, "o", color=MAGENTA, ms=7.5, label="Ordem sugerida", mec="white")
    ax.set_yticks(y, [k for k, _ in p])
    ax.set(xlabel="espera média simulada (h)", xlim=(0, None))
    ax.grid(axis="x", color="#e6e6e6"); ax.grid(axis="y", visible=False)
    ax.tick_params(length=0)
    ax.legend(ncols=2, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    salvar(fig, "simulacao.png")


def gerar() -> None:
    FIGURAS.mkdir(exist_ok=True)
    fluxo()
    erro_natureza()
    simulacao()
    usadas = {b[3] for _, blocos in SECOES for b in blocos if b[0] == "figura"}
    assert usadas == {f.name for f in FIGURAS.glob("*.png")}, "figuras do texto e da pasta não batem"
