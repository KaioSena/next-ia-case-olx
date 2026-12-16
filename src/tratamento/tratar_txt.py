"""Tratamento dos comprovantes em TXT (3 layouts), mantendo layout, separador, codificação e quebra de linha.
Aplica as mesmas decisões das planilhas e acrescenta linhas ao log de alterações."""
import re, datetime as dt
import pandas as pd
from tratamento import tratar_excel as t

CAMPOS = ["protocolo", "data", "valor", "favorecido", "cnpj", "cc", "forma", "conta", "via"]
PV = ["protocolo", "data", "valor", "favorecido", "cnpj", "cc", "forma", "conta", "via"]      # ; com cabeçalho
PIPE = ["data", "favorecido", "cnpj", "valor", "forma", "cc", "protocolo", "via", "conta"]    # | sem cabeçalho

RE_DATA = r"(?:\d{2}/\d{2}/(?:\d{4}|\d{2})|\d{4}-\d{2}-\d{2}|\d{2}-[a-z]{3}-\d{4})"
RE_VALOR = r"(?:R\$ ?)?-?(?:\d{1,3}(?:\.\d{3})+,\d{2}|\d+,\d{2}|\d+\.\d{2}|\d+)"
RE_CNPJ = r"\d{2}\.[\dO]{3}\.[\dO]{3}/ ?\d{4}-\d{1,2}"
RE_PV = re.compile(rf"^(?P<protocolo>PAG-2026-\d{{6}})?;?(?P<data>{RE_DATA})?;?(?P<valor>{RE_VALOR})?;?"
                   rf"(?P<favorecido>[^;]*?);?(?P<cnpj>{RE_CNPJ})?;(?P<cc>[^;]*);(?P<forma>[^;]*);(?P<conta>[^;]*);(?P<via>\d?)$")
MESES = {m.lower(): i + 1 for i, m in enumerate(["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"])}


def parse_data_txt(s):
    if not s: return None
    s = s.strip()
    m = re.fullmatch(r"(\d{2})-([a-z]{3})-(\d{4})", s.lower())
    try:
        if m: return dt.date(int(m.group(3)), MESES[m.group(2)], int(m.group(1))) if m.group(2) in MESES else None
        if re.fullmatch(r"\d{8}", s): return dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
    except ValueError: return None
    return t.parse_data(s)


def desfaz_mojibake(s):
    if s and "Ã" in s:
        try: return s.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError): return s
    return s


def ler(caminho):
    b = open(caminho, "rb").read()
    try: texto, enc = b.decode("utf-8"), "utf-8"
    except UnicodeDecodeError: texto, enc = b.decode("latin-1"), "latin-1"
    n_crlf = b.count(b"\r\n"); n_lf = b.count(b"\n") - n_crlf
    eol = "\r\n" if n_crlf > n_lf else "\n"
    misto = n_crlf > 0 and n_lf > 0
    final_eol = texto.endswith("\n")
    linhas = texto.splitlines()
    if linhas[0].startswith("protocolo;"): layout = "pv"
    elif "|" in linhas[0]: layout = "pipe"
    else: layout = "fixo"
    return linhas, layout, enc, eol, final_eol, (misto, n_crlf, n_lf)


POS_FIXO = [("data", 0, 8), ("valor", 8, 21), ("cnpj", 21, 35), ("favorecido", 35, 75), ("cc", 75, 85), ("protocolo", 85, 99), ("forma", 99, 102), ("via", 102, 103)]

def parse_fixo(x):
    """Largura fixa: data(8) valor_centavos(13, pode ter '-') cnpj(14) favorecido(40) cc(10) protocolo(14) forma(3) via(1)."""
    alinhada = len(x) == 103 or (re.fullmatch(r"[\d ]{8}[-\d ]{13}", x[:21] or "") and (x[21:35].isdigit() or not x[21:35].strip()))
    if alinhada:
        p, cortados = {}, []
        for k, i, j in POS_FIXO:
            if len(x) >= j: p[k] = x[i:j].strip()
            else:
                p[k] = x[i:].strip() if k == "favorecido" else ""   # nome cortado ainda ajuda a conferir o CNPJ
                if len(x) > i and x[i:].strip(): cortados.append(k)
        if len(x) == 103: return p, None
        return p, f"linha truncada ({len(x)} de 103 caracteres); campos cortados/ausentes: " + ", ".join(cortados + [k for k, i, j in POS_FIXO if len(x) <= i])
    m = re.match(r"^(?P<data>\d{8})(?P<valor>-?\d{12,13})(?P<cnpj>\d{13,14}) ?(?P<favorecido>.*?)\s*(?P<cc>CC-[A-Z]{2,3}-\d{2})?\s*(?P<protocolo>PAG\d{10})?\s*(?P<forma>[A-Z]{3})?(?P<via>\d)?\s*$", x)
    if not m: return None, "linha fora do layout"
    p = {k: (v or "").strip() for k, v in m.groupdict().items()}
    return p, f"linha deslocada ({len(x)} de 103 caracteres; CNPJ com dígito a menos empurrou os campos); campos separados pelo padrão de cada campo"


def montar_fixo(r):
    data = r["data"].strftime("%Y%m%d") if isinstance(r["data"], dt.date) else str(r["data"] or "")
    val = f"{int(round(r['valor'] * 100)):013d}" if isinstance(r["valor"], float) else str(r["valor"] or "")
    cn = t.dig(r["cnpj"]) if r["cnpj"] else ""
    nome = t.unicodedata.normalize("NFKD", str(r["favorecido"] or "")).encode("ascii", "ignore").decode().upper()
    prot = (r["protocolo"] or "").replace("-", "")
    return (data.ljust(8)[:8] + val.rjust(13, "0")[:13] if val else data.ljust(8)[:8] + " " * 13) + cn.ljust(14)[:14] + \
        nome.ljust(40)[:40] + (r["cc"] or "").ljust(10)[:10] + prot.ljust(14)[:14] + (r["forma"] or "").ljust(3)[:3] + str(r["via"] or "").ljust(1)[:1]


def fmt_val(v): return f"{v:.2f}" if isinstance(v, float) else (v or "")
def fmt_data(d): return d.strftime("%d/%m/%Y") if isinstance(d, dt.date) else (d or "")


def aplicar_regras(recs, reg, pad, layout):
    """Regras 1, 2A, 3A, 5A, 7A, 4A e 10A sobre registros já separados em campos. Devolve os registros mantidos."""
    prot = lambda r: r["_orig"]["protocolo"]

    # 1) datas (arquivo inteiro em ordem)
    for r in recs: r["data"] = parse_data_txt(r["_orig"]["data"])
    valida = lambda d: isinstance(d, dt.date) and d.year == 2026
    seq = [r["data"] for r in recs if valida(r["data"])]
    ordem_ok = all(a <= b for a, b in zip(seq, seq[1:]))
    if not ordem_ok: reg("-", None, "Data", "", "", "Informação", "1", "arquivo fora de ordem por data; datas inválidas NÃO foram deduzidas")
    for i, r in enumerate(recs):
        if valida(r["data"]):
            if r["_orig"]["data"] != fmt_data(r["data"]) and layout != "fixo": pad["data"] = pad.get("data", 0) + 1
            continue
        ant = next((x["data"] for x in reversed(recs[:i]) if valida(x["data"])), None)
        pos = next((x["data"] for x in recs[i + 1:] if valida(x["data"])), None)
        o = r["_orig"]["data"]
        if ordem_ok and ant and ant == pos:
            mot = "data vazia" if not o else ("data impossível (dia/mês inexistente)" if r["data"] is None else "ano fora do período do arquivo")
            reg(r["_linha"], prot(r), "Data", o, ant.strftime("%d/%m/%Y"), "Correção", "1", f"{mot}; corrigida pela data dos registros vizinhos (arquivo ordenado)")
            r["data"] = ant
        else:
            reg(r["_linha"], prot(r), "Data", o, o, "Sinalização", "1", f"data inválida e vizinhos com datas diferentes ({ant} / {pos}); conferir")
            r["data"] = o

    # 2) valores
    for r in recs:
        o = r["_orig"]["valor"]
        v = (int(o) / 100 if o and re.fullmatch(r"-?\d+", o) else None) if layout == "fixo" else t.parse_valor(o)
        if v is None:
            reg(r["_linha"], prot(r), "Valor", o, "", "Sinalização", "2A", "valor vazio; não usar valor para identificar o pagamento"); r["valor"] = ""; continue
        if v < 0:
            reg(r["_linha"], prot(r), "Valor", o, f"{abs(v):.2f}", "Correção", "2A", "valor negativo; tratado como erro de sinal"); v = abs(v)
        elif layout != "fixo" and o != f"{v:.2f}": pad["valor"] = pad.get("valor", 0) + 1
        r["valor"] = float(v)
        if v == 0: reg(r["_linha"], prot(r), "Valor", o, "0.00", "Sinalização", "2A", "valor zerado; não usar valor para identificar o pagamento")
        elif v >= 100000 and v == int(v):
            reg(r["_linha"], prot(r), "Valor", o, f"{v:.2f}", "Sinalização", "2A", f"valor redondo e muito acima do normal (possível vírgula perdida, ex.: {v/100:,.2f}); conferir com o financeiro")

    # 3) protocolo vazio
    for r in recs:
        if not r["protocolo"]:
            reg(r["_linha"], None, "Protocolo", r["_orig"]["protocolo"], "", "Sinalização", "3A", "protocolo vazio; buscar o mesmo pagamento (CNPJ + data + valor) nos outros arquivos na consolidação")

    # 5/7A) CNPJ, favorecido, centro de custo
    for r in recs:
        o = r["_orig"]; L = r["_linha"]
        nome_orig = desfaz_mojibake(o["favorecido"])
        cn = t.dig(o["cnpj"]) if o["cnpj"] else ""
        cn_corr = t.dig(str(o["cnpj"]).upper().replace("O", "0")) if o["cnpj"] else ""
        achado, como = None, None
        if cn in t.por_cnpj.index: achado = cn
        elif cn_corr in t.por_cnpj.index: achado, como = cn_corr, "letra O no lugar do zero"
        elif len(cn) == 14: pass
        else:
            cand = t.forn[t.forn.chave == "|".join(t.partes(nome_orig))]
            if len(cn) == 13:
                pref = t.forn[t.forn.cnpj_d.str.startswith(cn)]
                if len(pref) == 1 and t.mesmo_fornecedor(nome_orig, pref.razao_social.iloc[0]): cand = pref
            if len(cand) == 1:
                achado = cand.cnpj_d.iloc[0]
                como = ("CNPJ vazio" if not cn else "CNPJ incompleto") + "; recuperado pelo nome exato (com tipo societário) no cadastro de fornecedores"
        ccn = t.norm_cc(o["cc"])
        if achado is None:
            mot = ("fornecedor fora do cadastro (CNPJ e nome válidos, mas não cadastrados); mantido como está" if len(cn) == 14
                   else "CNPJ vazio/inválido e nome sem correspondência segura no cadastro")
            reg(L, prot(r), "CNPJ", o["cnpj"], o["cnpj"], "Sinalização", "5A", mot)
            limpo = re.sub(r"\s+", " ", nome_orig).strip()
            if limpo != o["favorecido"] and layout != "fixo":
                reg(L, prot(r), "Favorecido", o["favorecido"], limpo, "Correção", "5A", "acentuação quebrada e/ou espaços extras corrigidos (fornecedor fora do cadastro)")
            r["favorecido"] = limpo
            if ccn in t.ccs:
                if ccn != o["cc"]: reg(L, prot(r), "Centro de Custo", o["cc"], ccn, "Correção", "5A", "código fora do padrão; formato corrigido")
                r["cc"] = ccn
            else:
                reg(L, prot(r), "Centro de Custo", o["cc"], o["cc"], "Sinalização", "7A" if ccn else "5A",
                    "centro de custo vazio/inexistente e fornecedor fora do cadastro; sem padrão do fornecedor para usar")
            continue
        f = t.por_cnpj.loc[achado]
        if not como and o["cnpj"] != t.fmt_cnpj(achado) and layout != "fixo": como = "CNPJ com formatação errada (ex.: espaço no meio); formato corrigido"
        if layout == "fixo" and not como and o["cnpj"] != achado: como = "CNPJ com formatação errada"
        if como: reg(L, prot(r), "CNPJ", o["cnpj"], t.fmt_cnpj(achado), "Correção", "5A", como)
        r["cnpj"] = t.fmt_cnpj(achado)
        oficial = f.razao_social
        alvo_cmp = t.norm(oficial)[:40] if layout == "fixo" else oficial
        atual_cmp = o["favorecido"] if layout != "fixo" else t.norm(o["favorecido"])
        if atual_cmp != alvo_cmp:
            nn = t.norm(nome_orig); corte = t.norm(oficial)[:len(nn)]
            if t.mesmo_fornecedor(nome_orig, oficial) or (layout == "fixo" and len(nn) >= 10 and t.difflib.SequenceMatcher(None, nn, corte).ratio() >= 0.9):
                reg(L, prot(r), "Favorecido", o["favorecido"], oficial, "Correção", "5A", "nome com grafia diferente do cadastro (maiúsculas, acento, espaço, letra faltando, sufixo ausente ou nome cortado); trocado pelo nome oficial do CNPJ")
                r["favorecido"] = oficial
            else:
                reg(L, prot(r), "Favorecido", o["favorecido"], o["favorecido"], "Sinalização", "5A", f"conflito: o CNPJ pertence a '{oficial}' no cadastro, mas o nome é outro; não corrigido, conferir")
                r["favorecido"] = nome_orig
        else: r["favorecido"] = oficial
        if ccn in t.ccs:
            if ccn != o["cc"]: reg(L, prot(r), "Centro de Custo", o["cc"], ccn, "Correção", "5A", "código fora do padrão; formato corrigido")
            r["cc"] = ccn
        elif not o["cc"] or ccn is None and not re.search(r"\d{2}", o["cc"]):
            reg(L, prot(r), "Centro de Custo", o["cc"], f.centro_custo_padrao, "Correção", "5A", "vazio; usado o centro de custo padrão do fornecedor (política, regra 2)")
            r["cc"] = f.centro_custo_padrao
        else:
            reg(L, prot(r), "Centro de Custo", o["cc"], f.centro_custo_padrao, "Correção", "7A",
                "código inexistente no cadastro de centros de custo (sufixo 90-99); usado o centro de custo padrão do fornecedor (política, regra 2). "
                "Evidência: 47.495 de 47.495 registros com código válido batem com o padrão do fornecedor")
            r["cc"] = f.centro_custo_padrao

    # forma / via
    for r in recs:
        fo = t.norm_forma(r["_orig"]["forma"]) or r["_orig"]["forma"]
        if fo != r["_orig"]["forma"]: pad["forma"] = pad.get("forma", 0) + 1
        r["forma"] = fo
        vi = r["_orig"]["via"]; r["via"] = 2 if "2" in vi else (1 if vi else "")
        if r["via"] == 2: reg(r["_linha"], prot(r), "Via", vi, 2, "Informação", "-", "2ª via; a 1ª via deve estar em outro arquivo — na consolidação vale a 2ª via (política, regra 3)")

    # 4A / 10A duplicatas
    chave = lambda r: tuple(str(r[k]) for k in CAMPOS)
    vistos, remover = {}, set()
    for r in recs:
        if not r["protocolo"]: continue
        k = chave(r)
        if k in vistos:
            remover.add(id(r)); reg(r["_linha"], prot(r), "(linha inteira)", f"linha {r['_linha']}", f"mantida a linha {vistos[k]}", "Remoção", "4A", "duplicata exata do mesmo pagamento (após padronização)")
        else: vistos[k] = r["_linha"]
    grupos = {}
    for r in recs:
        if r["protocolo"] and id(r) not in remover: grupos.setdefault(r["protocolo"], []).append(r)
    for p, rs in grupos.items():
        if len(rs) < 2: continue
        sem_conta = lambda r: tuple(str(r[k]) for k in CAMPOS if k != "conta")
        if all(sem_conta(x) == sem_conta(rs[0]) for x in rs[1:]) and all(str(x["conta"]).startswith("BOL") for x in rs):
            for x in rs[1:]:
                remover.add(id(x)); reg(x["_linha"], p, "(linha inteira)", f"linha {x['_linha']}", f"mantida a linha {rs[0]['_linha']}", "Remoção", "10A",
                                        f"mesmo pagamento; só o código de barras diverge ({rs[0]['conta']} / {x['conta']}); código de barras nunca é exibido (política, regra 4)")
        else:
            for x in rs: reg(x["_linha"], p, "Protocolo", p, p, "Sinalização", "4", f"protocolo repetido com dados diferentes nas linhas {[y['_linha'] for y in rs]}; conferir")
    recs = [r for r in recs if id(r) not in remover]

    return recs


def tratar_txt(caminho, saida, log):
    nome_arq = str(caminho).replace("\\", "/").split("/")[-1]
    linhas, layout, enc, eol, final_eol, (misto, n_crlf, n_lf) = ler(caminho)
    def reg(linha, prot, campo, antes, depois, acao, decisao, motivo):
        log.append(dict(arquivo=nome_arq, aba="-", linha_original=linha, protocolo=prot or "(vazio)", campo=campo,
                        valor_original="" if antes is None else str(antes), valor_novo="" if depois is None else str(depois),
                        acao=acao, decisao=decisao, motivo=motivo))
    pad = {}
    if misto:
        reg("várias", None, "(quebra de linha)", f"{n_crlf} CRLF + {n_lf} LF", "CRLF" if eol == "\r\n" else "LF", "Correção", "12",
            "quebras de linha misturadas (Windows e Linux) no mesmo arquivo; padronizado para a quebra predominante")
    recs, trailer, vazias = [], None, 0
    cab = linhas[0] if layout == "pv" else None
    for i, x in enumerate(linhas[1:] if layout == "pv" else linhas, 2 if layout == "pv" else 1):
        if not x.strip(): vazias += 1; continue
        if x.upper().startswith("TOTAL") or x.startswith("99999999"): trailer = (i, x); continue
        if layout == "pv" and x.startswith("protocolo;"):
            reg(i, None, "(linha inteira)", x, "", "Remoção", "12", "cabeçalho repetido no meio do arquivo (arquivos concatenados)"); continue
        estrutura = None
        if layout == "pv":
            p = x.split(";")
            if len(p) == 9: r = dict(zip(PV, p))
            else:
                m = RE_PV.match(x)
                if not m: r = None
                else: r = {k: (v or "") for k, v in m.groupdict().items()}; estrutura = "separador ';' faltando entre campos"
        elif layout == "pipe":
            p = x.split("|")
            if len(p) == 10 and p[1] == "": p = [p[0]] + p[2:]; estrutura = "separador '|' duplicado após a data"
            r = dict(zip(PIPE, p)) if len(p) == 9 else None
        else:
            r, estrutura = parse_fixo(x)
        if r is None:
            reg(i, None, "(linha inteira)", x, "", "Sinalização", "12", "linha fora do layout; não foi possível separar os campos")
            continue
        r = {k: (r.get(k) or "").strip() if isinstance(r.get(k), str) or r.get(k) is None else r.get(k) for k in CAMPOS}
        if layout == "fixo" and r["protocolo"]:
            d6 = re.sub(r"\D", "", r["protocolo"][7:] if r["protocolo"].startswith("PAG2026") else "")
            r["protocolo"] = f"PAG-2026-{d6}" if len(d6) == 6 else ""
            if len(d6) != 6 and estrutura: reg(i, None, "Protocolo", x[85:99].strip(), "", "Sinalização", "12", "protocolo cortado pela linha truncada")
        if estrutura:
            reg(i, r["protocolo"], "(estrutura da linha)", x, "", "Sinalização" if "truncada" in estrutura else "Correção", "12",
                estrutura + ("; campos separados pelo padrão de cada campo" if "faltando" in estrutura or "duplicado" in estrutura else ""))
        r["_linha"], r["_orig"] = i, dict(r)
        recs.append(r)
    if vazias: reg("várias", None, "(linhas em branco)", f"{vazias} linhas", "removidas", "Correção", "12", "linhas em branco no meio do arquivo")
    recs = aplicar_regras(recs, reg, pad, layout)

    # saída
    out = []
    if layout == "pv": out.append(cab)
    for r in recs:
        if layout == "pv": out.append(";".join([r["protocolo"], fmt_data(r["data"]), fmt_val(r["valor"]), r["favorecido"], r["cnpj"], r["cc"], r["forma"], r["conta"], str(r["via"])]))
        elif layout == "pipe": out.append("|".join([fmt_data(r["data"]), r["favorecido"], r["cnpj"], fmt_val(r["valor"]), r["forma"], r["cc"], r["protocolo"], str(r["via"]), r["conta"]]))
        else: out.append(montar_fixo(r))
    if trailer:
        i, x = trailer
        n = len(recs); soma = round(sum(r["valor"] for r in recs if isinstance(r["valor"], float)), 2)
        if layout == "fixo": novo = f"99999999TOTAL {n:09d}"
        else: sep = "|" if layout == "pipe" else ";"; novo = f"TOTAL{sep}{n}{sep}{soma:.2f}"
        if novo != x: reg(i, None, "TOTAL", x, novo, "Correção", "-", "linha de total recalculada (quantidade e soma) após correções e remoções; inclui valores sinalizados")
        out.append(novo)
    for k, n in pad.items():
        reg("várias", None, {"data": "Data", "valor": "Valor", "forma": "Forma"}[k],
            {"data": "vários formatos (07-jan-2026, 20/07/26, 2026-01-07…)", "valor": "vários formatos (R$ 1.234,56 / 1.234,56 / 1234,56)", "forma": "várias grafias (Pix, Transf. TED, Bol.…)"}[k],
            {"data": "DD/MM/AAAA", "valor": "1234.56", "forma": "PIX / TED / BOL"}[k], "Padronização", "-", f"{n} campos padronizados")
    texto = eol.join(out) + (eol if final_eol else "")
    open(saida, "wb").write(texto.encode(enc, errors="replace"))
    return layout, enc
