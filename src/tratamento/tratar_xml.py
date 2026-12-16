"""Tratamento dos comprovantes em XML (layouts v1 <pagamento> e v2 <Registro>, às vezes no mesmo arquivo).
Leitura tolerante por registro (aguenta '&' sem escape, tag sem fechamento e arquivo cortado), mesmas regras
dos outros formatos e gravação de um XML válido no mesmo layout de cada registro."""
import re, html
from xml.sax.saxutils import escape, quoteattr
from tratamento import tratar_txt as tt

RE_INI = re.compile(r"<pagamento>|<Registro\b")


def _g(txt, tag):
    m = re.search(rf"<{tag}(?:\s[^>]*)?>([^<]*)", txt)
    return html.unescape(m.group(1).strip()) if m else ""


def _abertas(txt, tags):
    return [t for t in tags if re.search(rf"<{t}(?:\s[^>/]*)?>", txt) and f"</{t}>" not in txt]


def ler_registros(s):
    marcas = [m.start() for m in RE_INI.finditer(s)]
    fim_raiz = s.rfind("</")
    for k, ini in enumerate(marcas):
        fim = marcas[k + 1] if k + 1 < len(marcas) else len(s)
        txt = s[ini:fim]
        linha = s.count("\n", 0, ini) + 1
        if txt.startswith("<pagamento>"):
            conta = re.search(r'<contaDestino\s+banco="([^"]*)"\s+agencia="([^"]*)"\s+conta="([^"]*)"', txt)
            cod = _g(txt, "codigoBarras")
            sv = re.search(r'<segundaVia(?:\s+emitidoEm="([^"]*)")?', txt)
            moeda = re.search(r'<valor\s+moeda="([^"]*)"', txt)
            r = dict(layout="v1", protocolo=_g(txt, "protocolo"), data=_g(txt, "dataPagamento"), valor=_g(txt, "valor"),
                     favorecido=_g(txt, "nome"), cnpj=_g(txt, "cnpj"), cc=_g(txt, "centroCusto"), forma=_g(txt, "tipo"),
                     conta=("BOL:" + cod) if cod else ("/".join(conta.groups()) if conta else ""),
                     via="2" if sv else "1", emitido=(sv.group(1) or "") if sv else "",
                     descricao=_g(txt, "descricao"), autenticacao=_g(txt, "autenticacao"), moeda=moeda.group(1) if moeda else "BRL")
            fechado = "</pagamento>" in txt
            abertas = _abertas(txt, ["protocolo", "dataPagamento", "valor", "tipo", "nome", "cnpj", "centroCusto", "codigoBarras", "descricao", "autenticacao"])
        else:
            cab = re.match(r"<Registro\b([^>]*)", txt).group(1)
            at = {k2: html.unescape(v) for k2, v in re.findall(r'(\w+)="([^"]*)"', cab)}
            fav = re.search(r'<Fav\s+cnpj="([^"]*)"\s*>([^<]*)', txt)
            conta = re.search(r'<Conta\s+b="([^"]*)"\s+a="([^"]*)"\s+c="([^"]*)"', txt)
            cod = _g(txt, "CodBarras")
            r = dict(layout="v2", protocolo=at.get("protocolo", ""), data=at.get("data", ""), valor=at.get("vlr", ""),
                     favorecido=html.unescape(fav.group(2).strip()) if fav else "", cnpj=fav.group(1) if fav else "",
                     cc=_g(txt, "CC"), forma=at.get("forma", ""), conta=("BOL:" + cod) if cod else ("/".join(conta.groups()) if conta else ""),
                     via=at.get("via", "1"), emitido=at.get("emitido", ""), obs=_g(txt, "Obs"))
            fechado = "</Registro>" in txt
            abertas = _abertas(txt, ["Fav", "CC", "CodBarras", "Obs"])
        if not re.fullmatch(r"PAG-2026-\d{6}", r["protocolo"] or ""):
            r["protocolo_lido"] = r["protocolo"]; r["protocolo"] = ""
        amp = len(re.findall(r"&(?!amp;|lt;|gt;|quot;|apos;|#)", txt))
        yield linha, r, fechado, abertas, amp


def montar(r):
    via2 = str(r["via"]) == "2"
    data = tt.fmt_data(r["data"]); val = tt.fmt_val(r["valor"])
    conta = r["conta"] or ""
    if r["layout"] == "v1":
        p = ["  <pagamento>"]
        if via2: p.append(f'    <segundaVia emitidoEm={quoteattr(r.get("emitido", ""))}/>')
        p += [f"    <protocolo>{escape(r['protocolo'])}</protocolo>", f"    <dataPagamento>{escape(data)}</dataPagamento>",
              f"    <valor moeda={quoteattr(r.get('moeda') or 'BRL')}>{escape(val)}</valor>", f"    <tipo>{escape(r['forma'] or '')}</tipo>",
              f"    <favorecido><nome>{escape(r['favorecido'] or '')}</nome><cnpj>{escape(r['cnpj'] or '')}</cnpj></favorecido>"]
        if conta.startswith("BOL:"): p.append(f"    <codigoBarras>{escape(conta[4:])}</codigoBarras>")
        elif conta:
            b, a, c = (conta.split("/") + ["", "", ""])[:3]
            p.append(f"    <contaDestino banco={quoteattr(b)} agencia={quoteattr(a)} conta={quoteattr(c)}/>")
        p += [f"    <centroCusto>{escape(r['cc'] or '')}</centroCusto>", f"    <descricao>{escape(r.get('descricao', ''))}</descricao>",
              f"    <autenticacao>{escape(r.get('autenticacao', ''))}</autenticacao>", "  </pagamento>"]
        return "\n".join(p)
    at = f'protocolo={quoteattr(r["protocolo"])} data={quoteattr(data)} vlr={quoteattr(val)} forma={quoteattr(r["forma"] or "")}'
    if via2: at += f' via="2" emitido={quoteattr(r.get("emitido", ""))}'
    corpo = f'<Fav cnpj={quoteattr(r["cnpj"] or "")}>{escape(r["favorecido"] or "")}</Fav><CC>{escape(r["cc"] or "")}</CC>'
    if conta.startswith("BOL:"): corpo += f"<CodBarras>{escape(conta[4:])}</CodBarras>"
    elif conta:
        b, a, c = (conta.split("/") + ["", "", ""])[:3]
        corpo += f"<Conta b={quoteattr(b)} a={quoteattr(a)} c={quoteattr(c)}/>"
    corpo += f"<Obs>{escape(r.get('obs', ''))}</Obs>"
    return f"  <Registro {at}>{corpo}</Registro>"


def tratar_xml(caminho, saida, log):
    nome_arq = str(caminho).replace("\\", "/").split("/")[-1]
    b = open(caminho, "rb").read()
    s = b.decode("utf-8")
    def reg(linha, prot, campo, antes, depois, acao, decisao, motivo):
        log.append(dict(arquivo=nome_arq, aba="-", linha_original=linha, protocolo=prot or "(vazio)", campo=campo,
                        valor_original="" if antes is None else str(antes), valor_novo="" if depois is None else str(depois),
                        acao=acao, decisao=decisao, motivo=motivo))
    decl = re.match(r'<\?xml[^>]*encoding="([^"]+)"', s)
    if decl and decl.group(1).upper() != "UTF-8":
        reg(1, None, "(declaração XML)", decl.group(1), "UTF-8", "Correção", "12",
            "o arquivo diz ser ISO-8859-1, mas o conteúdo está em UTF-8 (acentos sairiam quebrados); declaração corrigida")
    raiz = re.search(r"<(comprovantes|Lote|lote)\b([^>]*)>", s)
    tag_raiz, attrs_raiz = raiz.group(1), raiz.group(2)
    if not re.search(rf"</{tag_raiz}>\s*$", s):
        reg("fim", None, "(estrutura do arquivo)", "sem fechamento da raiz", f"</{tag_raiz}>", "Correção", "12", "arquivo cortado no fim; fechamento da raiz incluído")
    recs, pad, amp_total = [], {}, 0
    for linha, r, fechado, abertas, amp in ler_registros(s):
        amp_total += amp
        if abertas:
            reg(linha, r["protocolo"], "(estrutura do registro)", "tag sem fechamento: " + ", ".join(f"<{a}>" for a in abertas), "fechada", "Correção", "12",
                "tag aberta e não fechada; conteúdo lido até a próxima tag")
        if not fechado:
            util = sum(bool(r[k]) for k in ("protocolo", "valor", "cnpj", "favorecido"))
            if util == 0:
                reg(linha, None, "(linha inteira)", f"fragmento: {r.get('protocolo_lido') or ''}"[:60], "", "Remoção", "12",
                    "registro cortado no fim do arquivo, sem nenhum dado aproveitável")
                continue
            reg(linha, r["protocolo"], "(estrutura do registro)", "registro sem fechamento (arquivo cortado)", "campos ausentes ficaram vazios",
                "Sinalização", "12", "registro incompleto no fim do arquivo; mantido com o que foi possível ler")
        if r.get("protocolo_lido") and r["protocolo_lido"] and not r["protocolo"]:
            reg(linha, None, "Protocolo", r["protocolo_lido"], "", "Sinalização", "12", "protocolo cortado/fora do padrão")
        r = {k: (v.strip() if isinstance(v, str) else v) for k, v in r.items()}
        r["_linha"], r["_orig"] = linha, dict(r)
        recs.append(r)
    if amp_total:
        reg("várias", None, "(caractere especial)", f"{amp_total} '&' sem escape", "&amp;", "Correção", "12",
            "'&' sem escape quebrava a leitura do XML; lido como texto e gravado escapado")
    recs = tt.aplicar_regras(recs, reg, pad, "xml")
    out = ['<?xml version="1.0" encoding="UTF-8"?>', f"<{tag_raiz}{attrs_raiz}>"] + [montar(r) for r in recs] + [f"</{tag_raiz}>", ""]
    for k, n in pad.items():
        reg("várias", None, {"data": "Data", "valor": "Valor", "forma": "Forma"}[k],
            {"data": "vários formatos (07-jan-2026, 13/01/26, 2026-01-07…)", "valor": "vários formatos (R$ 1.234,56 / 1.234,56 / 1234.56)", "forma": "várias grafias (Pix, Transf. TED, Bol.…)"}[k],
            {"data": "DD/MM/AAAA", "valor": "1234.56", "forma": "PIX / TED / BOL"}[k], "Padronização", "-", f"{n} campos padronizados")
    open(saida, "w", encoding="utf-8").write("\n".join(out))
    return len(recs)
