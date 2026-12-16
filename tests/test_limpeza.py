"""Funções de limpeza usadas em todos os formatos."""
import datetime as dt
from tratamento import tratar_excel as t
from tratamento import tratar_txt as tt


def test_valor_em_varios_formatos():
    assert t.parse_valor("R$ 1.604,15") == 1604.15
    assert t.parse_valor("10.418,55") == 10418.55
    assert t.parse_valor("5941.69") == 5941.69
    assert t.parse_valor("5073,90") == 5073.90
    assert t.parse_valor("R$ -1.970,62") == -1970.62
    assert t.parse_valor("") is None


def test_data_em_varios_formatos():
    assert tt.parse_data_txt("07-jan-2026") == dt.date(2026, 1, 7)
    assert tt.parse_data_txt("20/07/26") == dt.date(2026, 7, 20)
    assert tt.parse_data_txt("2026-01-07") == dt.date(2026, 1, 7)
    assert tt.parse_data_txt("20261014") == dt.date(2026, 10, 14)
    assert tt.parse_data_txt("30/02/2026") is None
    assert tt.parse_data_txt("15-xxx-2026") is None


def test_forma_e_centro_de_custo():
    assert t.norm_forma("Transferência PIX") == "PIX"
    assert t.norm_forma("Transf. TED") == "TED"
    assert t.norm_forma("boleto bancário") == "BOL"
    assert t.norm_cc("cc-fac-04") == "CC-FAC-04"
    assert t.norm_cc("CCRH06") == "CC-RH-06"
    assert t.norm_cc("PRD-05") == "CC-PRD-05"


def test_tipo_societario_diferencia_empresas():
    assert not t.mesmo_fornecedor("Prumo Gráfica ME", "Prumo Gráfica Ltda")
    assert t.mesmo_fornecedor("Sertao Tecnologia Ltda", "Sertão Tecnologia Ltda")
    assert t.mesmo_fornecedor("Pampa Soluções Lda", "Pampa Soluções Ltda")
    assert t.mesmo_fornecedor("Pulsar Produções", "Pulsar Produções Ltda")
    assert not t.mesmo_fornecedor("Bastos & Tavares Consultoria Ltda", "Barbosa & Tavares Consultoria Ltda")
