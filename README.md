# Previsão do tempo de berço e ordem de atracação de navios em portos brasileiros

César Macieira, 2026

**Aplicativo:** https://fila-navios.streamlit.app  
**Relatório técnico:** [PDF](documentacao/relatorio_tecnico.pdf) e [Word](documentacao/relatorio_tecnico.docx)

## Resumo

Navios que esperam vaga para atracar geram custo de sobreestadia e atrasam a carga. Este trabalho apresenta um piloto que prevê quantas horas cada navio vai ocupar o berço e sugere a ordem de atracação com menor espera. Foram usadas 226.895 escalas de navios com carga, registradas pela Agência Nacional de Transportes Aquaviários de 2018 a junho de 2025. A previsão é feita no momento da chegada, com um modelo de árvores de decisão com reforço de gradiente, que usa a carga, o berço e o ritmo das escalas já encerradas. Em 43.245 escalas de janeiro de 2024 a maio de 2025, fora do treino, o erro foi de 25,1% das horas de berço, contra 32,8% da conta de toneladas pelo ritmo habitual. Na simulação da fila de 12 portos, com 13.370 navios, a ordem sugerida reduziu a espera média em 17,7% em relação à ordem de chegada (intervalo de 95%: 15,0% a 20,4%). O ganho é simulado e supõe que todo navio esteja pronto ao chegar, o que nem sempre ocorre. O resultado está em um aplicativo aberto, em que é possível refazer a fila de um porto, editar os navios e baixar o plano.

**Palavras-chave:** portos; atracação de navios; tempo de berço; previsão; programação de filas.

## Sumário

1. Introdução
2. Dados
3. Método
4. Resultados
5. Limitações
6. Como reproduzir
7. Considerações finais

Referências, Apêndice A e Apêndice B e Licenças

## 1 Introdução

O berço é o lugar do cais em que o navio encosta para carregar ou descarregar. Quando os berços estão ocupados, os navios esperam na área de fundeio. Se a espera ultrapassa o prazo combinado no contrato de afretamento, quem alugou o navio paga a sobreestadia, um valor por dia de atraso.

A fila costuma seguir a ordem de chegada. Essa regra é simples, mas ignora que alguns navios ocupam o berço por um dia e outros por uma semana. Colocar um navio demorado na frente faz todos os outros esperarem. Para um único recurso, sabe-se desde Smith (1956) que atender antes as tarefas curtas reduz a soma das esperas. A escolha do berço e da ordem de cada navio é estudada como problema de alocação de berços (Bierwirth; Meisel, 2010).

Para usar essa ideia no cais, é preciso saber antes quanto tempo cada navio vai ocupar o berço. Pacheco *et al*. (2026) estudaram a previsão da permanência de navios com os mesmos registros públicos e alertaram para erros de método que fazem o resultado parecer melhor do que é, como usar informação que só existe depois da operação. Este trabalho evita esse uso: a previsão só recebe o que se conhece quando o navio chega.

### 1.1 Objetivos

O objetivo geral é apoiar a decisão de quem programa a atracação. Os objetivos específicos são:

- a) prever, na chegada, quantas horas o navio vai ocupar cada berço possível, com uma faixa provável;
- b) sugerir uma ordem de atracação com menor espera total e com limite para a espera de cada navio;
- c) medir o erro da previsão em um período que o modelo não viu e comparar com regras simples;
- d) medir, por simulação, quanto a ordem sugerida muda a espera em portos reais;
- e) reunir tudo em um aplicativo de uso simples.

## 2 Dados

Os dados são do Estatístico Aquaviário (ANTAQ, 2025), publicado pela Agência Nacional de Transportes Aquaviários sob a Open Database License (ODbL). Para cada escala, há porto, berço, tipo de navegação, carga por mercadoria e as datas de chegada, atracação, início e fim da operação e desatracação.

Em dezembro de 2026, o servidor de arquivos da agência estava fora do ar. Por isso, as tabelas foram obtidas de uma cópia pública (Pacheco, 2026), com os arquivos originais de 2018 a junho de 2025. A cópia foi usada sem alteração, mas não foi possível compará-la com o arquivo da agência.

### 2.1 Seleção das escalas

Ficaram as escalas de longo curso e de cabotagem em que houve movimentação de carga, com pelo menos 100 toneladas e de 2 a 720 horas de berço. A Tabela 1 mostra quantas escalas restaram em cada passo.

**Tabela 1 – Escalas restantes em cada passo da seleção**

| Passo | Escalas |
| --- | --- |
| Atracações registradas, de 2018 a junho de 2025 | 653.462 |
| Longo curso e cabotagem, com data e berço | 259.303 |
| Com movimentação de pelo menos 100 toneladas | 227.187 |
| Com 2 a 720 horas de berço | 226.895 |

Fonte: elaboração própria, com dados da ANTAQ (2025).

No período de teste, um navio ocupou o berço por 54 horas em média, e metade ocupou por até 38 horas. Poucos navios ficam muito mais tempo, o que torna a previsão mais difícil.

## 3 Método

A Figura 1 resume o caminho, dos registros públicos ao plano de atracação.

**Figura 1 – Etapas do estudo**

![Etapas do estudo](documentacao/figuras/fluxo.png)

Fonte: elaboração própria.

### 3.1 O que o modelo recebe

A previsão é feita no momento da chegada. O modelo recebe a carga (mercadoria, toneladas, contêineres, sentido), o berço, o porto, o tipo de navegação e a época do ano. Recebe também o ritmo recente: a mediana de toneladas ou contêineres por hora das últimas 3, 10 e 40 escalas do mesmo grupo. Os grupos combinam berço, porto, mercadoria, navio e rota. O Apêndice A lista as entradas.

Só entram no ritmo as escalas que já tinham terminado quando o navio chegou. Um teste automático altera as escalas futuras e confere que as entradas não mudam.

### 3.2 Modelo de previsão

Foi usado o LightGBM (Ke *et al*., 2017), que soma centenas de árvores de decisão pequenas, cada uma corrigindo o erro das anteriores. Ele aprende o logaritmo das horas de berço, com a perda de Huber (1964), menos sensível a casos extremos. O peso de cada escala é a duração elevada a 0,3: navios demorados contam mais, sem dominar o ajuste.

Outros dois modelos estimam a parte baixa e a parte alta da faixa provável, os quantis de 10% e de 90%. A faixa foi depois ajustada com as escalas de 2023, por tipo de carga, para conter 80% dos casos, no espírito da regressão quantílica conforme (Romano; Patterson; Candès, 2019).

### 3.3 Separação dos períodos

O modelo aprendeu com escalas até 2022, e todas as escolhas foram feitas em 2023. Depois, foi treinado de novo com dados até o fim de 2023 e medido de janeiro de 2024 a maio de 2025. O modelo do aplicativo usa a mesma receita com toda a base. Houve uma exceção, que precisa ser dita: antes da versão final, um teste rápido da ideia olhou uma vez o período de 2024 e 2025. As escolhas seguintes não usaram esse resultado.

### 3.4 Medida de erro e referências

O erro é a soma das diferenças absolutas entre previsto e ocorrido, dividida pela soma das horas ocorridas, como na Equação (1).

$$ \mathrm{Erro} = \frac{\sum_i |\hat{y}_i - y_i|}{\sum_i y_i} \qquad (1) $$

em que o numerador soma os erros das escalas, em horas, e o denominador soma as horas ocorridas.

O modelo foi comparado com duas regras que um programador pode usar sem modelo: o tempo habitual, que repete a mediana de horas de escalas parecidas, e o ritmo habitual, que divide a quantidade de carga pelo ritmo mediano. Os intervalos de 95% vêm do sorteio de semanas inteiras, com repetição, porque navios da mesma semana enfrentam condições parecidas (Künsch, 1989).

### 3.5 Ordem de atracação

Cada navio só pode ir a um berço do mesmo terminal que já tenha recebido a mesma mercadoria, no mesmo sentido, pelo menos cinco vezes, e com carga até 10% maior que a máxima registrada. Navios de contêiner têm janela marcada e entram antes, por ordem de chegada.

O plano parte de duas ordens: a de chegada e a dos navios mais rápidos. Em seguida, muda um navio de lugar por vez, centenas de vezes, e guarda a troca quando a soma das esperas diminui. Cada navio vai para o berço em que terminaria antes. No aplicativo, a espera pode ter um custo diferente para cada navio.

Quem espera mais do que um limite vai para o começo da fila e não troca mais de lugar. O limite foi escolhido em 2023, entre 5, 10, 15, 20 e 30 dias: a maior queda da espera veio com 30 dias. O usuário pode mudar esse valor.

### 3.6 Simulação da fila

A simulação refez a fila de 12 portos de janeiro de 2024 a maio de 2025, com os mesmos navios e as mesmas horas de chegada. Sempre que um berço ficava livre, o plano era refeito com as horas previstas. Depois, o navio ocupava o berço pelas horas que de fato ocorreram. Entre dois navios, o berço ficou 3 horas vazio, valor próximo da mediana de 2,8 horas observada de 2020 a 2023 quando havia fila. O primeiro mês serviu só para encher a fila e não entrou na conta.

Quando o plano manda o navio para um berço diferente do real, ninguém sabe quantas horas ele levaria. Nesse caso, as horas reais foram corrigidas pela razão entre as previsões dos dois berços. Como isso pode favorecer o modelo, a simulação foi repetida sem essa correção.

## 4 Resultados

### 4.1 Tempo de berço

O modelo errou 25,1% das horas de berço no teste (intervalo de 95%: 24,7% a 25,4%). O ritmo habitual errou 32,8%, e o tempo habitual, 35,4%. Em relação à melhor das duas regras, o erro caiu de 22% a 25%. Em metade das escalas, a diferença foi de até 5,9 horas. A Tabela 2 e a Figura 2 mostram o resultado por tipo de carga.

**Tabela 2 – Erro do tempo de berço por tipo de carga no teste**

| Tipo de carga | Escalas | Modelo (%) | Ritmo habitual (%) | Tempo habitual (%) | Dentro da faixa (%) |
| --- | --- | --- | --- | --- | --- |
| Granel sólido | 15.376 | 25,2 | 29,1 | 34,1 | 79 |
| Contêineres | 11.699 | 22,2 | 31,4 | 35,5 | 83 |
| Granel líquido e gasoso | 11.150 | 22,6 | 33,3 | 32,6 | 80 |
| Carga geral | 5.020 | 30,0 | 44,1 | 43,1 | 77 |
| Total | 43.245 | 25,1 | 32,8 | 35,4 | 80 |

Fonte: elaboração própria, com dados da ANTAQ (2025).

**Figura 2 – Erro do tempo de berço por tipo de carga no teste**

![Erro do tempo de berço por tipo de carga no teste](documentacao/figuras/erro_natureza.png)

Fonte: elaboração própria, com dados da ANTAQ (2025).

A faixa provável conteve 80,4% dos navios, perto dos 80% pretendidos. O modelo tende a prever um pouco menos do que ocorre: no total, faltaram 5,8% das horas, efeito dos navios que ficam parados muito além do normal.

A Tabela 3 traz os dez portos e terminais com mais escalas no teste. O aplicativo mostra todos os que tiveram pelo menos 200.

**Tabela 3 – Erro do tempo de berço nos dez portos e terminais com mais escalas no teste**

| Porto ou terminal | Escalas | Modelo (%) | Ritmo habitual (%) | Tempo habitual (%) | Dentro da faixa (%) |
| --- | --- | --- | --- | --- | --- |
| Santos | 6.428 | 24,0 | 32,1 | 35,2 | 82 |
| Paranaguá | 3.219 | 25,4 | 30,9 | 38,1 | 80 |
| Suape | 2.251 | 20,8 | 32,5 | 34,9 | 82 |
| Rio Grande | 1.780 | 25,8 | 30,1 | 34,9 | 82 |
| Rio de Janeiro | 1.735 | 28,3 | 43,6 | 44,6 | 84 |
| Itaqui | 1.326 | 19,2 | 27,6 | 33,6 | 77 |
| Vila do Conde | 1.130 | 24,4 | 36,1 | 33,3 | 81 |
| Terminal Portuário do Pecém | 1.058 | 22,8 | 27,1 | 37,9 | 73 |
| Terminal Aquaviário de São Sebastião (Almirante Barroso) | 1.005 | 21,6 | 33,8 | 28,2 | 78 |
| Porto Itapoá Terminais Portuários | 933 | 21,7 | 34,9 | 32,3 | 88 |

Fonte: elaboração própria, com dados da ANTAQ (2025).

Na página “Prever um navio”, o usuário informa menos dados: não se pede o navio nem a rota. Com só esses dados, o erro foi de 26,5% nas 40.119 escalas de teste cobertas pela página, contra 24,3% do modelo com todos os dados e 30,8% do ritmo habitual nas mesmas escalas.

### 4.2 Fila simulada

Com 13.370 navios, a espera média caiu de 59,3 para 48,8 horas, uma queda de 17,7% (intervalo de 95%: 15,0% a 20,4%). Sem a correção das horas entre berços, a queda foi de 15,0% (12,2% a 17,2%). A Tabela 4 e a Figura 3 mostram cada porto.

**Tabela 4 – Espera média simulada por porto, em horas**

| Porto | Navios | Ordem de chegada | Ordem sugerida | Queda (%) | Intervalo de 95% da queda (%) |
| --- | --- | --- | --- | --- | --- |
| Imbituba | 315 | 200 | 154 | 23 | 13,3 a 28,5 |
| São Francisco do Sul | 610 | 136 | 116 | 15 | 7,2 a 21,1 |
| Paranaguá | 1.731 | 136 | 113 | 17 | 11,5 a 21,3 |
| Itaqui | 1.264 | 76 | 52 | 31 | 24,4 a 36,3 |
| Itaguaí | 565 | 62 | 58 | 7 | −1,9 a 16,6 |
| Vila do Conde | 858 | 61 | 46 | 24 | 13,5 a 31,4 |
| Santos | 3.837 | 38 | 33 | 13 | 6,9 a 19,4 |
| Aratu | 662 | 37 | 33 | 11 | 8,2 a 13,0 |
| Rio Grande | 1.015 | 32 | 26 | 19 | 0,9 a 29,3 |
| Fortaleza | 447 | 18 | 17 | 4 | 0,6 a 6,4 |
| Vitória | 657 | 13 | 12 | 8 | −0,4 a 17,5 |
| Suape | 1.409 | 6 | 5 | 12 | 5,2 a 17,7 |

Fonte: elaboração própria, com dados da ANTAQ (2025). Nota: não inclui navios de contêiner. Limite de espera de 30 dias.

**Figura 3 – Espera média simulada por porto nas duas ordens**

![Espera média simulada por porto nas duas ordens](documentacao/figuras/simulacao.png)

Fonte: elaboração própria, com dados da ANTAQ (2025).

O ganho é maior onde a fila é longa e há mais de um berço possível. Onde quase não há espera, trocar a ordem muda pouco. Em Itaguaí e em Vitória, o intervalo inclui zero, e não dá para afirmar que houve ganho.

A previsão faz diferença. Com o ritmo habitual no lugar do modelo, a mesma busca reduz a espera em 9,3%. Com as horas exatas, o que é impossível na prática, a queda seria de 22,7%.

A ordem sugerida também tem perdedores: 13% dos navios esperam mais do que na ordem de chegada, e 3% esperam mais de cinco dias a mais. Um limite menor protege esses navios e reduz o ganho: em 2023, a queda foi de 11,9% com 15 dias e de 16,7% com 30.

### 4.3 Alternativas testadas

A Tabela 5 reúne o que foi testado em 2023, antes da medição final.

**Tabela 5 – Alternativas testadas na validação de 2023**

| Alternativa | Erro (%) | Decisão |
| --- | --- | --- |
| Modelo final (LightGBM, perda de Huber, peso moderado) | 26,4 | Usado |
| Mesmo modelo, com peso igual às horas de berço | 28,0 | Pior: poucas escalas longas dominam o ajuste |
| CatBoost | 26,9 a 27,1 | Sem ganho |
| Rede neural | 27,3 a 27,4 | Sem ganho |
| Combinação dos modelos | 26,2 a 26,4 | Ganho pequeno para o custo de manter vários modelos |

Fonte: elaboração própria, com dados da ANTAQ (2025). Nota: os testes foram feitos em rodadas diferentes, e diferenças de poucos décimos não são conclusivas.

Também foram testados, sem ganho útil:

- a) treinar de novo a cada trimestre;
- b) incluir origem e destino da carga em detalhe;
- c) usar a chuva: mesmo conhecendo a chuva exata dos cinco dias seguintes, com dados do projeto POWER (NASA, 2026), o erro cairia menos de um ponto; uma previsão de chuva real ajudaria ainda menos.

## 5 Limitações

- a) o ganho da fila é simulado e não foi testado na operação de um porto;
- b) a espera registrada é bem maior que a simulada: em Paranaguá, 236 horas contra 136; em Itaqui, 428 contra 76, porque a espera real também depende de carga pronta, documentos, maré, calado, contratos e prioridades, que não estão nos dados;
- c) a simulação supõe que todo navio esteja pronto para atracar quando chega;
- d) a quantidade de carga usada é a movimentada; na prática, só se conhece a planejada, e a diferença entre as duas não pôde ser medida;
- e) o comprimento e o calado do navio não são verificados: o critério é o que cada berço já recebeu;
- f) greve, acidente, quebra de equipamento e chuva não são previstos;
- g) os dados terminam em junho de 2025; mudanças posteriores nos portos exigem treinar de novo.

O próximo passo é ligar o aplicativo à programação de um porto ou terminal. Com a carga planejada, a hora em que cada navio fica pronto e as regras de prioridade, a fila pode ser acompanhada no dia a dia e o ganho, medido de verdade.

## 6 Como reproduzir

O código está em repositório público, no endereço https://github.com/cesarmacieira/fila-navios. É preciso ter Python 3.12. Não é necessário ter placa de vídeo, senha nem chave de acesso. Para abrir o aplicativo com os dados já preparados, use:

```powershell
pip install -r requirements.txt
streamlit run app.py
```

Para refazer o estudo, instale também `requirements-treino.txt` e siga o Quadro 1.

**Quadro 1 – Etapas para refazer o estudo**

| Etapa | Comando | O que faz |
| --- | --- | --- |
| 1 | `python 01_obter_dados.py` | Baixa as tabelas da ANTAQ (cerca de 3,3 GB em disco) |
| 2 | `python 02_preparar_dados.py` | Junta tudo em uma linha por escala |
| 3 | `python 03_treinar.py` | Monta as entradas e treina os modelos |
| 4 | `python 04_avaliar.py` | Mede o erro e compara com as regras |
| 5 | `python 05_simular_fila.py` | Escolhe o limite de espera e simula a fila |
| 6 | `python 06_preparar_app.py` | Gera os arquivos do aplicativo |
| 7 | `python 07_gerar_relatorio.py` | Monta as figuras, este relatório e o README |

Fonte: elaboração própria.

Os testes automáticos rodam com `python -m pytest tests`. O Apêndice B descreve os arquivos usados pelo aplicativo.

## 7 Considerações finais

O piloto mostra que os registros públicos bastam para prever o tempo de berço com erro de 25%, menor que o das regras simples em todos os tipos de carga. Mostra também que essa previsão, usada para ordenar a fila, reduz a espera simulada em cerca de 18%, sem nenhum equipamento novo no cais.

O ganho não é igual em todos os portos nem para todos os navios. Por isso, o aplicativo mostra quem espera mais, permite limitar a espera e deixa a decisão com quem programa a atracação.

## Referências

AGÊNCIA NACIONAL DE TRANSPORTES AQUAVIÁRIOS (Brasil). **Estatístico Aquaviário**. Brasília, DF: ANTAQ, 2025. Conjunto de dados. Disponível em: https://dados.gov.br/dados/conjuntos-dados/estatistico-aquaviario-ea. Acesso em: 30 dez. 2026.

ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. **ABNT NBR 10719**: informação e documentação: relatório técnico e/ou científico: apresentação. Rio de Janeiro: ABNT, 2025.

BIERWIRTH, C.; MEISEL, F. A survey of berth allocation and quay crane scheduling problems in container terminals. **European Journal of Operational Research**, v. 202, n. 3, p. 615-627, 2010. DOI: https://doi.org/10.1016/j.ejor.2009.05.031.

HUBER, P. J. Robust estimation of a location parameter. **The Annals of Mathematical Statistics**, v. 35, n. 1, p. 73-101, 1964. DOI: https://doi.org/10.1214/aoms/1177703732.

KE, G. *et al*. LightGBM: a highly efficient gradient boosting decision tree. **Advances in Neural Information Processing Systems**, v. 30, 2017. Disponível em: https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html. Acesso em: 30 dez. 2026.

KÜNSCH, H. R. The jackknife and the bootstrap for general stationary observations. **The Annals of Statistics**, v. 17, n. 3, p. 1217-1241, 1989. DOI: https://doi.org/10.1214/aos/1176347265.

NATIONAL AERONAUTICS AND SPACE ADMINISTRATION. **Prediction Of Worldwide Energy Resources (POWER)**. Hampton: NASA, 2026. Conjunto de dados. Disponível em: https://power.larc.nasa.gov/. Acesso em: 30 dez. 2026.

PACHECO, E. C. B. **ANTAQ ship-turnaround dataset and reproduction artifacts**. [S. l.]: Zenodo, 2026. Conjunto de dados. DOI: https://doi.org/10.5281/zenodo.20549767.

PACHECO, E. C. B. *et al*. Methodological pitfalls in predicting ship turnaround time at Brazilian ports: an empirical audit and a reproducible pipeline. **IEEE Transactions on Intelligent Transportation Systems**, 2026.

ROMANO, Y.; PATTERSON, E.; CANDÈS, E. Conformalized quantile regression. **Advances in Neural Information Processing Systems**, v. 32, 2019. Disponível em: https://arxiv.org/abs/1905.03222. Acesso em: 30 dez. 2026.

SMITH, W. E. Various optimizers for single-stage production. **Naval Research Logistics Quarterly**, v. 3, n. 1-2, p. 59-66, 1956. DOI: https://doi.org/10.1002/nav.3800030106.

## Apêndice A – Entradas do modelo

O Quadro 2 agrupa as entradas do modelo. Todas são conhecidas quando o navio chega, com a ressalva de que a quantidade registrada é a movimentada.

**Quadro 2 – Entradas do modelo, por grupo**

| Grupo | O que contém |
| --- | --- |
| Local | Berço, porto, terminal, latitude e longitude |
| Carga | Mercadoria principal e segunda mercadoria, tipo, acondicionamento, toneladas, contêineres, TEU, parte embarcada, parte em contêiner e parte vazia |
| Viagem | Tipo de navegação, sentido, nacionalidade do armador, número de mercadorias e de rotas |
| Época | Mês, dia da semana e ano |
| Ritmo recente | Mediana do ritmo das últimas 3, 10 e 40 escalas de nove grupos, que combinam berço, porto, mercadoria, tipo de carga, navio e rota |
| Tempo recente | Mediana das horas de berço das últimas 15 escalas dos mesmos grupos |
| Carga em relação ao habitual | Diferença entre a carga do navio e a mediana das últimas 15 escalas de cada grupo |
| Paradas recentes | Parte do tempo parada no berço e parte parada por chuva nas últimas 15 escalas |
| Conta do ritmo habitual | A previsão da regra simples, que o modelo corrige |

Fonte: elaboração própria.

## Apêndice B – Arquivos usados pelo aplicativo

O aplicativo lê só arquivos já preparados, descritos no Quadro 3. Eles derivam da base da ANTAQ e seguem a mesma licença, a ODbL. O número IMO dos navios foi retirado.

**Quadro 3 – Arquivos do aplicativo**

| Arquivo | Conteúdo |
| --- | --- |
| `dados_app/fila_navios.parquet` | Escalas de 12 portos no período de teste, com a previsão feita na chegada |
| `dados_app/fila_pares.parquet` | Horas previstas de cada navio em cada berço possível |
| `dados_app/simulacao_mensal.parquet` | Espera média simulada, por porto e mês |
| `dados_app/perfil.parquet` | O que é usual em cada berço, por mercadoria e sentido |
| `dados_app/estado_*.parquet` | Medianas mais recentes de cada grupo |
| `dados_app/amostra_teste.parquet` | Amostra de 4.000 escalas para o gráfico de previsto e ocorrido |
| `modelos/app.joblib` | Modelos treinados com toda a base |
| `relatorios/*.json` | Medidas de erro, simulação e base |

Fonte: elaboração própria.

## Licenças

Os arquivos de `dados_app/` derivam do Estatístico Aquaviário da ANTAQ e estão sob a [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). A cópia dos arquivos originais foi publicada por Pacheco (2026) sob a licença CC BY 4.0.
