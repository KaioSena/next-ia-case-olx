# Agente de comprovantes de pagamento — case Next AI (Grupo OLX)

Assistente que atende os pedidos de comprovante de pagamento feitos ao financeiro. A pessoa escreve o pedido em texto livre, por e-mail, Slack, planilha ou chat. O agente encontra o pagamento e, seguindo a política da empresa, decide entre **enviar o comprovante**, **pedir mais informações** ou **encaminhar ao financeiro**.

Antes de responder, ele trata e unifica 175 arquivos de comprovantes (Excel, TXT e XML) cheios de erros, usando o cadastro oficial como referência.

**Resultado nos 200 pedidos com gabarito:** 100% de decisões corretas e **nenhum comprovante enviado a quem não podia**.

<p align="center"><img src="docs/imagens/demo_chat.gif" width="560" alt="Demonstração: a pessoa escreve só parte do nome do fornecedor, o chat sugere o nome completo e envia o comprovante"></p>

## Como iniciar

**Requisito:** Python 3.11 ou superior.

**1. Baixe o projeto e instale as dependências**
```bash
git clone https://github.com/KaioSena/next-ia-case-olx.git
cd next-ia-case-olx
pip install -r requirements.txt
```

**2. Coloque a base do case descompactada em `data/`.** **Ela não vai para o repositório.**
```
data/
└── base_candidato/
    ├── comprovantes/      (excel/, txt/, xml/)
    ├── pedidos/
    ├── treino/
    └── centros_de_custo.xlsx
```

**3. Abra o chat**

No Windows, dê dois cliques em **`Abrir agente.bat`**. Em qualquer sistema:
```bash
streamlit run app.py
```

**4. Na primeira vez, clique em "Preparar a base".** Leva cerca de 1 minuto e não precisa ser repetido.

**5. Teste.** Entre com um e-mail da lateral (**🧪 E-mails para testar**) e faça um pedido, por exemplo:
> Podem me mandar o comprovante do pagamento da Brisa Manutenção Ltda de 14/10, no valor de R$ 8.165,88?

### Pela linha de comando (opcional)
```bash
python src/pipeline.py    # processa tudo e gera results/predicoes.csv (≈ 1 min)
python -m pytest -v       # 19 testes automatizados
```

## Veja rodando

**Sem permissão, não envia.** O mesmo pedido, feito por alguém de Marketing, é encaminhado ao financeiro, porque o pagamento pertence ao centro de custo de Tech.

<img src="docs/imagens/chat_escalado.png" width="520" alt="Pedido encaminhado ao financeiro">

**Pedido incompleto ou formato errado.** Quando há mais de um pagamento possível, o agente pergunta a data ou o valor. Se a pessoa escreve num formato que ele não entende, ele pede de novo mostrando um exemplo.

<img src="docs/imagens/chat_validacao.png" width="520" alt="Pedido de informação e validação de formato">

| Dado | Formatos aceitos |
|---|---|
| Data | `14/10/2026`, `14/10`, `10/2026` (mês), `14 de outubro` |
| Valor | `R$ 8.165,88`, `8.165,88`, `8,2 mil` |
| Protocolo | `PAG-2026-139293` |

## O que ele faz

1. **Trata os dados:** corrige CNPJ, nome, centro de custo, datas e valores usando o cadastro oficial. O que não dá para confirmar fica sinalizado, nunca inventado, e o arquivo original nunca é alterado. São 16.892 correções e 4.301 sinalizações, todas registradas em log.
2. **Consolida:** une cópias do mesmo pagamento (1ª e 2ª via, arquivos repetidos): 149.560 registros → 148.149 pagamentos.
3. **Atende o pedido, seguindo a política:**
   - identifica quem pede pelo cadastro (e-mail ou ID do Slack), nunca pelo que está escrito no pedido;
   - lê fornecedor, data, valor ou protocolo, aceitando erros de digitação ("Pama Engenharia") e valores aproximados ("cerca de R$ 8,2 mil");
   - **envia** quando encontra um único pagamento e quem pede é da área dona do centro de custo (folha só para RH e Finanças);
   - **pede informação** quando há mais de um pagamento possível ou falta um dado;
   - **escala** para o financeiro quando não encontra o comprovante, falta o protocolo ou a pessoa não tem permissão;
   - mostra a conta só pelos 4 últimos dígitos e omite o código de barras do boleto.
4. **Conversa pelo chat.** Estes recursos ficam só na interface; quem decide continua sendo o agente:
   - sugere até 3 fornecedores da área de quem pede quando o nome vem incompleto ("Midia hori");
   - encontra o pagamento pelo dia e valor exatos quando a pessoa não lembra o fornecedor;
   - lembra o que já foi informado e pede só o que falta;
   - recusa datas futuras e formatos que não entende, mostrando um exemplo;
   - permite trocar de comprovante ou encerrar, e confirma antes de descartar um pedido em andamento;
   - segue o tema claro ou escuro do sistema.

## Estrutura

```
src/tratamento/   tratamento dos arquivos e consolidação
src/agente/       leitura dos pedidos, regras da política e validação
src/pipeline.py   roda tudo e gera results/predicoes.csv
app.py            interface de chat
tests/            testes automatizados
results/          predicoes.csv e validacao_treino.csv
docs/             documentação
data/             base do case (não versionada)
```

## Fora do escopo

- **Envio real** do comprovante: o agente decide e escreve a resposta; o envio fica com o financeiro.
- **LLM em tempo de execução**: as regras ficam em código, o que garante custo zero, resultado reprodutível e nenhum dado saindo da máquina.
- **Login corporativo (SSO)**: no protótipo, a pessoa se identifica pelo e-mail digitado.
- **Atualização automática** da base: novos arquivos exigem reprocessar (≈ 1 min).

## Documentação

| Documento | Conteúdo |
|---|---|
| [1 - Arquitetura](docs/1%20-%20Arquitetura.md) | Componentes, decisões, padrões e intervenção humana |
| [2 - Processo atual e futuro](docs/2%20-%20Processo_atual_e_futuro.md) | Fluxograma AS-IS x TO-BE |
| [3 - Qualidade de dados](docs/3%20-%20Relatorio_qualidade_dados.md) | Defeitos encontrados e como foram tratados |
| [3.1 - Painel do tratamento](docs/3.1%20-%20Painel_tratamento.html) | Resumo visual das correções (abrir no navegador) |
| [4 - Uso de IA](docs/4%20-%20Uso_de_ia.md) | Ferramentas, prompts e o que foi aceito ou rejeitado |
| [5 - Estimativa de custo](docs/5%20-%20Estimativa_custo.md) | Implantação, operação e retorno na empresa |

> Os 200 pedidos de treino também foram usados para ajustar o agente, então o acerto nos outros 7.800 pode ser um pouco menor. Distribuição prevista: enviar 50%, pedir informação 25% e escalar 25%.
