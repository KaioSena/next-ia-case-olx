# Agente de comprovantes de pagamento — case Next AI (Grupo OLX)

Agente que atende os pedidos de comprovante de pagamento feitos ao financeiro. Para cada pedido, ele decide entre **enviar**, **pedir informação** ou **escalar para o financeiro**, seguindo a política de atendimento do case.

**Resultado nos 200 pedidos com gabarito:** ação certa em 200 de 200, protocolo e arquivo certos em todos os envios e **nenhum comprovante enviado a quem não podia**.

## Como rodar do zero

Requisito: Python 3.11 ou superior.

```bash
git clone <este repositório>
cd next-ai-comprovantes
pip install -r requirements.txt
```

Coloque a base do case **descompactada** em `data/`. **Ela não vai para o repositório**

```
data/
└── base_candidato/
    ├── comprovantes/          (excel/, txt/, xml/)
    ├── pedidos/               (pedidos.csv, slack_export.json, emails/)
    ├── treino/                (respostas_treino.csv)
    ├── centros_de_custo.xlsx
    ├── politica_atendimento.md
    └── dicionario_layouts.md
```

### Pela interface (chat)

No Windows, dê dois cliques em **`Abrir agente.bat`**. Em qualquer sistema:

```bash
streamlit run app.py
```

Abre no navegador um chat:
- o assistente pede o **e-mail corporativo** e identifica a pessoa e a área pelo cadastro;
- a pessoa faz o pedido em texto livre, com fornecedor, data e valor, ou direto pelo **protocolo**;
- a resposta traz o selo da decisão e, quando o comprovante é enviado, um cartão com fornecedor, valor, data, forma e protocolo.

Data, valor e protocolo passam por validação. Se o formato não for reconhecido, o chat pede o dado de novo com um exemplo:

| Dado | Formatos aceitos |
|---|---|
| Data | `14/10/2026`, `14/10`, `10/2026` (mês), `14 de outubro` |
| Valor | `R$ 8.165,88`, `8.165,88`, `8,2 mil` |
| Protocolo | `PAG-2026-139293` |

Na primeira vez, o chat oferece o botão **Preparar a base** (cerca de 1 minuto). Se a base não estiver em `data/`, ele pede o `base_candidato.zip` e descompacta sozinho. A lateral tem modo noturno, e-mails de teste de cada área e o download de `predicoes.csv` e do log.

### Pela linha de comando

```bash
python src/pipeline.py                 # tudo: tratamento -> consolidação -> agente (≈ 1 min)
python src/pipeline.py --etapa agente  # só o agente, reaproveitando a base consolidada
python -m pytest -v                    # testes automatizados (precisam da base em data/)
```

## Estrutura

```
data/                     dados de entrada (base do case; não versionada)
src/
  config.py               caminhos
  pipeline.py             ponto de entrada: tratamento -> consolidação -> agente
  tratamento/             código de tratamento dos dados
    tratar_excel.py         Excel (mantém layout, colore o que mudou)
    tratar_txt.py           TXT nos 3 layouts (ponto e vírgula, pipe, largura fixa)
    tratar_xml.py           XML nos 2 layouts, inclusive quebrados
    carregar_tratados.py    lê os arquivos tratados numa tabela única
    consolidar.py           une cópias do mesmo pagamento (2ª via, formatos diferentes)
  agente/                 agente
    pedidos.py              une CSV, Slack e e-mail e identifica o solicitante pelo cadastro
    regras.py               a política em código: busca do pagamento e decisão
    validacao.py            confere data, valor e protocolo digitados no chat
app.py                    interface de chat (Streamlit)
tests/                    testes automatizados
results/                  saídas: predicoes.csv, validacao_treino.csv (+ arquivos gerados, fora do Git)
docs/                     arquitetura, qualidade de dados, uso de IA, custo, processo e painel
```

## O que é gerado (`results/`)

| Arquivo | Conteúdo | No Git |
|---|---|---|
| `predicoes.csv` | Decisão para os 7.800 pedidos sem gabarito: `id_pedido`, `acao`, `protocolo`, `arquivo`, `justificativa`, `resposta_rascunho` | sim |
| `validacao_treino.csv` | Resposta do agente lado a lado com o gabarito dos 200 pedidos | sim |
| `log_alteracoes.xlsx` | Cada correção, sinalização e remoção nos dados, com valor antes/depois e motivo | gerado |
| `base_consolidada.csv` | Uma linha por pagamento, com origem e marcas de qualidade | gerado |
| `tratados/` | Cópia tratada de cada um dos 175 arquivos, no formato original | gerado |

## O que foi implementado

1. **Tratamento dos 175 arquivos** em 3 formatos e vários layouts, usando o cadastro oficial como referência:
   - CNPJ e nome corrigidos pelo cadastro;
   - centro de custo vazio ou inexistente substituído pelo padrão do fornecedor (regra 2);
   - datas corrigidas pelos vizinhos;
   - valores negativos corrigidos;
   - duplicatas removidas;
   - TXT e XML quebrados recuperados.

   O original nunca é alterado. O que não pode ser confirmado fica sinalizado, não adivinhado. São 16.892 correções e 4.301 sinalizações, detalhadas em [3 - Relatorio_qualidade_dados.md](docs/3%20-%20Relatorio_qualidade_dados.md).
2. **Consolidação**: 149.560 registros → 148.149 pagamentos. 1ª e 2ª via viram um pagamento, e vale a 2ª (regra 3). O mesmo pagamento em dois arquivos fica com a cópia mais completa.
3. **Agente por regras**:
   - identifica o solicitante pelo cadastro (nunca pelo texto);
   - lê fornecedor (inclusive com erro de grafia), valor, data, forma ou protocolo;
   - aplica as 6 regras da política;
   - mostra a conta só pelos 4 últimos dígitos e omite o código de barras.
4. **Interface de chat** para uso pelo financeiro e para demonstração.
5. **Testes automatizados**: limpeza, leitura dos layouts quebrados, tratamento de arquivos reais, regras do agente e validação.

## Fora do escopo

- **Envio real** do comprovante (e-mail, Slack, anexo do PDF): o agente gera a decisão e o rascunho da resposta, e o envio fica com o financeiro.
- **LLM em tempo de execução**: a leitura dos pedidos é feita por regras e busca aproximada de nomes. Assim o custo é zero, o resultado é reprodutível e nenhum dado sai da máquina. A IA foi usada só no desenvolvimento ([4 - Uso_de_ia.md](docs/4%20-%20Uso_de_ia.md)).
- **Autenticação real**: o chat identifica a pessoa pelo e-mail digitado; em produção, viria do login corporativo (SSO).
- **Correção de dados sem confirmação**: valores zerados/vazios, protocolos ausentes e fornecedores fora do cadastro ficam sinalizados para o financeiro, não são inventados.
- **Atualização automática** da base com novos arquivos: hoje é preciso reprocessar (cerca de 1 minuto).

## Documentação

| Documento | Conteúdo |
|---|---|
| [1 - Arquitetura.md](docs/1%20-%20Arquitetura.md) | Componentes, decisões, alternativas descartadas, padrões e intervenção humana |
| [2 - Processo_atual_e_futuro.md](docs/2%20-%20Processo_atual_e_futuro.md) | Fluxograma do processo atual x proposto |
| [3 - Relatorio_qualidade_dados.md](docs/3%20-%20Relatorio_qualidade_dados.md) | Defeitos encontrados, como cada um foi tratado e o que ficou sinalizado ou descartado |
| [3.1 - Painel_tratamento.html](docs/3.1%20-%20Painel_tratamento.html) | Painel visual das correções e sinalizações (abrir no navegador) |
| [4 - Uso_de_ia.md](docs/4%20-%20Uso_de_ia.md) | Ferramentas, principais prompts e o que foi aceito ou rejeitado |
| [5 - Estimativa_custo.md](docs/5%20-%20Estimativa_custo.md) | Custo de implantação, operação e retorno no uso pela empresa |

## Observação sobre o acerto

Os 200 pedidos de treino também foram usados para ajustar o agente, então o acerto nos 7.800 restantes pode ser um pouco menor. A distribuição prevista nos 7.800 é: enviar 3.898 (50%), pedir informação 1.944 (25%) e escalar 1.958 (25%).
