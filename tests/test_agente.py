"""Regras do agente sobre uma base pequena montada no teste."""
import types
import pandas as pd
from agente import regras as agente


def base_teste():
    linhas = [
        # protocolo, data, valor, favorecido, cnpj, cc, area, folha, forma, conta
        ("PAG-2026-000001", "2026-05-13", 8181.30, "Pampa Engenharia ME", "99.999.010/0001-00", "CC-JUR-05", "Jurídico", False, "PIX", "001/1/12345-6"),
        ("PAG-2026-000002", "2026-03-02", 1000.00, "Delta Construções Ltda", "99.999.020/0001-00", "CC-MKT-01", "Marketing", False, "TED", "001/1/11111-1"),
        ("PAG-2026-000003", "2026-03-20", 2000.00, "Delta Construções Ltda", "99.999.020/0001-00", "CC-MKT-01", "Marketing", False, "TED", "001/1/11111-1"),
        ("PAG-2026-000004", "2026-10-05", 1572281.03, "Folha de pagamento - Colaboradores", "99.999.030/0001-00", "CC-RH-02", "RH", True, "TED", "001/1/22222-2"),
    ]
    b = pd.DataFrame(linhas, columns=["protocolo", "data", "valor", "favorecido", "cnpj", "cc", "area_dona", "folha", "forma", "conta"])
    b["data"] = pd.to_datetime(b.data)
    b = b.assign(via=1, arquivo="teste.xlsx", fornecedor_cadastrado=True, valor_confiavel=True, data_ok=True, sem_protocolo=False)
    return agente.Agente(b)


AG = base_teste()


def pedido(texto, area):
    return types.SimpleNamespace(id_pedido="PED-T", texto=texto, area=area, quando=pd.Timestamp("2026-11-20 10:00"))


def test_envia_com_erro_de_grafia_e_valor_aproximado():
    r = AG.decidir(pedido("Podem mandar o comprovante da Pama Engenharia ME paga em 13 de maio? Foi cerca de R$ 8,2 mil.", "Jurídico"))
    assert r["acao"] == "enviar" and r["protocolo"] == "PAG-2026-000001"
    assert "12345" not in r["resposta_rascunho"] and "conta final 3456" in r["resposta_rascunho"]   # só os 4 últimos dígitos


def test_escala_quando_area_nao_e_dona():
    r = AG.decidir(pedido("Podem mandar o comprovante da Pampa Engenharia ME paga em 13 de maio? Foi cerca de R$ 8,2 mil.", "Tech"))
    assert r["acao"] == "escalar" and "pertence a Jurídico" in r["justificativa"]


def test_pede_informacao_com_dois_pagamentos_no_mes():
    r = AG.decidir(pedido("Preciso do comprovante do pagamento da Delta Construções Ltda de março.", "Marketing"))
    assert r["acao"] == "pedir_informacao" and r["protocolo"] == "PAG-2026-000002 | PAG-2026-000003"


def test_folha_so_para_rh_e_financas():
    txt = "Oi, preciso do comprovante do pagamento da folha de outubro, no valor de R$ 1.572.281,03."
    assert AG.decidir(pedido(txt, "Finanças"))["acao"] == "enviar"
    assert AG.decidir(pedido(txt, "Marketing"))["acao"] == "escalar"


def test_escala_sem_comprovante_e_sem_cadastro():
    assert AG.decidir(pedido("Podem enviar o comprovante do pagamento para a Sirius Comunicação? Foi em outubro.", "Tech"))["acao"] == "escalar"
    assert AG.decidir(pedido("Podem me mandar o comprovante da Delta Construções Ltda?", None))["acao"] == "escalar"


def test_busca_direta_pelo_protocolo():
    assert AG.decidir(pedido("Preciso do comprovante do protocolo PAG-2026-000001", "Jurídico"))["acao"] == "enviar"
    assert AG.decidir(pedido("comprovante pag 2026 000001 por favor", "Tech"))["acao"] == "escalar"        # área não é a dona
    assert AG.decidir(pedido("Preciso do comprovante PAG-2026-999999", "Jurídico"))["acao"] == "escalar"   # protocolo inexistente
