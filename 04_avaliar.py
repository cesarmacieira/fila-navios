"""Mede o erro nas escalas fora do treino e compara com duas regras simples de planejamento."""
import json

import numpy as np
import pandas as pd

from config import PROC, RELATORIOS

METODOS = {"modelo": "centro", "regra_ritmo": "regra_ritmo", "regra_tempo": "regra_tempo"}


def medir(x: pd.DataFrame, coluna: str) -> dict:
    e = x[coluna] - x.horas_berco
    a = e.abs()
    return {"erro": a.sum() / x.horas_berco.sum(), "vies": e.sum() / x.horas_berco.sum(), "mediano_h": a.median(), "medio_h": a.mean(),
            "ate_25": (a <= 0.25 * x.horas_berco).mean(), "ate_12h": (a <= 12).mean()}


def quadro(x: pd.DataFrame) -> dict:
    r = {"escalas": len(x), "horas_media": x.horas_berco.mean(), "horas_mediana": x.horas_berco.median(), "faixa": x.horas_berco.between(x.baixo, x.alto).mean(),
         "largura_faixa_h": (x.alto - x.baixo).median()}
    return r | {k: medir(x, c) for k, c in METODOS.items()}


def intervalo(x: pd.DataFrame, n: int = 1000) -> dict:
    """Intervalo de 95% do erro, sorteando semanas inteiras."""
    s = x.assign(sem=x.atracacao.dt.to_period("W"), **{f"a_{k}": (x[c] - x.horas_berco).abs() for k, c in METODOS.items()}).groupby("sem")[["horas_berco"] + [f"a_{k}" for k in METODOS]].sum().to_numpy()
    i = np.random.default_rng(7).integers(0, len(s), (n, len(s)))
    t = s[i].sum(axis=1)
    return {k: [float(v) for v in np.quantile(t[:, j + 1] / t[:, 0], [0.025, 0.975])] for j, k in enumerate(METODOS)} | {
        "reducao": [float(v) for v in np.quantile(1 - t[:, 1] / np.minimum(t[:, 2], t[:, 3]), [0.025, 0.975])]}


def main() -> None:
    saida = {}
    for nome in ("validacao", "teste"):
        x = pd.read_parquet(PROC / f"previsto_{nome}.parquet")
        por = lambda c, minimo=0: {str(k): quadro(g) for k, g in sorted(x.groupby(c), key=lambda z: -len(z[1])) if len(g) >= minimo}
        saida[nome] = {"inicio": str(x.atracacao.min().date()), "fim": str(x.atracacao.max().date()), "geral": quadro(x), "ic95": intervalo(x), "por_natureza": por("natureza"),
                       "por_porto": por("porto", 200), "por_trimestre": por(x.atracacao.dt.to_period("Q").astype(str))}
        g = saida[nome]["geral"]
        print(nome, len(x), {k: round(100 * g[k]["erro"], 1) for k in METODOS}, "faixa", round(100 * g["faixa"], 1), saida[nome]["ic95"])
        for k, v in list(saida[nome]["por_natureza"].items()) + list(saida[nome]["por_porto"].items())[:25] + list(saida[nome]["por_trimestre"].items()):
            print("  ", k[:45].ljust(45), v["escalas"], round(v["horas_media"]), {m: round(100 * v[m]["erro"], 1) for m in METODOS}, "faixa", round(100 * v["faixa"]), "med", round(v["modelo"]["mediano_h"], 1))
    RELATORIOS.joinpath("avaliacao.json").write_text(json.dumps(saida, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
