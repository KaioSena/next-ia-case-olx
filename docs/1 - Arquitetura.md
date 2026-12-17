# Decisões de arquitetura

![Arquitetura do agente de comprovantes](1.1%20-%20Arquitetura.png)

## Componentes

| Componente | O que faz | Por quê |
|---|---|---|
| **Tratamento** (`src/tratamento`) | Corrige os arquivos usando o cadastro e grava uma cópia no formato original, com log | Dados ruins quebram a busca. Corrigir na origem deixa o agente simples e auditável |
| **Consolidação** | Une cópias do mesmo pagamento (2ª via, formatos diferentes) | A política diz que são o mesmo pagamento (regra 3) |
| **Agente** (`src/agente`) | Identifica quem pede, lê o pedido, busca o pagamento e aplica a política | Regras em código: resultado reprodutível, sem inventar comprovante, custo zero |
| **Chat** (`app.py`) | Interface para o financeiro e para a demonstração | Usa o mesmo agente do `predicoes.csv` |

## Decisões principais

- **Agente por regras, sem LLM.** A política tem 6 regras objetivas; código garante a mesma resposta sempre e nenhum dado sai da máquina.
- **Cadastro é a fonte da verdade.** O que não pode ser confirmado nele fica sinalizado, nunca corrigido por palpite.
- **Solicitante identificado pelo e-mail ou ID do Slack**, nunca pelo texto do pedido.
- **Na dúvida, não envia.** Qualquer incerteza vira "pedir informação" ou "escalar".

## Alternativas descartadas

| Alternativa | Motivo |
|---|---|
| LLM por API | Envia dados bancários para fora, tem custo por pedido e a resposta pode variar |
| LLM local (Ollama) | Pesado para a máquina e sem ganho numa política tão objetiva |
| Corrigir por similaridade | Trocou fornecedores parecidos ("Bastos" → "Barbosa"); ficou só para ler os pedidos |
| Banco de dados | Desnecessário: a base inteira carrega em menos de 1 segundo |

## Padrões usados

| Padrão | Onde |
|---|---|
| Pipeline (ETL) | Tratamento → consolidação → agente, cada etapa com entrada e saída em arquivo |
| Adapter | 3 canais de pedido e 3 formatos de comprovante normalizados numa tabela única |
| Strategy | Um tratador por formato, todos com a mesma assinatura |
| Facade | `Agente.decidir(pedido)` esconde leitura, busca e regras; usado pelo pipeline e pelo chat |
| Audit log | Toda alteração nos dados registrada com antes, depois e motivo |

## Intervenção humana

> **De onde vêm os números desta seção:** da execução completa sobre a **base de dados do case**, e não dos testes automatizados. São os 149.560 registros dos 175 arquivos (148.149 pagamentos depois de tratar) e os 7.800 pedidos sem gabarito (`results/predicoes.csv`). Os 19 testes automatizados usam bases pequenas montadas dentro deles só para conferir cada regra; eles não geram nenhum desses números.

1. **Escalar** (1.958 dos 7.800 pedidos, 25%): sem permissão, sem comprovante ou sem protocolo.
2. **Pedir informação** (1.944 dos 7.800 pedidos, 25%): mais de um pagamento possível ou pedido sem informação mínima.
3. **Dados sinalizados** (4.301 problemas em 4.110 dos 148.149 pagamentos, cerca de 2,8%): dados com defeito que o tratamento **não corrigiu**, porque não havia como confirmar o valor certo no cadastro. Em vez de adivinhar, o dado fica como veio e é marcado para o financeiro conferir na origem.

   | Problema | Qtde | O que o agente faz enquanto ninguém confere |
   |---|---:|---|
   | Valor vazio, zerado ou suspeito | 1.887 | Usa o fornecedor e a data para achar o pagamento; o valor sozinho não o descarta |
   | Fornecedor fora do cadastro | 1.314 | Mantém o pagamento, sem trocar o CNPJ por palpite |
   | Protocolo vazio | 950 | Escala: sem protocolo não há comprovante para enviar |
   | Linha de TXT cortada | 65 | Mantém o que foi possível ler |
   | Data incerta (vizinhos discordam) | 50 | Usa o fornecedor e o valor para achar o pagamento |
   | Centro de custo sem padrão | 35 | Escala: não dá para saber a área dona |

   Um pagamento pode ter mais de um problema, por isso 4.301 problemas correspondem a 4.110 pagamentos. Onde conferir: `results/log_alteracoes.xlsx` (uma linha por sinalização, com arquivo, linha, valor original e motivo) e as células em vermelho nas planilhas de `results/tratados/`.

4. **Envio**: o agente gera o rascunho; quem envia é o financeiro.
