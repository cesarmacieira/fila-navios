import importlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fila.atributos import ENTRADAS, HISTORICO, completar, preparar
from fila.consulta import SEM_CONSULTA, completar_com_estado, estado
from fila.painel import horas_por_berco, plano, situacao
from fila.simulador import planejar, simular

RAIZ = Path(__file__).parents[1]
BASE = RAIZ / "data" / "processados" / "atracacoes.parquet"
precisa_da_base = pytest.mark.skipif(not BASE.exists(), reason="rode as etapas 01 e 02 antes")


@pytest.fixture(scope="module")
def escalas():
    d = pd.read_parquet(BASE)
    return preparar(d[(d.porto.isin(["Imbituba", "Aratu"])) & (d.atracacao >= "2021")])


@precisa_da_base
def test_entradas_nao_usam_o_futuro(escalas):
    corte = pd.Timestamp("2023-06-01")
    antes = completar(escalas, escalas[escalas.quando < corte])
    mudado = escalas.copy()
    futuro = mudado.desatracacao >= corte
    mudado.loc[futuro, ["lritmo", "lh", "lu", "parado", "chuva"]] = 99.0
    depois = completar(mudado, escalas[escalas.quando < corte])
    colunas = [h[0] for h in HISTORICO]
    pd.testing.assert_frame_equal(antes[colunas], depois[colunas])
    assert futuro.sum() > 100 and antes[colunas].notna().any().all()


@precisa_da_base
def test_estado_do_aplicativo_da_o_mesmo_resultado_da_base(escalas):
    corte = pd.Timestamp("2024-03-01")
    hist = escalas[escalas.desatracacao < corte]
    cons = escalas[escalas.quando >= corte].head(200).copy()
    cons["quando"] = pd.Series(corte, index=cons.index).astype(escalas.quando.dtype)
    a, b = completar(hist, cons), completar_com_estado(estado(hist), cons)
    fora = [h[0] for h in HISTORICO if h[1] in SEM_CONSULTA] + [f"carga_{k}" for k in SEM_CONSULTA]
    colunas = [c for c in ENTRADAS if c not in fora]
    pd.testing.assert_frame_equal(a[colunas], b[colunas], check_dtype=False)


def test_ordem_sugerida_poe_os_rapidos_antes():
    # exemplo da página "Como funciona": 100, 20 e 30 horas em um berço
    h = np.array([[100.0], [20.0], [30.0]])
    _, _, chegada = planejar(0, [-3, -2, -1], h, [0], [False] * 3, "chegada", preparo_h=0)
    _, _, sugerida = planejar(0, [-3, -2, -1], h, [0], [False] * 3, "sugerida", preparo_h=0)
    assert list(chegada) == [0, 100, 120] and list(sugerida) == [50, 0, 20]


def test_limite_de_espera_e_janela_marcada():
    h = np.array([[100.0], [20.0], [30.0]])
    _, _, e = planejar(0, [-800, -2, -1], h, [0], [False] * 3, "sugerida", teto_h=720, preparo_h=0)
    assert e[0] == 0                                  # passou do limite: entra primeiro
    _, _, e = planejar(0, [-3, -2, -1], h, [0], [False, False, True], "chegada", preparo_h=0)
    assert e[2] == 0                                  # janela marcada: entra primeiro
    _, _, e = planejar(0, [-3, -2, -1], h, [0], [False] * 3, "sugerida", preparo_h=0, custo=[50, 1, 1])
    assert e[0] == 0                                  # espera muito cara: entra primeiro


def test_simulacao_nao_sobrepoe_navios_e_respeita_berco():
    r = np.random.default_rng(1)
    k = 80
    nav = pd.DataFrame({"id": np.arange(k), "pronto": np.sort(r.uniform(0, 900, k)), "prioridade": r.random(k) < 0.2, "anterior": None})
    pares = pd.DataFrame([(i, b, *(2 * [r.uniform(10, 60)])) for i in range(k) for b in "ABC" if b == "A" or r.random() < 0.6], columns=["id", "berco", "previsto", "ocorrido"])
    pares["ocorrido"] *= r.uniform(0.7, 1.4, len(pares))
    for ordem in ("chegada", "sugerida"):
        s = simular(nav, pares, ordem, preparo_h=3)
        assert len(s) == k and (s.espera >= 0).all()
        m = s.merge(pares, left_on=["id", "berco_sim"], right_on=["id", "berco"])
        assert len(m) == k and np.allclose(m.sai - m.entra, m.ocorrido)
        for _, g in s.sort_values("entra").groupby("berco_sim"):
            assert (g.entra.to_numpy()[1:] >= g.sai.to_numpy()[:-1] + 3 - 1e-6).all()


def test_plano_do_painel_usa_so_bercos_possiveis_e_nao_piora():
    n, p = pd.read_parquet(RAIZ / "dados_app" / "fila_navios.parquet"), pd.read_parquet(RAIZ / "dados_app" / "fila_pares.parquet")
    n["berco"] = n.berco.astype(str)
    for porto, dia in (("Paranaguá", "2025-03-15 08:00"), ("Santos", "2024-09-05 08:00"), ("Itaqui", "2024-07-10 08:00"), ("Imbituba", "2024-10-20 08:00")):
        agora = pd.Timestamp(dia)
        no_berco, fila = situacao(n, porto, agora)
        assert len(fila) > 3 and (no_berco.saida_prevista > agora).all()
        h = horas_por_berco(p, fila.id.tolist())
        f = fila.assign(custo_dia=20.0)
        a, b = (plano(f, h, no_berco, agora, o, 30, 3) for o in ("chegada", "sugerida"))
        assert all(np.isfinite(h.loc[i, x]) for i, x in zip(b.id, b.berco))
        assert sorted(b.id) == sorted(fila.id) and b.espera_h.sum() <= a.espera_h.sum()


def test_arquivos_do_aplicativo_nao_tem_numero_do_navio():
    for a in (RAIZ / "dados_app").glob("*.parquet"):
        assert "imo" not in pd.read_parquet(a).columns, a.name


def test_documentacao_nao_tem_referencia_cruzada_perdida():
    d = importlib.import_module("documentacao.conteudo")
    for _, blocos in [*d.SECOES, *d.APENDICES]:
        for b in blocos:
            for t in (b[1] if b[0] == "lista" else [b[1]] if b[0] == "p" else []):
                assert "{" not in d.texto(t), t
