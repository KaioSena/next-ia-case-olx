"""Trata arquivos reais da base (um Excel, todos os TXT e todos os XML) numa pasta temporária e confere o resultado."""
import hashlib
import os
import xml.etree.ElementTree as ET
from openpyxl import load_workbook
from config import BASE
from tratamento import tratar_excel, tratar_txt, tratar_xml

COMP = BASE / "comprovantes"
ACOES = {"Correção", "Sinalização", "Remoção", "Informação", "Padronização"}


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def cabecalho(ws):
    for r in range(1, 15):
        vals = [str(c.value).strip().lower() if c.value is not None else "" for c in ws[r]]
        if any(v in ("protocolo", "id") for v in vals):
            return [v for v in vals if v]


def test_excel_mantem_layout_e_nao_altera_original(tmp_path):
    orig = COMP / "excel" / "conciliacao_02.xlsx"
    antes = md5(orig)
    log = []
    tratar_excel.tratar(str(orig), str(tmp_path / "conciliacao_02_tratado.xlsx"), log)
    assert md5(orig) == antes                                   # original intocado
    a, b = load_workbook(orig), load_workbook(tmp_path / "conciliacao_02_tratado.xlsx")
    assert [w.title for w in a.worksheets] == [w.title for w in b.worksheets]
    for wa, wb_ in zip(a.worksheets, b.worksheets):
        assert cabecalho(wa) == cabecalho(wb_)                  # mesmas colunas, mesma ordem
    assert log and all(r["acao"] in ACOES and r["decisao"] for r in log)
    removidas = sum(r["acao"] == "Remoção" for r in log)
    assert sum(w.max_row for w in a.worksheets) - sum(w.max_row for w in b.worksheets) <= removidas


def test_todos_os_txt_mantem_layout_e_saem_padronizados(tmp_path):
    for f in sorted(os.listdir(COMP / "txt")):
        log = []
        saida = tmp_path / f.replace(".txt", "_tratado.txt")
        tratar_txt.tratar_txt(str(COMP / "txt" / f), str(saida), log)
        _, layout_o, enc_o, _, _, _ = tratar_txt.ler(COMP / "txt" / f)
        linhas, layout_t, enc_t, _, _, (misto, _, _) = tratar_txt.ler(saida)
        assert (layout_t, enc_t) == (layout_o, enc_o), f      # mesmo layout e mesma codificação do original
        assert not misto, f                                      # um tipo de quebra de linha só
        assert all(l.strip() for l in linhas), f                 # sem linhas em branco
        assert all(r["acao"] in ACOES for r in log), f


def test_todos_os_xml_saem_bem_formados(tmp_path):
    quebrados = 0
    for f in sorted(os.listdir(COMP / "xml")):
        orig = COMP / "xml" / f
        try: ET.parse(orig)
        except ET.ParseError: quebrados += 1
        saida = tmp_path / f.replace(".xml", "_tratado.xml")
        tratar_xml.tratar_xml(str(orig), str(saida), [])
        raiz = ET.parse(saida).getroot()                        # falha se o XML tratado estiver quebrado
        assert len(raiz) > 0, f
    assert quebrados > 0                                        # a base tem XML quebrado; o tratamento corrige todos
