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

1. **Escalar** (25% dos pedidos): sem permissão, sem comprovante ou sem protocolo.
2. **Pedir informação** (25%): mais de um pagamento possível.
3. **Sinalizações** (4.301 dados): conferência pelo financeiro.
4. **Envio**: o agente gera o rascunho; quem envia é o financeiro.
