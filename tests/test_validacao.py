"""Formatos de data, valor e protocolo aceitos no chat."""
from agente.validacao import problemas


def test_formatos_aceitos():
    for t in ["Foi dia 14/10, R$ 8.165,88", "14/10/2026", "2026-10-14", "10/2026", "14 de outubro",
              "uns R$ 8,2 mil", "8.165,88 reais", "PAG-2026-139293", "protocolo pag 2026 139293",
              "Preciso do comprovante de um pagamento que fizemos mês passado.", "pagamento de 23 de março"]:
        assert problemas(t) == [], t


def test_formatos_recusados_pedem_de_novo():
    casos = {"14-10-2026": "data", "Foi dia 14-10, ok": "data", "32/13": "data", "30/02/2026": "data", "14 de outubrro": "data",
             "R$ 8165": "valor", "R$ 8165.88": "valor", "PAG-2026-1392": "protocolo", "protocolo 12345": "protocolo"}
    for t, campo in casos.items():
        assert [c for c, _ in problemas(t)] == [campo], t
