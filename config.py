"""Caminhos, datas e regras de seleção usadas em todas as etapas."""
from pathlib import Path

RAIZ = Path(__file__).parent
BRUTOS = RAIZ / "data" / "brutos"
PROC = RAIZ / "data" / "processados"
APP = RAIZ / "dados_app"
MODELOS = RAIZ / "modelos"
RELATORIOS = RAIZ / "relatorios"

ANOS = range(2018, 2026)
# Cópia pública das tabelas da ANTAQ, sem alteração, usada enquanto o servidor da agência está fora do ar
FONTE = "https://zenodo.org/api/records/20549767/files/antaq-turnaround-data-v1.2.zip/content"

# Períodos pela data de atracação: treino até o fim de 2022, escolhas em 2023, medição final depois
INICIO_VALIDACAO = "2023-01-01"
INICIO_TESTE = "2024-01-01"
FIM_TESTE = "2025-06-01"      # junho de 2025 está incompleto na base

TONELADAS_MIN = 100
HORAS_MIN, HORAS_MAX = 2, 720
NAVEGACAO = ("Longo Curso", "Cabotagem")
PREPARO_H = 3.0               # horas entre dois navios no mesmo berço: mediana de 2,8 h quando havia fila, de 2020 a 2023
