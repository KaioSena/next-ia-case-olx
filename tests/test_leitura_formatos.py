"""Leitura dos layouts de TXT e XML, inclusive os casos quebrados da base."""
from tratamento import tratar_txt as tt
from tratamento import tratar_xml as tx

LINHA_FIXA = "20261014000000081658899300172000100BRISA MANUTENCAO LTDA                   CC-TEC-01 PAG2026139293 PIX1"


def test_txt_largura_fixa_completa():
    r, problema = tt.parse_fixo(LINHA_FIXA)
    assert problema is None
    assert r["data"] == "20261014" and r["valor"] == "0000000816588"
    assert r["cc"] == "CC-TEC-01" and r["protocolo"] == "PAG2026139293" and r["forma"] == "PIX" and r["via"] == "1"


def test_txt_largura_fixa_truncada():
    r, problema = tt.parse_fixo(LINHA_FIXA[:61])
    assert "truncada" in problema
    assert r["cnpj"] == "99300172000100" and r["protocolo"] == ""


def test_txt_campos_colados_sem_separador():
    linha = "PAG-2026-078174;10-jun-2026R$ 3.983,05;Avenida Logística ME;99.300.782/0001-00;CC-RH-01;pix;260/4241/59521-5;1"
    r = tt.RE_PV.match(linha).groupdict()
    assert r["data"] == "10-jun-2026" and r["valor"] == "R$ 3.983,05" and r["favorecido"] == "Avenida Logística ME"


def test_xml_tolerante_a_e_comercial_e_tag_aberta():
    s = """<lote id="1">
  <Registro protocolo="PAG-2026-000001" data="13/01/26" vlr="R$ 1.000,00" forma="pix"><Fav cnpj="99.300.001/0001-00">Silva & Araújo ME</Fav><CC>CC-RH-01<Conta b="001" a="1234" c="12345-6"/><Obs>x</Obs></Registro>
  <pagamento>
    <protocolo>PAG-2026-000002</protocolo>
    <dataPagamento>2026-01-14</dataPagamento>
    <valor moeda="BRL">10.418,55</valor>
    <tipo>Pix
    <favorecido><nome>Tavares &amp; Macedo ME</nome><cnpj>99.300.002/0001-00</cnpj></favorecido>
  </pagamento>
  <Registro protocolo="PAG-"""
    regs = list(tx.ler_registros(s))
    assert len(regs) == 3
    (_, r1, ok1, ab1, amp1), (_, r2, ok2, ab2, _), (_, r3, ok3, _, _) = regs
    assert r1["favorecido"] == "Silva & Araújo ME" and r1["cc"] == "CC-RH-01" and amp1 == 1 and "CC" in ab1
    assert r1["conta"] == "001/1234/12345-6"
    assert r2["forma"] == "Pix" and r2["favorecido"] == "Tavares & Macedo ME" and "tipo" in ab2
    assert not ok3 and r3["protocolo"] == ""
