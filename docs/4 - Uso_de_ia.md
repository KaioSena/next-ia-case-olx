# Registro do uso de IA

## Ferramentas

| Ferramenta | Para quê | Custo |
|---|---|---|
| **Claude (claude.ai, plano Pro)**, numa conversa contínua com acesso a uma área de trabalho para rodar código | Leitura do case, análise dos dados, escrita e teste do código, documentação | Assinatura Pro (ver `5 - Estimativa_custo.md`) |

Nenhuma IA roda dentro da solução: o agente funciona por regras em Python (ver `1 - Arquitetura.md`). A IA foi usada só no desenvolvimento.

## Como foi o trabalho

A IA foi usada como par de programação, e as decisões ficaram comigo. O tratamento foi feito **arquivo por arquivo**, com a IA levantando os problemas encontrados e fazendo **uma pergunta por vez** sobre cada regra e foi registrada no log de alterações.

Regras que impus desde o início:
- "não altere o formato do arquivo, não mude nome de coluna nem nada"
- usar `centros_de_custo.xlsx` como referência e **avisar sempre que outra fonte fosse usada**
- original nunca alterado; tudo registrado em log para a banca
- sem API de LLM nem Ollama na solução

## Principais prompts (resumidos)

| Etapa | Pedido à IA |
|---|---|
| Entendimento | Ler o case e a política; explicar como saber se uma área tem acesso a um comprovante |
| Processo | Montar o processo atual e o proposto a partir do case e da base (`2 - Processo_atual_e_futuro.md`) |
| Tratamento | "Abrir planilha por planilha e, com seu auxílio, corrigir dados duplicados, errados ou faltantes"; para cada dúvida, perguntar antes de alterar |
| Log e painel | Gerar o log de alterações para a banca; depois, um painel objetivo com correções e sinalizações |
| Consolidação | Juntar os formatos; unir os registros repetidos sem protocolo e escalá-los |
| Agente | Criar o agente seguindo a política; validar nos 200 pedidos de treino |
| Repositório | Organizar o repositório com README, testes, documentação e predições |
| Interface | Trocar a linha de comando por uma interface em formato de chat, para uma banca não técnica |
| Desempenho | Deixar o processamento mais rápido mantendo os resultados idênticos |

## O que aceitei, ajustei ou rejeitei

### Rejeitado ou corrigido por mim
| Sugestão da IA | O que aconteceu |
|---|---|
| Trocar CNPJ e nome por similaridade com o cadastro | **Rejeitado.** Ao pedir a linha de "Barbosa & Tavares Consultoria Ltda", vi que a regra trocava fornecedores parecidos ("Bastos & Tavares" → "Barbosa & Tavares"). Nova regra: CNPJ bem formado nunca é trocado, e o tipo societário (ME, Ltda, EPP) precisa bater. |
| Registrar datas como "data inferida" sem corrigir | **Ajustado.** Pedi outra explicação; a data passou a ser corrigida pelos registros vizinhos **só quando os dois vizinhos concordam**. Caso contrário, fica sinalizada. |
| Substituir na hora centros de custo inexistentes (sufixo 90–99) | **Adiado e depois aceito com evidência.** Pedi para analisar todos os arquivos antes. A troca pelo centro de custo padrão só foi feita depois de comprovar que 47.495 de 47.495 registros válidos batem com o padrão, como manda a regra 2 da política. |
| Prioridade fixa XML > TXT > Excel para cópias repetidas | **Questionado.** Perguntei em que a classificação se baseava; a IA reconheceu que era convenção. Trocamos por critério de dados (cópia mais completa), com o formato só como desempate. |
| LLM para gerar o resumo do painel e interpretar pedidos em tempo real | **Rejeitado.** A banca não recomenda API, e o Ollama é pesado para a máquina. O resumo do painel ficou estático e o agente ficou por regras. |
| Primeiras versões do painel e da interface | **Ajustadas várias vezes.** Painel mais objetivo e com os gráficos lado a lado; a interface passou de linha de comando → abas → chat, com linguagem natural, identificação por e-mail, validação dos formatos, botões Sim/Não e modo noturno. |

### Erros da IA encontrados nos testes
- No chat, a primeira linha da mensagem era tratada como assunto de e-mail e descartada, e o complemento de um pedido "esquecia" o fornecedor. Foi encontrado testando a conversa e corrigido.
- A IA afirmou que os testes rodavam sem a base; ao rodar sem a pasta `data/`, falharam. Corrigido com uma mensagem clara.
- Uma comparação de desempenho foi feita sem o pipeline ter rodado. A própria IA percebeu, refez a execução do zero e só então confirmou os resultados idênticos.

### Aceito
- Agente por regras, com a política em código e justificativa fixa por decisão.
- Consolidação: a 2ª via vence (regra 3); o mesmo pagamento em dois arquivos vira um só; pagamento sem protocolo é escalado.
- Validação por regex do que o solicitante digita e busca direta pelo protocolo, mantendo as regras de permissão.
- Otimizações de desempenho: de cerca de 3 min 40 s para cerca de 1 min, com saídas comparadas byte a byte.

## Como validei o que a IA produziu
- **Gabarito:** nos 200 pedidos de treino, 100% de ação certa, protocolo e arquivo certos em todos os envios, e nenhum envio indevido.
- **Conferência de amostras:** os protocolos do gabarito foram procurados nos arquivos tratados certos (46 Excel, 48 TXT, 36 XML).
- **Testes automatizados** (`tests/`): limpeza, leitura dos layouts quebrados, tratamento de arquivos reais, regras do agente e validação.
- **Comparação antes/depois** em toda mudança que não deveria alterar resultado (reorganização de pastas, otimização).
