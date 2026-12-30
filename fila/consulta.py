"""Previsão para um navio novo, com os poucos dados que o usuário informa.

O aplicativo não carrega a base inteira. Ele usa duas tabelas prontas: o estado, com as medianas mais recentes de cada
grupo de escalas, e o perfil, com o que é usual em cada berço para cada mercadoria e sentido.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from fila.atributos import CHAVES, HISTORICO, finalizar, medidas_da_carga

GRUPO = ["cod_porto", "berco", "natureza", "nome_merc", "merc", "sentido"]
SEM_CONSULTA = ("navio", "navio_porto", "rota")          # o aplicativo não pede o navio nem a rota
CONTEINER = "Carga Conteinerizada"


def estado(hist: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Mediana das últimas escalas encerradas de cada grupo, ao fim do histórico."""
    saida = {}
    f = hist.sort_values("desatracacao", kind="stable")
    for chave, colunas in CHAVES.items():
        if chave in SEM_CONSULTA:
            continue
        g = f.dropna(subset=colunas).groupby(colunas, sort=False, observed=True)
        partes = {nome: g[valor].apply(lambda s, n=n: s.iloc[-n:].median()) for nome, k, valor, n in HISTORICO if k == chave}
        saida[chave] = pd.DataFrame(partes).reset_index()
    return saida


def completar_com_estado(est: dict[str, pd.DataFrame], cons: pd.DataFrame) -> pd.DataFrame:
    """Mesmo resultado de atributos.completar para previsões feitas ao fim do histórico."""
    d = cons.reset_index(drop=True)
    for chave, colunas in CHAVES.items():
        if chave in est:
            d = d.merge(est[chave], on=colunas, how="left")
        else:
            d = d.assign(**{nome: np.nan for nome, k, _, _ in HISTORICO if k == chave})
    return finalizar(d)


def perfil(hist: pd.DataFrame, minimo: int = 5) -> pd.DataFrame:
    """O que é usual em cada berço, por mercadoria e sentido."""
    h = hist.assign(t_por_caixa=hist.t / hist.unid.where(hist.unid > 0), outras_por_t=hist.unid_outras / hist.t, emb_t=hist.t_emb / hist.t, cont_t=hist.t_cont / hist.t,
                    caixas=hist.unid.where(hist.unid > 0))
    g = h.groupby(GRUPO, observed=True)
    p = g.agg(n=("t", "size"), t_mediana=("t", "median"), t_max=("t", "max"), caixas_mediana=("caixas", "median"), caixas_max=("caixas", "max"),
              **{c: (c, "median") for c in ("t_por_caixa", "outras_por_t", "emb_t", "cont_t", "f_unid_emb", "f_vazio", "teu_unid", "lat", "lon")}).reset_index()
    p = p[p.n >= minimo]
    for c in ("terminal", "acond", "navegacao", "porto", "uf", "nome_berco"):
        usual = h.dropna(subset=[c]).groupby(GRUPO + [c], observed=True).size().reset_index(name="_n").sort_values("_n").drop_duplicates(GRUPO, keep="last")
        p = p.merge(usual.drop(columns="_n"), on=GRUPO, how="left")
    return p.reset_index(drop=True)


def montar(p: pd.DataFrame, quantidade, quando, navegacao=None) -> pd.DataFrame:
    """Uma linha por berço do perfil, no formato que o modelo espera. quantidade: contêineres, ou toneladas para as demais cargas."""
    d = p.reset_index(drop=True).copy()
    q = np.broadcast_to(np.asarray(quantidade, float), len(d))
    caixa = d.natureza.eq(CONTEINER) & d.t_por_caixa.notna()
    d["unid"] = np.where(caixa, q, (q / d.t_por_caixa).where(d.cont_t > 0).fillna(0))
    d["t"] = np.where(caixa, q * d.t_por_caixa, q)
    d["teu"], d["unid_emb"], d["unid_vazio"] = d.unid * d.teu_unid.fillna(0), d.unid * d.f_unid_emb.fillna(0), d.unid * d.f_vazio.fillna(0)
    d["unid_outras"], d["t_emb"], d["t_cont"] = d.t * d.outras_por_t.fillna(0), d.t * d.emb_t, d.t * d.cont_t
    d["quando"] = pd.to_datetime(quando) if np.ndim(quando) == 0 else pd.Series(pd.to_datetime(quando)).to_numpy()
    if navegacao is not None:
        d["navegacao"] = navegacao
    d["merc2"], d["armador"], d["p_merc"], d["p_natureza"], d["n_merc"], d["n_rotas"] = None, None, 1.0, 1.0, 1, 1
    return medidas_da_carga(d)


def opcoes(p: pd.DataFrame, cod_porto: str, natureza: str, nome_merc: str, sentido: str) -> pd.DataFrame:
    """Berços do porto que já receberam essa carga. Fica o código de mercadoria mais comum em cada berço."""
    x = p[(p.cod_porto == cod_porto) & (p.natureza == natureza) & (p.nome_merc == nome_merc) & (p.sentido == sentido)]
    return x.sort_values("n").drop_duplicates("berco", keep="last").sort_values("n", ascending=False)
