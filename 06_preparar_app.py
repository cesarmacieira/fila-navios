"""Mede a previsão feita só com os dados que o aplicativo pede e grava os arquivos que o aplicativo lê.

O número do navio (IMO) não vai para os arquivos do aplicativo.
"""
import json
import sys
from importlib import import_module

import numpy as np
import pandas as pd

from config import APP, FIM_TESTE, INICIO_TESTE, PROC, RELATORIOS
from fila.atributos import HISTORICO, completar, preparar
from fila.consulta import CONTEINER, SEM_CONSULTA, estado, montar, perfil
from fila.modelo import prever

simulacao = import_module("05_simular_fila")
IGUAIS = ["cod_porto", "natureza", "nome_merc", "sentido", "berco"]


def medir_consulta(h: pd.DataFrame) -> dict:
    """Erro no teste quando só se conhece porto, berço, mercadoria, sentido, quantidade e data."""
    ini = pd.Timestamp(INICIO_TESTE)
    p = perfil(h[(h.desatracacao < ini) & (h.quando >= ini - pd.DateOffset(months=30))])
    d = pd.read_parquet(PROC / "entradas.parquet")
    d = d[(d.quando >= ini) & (d.atracacao >= ini) & (d.atracacao < FIM_TESTE)]
    comum = p.sort_values("n").drop_duplicates(IGUAIS, keep="last")
    m = d[IGUAIS + ["id", "t", "unid", "quando", "navegacao", "horas_berco", "regra_ritmo"]].rename(columns={"t": "t0", "unid": "u0", "navegacao": "nav"}).merge(comum, on=IGUAIS)
    m["q"] = np.where(m.natureza.eq(CONTEINER), m.u0, m.t0)
    m = m[m.q > 0].reset_index(drop=True)
    c = completar(h, montar(m, m.q, m.quando, m.nav.to_numpy()).assign(imo=None, origem=None, destino=None))
    for nome in [n for n, k, _, _ in HISTORICO if k in SEM_CONSULTA] + [f"carga_{k}" for k in SEM_CONSULTA]:
        c[nome] = np.nan
    modelo = simulacao.carregar_modelo("teste")
    r, inteiro = prever(modelo, c), prever(modelo, d.set_index("id").loc[m.id]).reset_index(drop=True)
    erro = lambda v, i=slice(None): float((v[i] - m.horas_berco[i]).abs().sum() / m.horas_berco[i].sum())
    return {"escalas": len(m), "parte_coberta": len(m) / len(d), "erro": erro(r.centro), "erro_com_tudo": erro(inteiro.centro), "erro_regra": erro(m.regra_ritmo),
            "faixa": float(m.horas_berco.between(r.baixo, r.alto).mean()), "por_natureza": {k: erro(r.centro, g.index) for k, g in m.groupby("natureza")}}


def dados_da_fila() -> None:
    """Navios e previsões do período de teste, para montar a fila de um dia qualquer."""
    n, p = pd.read_parquet(PROC / "navios_teste.parquet"), pd.read_parquet(PROC / "pares_teste.parquet")
    novo = {k: i for i, k in enumerate(n.sort_values("quando").id)}
    p = p.assign(id=p.id.map(novo).astype("int32"))
    n = n.merge(p.rename(columns={"id": "num"}), left_on=[n.id.map(novo), "berco"], right_on=["num", "berco"], suffixes=("", "_p"))
    colunas = ["num", "porto", "berco", "nome_berco", "terminal", "natureza", "nome_merc", "sentido", "t", "unid", "quando", "atracacao", "desatracacao", "horas_berco", "centro", "baixo", "alto"]
    n = n[colunas].rename(columns={"num": "id"})
    f = n.select_dtypes("float64").columns
    n.astype({c: "float32" for c in f} | {c: "category" for c in ("porto", "berco", "nome_berco", "terminal", "natureza", "nome_merc", "sentido")}).sort_values("quando").to_parquet(APP / "fila_navios.parquet", index=False)
    p[["id", "berco", "centro"]].astype({"centro": "float32", "berco": "category"}).to_parquet(APP / "fila_pares.parquet", index=False)
    x = pd.read_parquet(PROC / "simulacao_navios.parquet")
    x["mes"] = x.quando.dt.strftime("%Y-%m")
    x.groupby(["porto", "mes"]).agg(navios=("id", "size"), chegada=("chegada", "mean"), sugerida=("sugerida", "mean")).reset_index().to_parquet(APP / "simulacao_mensal.parquet", index=False)


def dados_da_consulta(h: pd.DataFrame) -> None:
    fim = pd.Timestamp(FIM_TESTE)
    p = perfil(h[(h.desatracacao < fim) & (h.quando >= fim - pd.DateOffset(months=30))])
    p.to_parquet(APP / "perfil.parquet", index=False)
    for chave, t in estado(h[h.desatracacao < fim]).items():
        for c in t.columns.intersection(["berco"]):
            t = t[t[c].isin(p.berco)]
        t.to_parquet(APP / f"estado_{chave}.parquet", index=False)
    v = pd.read_parquet(PROC / "previsto_teste.parquet", columns=["porto", "natureza", "horas_berco", "centro", "baixo", "alto"])
    v.sample(4000, random_state=7).astype({c: "float32" for c in ("horas_berco", "centro", "baixo", "alto")}).to_parquet(APP / "amostra_teste.parquet", index=False)


def main() -> None:
    APP.mkdir(exist_ok=True)
    h = preparar(pd.read_parquet(PROC / "atracacoes.parquet"))
    if "--sem-medir" not in sys.argv:
        r = medir_consulta(h)
        RELATORIOS.joinpath("consulta.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
        print(r)
    dados_da_fila()
    dados_da_consulta(h)
    for a in sorted(APP.glob("*.parquet")):
        print(a.name, f"{a.stat().st_size / 1e3:.0f} kB", len(pd.read_parquet(a)))


if __name__ == "__main__":
    main()
