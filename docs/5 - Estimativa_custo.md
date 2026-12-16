# Estimativa de custo — uso na empresa

Cenário: o agente sai do protótipo e passa a atender os pedidos de comprovante da empresa toda.

**Premissas** (ajuste com os números reais da empresa):
- Volume: **≈ 8.000 pedidos/mês**, o volume observado em novembro/2026.
- Tempo de um analista para atender um pedido à mão: **≈ 5 min**.
- Custo/hora interno: desenvolvimento **R$ 100/h**; analista do financeiro **R$ 60/h**.
- Câmbio: US$ 1 ≈ R$ 5,10.

## 1. Implantação (custo único)

O que falta para o protótipo virar um serviço da empresa:

| Melhoria | Horas |
|---|---:|
| Integrar os canais: bot no Slack e leitura da caixa de e-mail do financeiro | 40 |
| Login corporativo (SSO) no lugar do e-mail digitado | 16 |
| Carga automática dos comprovantes (direto dos sistemas ou agendada), sem arquivos manuais | 40 |
| Envio do comprovante em PDF, com aprovação do analista durante o piloto | 24 |
| Banco de dados com histórico de pedidos e decisões (auditoria) | 24 |
| Monitoramento, logs e alertas | 16 |
| Revisão de segurança e LGPD (dados bancários) | 16 |
| Piloto de 4 semanas com o financeiro e ajuste das regras | 40 |
| **Total** | **216 h ≈ R$ 21.600** |

## 2. Operação (custo mensal)

| Item | Custo/mês |
|---|---:|
| Servidor pequeno na nuvem (2 vCPU, 4 GB): processa a base em ≈ 1 min e responde cada pedido em < 1 s | ≈ US$ 30 ≈ R$ 155 |
| Armazenamento, backup e logs | ≈ R$ 50 |
| Manutenção: ajuste de regras e layouts novos (≈ 8 h) | ≈ R$ 800 |
| **Total** | **≈ R$ 1.000** |

O agente funciona por regras, sem IA em tempo de execução, então **o custo não cresce com o número de pedidos**.

### LLM opcional
Um LLM poderia ajudar a ler os pedidos de texto muito livre, mas **nunca decidir**. A decisão continua nas regras.

Premissas: Claude Haiku 5.5 a US$ 0,10 por milhão de tokens de entrada e US$ 0,50 de saída; ≈ 1.000 tokens de entrada e 150 de saída por pedido.

| Uso | Custo/mês |
|---|---:|
| Só nos pedidos ambíguos (≈ 15%) | ≈ US$ 0,21 (R$ 1) |
| Em todos os 8.000 pedidos | ≈ US$ 1,40 (R$ 7) |

O custo em dinheiro é irrisório. O custo real está em enviar dados bancários para fora da empresa e em monitorar a qualidade das respostas.

## 3. Retorno

| | Por mês |
|---|---:|
| Pedidos resolvidos sem analista (enviar + pedir informação ≈ 75%) | ≈ 6.000 |
| Horas do financeiro liberadas (6.000 × 5 min) | **≈ 500 h** |
| Valor dessas horas (× R$ 60/h) | **≈ R$ 30.000** |
| Custo de operação | ≈ R$ 1.000 |

**Retorno da implantação: em cerca de 1 mês.** Os 25% escalados continuam com o financeiro, que deixa de gastar tempo com busca e cópia de dados.

Há ganhos que não entram na conta:
- **zero envio indevido** de comprovante para área sem permissão;
- conta bancária sempre mascarada;
- toda decisão registrada para auditoria.

## 4. Custo já realizado (protótipo)

O protótipo foi feito com um assistente de IA (Claude, plano Pro, US$ 20/mês), **sem gasto com API**, rodando no próprio computador. Bibliotecas: código aberto (pandas, openpyxl, streamlit, pytest).

Otimizações já feitas: o processamento completo caiu de ≈ 3 min 40 s para ≈ 1 min, com os resultados idênticos.

Fontes:
- [Azure B2s (2 vCPU, 4 GB) — preço mensal](https://www.economize.cloud/resources/azure/pricing/virtual-machine/b2s/)
- [AWS t3.medium (2 vCPU, 4 GB) — preço por hora](https://instances.vantage.sh/aws/ec2/t3.medium?currency=USD)
- [Claude Haiku 5.5 — preço por token](https://techenclave.com/news/items/claude-haiku-5-5-launches-with-0-10-input-pricing-for-shorter-prompts)
