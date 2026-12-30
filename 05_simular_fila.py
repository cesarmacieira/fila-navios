"""Refaz a fila de cada porto e compara a ordem de chegada com a ordem sugerida.

O teto de espera é escolhido em 2023, com o modelo que só viu dados até 2022. O ganho é medido de 2024 em diante.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd

from config import FIM_TESTE, INICIO_TESTE, INICIO_VALIDACAO, MODELOS, PREPARO_H, PROC, RELATORIOS
from fila.atributos import completar, preparar
from fila.modelo import prever
from fila.simulador import bercos_possiveis, simular

PORTOS = ["Paranaguá", "Santos", "Itaqui", "Rio Grande", "São Francisco do Sul", "Vila do Conde", "Itaguaí", "Imbituba", "Aratu", "Suape", "Fortaleza", "Vitória"]
TETOS = (120, 240, 360, 480, 720)
# período: (início, fim, modelo, início do histórico de berços)
PERIODOS = {"validacao": (INICIO_VALIDACAO, INICIO_TESTE, "validacao", "2020-07-01"), "teste": (INICIO_TESTE, FIM_TESTE, "teste", "2021-07-01")}


def carregar_modelo(nome: str) -> dict:
    m = joblib.load(MODELOS / f"{nome}.joblib")
    return {**m, "modelos": {k: lgb.Booster(model_str=s) for k, s in m["modelos"].items()}}


def pernas(n: pd.DataFrame) -> pd.Series:
    """Id da escala anterior quando o mesmo navio só trocou de berço."""
    n = n.sort_values("atracacao")
    g = n.groupby(["imo", "cod_porto"], dropna=True)
    ant, fim = g["id"].shift(), g["desatracacao"].shift()
    troca = fim.notna() & (n.quando <= fim) & ((n.atracacao - fim) < pd.Timedelta(hours=96))
    return ant.where(troca)


def montar_pares(todos: pd.DataFrame, periodo: str) -> None:
    """Horas previstas e ocorridas de cada navio em cada berço que ele pode usar."""
    inicio, fim, modelo, desde = PERIODOS[periodo]
    d = todos[todos.porto.isin(PORTOS)]
    n = d[(d.quando >= inicio) & (d.atracacao < fim)].copy()
    n["anterior"] = pernas(n)
    p = bercos_possiveis(d[(d.desatracacao < inicio) & (d.quando >= desde)], n)
    c = completar(todos, p.merge(n.drop(columns="berco"), on="id"))
    p = pd.concat([c[["id", "berco", "regra_ritmo"]], prever(carregar_modelo(modelo), c)], axis=1)
    real = n[["id", "berco", "horas_berco"]].merge(p[["id", "berco", "centro"]], on=["id", "berco"]).rename(columns={"centro": "previsto_real"})
    p = p.merge(real[["id", "horas_berco", "previsto_real"]], on="id")
    p["ocorrido"] = p.horas_berco * p.centro / p.previsto_real        # em outro berço, as horas reais mudam na proporção prevista
    p.to_parquet(PROC / f"pares_{periodo}.parquet")
    n["horas0"] = (n.quando - pd.Timestamp(inicio)).dt.total_seconds() / 3600
    n.drop(columns=["coord"]).to_parquet(PROC / f"navios_{periodo}.parquet")
    print(periodo, "pares", len(p), "navios", len(n), "berços por navio", round(len(p) / len(n), 2), flush=True)


def resumo(e: pd.Series) -> dict:
    return {"media": float(e.mean()), "mediana": float(e.median()), "p90": float(e.quantile(.9)), "maior": float(e.max()), "total": float(e.sum())}


def rodar(tarefa: tuple) -> tuple[dict, pd.DataFrame]:
    """casos: nome -> (ordem, coluna com as horas do plano, coluna com as horas ocorridas, teto)."""
    porto, periodo, casos = tarefa
    n = pd.read_parquet(PROC / f"navios_{periodo}.parquet").query("porto == @porto").reset_index(drop=True)
    p = pd.read_parquet(PROC / f"pares_{periodo}.parquet").query("id in @n.id")
    nav = pd.DataFrame({"id": n.id, "pronto": n.horas0, "prioridade": n.natureza.eq("Carga Conteinerizada"), "anterior": n.anterior})
    conta = (n.horas0 > 24 * 30) & ~nav.prioridade                         # o primeiro mês só enche a fila
    saida = {"navios": int(conta.sum()), "espera_registrada": float(n.horas_espera[conta & n.anterior.isna()].mean())}
    linhas = n.loc[conta, ["id", "porto", "horas0", "quando", "nome_merc", "natureza", "t"]].set_index("id")
    for nome, (ordem, plano, ocorrido, teto) in casos.items():
        r = simular(nav, p[["id", "berco"]].assign(previsto=p[plano], ocorrido=p[ocorrido]), ordem, teto, PREPARO_H).set_index("id")
        linhas[nome] = r.espera.reindex(linhas.index)
        assert linhas[nome].notna().all(), (porto, nome)
        saida[nome] = resumo(linhas[nome])
    return saida, linhas.reset_index()


def lote(periodo: str, casos: dict) -> tuple[dict, pd.DataFrame]:
    with ProcessPoolExecutor(12) as e:
        r = list(e.map(rodar, [(p, periodo, casos) for p in PORTOS]))
    return {p: x[0] for p, x in zip(PORTOS, r)}, pd.concat([x[1] for x in r], ignore_index=True)


def ganho(x: pd.DataFrame, a: str, b: str, sorteios: int = 2000) -> dict:
    """Queda da espera de a para b, com intervalo de 95% obtido sorteando pares de porto e mês inteiros."""
    m = x.assign(mes=x.quando.dt.to_period("M")).groupby(["porto", "mes"])[[a, b]].sum().to_numpy()
    s = m[np.random.default_rng(7).integers(0, len(m), (sorteios, len(m)))].sum(axis=1)
    return {"queda": float(1 - m[:, 1].sum() / m[:, 0].sum()), "ic95": [float(v) for v in np.quantile(1 - s[:, 1] / s[:, 0], [.025, .975])],
            "meses_melhores": float((m[:, 1] < m[:, 0]).mean()), "horas": float(m[:, 0].sum() - m[:, 1].sum())}


def main() -> None:
    if "--pares" in sys.argv or not (PROC / "pares_teste.parquet").exists():
        todos = preparar(pd.read_parquet(PROC / "atracacoes.parquet"))
        for periodo in PERIODOS:
            montar_pares(todos, periodo)
    _, v = lote("validacao", {"chegada": ("chegada", "centro", "ocorrido", 0)} | {f"teto_{t}": ("sugerida", "centro", "ocorrido", t) for t in TETOS})
    escolha = {str(t): ganho(v, "chegada", f"teto_{t}")["queda"] for t in TETOS}
    teto = max(TETOS, key=lambda t: escolha[str(t)])
    print("2023, queda por teto", escolha, "escolhido", teto, flush=True)
    casos = {"chegada": ("chegada", "centro", "ocorrido", 0), "sugerida": ("sugerida", "centro", "ocorrido", teto), "com_regra": ("sugerida", "regra_ritmo", "ocorrido", teto),
             "perfeita": ("sugerida", "ocorrido", "ocorrido", teto),
             "chegada_mesmas_horas": ("chegada", "centro", "horas_berco", 0), "sugerida_mesmas_horas": ("sugerida", "centro", "horas_berco", teto)}
    r, x = lote("teste", casos)
    x.to_parquet(PROC / "simulacao_navios.parquet")
    for p in r:
        r[p]["ganho"] = ganho(x[x.porto == p], "chegada", "sugerida")
    geral = {"navios": len(x), **{c: resumo(x[c]) for c in casos}, "ganho": ganho(x, "chegada", "sugerida"), "ganho_regra": ganho(x, "chegada", "com_regra"),
             "ganho_sobre_regra": ganho(x, "com_regra", "sugerida"), "ganho_perfeita": ganho(x, "chegada", "perfeita"),
             "ganho_mesmas_horas": ganho(x, "chegada_mesmas_horas", "sugerida_mesmas_horas")}
    piora = x.sugerida - x.chegada
    geral |= {"esperam_mais": float((piora > 1).mean()), "esperam_mais_de_5_dias_a_mais": float((piora > 120).mean())}
    RELATORIOS.joinpath("simulacao.json").write_text(json.dumps({"teto": teto, "preparo_h": PREPARO_H, "tetos_2023": escolha, "geral": geral, "portos": r}, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, z in [("GERAL", geral), *r.items()]:
        print(k[:20].ljust(20), z["navios"], {c: (round(z[c]["media"], 1), round(z[c]["maior"])) for c in casos}, {c: round(q, 3) if isinstance(q, float) else q for c, q in z["ganho"].items()})
    print({k: g for k, g in geral.items() if k.startswith(("ganho_", "esperam"))})


if __name__ == "__main__":
    main()
