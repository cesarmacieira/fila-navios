"""Treina o modelo três vezes: para as escolhas (2023), para a medição final (2024 em diante) e para o aplicativo (toda a base)."""
import sys
import time

import joblib
import pandas as pd

from config import FIM_TESTE, INICIO_TESTE, INICIO_VALIDACAO, MODELOS, PROC
from fila.atributos import completar, preparar
from fila.modelo import calibrar, prever, treinar

INICIO = "2018-02-01"      # o primeiro mês não tem histórico


def main() -> None:
    t0 = time.time()
    h = preparar(pd.read_parquet(PROC / "atracacoes.parquet"))
    d = completar(h, h)
    d.to_parquet(PROC / "entradas.parquet")
    ate = lambda fim: d[(d.desatracacao < fim) & (d.quando >= INICIO)]
    entre = lambda i, f: d[(d.quando >= i) & (d.atracacao >= i) & (d.atracacao < f)]
    val, teste = entre(INICIO_VALIDACAO, INICIO_TESTE), entre(INICIO_TESTE, FIM_TESTE)
    print("entradas", len(d), round(time.time() - t0), flush=True)
    m_val = treinar(ate(INICIO_VALIDACAO))
    ajuste = calibrar(m_val, val)
    print("faixa calibrada em 2023", ajuste, round(time.time() - t0), flush=True)
    m_teste = treinar(ate(INICIO_TESTE))
    m_app = treinar(d[d.quando >= INICIO])
    for nome, m in {"validacao": m_val, "teste": m_teste, "app": m_app}.items():
        m["ajuste"] = ajuste
        joblib.dump({**m, "modelos": {k: b.model_to_string() for k, b in m["modelos"].items()}}, MODELOS / f"{nome}.joblib", compress=3)
    colunas = ["id", "imo", "cod_porto", "porto", "uf", "berco", "terminal", "merc", "nome_merc", "natureza", "sentido", "navegacao", "t", "unid", "quando", "chegada", "atracacao", "desatracacao",
               "horas_berco", "horas_espera", "regra_ritmo", "regra_tempo"]
    for nome, base, m in (("validacao", val, m_val), ("teste", teste, m_teste)):
        pd.concat([base[colunas], prever(m, base)], axis=1).to_parquet(PROC / f"previsto_{nome}.parquet")
    print("fim", round(time.time() - t0))


if __name__ == "__main__":
    sys.exit(main())
