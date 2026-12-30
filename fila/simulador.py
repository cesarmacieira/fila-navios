"""Fila de atracação: quem pode usar cada berço, em que ordem os navios atracam e quanto cada um espera.

Regras
- Um navio só vai a um berço que já recebeu a mesma mercadoria, no mesmo sentido e no mesmo terminal, com carga de porte parecido.
- Contêiner tem janela marcada: atraca por ordem de chegada e na frente dos demais.
- O plano usa horas previstas; na simulação, a ocupação do berço usa as horas que de fato ocorreram.
"""
from __future__ import annotations

import heapq

import numpy as np
import pandas as pd

try:
    from numba import njit
except ImportError:                       # o aplicativo planeja uma fila por vez e não precisa de compilação
    def njit(**_):
        return lambda f: f

ORDENS = {"chegada": "Ordem de chegada", "sugerida": "Ordem sugerida"}


def bercos_possiveis(hist: pd.DataFrame, navios: pd.DataFrame, minimo: int = 5, folga: float = 1.1) -> pd.DataFrame:
    """Pares navio e berço. hist: escalas anteriores do porto; navios: as que entram na fila."""
    ch = ["cod_porto", "terminal", "merc", "sentido"]
    usos = hist.groupby(ch + ["berco"], dropna=False, observed=True).agg(n=("t", "size"), t_max=("t", "max")).reset_index()
    p = navios[["id", "berco", "t"] + ch].rename(columns={"berco": "berco_real"}).merge(usos[usos.n >= minimo], on=ch, how="left")
    p = p[p.berco.notna() & (p.t <= folga * p.t_max)][["id", "berco"]]
    return pd.concat([p, navios[["id", "berco"]]]).drop_duplicates().reset_index(drop=True)


@njit(cache=True)
def _encaixar(ordem, agora, chegou, horas, livre, peso, preparo, berco, entra):
    """Coloca os navios, na ordem dada, no berço em que terminam antes. Devolve o custo da espera."""
    f = livre.copy()
    custo = 0.0
    for i in ordem:
        melhor, onde = np.inf, -1
        for b in range(len(f)):
            fim = max(f[b], agora) + horas[i, b]
            if fim < melhor:
                melhor, onde = fim, b
        berco[i], entra[i] = onde, max(f[onde], agora)
        f[onde] = melhor + preparo
        custo += peso[i] * (entra[i] - chegou[i])
    return custo


@njit(cache=True)
def _planejar(agora, chegou, horas, livre, peso, teto, preparo, tentativas, semente):
    """Parte das ordens por chegada e por menor tempo de berço e melhora a melhor delas trocando navios de lugar.
    Quem já passou do teto de espera fica no começo, por ordem de chegada, e não troca de lugar."""
    n = len(chegou)
    np.random.seed(semente)
    berco, entra = np.empty(n, np.int64), np.empty(n)
    menor = np.array([horas[i].min() for i in range(n)])
    a, b = np.argsort(chegou, kind="mergesort"), np.argsort(menor, kind="mergesort")
    atrasado = agora - chegou > teto
    fixos = int(atrasado.sum())
    b = np.concatenate((a[atrasado[a]], b[~atrasado[b]]))
    a = np.concatenate((a[atrasado[a]], a[~atrasado[a]]))
    ca = _encaixar(a, agora, chegou, horas, livre, peso, preparo, berco, entra)
    cb = _encaixar(b, agora, chegou, horas, livre, peso, preparo, berco, entra)
    ordem, custo = (a, ca) if ca <= cb else (b, cb)
    for _ in range(tentativas if n - fixos > 1 else 0):
        i, j = np.random.randint(fixos, n), np.random.randint(fixos, n)
        if i == j:
            continue
        nova = ordem.copy()
        x = nova[i]
        if i < j:
            nova[i:j] = ordem[i + 1:j + 1]
        else:
            nova[j + 1:i + 1] = ordem[j:i]
        nova[j] = x
        c = _encaixar(nova, agora, chegou, horas, livre, peso, preparo, berco, entra)
        if c < custo - 1e-9:
            ordem, custo = nova, c
    _encaixar(ordem, agora, chegou, horas, livre, peso, preparo, berco, entra)
    return ordem, berco, entra


def planejar(agora: float, chegou, horas, livre, prioridade, ordem: str = "sugerida", teto_h: float = 720, preparo_h: float = 3, tentativas: int = 600, custo=None):
    """Plano para a fila de agora. horas[i, b]: previsão do navio i no berço b, ou infinito se não puder usar. livre[b]: hora prevista de liberação.
    custo[i]: quanto vale uma hora de espera do navio i; sem ele, todos valem o mesmo.
    Devolve a ordem, o berço e a hora prevista de entrada de cada navio."""
    chegou, horas, livre = np.asarray(chegou, float), np.asarray(horas, float), np.asarray(livre, float)
    prioridade = np.asarray(prioridade, bool)
    if ordem == "chegada":
        o = np.lexsort((chegou, ~prioridade))
        b, e = np.empty(len(o), np.int64), np.empty(len(o))
        _encaixar(o, agora, chegou, horas, livre, np.ones(len(o)), preparo_h, b, e)
        return o, b, e
    peso = np.where(prioridade, 20.0, 1.0) * (1.0 if custo is None else np.asarray(custo, float))
    return _planejar(agora, chegou, horas, livre, peso, teto_h, preparo_h, tentativas, 7)


def simular(navios: pd.DataFrame, pares: pd.DataFrame, ordem: str = "sugerida", teto_h: float = 720, preparo_h: float = 3, tentativas: int = 600) -> pd.DataFrame:
    """navios: id, pronto (horas), prioridade (contêiner), anterior (id da perna anterior na mesma escala). pares: id, berco, previsto, ocorrido (horas)."""
    ids = navios["id"].to_numpy()
    pos = {k: i for i, k in enumerate(ids)}
    nomes = np.array(sorted(pares["berco"].astype(str).unique()))
    cb = {b: j for j, b in enumerate(nomes)}
    prev, real = np.full((len(ids), len(nomes)), np.inf), np.full((len(ids), len(nomes)), np.inf)
    i, j = pares["id"].map(pos).to_numpy(), pares["berco"].astype(str).map(cb).to_numpy()
    prev[i, j], real[i, j] = pares["previsto"], pares["ocorrido"]
    chegou, prioridade = navios["pronto"].to_numpy(float).copy(), navios["prioridade"].to_numpy(bool)
    seguinte = {pos[a]: k for k, a in enumerate(navios["anterior"]) if a in pos}
    presos = set(seguinte.values())
    eventos = [(t, 0, k) for k, t in enumerate(chegou) if k not in presos]
    heapq.heapify(eventos)
    livre, estimado, usado, entrou = np.full(len(nomes), -1e9), np.full(len(nomes), -1e9), np.zeros(len(nomes)), np.zeros(len(nomes))
    fila, saida = [], {}
    while eventos:
        agora = eventos[0][0]
        while eventos and eventos[0][0] <= agora:
            _, k, x = heapq.heappop(eventos)
            if k == 0:
                fila.append(x)
        if not fila:
            continue
        f = np.array(fila)
        ativos = np.isfinite(prev[f]).any(axis=0)
        if not (livre[ativos] <= agora).any():
            continue
        # quem passou da hora prevista ainda ocupa o berço: supõe mais 15% do tempo previsto
        vaga = np.where(livre <= agora, agora, np.maximum(estimado, agora + 0.15 * usado))
        _, b, e = planejar(agora, chegou[f], prev[np.ix_(f, ativos)], vaga[ativos], prioridade[f], ordem, teto_h, preparo_h, min(tentativas, 40 * len(f)))
        onde = np.flatnonzero(ativos)[b]
        for x, bb, ee in zip(f, onde, e):
            if ee <= agora and livre[bb] <= agora:
                fim = agora + real[x, bb]
                livre[bb], estimado[bb], usado[bb] = fim + preparo_h, agora + prev[x, bb] + preparo_h, prev[x, bb]
                saida[x] = (nomes[bb], agora, fim)
                fila.remove(x)
                heapq.heappush(eventos, (livre[bb], 1, int(bb)))
                if x in seguinte:                                 # troca de berço: a segunda perna espera a primeira terminar
                    s = seguinte[x]
                    chegou[s] = max(chegou[s], fim)
                    heapq.heappush(eventos, (chegou[s], 0, s))
    r = pd.DataFrame.from_dict(saida, orient="index", columns=["berco_sim", "entra", "sai"])
    r["id"], r["espera"] = ids[r.index], r.entra - chegou[r.index]
    return r.reset_index(drop=True)
