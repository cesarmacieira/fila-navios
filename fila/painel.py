"""Monta a situação de um porto em um dia e compara a ordem de chegada com a ordem sugerida."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from fila.consulta import CONTEINER
from fila.simulador import planejar

HORA = pd.Timedelta(hours=1)


def nome_do_berco(nome: str) -> str:
    return re.sub(r"^BERÇO\b", "Berço", str(nome).strip())


def situacao(navios: pd.DataFrame, porto: str, agora: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Navios nos berços e navios esperando, segundo os registros. A saída prevista só usa o que se sabia na chegada."""
    g = navios[(navios.porto == porto) & (navios.quando <= agora) & (navios.desatracacao > agora)]
    no_berco = g[g.atracacao <= agora].sort_values("atracacao").copy()
    prevista = no_berco.atracacao + no_berco.centro * HORA
    no_berco["atrasado"] = prevista <= agora
    # quem passou da hora prevista ainda ocupa o berço: supõe mais 15% do tempo previsto
    no_berco["saida_prevista"] = prevista.where(~no_berco.atrasado, agora + 0.15 * no_berco.centro * HORA).dt.round("min")
    fila = g[g.atracacao > agora].sort_values(["quando", "id"]).copy()
    fila["navio"] = [f"N{i:02d}" for i in range(1, len(fila) + 1)]
    fila["janela"] = fila.natureza.eq(CONTEINER)
    return no_berco, fila


def horas_por_berco(pares: pd.DataFrame, ids) -> pd.DataFrame:
    """Previsão de cada navio (linha) em cada berço (coluna). Vazio quando o navio não pode usar o berço."""
    p = pares[pares.id.isin(ids)]
    return p.assign(berco=p.berco.astype(str)).pivot(index="id", columns="berco", values="centro").reindex(ids)


def plano(fila: pd.DataFrame, horas: pd.DataFrame, no_berco: pd.DataFrame, agora: pd.Timestamp, ordem: str, teto_dias: float, preparo_h: float) -> pd.DataFrame:
    """fila: id, quando, janela, custo_dia (US$ mil). Devolve posição, berço, entrada e saída previstas de cada navio."""
    em_horas = lambda t: (t - agora).dt.total_seconds().to_numpy() / 3600
    livre = pd.Series(0.0, index=horas.columns)
    if len(no_berco):
        saida = pd.Series(em_horas(no_berco.saida_prevista) + preparo_h, index=no_berco.berco.astype(str)).groupby(level=0).max()
        livre.update(saida[saida.index.isin(livre.index)])
    h = horas.fillna(np.inf).to_numpy(float)
    custo = fila.custo_dia / max(fila.custo_dia.mean(), 1e-9) + 1e-3        # custo zero ainda desempata pela espera
    _, b, entra = planejar(0.0, em_horas(fila.quando), h, livre.to_numpy(), fila.janela, ordem, teto_dias * 24, preparo_h, 1500, custo)
    r = pd.DataFrame({"id": fila.id.to_numpy(), "navio": fila.navio.to_numpy(), "berco": horas.columns.to_numpy()[b], "espera_h": entra, "horas": h[np.arange(len(b)), b]})
    r["entra"], r["sai"] = agora + pd.to_timedelta(r.espera_h, unit="h").dt.round("min"), agora + pd.to_timedelta(r.espera_h + r.horas, unit="h").dt.round("min")
    r["custo"] = r.espera_h / 24 * fila.custo_dia.to_numpy()
    r = r.sort_values(["espera_h", "navio"]).reset_index(drop=True)
    r.insert(0, "posicao", np.arange(1, len(r) + 1))
    return r
