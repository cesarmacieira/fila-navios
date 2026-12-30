"""Modelo do tempo de berço: estimativa central e faixa de 80%."""
from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd

from fila.atributos import HMAX, HMIN, matriz, niveis_de

COMUNS = dict(n_estimators=900, learning_rate=0.04, num_leaves=95, min_child_samples=60, subsample=0.8, subsample_freq=1, colsample_bytree=0.3, reg_lambda=10,
              cat_smooth=50, cat_l2=30, verbose=-1, n_jobs=16, random_state=7)
ALVOS = {"centro": dict(objective="huber", alpha=0.3), "baixo": dict(objective="quantile", alpha=0.1, n_estimators=500), "alto": dict(objective="quantile", alpha=0.9, n_estimators=500)}


def treinar(d: pd.DataFrame, partes=tuple(ALVOS)) -> dict:
    """d: escalas do treino, com as entradas. O peso evita que navios parados por semanas dominem o ajuste."""
    niveis = niveis_de(d)
    x, peso = matriz(d, niveis), d.horas_berco ** 0.3
    return {"niveis": niveis, "ajuste": {}, "modelos": {k: lgb.LGBMRegressor(**{**COMUNS, **ALVOS[k]}).fit(x, d.lh, sample_weight=peso if k == "centro" else None).booster_ for k in partes}}


def prever(m: dict, d: pd.DataFrame) -> pd.DataFrame:
    x = matriz(d, m["niveis"])
    p = pd.DataFrame({k: b.predict(x) for k, b in m["modelos"].items()}, index=d.index)
    if "baixo" in p:
        folga = d.natureza.astype(str).map(m["ajuste"]).fillna(0).to_numpy() if m["ajuste"] else 0
        p["baixo"], p["alto"] = np.minimum(p.baixo - folga, p.centro), np.maximum(p.alto + folga, p.centro)
    return np.exp(p).clip(HMIN, HMAX)


def calibrar(m: dict, d: pd.DataFrame, cobertura: float = 0.8) -> dict:
    """Folga da faixa por tipo de carga, medida em escalas fora do treino, para que a faixa contenha 80% dos casos."""
    x = matriz(d, m["niveis"])
    b, a = m["modelos"]["baixo"].predict(x), m["modelos"]["alto"].predict(x)
    fora = pd.Series(np.maximum(b - d.lh, d.lh - a), index=d.index)
    return {str(k): float(g.quantile(cobertura)) for k, g in fora.groupby(d.natureza.astype(str))}
