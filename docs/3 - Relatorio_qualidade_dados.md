# Relatório de qualidade de dados

**Base:** 175 arquivos (25 Excel, 50 TXT, 100 XML), 149.560 registros.
**Referência:** `centros_de_custo.xlsx` (fornecedores, centros de custo e solicitantes).

**Regras:** o original nunca é alterado; só se corrige o que pode ser confirmado; o resto fica sinalizado; toda mudança vai para `results/log_alteracoes.xlsx`.

## Resumo

| Ação | Qtde |
|---|---:|
| Correção | 16.892 |
| Sinalização (mantido, para conferência) | 4.301 |
| Informação (escolha entre cópias do mesmo pagamento) | 1.911 |
| Padronização (mesmo valor no formato padrão) | 540 |
| Remoção (duplicatas e sobras de estrutura) | 449 |

**Resultado:** 149.560 registros → **148.149 pagamentos** (941 sem protocolo).

## Defeitos e tratamento

| Campo | Defeito | Qtde | Tratamento |
|---|---|---:|---|
| Fornecedor | Nome com grafia diferente do cadastro | 5.585 | Corrigido pelo nome oficial do CNPJ |
| | CNPJ vazio, incompleto, mal formatado ou com letra O | 3.773 | Corrigido pelo cadastro (nome exato, com tipo societário) |
| | Fornecedor fora do cadastro ou sem correspondência | 1.314 | **Sinalizado**: CNPJ válido nunca é trocado |
| Centro de custo | Vazio ou código inexistente | 3.052 | Corrigido pelo padrão do fornecedor (regra 2)* |
| | Fora do padrão (`ccrh06`) | 1.489 | Corrigido o formato |
| | Sem padrão para usar | 35 | **Sinalizado** (o agente escala) |
| Data | Vazia, impossível ou fora do período | 2.199 | Corrigida pelos registros vizinhos, só se os dois concordam |
| | Vizinhos com datas diferentes | 50 | **Sinalizada** |
| Valor | Negativo | 454 | Corrigido (erro de sinal) |
| | Vazio, zerado ou suspeito | 1.887 | **Sinalizado**: não é usado para descartar um pagamento |
| Protocolo | Vazio | 950 | **Sinalizado** e procurado nos outros arquivos |
| Duplicatas | Mesma linha repetida no arquivo | 439 | **Removida** |
| | 1ª e 2ª via | 500 | Consolidado: vale a 2ª via (regra 3) |
| | Mesmo pagamento em 2 arquivos | 905 | Consolidado: fica a cópia mais completa |
| Estrutura | TXT: campos colados, separador duplicado, linhas em branco, quebras misturadas | 184 | Corrigido |
| | TXT: linha truncada | 63 | **Sinalizada** |
| | XML: `&` sem escape, tag aberta, arquivo cortado, codificação errada | 17 | Corrigido: todo XML tratado é bem formado |
| | Excel: nome de aba inválido | 22 | Renomeada |

\* Evidência: nos 47.495 registros com código válido, 100% batem com o padrão do fornecedor.

## O que fica para conferência humana

Dos 148.149 pagamentos, ficam marcados para conferência:
- 941 sem protocolo (o agente escala);
- 1.301 de fornecedores fora do cadastro;
- 1.873 com valor não confiável;
- 43 sem data confiável;
- 35 com centro de custo sem área dona (o agente escala).

## Onde ver

- `results/log_alteracoes.xlsx`: cada mudança, com antes, depois e motivo.
- `results/tratados/`: os arquivos tratados. No Excel, amarelo = corrigido e vermelho = sinalizado.
- `docs/3.1 - Painel_tratamento.html`: resumo visual.
