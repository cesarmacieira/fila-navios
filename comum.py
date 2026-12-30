"""Leitura dos arquivos do aplicativo e formatação de números em português."""
import json
from pathlib import Path

import joblib
import lightgbm as lgb
import pandas as pd
import streamlit as st

from fila.painel import nome_do_berco

RAIZ = Path(__file__).parent
NATUREZAS = {"Granel Sólido": "Granel sólido", "Granel Líquido e Gasoso": "Granel líquido e gasoso", "Carga Conteinerizada": "Contêineres", "Carga Geral": "Carga geral"}


def n(v: float, casas: int = 0) -> str:
    return f"{v:,.{casas}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def pct(v: float, casas: int = 0) -> str:
    return f"{n(100 * v, casas)}%"


def tempo(horas: float) -> str:
    """Horas em texto curto: 31 h, ou 5 dias e 3 h."""
    h = round(horas)
    if h < 72:
        return f"{h} h"
    d, r = divmod(h, 24)
    return f"{d} dias e {r} h" if r else f"{d} dias"


def relatorio(nome: str) -> dict:
    return json.loads((RAIZ / "relatorios" / f"{nome}.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def tabela(nome: str) -> pd.DataFrame:
    t = pd.read_parquet(RAIZ / "dados_app" / f"{nome}.parquet")
    if "nome_berco" in t:
        t["nome_berco"] = t.nome_berco.astype(str).map(nome_do_berco)
    for c in t.select_dtypes("category"):
        t[c] = t[c].astype("str").astype("object")
    return t


@st.cache_resource(show_spinner="Abrindo o modelo…")
def modelo() -> dict:
    m = joblib.load(RAIZ / "modelos" / "app.joblib")
    return {**m, "modelos": {k: lgb.Booster(model_str=s) for k, s in m["modelos"].items()}}
