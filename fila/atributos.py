"""Entradas do modelo. Só usa o que se conhece quando o navio chega: a carga planejada, o berço e as escalas já encerradas."""
from __future__ import annotations

import numpy as np
import pandas as pd

HMIN, HMAX = 2, 720
CATEGORIAS = ["berco", "cod_porto", "terminal", "merc", "merc2", "natureza", "acond", "navegacao", "sentido", "armador"]
CHAVES = {
    "berco_merc": ["berco", "merc", "sentido"], "porto_merc": ["cod_porto", "merc", "sentido"], "berco_nat": ["berco", "natureza", "sentido"],
    "porto_nat": ["cod_porto", "natureza", "sentido"], "merc": ["merc", "sentido"], "nat": ["natureza", "sentido"],
    "navio": ["imo", "natureza", "sentido"], "navio_porto": ["imo", "cod_porto"], "rota": ["cod_porto", "origem", "destino", "merc"],
}
ORDEM_REGRA = ["berco_merc", "porto_merc", "porto_nat", "nat"]
JANELAS = (3, 10, 40)
# (nome da entrada, chave do grupo, valor resumido, quantas escalas)
HISTORICO = ([(f"ritmo_{k}_{n}", k, "lritmo", n) for k in CHAVES for n in JANELAS] + [(f"horas_{k}", k, "lh", 15) for k in CHAVES] +
             [(f"usual_{k}", k, "lu", 15) for k in CHAVES] + [("parado_berco", "berco_nat", "parado", 15), ("chuva_porto", "porto_nat", "chuva", 15)])
NUMEROS = ([f"ritmo_{k}_{n}" for k in CHAVES for n in JANELAS] + [f"{p}_{k}" for k in CHAVES for p in ("horas", "carga")] +
           ["parado_berco", "chuva_porto", "lregra", "lt", "lu", "mes", "dia_semana", "ano_dec", "l_unid", "l_teu", "l_unid_outras", "l_t_cont", "f_emb", "f_unid_emb",
            "f_vazio", "f_cont", "teu_unid", "n_merc", "n_rotas", "p_merc", "p_natureza", "lat", "lon"])
ENTRADAS = CATEGORIAS + NUMEROS


def preparar(todos: pd.DataFrame) -> pd.DataFrame:
    """Escalas úteis, com o momento da previsão (a chegada) e as medidas que alimentam o histórico."""
    d = todos[todos["util"]].copy()
    valida = d.chegada.notna() & (d.chegada <= d.atracacao) & (d.chegada > d.atracacao - pd.Timedelta(days=120))
    d["quando"] = d.chegada.where(valida, d.atracacao)
    d["sentido"] = np.where(d.t_emb > 0.5 * d.t, "embarque", "desembarque")
    d = medidas_da_carga(d)
    d["lh"] = np.log(d.horas_berco)
    d["lritmo"] = d.lu - d.lh
    d["parado"] = (d.h_parado.fillna(0) / d.horas_berco).clip(0, 1)
    d["chuva"] = (d.h_chuva.fillna(0) / d.horas_berco).clip(0, 1)
    return d.sort_values("quando", kind="stable").reset_index(drop=True)


def medidas_da_carga(d: pd.DataFrame) -> pd.DataFrame:
    d["unidades"] = np.where(d.natureza.eq("Carga Conteinerizada") & d.unid.gt(0), d.unid, d.t)     # contêiner se mede em caixas; o resto, em toneladas
    d["lt"], d["lu"] = np.log(d.t), np.log(d.unidades)
    d["l_unid"], d["l_teu"], d["l_unid_outras"], d["l_t_cont"] = (np.log1p(d[c]) for c in ("unid", "teu", "unid_outras", "t_cont"))
    caixas = d.unid.where(d.unid > 0)
    d["f_emb"], d["f_cont"], d["f_unid_emb"], d["f_vazio"], d["teu_unid"] = d.t_emb / d.t, d.t_cont / d.t, d.unid_emb / caixas, d.unid_vazio / caixas, d.teu / caixas
    return d


def _grupos(hist: pd.DataFrame, cons: pd.DataFrame, chaves: list[str]) -> tuple[np.ndarray, np.ndarray]:
    k = pd.concat([hist[chaves], cons[chaves]]).astype("object").groupby(chaves, sort=False, dropna=True).ngroup().to_numpy()
    return k[:len(hist)], k[len(hist):]


def completar(hist: pd.DataFrame, cons: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta às consultas a mediana das últimas escalas do grupo encerradas antes do momento da previsão."""
    novas, base = {}, cons.reset_index(drop=True)
    for chave, colunas in CHAVES.items():
        kh, kc = _grupos(hist, base, colunas)
        q = pd.DataFrame({"k": kc, "t": base["quando"].to_numpy(), "i": np.arange(len(base))}).sort_values("t", kind="stable")
        f = pd.DataFrame({"k": kh, "t": hist["desatracacao"].to_numpy(), **{v: hist[v].to_numpy() for v in ("lritmo", "lh", "lu", "parado", "chuva")}})
        f = f[f.k >= 0].sort_values("t", kind="stable").reset_index(drop=True)
        g, itens = f.groupby("k"), [h for h in HISTORICO if h[1] == chave]
        for nome, _, valor, n in itens:
            f["m_" + nome] = g[valor].rolling(n, min_periods=1).median().droplevel(0)
        r = pd.merge_asof(q, f[["k", "t"] + ["m_" + h[0] for h in itens]], on="t", by="k", allow_exact_matches=False).sort_values("i")
        novas |= {h[0]: r["m_" + h[0]].to_numpy() for h in itens}
    return finalizar(pd.concat([base, pd.DataFrame(novas)], axis=1))


def finalizar(d: pd.DataFrame) -> pd.DataFrame:
    novas = {f"carga_{k}": d.lu - d[f"usual_{k}"] for k in CHAVES}                                  # carga maior ou menor que a usual do grupo
    ritmo, horas = d[f"ritmo_{ORDEM_REGRA[0]}_40"], d[f"horas_{ORDEM_REGRA[0]}"]
    for k in ORDEM_REGRA[1:]:
        ritmo, horas = ritmo.fillna(d[f"ritmo_{k}_40"]), horas.fillna(d[f"horas_{k}"])
    novas["regra_ritmo"], novas["regra_tempo"] = np.exp(d.lu - ritmo).clip(HMIN, HMAX), np.exp(horas)      # referências do planejador
    novas["lregra"] = np.log(novas["regra_ritmo"])
    q = d.quando.dt
    novas |= {"mes": q.month, "dia_semana": q.dayofweek, "ano_dec": q.year + q.dayofyear / 366}
    return pd.concat([d, pd.DataFrame(novas)], axis=1)


def matriz(d: pd.DataFrame, niveis: dict[str, list[str]]) -> pd.DataFrame:
    """Tabela no formato do modelo. Categoria nunca vista no treino vira valor ausente."""
    x = d[NUMEROS].astype("float32")
    cat = {c: pd.Categorical(d[c].astype("object").where(d[c].notna()), categories=niveis[c]) for c in CATEGORIAS}
    return pd.concat([pd.DataFrame(cat, index=d.index), x], axis=1)


def niveis_de(d: pd.DataFrame, minimo: int = 10) -> dict[str, list[str]]:
    return {c: sorted(n.index[n >= minimo]) for c in CATEGORIAS for n in [d[c].value_counts()]}
