"""Como funciona, em linguagem simples."""
import streamlit as st

from comum import n, pct, relatorio
from estilo import nota, passos, topo

av, sim, dados, cons = relatorio("avaliacao")["teste"], relatorio("simulacao"), relatorio("dados"), relatorio("consulta")
g, s = av["geral"], sim["geral"]
topo("Como funciona", "Do registro público ao plano de atracação. Aqui está o que o aplicativo faz, quanto ele acerta e o que ele não enxerga.")

st.subheader("O problema")
st.write("Navio parado esperando berço custa caro. Quando a espera passa do prazo do contrato, quem alugou o navio paga uma multa por dia, a sobreestadia (*demurrage*).")
st.write("A fila costuma seguir a ordem de chegada. Só que um navio que ocupa o berço por uma semana faz todos os outros esperarem. Se o porto souber antes quanto tempo cada navio vai levar, pode encaixar os rápidos e distribuir melhor os berços.")

st.subheader("O caminho até o plano")
passos([
    ("Reunir as escalas passadas", f"O estudo usa {n(dados['uteis'])} escalas de navios com carga, registradas pela ANTAQ de 2018 a 2025, com as datas de chegada, atracação e saída."),
    ("Olhar o ritmo recente", "Para cada navio, o aplicativo calcula com que rapidez aquele berço, aquele porto e aquela mercadoria foram atendidos nas últimas escalas já encerradas."),
    ("Prever as horas no berço", "Um modelo estatístico junta o ritmo recente, a quantidade, o tipo de carga e a época do ano. Ele dá uma previsão e uma faixa provável."),
    ("Ver onde cada navio cabe", "Um navio só pode ir a um berço que já recebeu a mesma mercadoria, no mesmo sentido, com carga de porte parecido."),
    ("Testar muitas ordens", "O aplicativo começa pela ordem de chegada, troca navios de lugar centenas de vezes e fica com a ordem de menor espera total."),
    ("Proteger quem já esperou", f"Quem passa da espera máxima, de {sim['teto'] // 24} dias no início, vai para a frente da fila. Contêineres têm janela marcada e entram antes."),
])

st.subheader("Um exemplo com três navios")
st.write("Um berço acabou de ficar livre e há três navios esperando. A ocupa o berço por 100 horas, B por 20 e C por 30.")
st.table({"Ordem": ["Chegada: A, B, C", "Sugerida: B, C, A"], "Espera de A": ["0 h", "50 h"], "Espera de B": ["100 h", "0 h"], "Espera de C": ["120 h", "20 h"], "Soma": ["220 h", "70 h"]})
st.write("Nada ficou mais rápido no cais. Só mudou a ordem. O navio A espera mais, e é por isso que existe a espera máxima. A conta não inclui o intervalo entre um navio e outro.")

st.subheader("Quanto acerta")
st.markdown(f"- **Tempo no berço:** erro de {pct(g['modelo']['erro'])}. A cada 100 horas de berço, a previsão erra cerca de {n(100 * g['modelo']['erro'])}. A conta usual, de toneladas pelo ritmo habitual, erra {pct(g['regra_ritmo']['erro'])}.\n"
            f"- **Na página “Prever um navio”:** erro de {pct(cons['erro'])}, porque ela pede menos dados.\n"
            f"- **Faixa provável:** {pct(g['faixa'])} dos navios ficaram dentro dela.\n"
            f"- **Fila:** na simulação de 12 portos, a espera média caiu {pct(s['ganho']['queda'])} em relação à ordem de chegada.")
st.write(f"Tudo foi medido em navios de janeiro de 2024 a maio de 2025, que o modelo não viu no treino.")

st.subheader("O que o aplicativo não enxerga")
nota("O ganho da fila é de simulação.", "Ele mostra o potencial da troca de ordem, e não uma economia já obtida em um porto.")
st.markdown("- Não sabe se a carga estava pronta, se havia calado, maré, prático ou rebocador, nem as prioridades de contrato.\n"
            "- Não verifica o comprimento nem o calado do navio: usa os navios que cada berço já recebeu.\n"
            "- Não prevê greve, acidente nem quebra de equipamento.\n"
            "- Não mostra a fila de hoje: os dados públicos usados vão até maio de 2025. Para o uso diário, é preciso ligar o aplicativo à programação do porto ou do terminal.")

st.subheader("Como usar")
passos([
    ("Abra a fila", "Na página “Fila do porto”, escolha um exemplo ou um porto e um dia."),
    ("Ajuste ao seu caso", "Em “Editar a fila”, tire navios, corrija horas, marque janelas e informe o custo do dia parado."),
    ("Compare e baixe", "Veja a linha do tempo nas duas ordens e baixe o plano em planilha."),
])

st.subheader("Palavras usadas")
for t, d in [("Berço", "Lugar do cais onde o navio encosta para carregar ou descarregar."), ("Escala", "Cada passagem de um navio por um berço."), ("Tempo no berço", "Horas entre a atracação e a saída."),
             ("Janela marcada", "Data e hora combinadas para atracar. É comum em navios de contêiner."), ("Sobreestadia", "Valor pago por dia quando o navio fica além do prazo do contrato."),
             ("Faixa provável", "Intervalo feito para conter o tempo real em 8 de cada 10 navios."), ("Granel", "Carga solta, sem embalagem, como soja, minério ou combustível.")]:
    st.markdown(f"**{t}**  \n{d}")
st.write("Quer o detalhe do método, das fontes e da validação?")
st.page_link("paginas/documentacao.py", label="Abrir a documentação técnica", icon=":material/description:")
