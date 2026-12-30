from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).parents[1]


def abrir(pagina: str = "") -> AppTest:
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60).run()
    if pagina:
        app.switch_page(f"paginas/{pagina}.py").run()
    assert not app.exception
    return app


def test_fila_abre_em_todos_os_portos():
    app = abrir()
    for porto in app.selectbox(key="porto").options:
        for dia in (date(2024, 2, 1), date(2024, 9, 5), date(2025, 5, 20)):
            app.selectbox(key="porto").select(porto)
            app.date_input(key="dia").set_value(dia).run()
            assert not app.exception, (porto, dia)
    app.number_input(key="teto").set_value(5)
    app.number_input(key="diaria").set_value(0).run()
    assert not app.exception


@pytest.mark.parametrize("parte", range(4))
def test_previsao_abre_em_todos_os_portos(parte):
    app = abrir("prever_navio")
    p = pd.read_parquet(RAIZ / "dados_app" / "perfil.parquet")
    for cod in sorted(p.cod_porto.unique())[parte::4]:
        app.selectbox(key="pv_porto").set_value(cod).run()
        assert not app.exception, cod
        for t in p[p.cod_porto == cod].natureza.unique():
            app.selectbox(key="pv_nat").set_value(t).run()
            assert not app.exception, (cod, t)


def test_quantidade_grande_demais_avisa():
    app = abrir("prever_navio")
    app.number_input[0].set_value(500_000).run()
    assert not app.exception and app.warning


def test_demais_paginas():
    abrir("resultados")
    abrir("como_funciona")
    app = abrir("documentacao")
    for secao in app.radio[0].options:
        app.radio[0].set_value(secao).run()
        assert not app.exception, secao
