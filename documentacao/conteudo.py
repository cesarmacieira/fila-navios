"""Texto único do estudo: alimenta a página do aplicativo, o relatório em Word e PDF e o README."""
from __future__ import annotations

import json
import re
from pathlib import Path

RAIZ = Path(__file__).parents[1]
FIGURAS = Path(__file__).parent / "figuras"
TITULO = "Previsão do tempo de berço e ordem de atracação de navios em portos brasileiros"
AUTOR, ANO = "César Macieira", "2026"
APP = "https://fila-navios.streamlit.app"
REPO = "https://github.com/cesarmacieira/fila-navios"
OBJETIVO = "Relatório técnico do piloto de previsão do tempo de berço e de ordem de atracação de navios, com o método, os dados, a validação e os resultados."


def _ler(nome: str) -> dict:
    return json.loads((RAIZ / "relatorios" / f"{nome}.json").read_text(encoding="utf-8"))


def n(v: float, casas: int = 0) -> str:
    return f"{v:,.{casas}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def pc(v: float, casas: int = 1) -> str:
    return n(100 * v, casas)


av, sim, dados, cons = _ler("avaliacao"), _ler("simulacao"), _ler("dados"), _ler("consulta")
g, ic, val, s = av["teste"]["geral"], av["teste"]["ic95"], av["validacao"]["geral"], sim["geral"]
teto = sim["teto"] // 24
NAT = {"Granel Sólido": "Granel sólido", "Granel Líquido e Gasoso": "Granel líquido e gasoso", "Carga Conteinerizada": "Contêineres", "Carga Geral": "Carga geral"}
faixa = lambda x, casas=1: f"{pc(x[0], casas)}% a {pc(x[1], casas)}%"
PROPRIA, ANTAQ = "elaboração própria.", "elaboração própria, com dados da ANTAQ (2025)."

RESUMO = (
    "Navios que esperam vaga para atracar geram custo de sobreestadia e atrasam a carga. Este trabalho apresenta um piloto que prevê quantas horas cada navio vai ocupar o berço e sugere a ordem de atracação com menor espera. "
    f"Foram usadas {n(dados['uteis'])} escalas de navios com carga, registradas pela Agência Nacional de Transportes Aquaviários de 2018 a junho de 2025. A previsão é feita no momento da chegada, com um modelo de árvores de decisão "
    f"com reforço de gradiente, que usa a carga, o berço e o ritmo das escalas já encerradas. Em {n(g['escalas'])} escalas de janeiro de 2024 a maio de 2025, fora do treino, o erro foi de {pc(g['modelo']['erro'])}% das horas de berço, "
    f"contra {pc(g['regra_ritmo']['erro'])}% da conta de toneladas pelo ritmo habitual. Na simulação da fila de 12 portos, com {n(s['navios'])} navios, a ordem sugerida reduziu a espera média em {pc(s['ganho']['queda'])}% "
    f"em relação à ordem de chegada (intervalo de 95%: {faixa(s['ganho']['ic95'])}). O ganho é simulado e supõe que todo navio esteja pronto ao chegar, o que nem sempre ocorre. O resultado está em um aplicativo aberto, em que é possível refazer a fila de um porto, editar os navios e baixar o plano.")
PALAVRAS = "portos; atracação de navios; tempo de berço; previsão; programação de filas."

tentativas = [
    ["Modelo final (LightGBM, perda de Huber, peso moderado)", "26,4", "Usado"], ["Mesmo modelo, com peso igual às horas de berço", "28,0", "Pior: poucas escalas longas dominam o ajuste"],
    ["CatBoost", "26,9 a 27,1", "Sem ganho"], ["Rede neural", "27,3 a 27,4", "Sem ganho"], ["Combinação dos modelos", "26,2 a 26,4", "Ganho pequeno para o custo de manter vários modelos"]]


def linha_erro(nome: str, z: dict) -> list[str]:
    return [nome, n(z["escalas"]), pc(z["modelo"]["erro"]), pc(z["regra_ritmo"]["erro"]), pc(z["regra_tempo"]["erro"]), pc(z["faixa"], 0)]


SECOES = [
("Introdução", [
    ("p", "O berço é o lugar do cais em que o navio encosta para carregar ou descarregar. Quando os berços estão ocupados, os navios esperam na área de fundeio. Se a espera ultrapassa o prazo combinado no contrato de afretamento, quem alugou o navio paga a sobreestadia, um valor por dia de atraso."),
    ("p", "A fila costuma seguir a ordem de chegada. Essa regra é simples, mas ignora que alguns navios ocupam o berço por um dia e outros por uma semana. Colocar um navio demorado na frente faz todos os outros esperarem. Para um único recurso, sabe-se desde Smith (1956) que atender antes as tarefas curtas reduz a soma das esperas. "
          "A escolha do berço e da ordem de cada navio é estudada como problema de alocação de berços (Bierwirth; Meisel, 2010)."),
    ("p", "Para usar essa ideia no cais, é preciso saber antes quanto tempo cada navio vai ocupar o berço. Pacheco *et al*. (2026) estudaram a previsão da permanência de navios com os mesmos registros públicos e alertaram para erros de método que fazem o resultado parecer melhor do que é, como usar informação que só existe depois da operação. Este trabalho evita esse uso: "
          "a previsão só recebe o que se conhece quando o navio chega."),
    ("sub", "Objetivos"),
    ("p", "O objetivo geral é apoiar a decisão de quem programa a atracação. Os objetivos específicos são:"),
    ("lista", ["prever, na chegada, quantas horas o navio vai ocupar cada berço possível, com uma faixa provável", "sugerir uma ordem de atracação com menor espera total e com limite para a espera de cada navio",
               "medir o erro da previsão em um período que o modelo não viu e comparar com regras simples", "medir, por simulação, quanto a ordem sugerida muda a espera em portos reais", "reunir tudo em um aplicativo de uso simples"]),
]),
("Dados", [
    ("p", "Os dados são do Estatístico Aquaviário (ANTAQ, 2025), publicado pela Agência Nacional de Transportes Aquaviários sob a Open Database License (ODbL). Para cada escala, há porto, berço, tipo de navegação, carga por mercadoria e as datas de chegada, atracação, início e fim da operação e desatracação."),
    ("p", "Em dezembro de 2026, o servidor de arquivos da agência estava fora do ar. Por isso, as tabelas foram obtidas de uma cópia pública (Pacheco, 2026), com os arquivos originais de 2018 a junho de 2025. A cópia foi usada sem alteração, mas não foi possível compará-la com o arquivo da agência."),
    ("sub", "Seleção das escalas"),
    ("p", "Ficaram as escalas de longo curso e de cabotagem em que houve movimentação de carga, com pelo menos 100 toneladas e de 2 a 720 horas de berço. A {T:funil} mostra quantas escalas restaram em cada passo."),
    ("tabela", "funil", "Escalas restantes em cada passo da seleção", ["Passo", "Escalas"], [["Atracações registradas, de 2018 a junho de 2025", n(dados["atracacoes"])], ["Longo curso e cabotagem, com data e berço", n(dados["navegacao_maritima"])],
        ["Com movimentação de pelo menos 100 toneladas", n(dados["com_carga"])], ["Com 2 a 720 horas de berço", n(dados["uteis"])]], ANTAQ),
    ("p", f"No período de teste, um navio ocupou o berço por {n(g['horas_media'])} horas em média, e metade ocupou por até {n(g['horas_mediana'])} horas. Poucos navios ficam muito mais tempo, o que torna a previsão mais difícil."),
]),
("Método", [
    ("p", "A {F:fluxo} resume o caminho, dos registros públicos ao plano de atracação."),
    ("figura", "fluxo", "Etapas do estudo", "fluxo.png", PROPRIA),
    ("sub", "O que o modelo recebe"),
    ("p", "A previsão é feita no momento da chegada. O modelo recebe a carga (mercadoria, toneladas, contêineres, sentido), o berço, o porto, o tipo de navegação e a época do ano. Recebe também o ritmo recente: a mediana de toneladas ou contêineres por hora das últimas 3, 10 e 40 escalas do mesmo grupo. "
          "Os grupos combinam berço, porto, mercadoria, navio e rota. O Apêndice A lista as entradas."),
    ("p", "Só entram no ritmo as escalas que já tinham terminado quando o navio chegou. Um teste automático altera as escalas futuras e confere que as entradas não mudam."),
    ("sub", "Modelo de previsão"),
    ("p", "Foi usado o LightGBM (Ke *et al*., 2017), que soma centenas de árvores de decisão pequenas, cada uma corrigindo o erro das anteriores. Ele aprende o logaritmo das horas de berço, com a perda de Huber (1964), menos sensível a casos extremos. O peso de cada escala é a duração elevada a 0,3: navios demorados contam mais, sem dominar o ajuste."),
    ("p", "Outros dois modelos estimam a parte baixa e a parte alta da faixa provável, os quantis de 10% e de 90%. A faixa foi depois ajustada com as escalas de 2023, por tipo de carga, para conter 80% dos casos, no espírito da regressão quantílica conforme (Romano; Patterson; Candès, 2019)."),
    ("sub", "Separação dos períodos"),
    ("p", "O modelo aprendeu com escalas até 2022, e todas as escolhas foram feitas em 2023. Depois, foi treinado de novo com dados até o fim de 2023 e medido de janeiro de 2024 a maio de 2025. O modelo do aplicativo usa a mesma receita com toda a base. "
          "Houve uma exceção, que precisa ser dita: antes da versão final, um teste rápido da ideia olhou uma vez o período de 2024 e 2025. As escolhas seguintes não usaram esse resultado."),
    ("sub", "Medida de erro e referências"),
    ("p", "O erro é a soma das diferenças absolutas entre previsto e ocorrido, dividida pela soma das horas ocorridas, como na {E:erro}."),
    ("eq", "erro", r"\mathrm{Erro} = \frac{\sum_i |\hat{y}_i - y_i|}{\sum_i y_i}"),
    ("p", "em que o numerador soma os erros das escalas, em horas, e o denominador soma as horas ocorridas."),
    ("p", "O modelo foi comparado com duas regras que um programador pode usar sem modelo: o tempo habitual, que repete a mediana de horas de escalas parecidas, e o ritmo habitual, que divide a quantidade de carga pelo ritmo mediano. Os intervalos de 95% vêm do sorteio de semanas inteiras, com repetição, porque navios da mesma semana enfrentam condições parecidas (Künsch, 1989)."),
    ("sub", "Ordem de atracação"),
    ("p", "Cada navio só pode ir a um berço do mesmo terminal que já tenha recebido a mesma mercadoria, no mesmo sentido, pelo menos cinco vezes, e com carga até 10% maior que a máxima registrada. Navios de contêiner têm janela marcada e entram antes, por ordem de chegada."),
    ("p", "O plano parte de duas ordens: a de chegada e a dos navios mais rápidos. Em seguida, muda um navio de lugar por vez, centenas de vezes, e guarda a troca quando a soma das esperas diminui. Cada navio vai para o berço em que terminaria antes. No aplicativo, a espera pode ter um custo diferente para cada navio."),
    ("p", f"Quem espera mais do que um limite vai para o começo da fila e não troca mais de lugar. O limite foi escolhido em 2023, entre 5, 10, 15, 20 e 30 dias: a maior queda da espera veio com {teto} dias. O usuário pode mudar esse valor."),
    ("sub", "Simulação da fila"),
    ("p", f"A simulação refez a fila de 12 portos de janeiro de 2024 a maio de 2025, com os mesmos navios e as mesmas horas de chegada. Sempre que um berço ficava livre, o plano era refeito com as horas previstas. Depois, o navio ocupava o berço pelas horas que de fato ocorreram. Entre dois navios, o berço ficou {n(sim['preparo_h'])} horas vazio, "
          "valor próximo da mediana de 2,8 horas observada de 2020 a 2023 quando havia fila. O primeiro mês serviu só para encher a fila e não entrou na conta."),
    ("p", "Quando o plano manda o navio para um berço diferente do real, ninguém sabe quantas horas ele levaria. Nesse caso, as horas reais foram corrigidas pela razão entre as previsões dos dois berços. Como isso pode favorecer o modelo, a simulação foi repetida sem essa correção."),
]),
("Resultados", [
    ("sub", "Tempo de berço"),
    ("p", f"O modelo errou {pc(g['modelo']['erro'])}% das horas de berço no teste (intervalo de 95%: {faixa(ic['modelo'])}). O ritmo habitual errou {pc(g['regra_ritmo']['erro'])}%, e o tempo habitual, {pc(g['regra_tempo']['erro'])}%. Em relação à melhor das duas regras, o erro caiu de {faixa(ic['reducao'], 0)}. "
          f"Em metade das escalas, a diferença foi de até {n(g['modelo']['mediano_h'], 1)} horas. A {{T:natureza}} e a {{F:natureza}} mostram o resultado por tipo de carga."),
    ("tabela", "natureza", "Erro do tempo de berço por tipo de carga no teste", ["Tipo de carga", "Escalas", "Modelo (%)", "Ritmo habitual (%)", "Tempo habitual (%)", "Dentro da faixa (%)"],
     [linha_erro(NAT[k], z) for k, z in av["teste"]["por_natureza"].items()] + [linha_erro("Total", g)], ANTAQ),
    ("figura", "natureza", "Erro do tempo de berço por tipo de carga no teste", "erro_natureza.png", ANTAQ),
    ("p", f"A faixa provável conteve {pc(g['faixa'])}% dos navios, perto dos 80% pretendidos. O modelo tende a prever um pouco menos do que ocorre: no total, faltaram {pc(-g['modelo']['vies'])}% das horas, efeito dos navios que ficam parados muito além do normal."),
    ("p", "A {T:portos} traz os dez portos e terminais com mais escalas no teste. O aplicativo mostra todos os que tiveram pelo menos 200."),
    ("tabela", "portos", "Erro do tempo de berço nos dez portos e terminais com mais escalas no teste", ["Porto ou terminal", "Escalas", "Modelo (%)", "Ritmo habitual (%)", "Tempo habitual (%)", "Dentro da faixa (%)"],
     [linha_erro(k, z) for k, z in list(av["teste"]["por_porto"].items())[:10]], ANTAQ),
    ("p", f"Na página “Prever um navio”, o usuário informa menos dados: não se pede o navio nem a rota. Com só esses dados, o erro foi de {pc(cons['erro'])}% nas {n(cons['escalas'])} escalas de teste cobertas pela página, contra {pc(cons['erro_com_tudo'])}% do modelo com todos os dados e {pc(cons['erro_regra'])}% do ritmo habitual nas mesmas escalas."),
    ("sub", "Fila simulada"),
    ("p", f"Com {n(s['navios'])} navios, a espera média caiu de {n(s['chegada']['media'], 1)} para {n(s['sugerida']['media'], 1)} horas, uma queda de {pc(s['ganho']['queda'])}% (intervalo de 95%: {faixa(s['ganho']['ic95'])}). Sem a correção das horas entre berços, a queda foi de {pc(s['ganho_mesmas_horas']['queda'])}% "
          f"({faixa(s['ganho_mesmas_horas']['ic95'])}). A {{T:simulacao}} e a {{F:simulacao}} mostram cada porto."),
    ("tabela", "simulacao", "Espera média simulada por porto, em horas", ["Porto", "Navios", "Ordem de chegada", "Ordem sugerida", "Queda (%)", "Intervalo de 95% da queda (%)"],
     [[k, n(z["navios"]), n(z["chegada"]["media"]), n(z["sugerida"]["media"]), pc(z["ganho"]["queda"], 0), f"{pc(z['ganho']['ic95'][0])} a {pc(z['ganho']['ic95'][1])}".replace('-', '−')] for k, z in sorted(sim["portos"].items(), key=lambda z: -z[1]["chegada"]["media"])],
     ANTAQ + " Nota: não inclui navios de contêiner. Limite de espera de 30 dias."),
    ("figura", "simulacao", "Espera média simulada por porto nas duas ordens", "simulacao.png", ANTAQ),
    ("p", f"O ganho é maior onde a fila é longa e há mais de um berço possível. Onde quase não há espera, trocar a ordem muda pouco. Em Itaguaí e em Vitória, o intervalo inclui zero, e não dá para afirmar que houve ganho."),
    ("p", f"A previsão faz diferença. Com o ritmo habitual no lugar do modelo, a mesma busca reduz a espera em {pc(s['ganho_regra']['queda'])}%. Com as horas exatas, o que é impossível na prática, a queda seria de {pc(s['ganho_perfeita']['queda'])}%."),
    ("p", f"A ordem sugerida também tem perdedores: {pc(s['esperam_mais'], 0)}% dos navios esperam mais do que na ordem de chegada, e {pc(s['esperam_mais_de_5_dias_a_mais'], 0)}% esperam mais de cinco dias a mais. Um limite menor protege esses navios e reduz o ganho: em 2023, a queda foi de {pc(sim['tetos_2023']['360'])}% com 15 dias e de {pc(sim['tetos_2023']['720'])}% com 30."),
    ("sub", "Alternativas testadas"),
    ("p", "A {T:tentativas} reúne o que foi testado em 2023, antes da medição final."),
    ("tabela", "tentativas", "Alternativas testadas na validação de 2023", ["Alternativa", "Erro (%)", "Decisão"], tentativas, ANTAQ + " Nota: os testes foram feitos em rodadas diferentes, e diferenças de poucos décimos não são conclusivas."),
    ("p", "Também foram testados, sem ganho útil:"),
    ("lista", ["treinar de novo a cada trimestre", "incluir origem e destino da carga em detalhe",
               "usar a chuva: mesmo conhecendo a chuva exata dos cinco dias seguintes, com dados do projeto POWER (NASA, 2026), o erro cairia menos de um ponto; uma previsão de chuva real ajudaria ainda menos"]),
]),
("Limitações", [
    ("lista", ["o ganho da fila é simulado e não foi testado na operação de um porto",
               f"a espera registrada é bem maior que a simulada: em Paranaguá, {n(sim['portos']['Paranaguá']['espera_registrada'])} horas contra {n(sim['portos']['Paranaguá']['chegada']['media'])}; em Itaqui, {n(sim['portos']['Itaqui']['espera_registrada'])} contra {n(sim['portos']['Itaqui']['chegada']['media'])}, porque a espera real também depende de carga pronta, documentos, maré, calado, contratos e prioridades, que não estão nos dados",
               "a simulação supõe que todo navio esteja pronto para atracar quando chega",
               "a quantidade de carga usada é a movimentada; na prática, só se conhece a planejada, e a diferença entre as duas não pôde ser medida",
               "o comprimento e o calado do navio não são verificados: o critério é o que cada berço já recebeu",
               "greve, acidente, quebra de equipamento e chuva não são previstos",
               "os dados terminam em junho de 2025; mudanças posteriores nos portos exigem treinar de novo"]),
    ("p", "O próximo passo é ligar o aplicativo à programação de um porto ou terminal. Com a carga planejada, a hora em que cada navio fica pronto e as regras de prioridade, a fila pode ser acompanhada no dia a dia e o ganho, medido de verdade."),
]),
("Como reproduzir", [
    ("p", f"O código está em repositório público, no endereço {REPO}. É preciso ter Python 3.12. Não é necessário ter placa de vídeo, senha nem chave de acesso. Para abrir o aplicativo com os dados já preparados, use:"),
    ("codigo", "pip install -r requirements.txt\nstreamlit run app.py"),
    ("p", "Para refazer o estudo, instale também `requirements-treino.txt` e siga o {Q:etapas}."),
    ("quadro", "etapas", "Etapas para refazer o estudo", ["Etapa", "Comando", "O que faz"], [
        ["1", "`python 01_obter_dados.py`", "Baixa as tabelas da ANTAQ (cerca de 3,3 GB em disco)"], ["2", "`python 02_preparar_dados.py`", "Junta tudo em uma linha por escala"],
        ["3", "`python 03_treinar.py`", "Monta as entradas e treina os modelos"], ["4", "`python 04_avaliar.py`", "Mede o erro e compara com as regras"], ["5", "`python 05_simular_fila.py`", "Escolhe o limite de espera e simula a fila"],
        ["6", "`python 06_preparar_app.py`", "Gera os arquivos do aplicativo"], ["7", "`python 07_gerar_relatorio.py`", "Monta as figuras, este relatório e o README"]], PROPRIA),
    ("p", "Os testes automáticos rodam com `python -m pytest tests`. O Apêndice B descreve os arquivos usados pelo aplicativo."),
]),
("Considerações finais", [
    ("p", f"O piloto mostra que os registros públicos bastam para prever o tempo de berço com erro de {pc(g['modelo']['erro'], 0)}%, menor que o das regras simples em todos os tipos de carga. Mostra também que essa previsão, usada para ordenar a fila, reduz a espera simulada em cerca de {pc(s['ganho']['queda'], 0)}%, sem nenhum equipamento novo no cais."),
    ("p", "O ganho não é igual em todos os portos nem para todos os navios. Por isso, o aplicativo mostra quem espera mais, permite limitar a espera e deixa a decisão com quem programa a atracação."),
]),
]

ACESSO = "Acesso em: 30 dez. 2026."
REFERENCIAS = [
    f"AGÊNCIA NACIONAL DE TRANSPORTES AQUAVIÁRIOS (Brasil). **Estatístico Aquaviário**. Brasília, DF: ANTAQ, 2025. Conjunto de dados. Disponível em: https://dados.gov.br/dados/conjuntos-dados/estatistico-aquaviario-ea. {ACESSO}",
    "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. **ABNT NBR 10719**: informação e documentação: relatório técnico e/ou científico: apresentação. Rio de Janeiro: ABNT, 2025.",
    "BIERWIRTH, C.; MEISEL, F. A survey of berth allocation and quay crane scheduling problems in container terminals. **European Journal of Operational Research**, v. 202, n. 3, p. 615-627, 2010. DOI: https://doi.org/10.1016/j.ejor.2009.05.031.",
    "HUBER, P. J. Robust estimation of a location parameter. **The Annals of Mathematical Statistics**, v. 35, n. 1, p. 73-101, 1964. DOI: https://doi.org/10.1214/aoms/1177703732.",
    f"KE, G. *et al*. LightGBM: a highly efficient gradient boosting decision tree. **Advances in Neural Information Processing Systems**, v. 30, 2017. Disponível em: https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html. {ACESSO}",
    "KÜNSCH, H. R. The jackknife and the bootstrap for general stationary observations. **The Annals of Statistics**, v. 17, n. 3, p. 1217-1241, 1989. DOI: https://doi.org/10.1214/aos/1176347265.",
    f"NATIONAL AERONAUTICS AND SPACE ADMINISTRATION. **Prediction Of Worldwide Energy Resources (POWER)**. Hampton: NASA, 2026. Conjunto de dados. Disponível em: https://power.larc.nasa.gov/. {ACESSO}",
    "PACHECO, E. C. B. **ANTAQ ship-turnaround dataset and reproduction artifacts**. [S. l.]: Zenodo, 2026. Conjunto de dados. DOI: https://doi.org/10.5281/zenodo.20549767.",
    "PACHECO, E. C. B. *et al*. Methodological pitfalls in predicting ship turnaround time at Brazilian ports: an empirical audit and a reproducible pipeline. **IEEE Transactions on Intelligent Transportation Systems**, 2026.",
    f"ROMANO, Y.; PATTERSON, E.; CANDÈS, E. Conformalized quantile regression. **Advances in Neural Information Processing Systems**, v. 32, 2019. Disponível em: https://arxiv.org/abs/1905.03222. {ACESSO}",
    "SMITH, W. E. Various optimizers for single-stage production. **Naval Research Logistics Quarterly**, v. 3, n. 1-2, p. 59-66, 1956. DOI: https://doi.org/10.1002/nav.3800030106.",
]
SIGLAS = [("ANTAQ", "Agência Nacional de Transportes Aquaviários"), ("CSV", "Arquivo de texto com valores separados (comma-separated values)"), ("IMO", "Número de registro do navio na Organização Marítima Internacional"),
          ("NASA", "National Aeronautics and Space Administration"), ("ODbL", "Open Database License"), ("TEU", "Unidade equivalente a um contêiner de 20 pés")]

APENDICES = [
("Entradas do modelo", [
    ("p", "O {Q:entradas} agrupa as entradas do modelo. Todas são conhecidas quando o navio chega, com a ressalva de que a quantidade registrada é a movimentada."),
    ("quadro", "entradas", "Entradas do modelo, por grupo", ["Grupo", "O que contém"], [
        ["Local", "Berço, porto, terminal, latitude e longitude"], ["Carga", "Mercadoria principal e segunda mercadoria, tipo, acondicionamento, toneladas, contêineres, TEU, parte embarcada, parte em contêiner e parte vazia"],
        ["Viagem", "Tipo de navegação, sentido, nacionalidade do armador, número de mercadorias e de rotas"], ["Época", "Mês, dia da semana e ano"],
        ["Ritmo recente", "Mediana do ritmo das últimas 3, 10 e 40 escalas de nove grupos, que combinam berço, porto, mercadoria, tipo de carga, navio e rota"],
        ["Tempo recente", "Mediana das horas de berço das últimas 15 escalas dos mesmos grupos"], ["Carga em relação ao habitual", "Diferença entre a carga do navio e a mediana das últimas 15 escalas de cada grupo"],
        ["Paradas recentes", "Parte do tempo parada no berço e parte parada por chuva nas últimas 15 escalas"], ["Conta do ritmo habitual", "A previsão da regra simples, que o modelo corrige"]], PROPRIA)]),
("Arquivos usados pelo aplicativo", [
    ("p", "O aplicativo lê só arquivos já preparados, descritos no {Q:arquivos}. Eles derivam da base da ANTAQ e seguem a mesma licença, a ODbL. O número IMO dos navios foi retirado."),
    ("quadro", "arquivos", "Arquivos do aplicativo", ["Arquivo", "Conteúdo"], [
        ["`dados_app/fila_navios.parquet`", "Escalas de 12 portos no período de teste, com a previsão feita na chegada"], ["`dados_app/fila_pares.parquet`", "Horas previstas de cada navio em cada berço possível"],
        ["`dados_app/simulacao_mensal.parquet`", "Espera média simulada, por porto e mês"], ["`dados_app/perfil.parquet`", "O que é usual em cada berço, por mercadoria e sentido"],
        ["`dados_app/estado_*.parquet`", "Medianas mais recentes de cada grupo"], ["`dados_app/amostra_teste.parquet`", "Amostra de 4.000 escalas para o gráfico de previsto e ocorrido"],
        ["`modelos/app.joblib`", "Modelos treinados com toda a base"], ["`relatorios/*.json`", "Medidas de erro, simulação e base"]], PROPRIA)]),
]


def _numerar() -> dict[str, int]:
    """Número de cada tabela, quadro, figura e equação, na ordem em que aparecem."""
    conta, saida = {}, {}
    for _, blocos in SECOES + APENDICES:
        for b in blocos:
            if b[0] in ("tabela", "quadro", "figura", "eq"):
                letra = {"tabela": "T", "quadro": "Q", "figura": "F", "eq": "E"}[b[0]]
                conta[letra] = conta.get(letra, 0) + 1
                assert f"{letra}:{b[1]}" not in saida, b[1]
                saida[f"{letra}:{b[1]}"] = conta[letra]
    return saida


NUMERO = _numerar()
NOME = {"T": "Tabela", "Q": "Quadro", "F": "Figura"}


def texto(t: str) -> str:
    """Troca as chamadas {T:chave} pelo nome numerado."""
    f = lambda m: f"Equação ({NUMERO[m[0][1:-1]]})" if m[1] == "E" else f"{NOME[m[1]]} {NUMERO[m[0][1:-1]]}"
    return re.sub(r"\{([TQFE]):\w+\}", f, t)
