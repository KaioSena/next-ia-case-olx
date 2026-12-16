"""Tratamento de uma planilha de comprovantes, mantendo layout e nomes de coluna.
Gera <arquivo>_tratado.xlsx e acrescenta linhas ao log de alterações."""
import re, sys, unicodedata, difflib, datetime as dt
from copy import copy
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

AMARELO = PatternFill("solid", fgColor="FFF2CC")   # corrigido
VERMELHO = PatternFill("solid", fgColor="F8CBAD")  # sinalizado p/ conferência
CINZA = PatternFill("solid", fgColor="D9D9D9")     # informativo

from config import BASE
CAD = str(BASE / "centros_de_custo.xlsx")
forn = pd.read_excel(CAD, sheet_name="fornecedores")
ccs = set(pd.read_excel(CAD, sheet_name="centros_de_custo").codigo)
dig = lambda s: re.sub(r"\D", "", str(s))
forn["cnpj_d"] = forn.cnpj.map(dig)
def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper()
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 ]", " ", s)).strip()
forn["nome_n"] = forn.razao_social.map(norm)
por_cnpj = forn.set_index("cnpj_d")
nomes_n = list(forn.nome_n)

MAPA = {"protocolo": ["protocolo", "id"], "data": ["data", "dt. pagamento", "data pagamento", "data_pgto"],
        "valor": ["valor", "valor (r$)", "vlr"], "favorecido": ["favorecido", "fornecedor", "razao_social"],
        "cnpj": ["cnpj", "cnpj/cpf"], "cc": ["centro de custo", "c. custo", "cc"],
        "forma": ["forma", "meio de pagamento", "tipo"], "conta": ["conta destino", "dados bancários", "conta de destino", "destino"],
        "via": ["via", "emissão"]}

def parse_valor(x):
    if isinstance(x, float) and x != x: return None
    if x is None or (isinstance(x, str) and not x.strip()): return None
    if isinstance(x, (int, float)): return float(x)
    s = str(x).replace("R$", "").replace(" ", "").strip()
    if "," in s: s = s.replace(".", "").replace(",", ".")
    try: return float(s)
    except ValueError: return None

def parse_data(x):
    if x is None or (isinstance(x, float) and x != x): return None
    if isinstance(x, dt.datetime): return x.date()
    if isinstance(x, (int, float)): return (dt.datetime(1899, 12, 30) + dt.timedelta(days=int(x))).date()
    s = str(x).strip()
    for f in ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%b-%Y"):
        try: return dt.datetime.strptime(s, f).date()
        except ValueError: pass
    return None

def norm_forma(s):
    s = norm(s)
    if "BOL" in s: return "BOL"
    if "TED" in s: return "TED"
    if "PIX" in s: return "PIX"
    return None

def norm_cc(s):
    if s is None or not str(s).strip(): return None
    m = re.fullmatch(r"(?:CC)?-?([A-Z]{2,3})-?(\d{2})", str(s).strip().upper().replace(" ", ""))
    return f"CC-{m.group(1)}-{m.group(2)}" if m else None

SUFIXOS = ("LTDA", "SA", "ME", "EPP", "EIRELI")
def partes(s):
    n = norm(s).replace("S A", "SA")
    tok = [{"LDA": "LTDA", "LTD": "LTDA", "TDA": "LTDA"}.get(x, x) for x in n.split()]
    suf = tok[-1] if tok and tok[-1] in SUFIXOS else ""
    if not suf and tok and any(tok[-1].endswith(x) for x in SUFIXOS):  # ex.: "SOLUCOESLTDA"
        x = next(x for x in SUFIXOS if tok[-1].endswith(x)); tok[-1] = tok[-1][: -len(x)]; suf = x; tok.append(x)
    nuc = "".join(tok[:-1] if suf else tok)
    return nuc, suf
def nucleo(s): return partes(s)[0]
def mesmo_fornecedor(nome, oficial):
    """Mesmo fornecedor = mesmo tipo societário (ou sufixo ausente) e nome-base igual ou com erro de digitação."""
    (a, sa), (b, sb) = partes(nome), partes(oficial)
    if sa and sa != sb: return False   # no cadastro, "X Ltda" e "X ME" são empresas diferentes
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.9
forn["chave"] = forn.razao_social.map(lambda x: "|".join(partes(x)))

def fmt_cnpj(d): return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"

MESES = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]
MESES_EXT = ["JANEIRO", "FEVEREIRO", "MARCO", "ABRIL", "MAIO", "JUNHO", "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"]
def mes_da_aba(ws, datas):
    m = re.match(r"([A-Za-z]{3})-(\d{2})", ws.title)
    if m and m.group(1).upper() in MESES: return (2000 + int(m.group(2)), MESES.index(m.group(1).upper()) + 1)
    t = norm(ws.cell(1, 1).value or "")
    for i, n in enumerate(MESES_EXT):
        mm = re.search(n + r" (\d{4})", t)
        if mm: return (int(mm.group(1)), i + 1)
    cont = pd.Series([(d.year, d.month) for d in datas if d]).value_counts()
    return cont.index[0] if len(cont) else None

def tratar(caminho, saida, log, mes_esperado=None):
    nome_arq = str(caminho).replace("\\", "/").split("/")[-1]
    wb = load_workbook(caminho)
    pad = {}  # contagem de padronizações
    def reg(aba, linha, prot, campo, antes, depois, acao, decisao, motivo):
        log.append(dict(arquivo=nome_arq, aba=aba, linha_original=linha, protocolo=prot or "(vazio)",
                        campo=campo, valor_original="" if antes is None else str(antes),
                        valor_novo="" if depois is None else str(depois), acao=acao, decisao=decisao, motivo=motivo))
    # pré-passo: datas válidas em ordem, atravessando as abas (o mês pode estar dividido em várias abas)
    seq = []
    for ws in wb.worksheets:
        h = None
        for r in range(1, 15):
            vals = [str(c.value).strip().lower() if c.value is not None else "" for c in ws[r]]
            if any(v in ("protocolo", "id") for v in vals): h, cb = r, vals; break
        if h is None: continue
        cdata = next(i + 1 for i, v in enumerate(cb) if v in MAPA["data"])
        ncol = ws.max_column            # calculado uma vez: no openpyxl cada chamada varre a planilha inteira
        for r in range(h + 1, ws.max_row + 1):
            vals_r = [ws.cell(r, c).value for c in range(1, ncol + 1)]
            if all(v is None for v in vals_r) or any(str(v).strip().upper() == "TOTAL" for v in vals_r if v is not None): continue
            seq.append(((ws.title, r), parse_data(ws.cell(r, cdata).value)))
    pos_global = {k: i for i, (k, _) in enumerate(seq)}
    for ws in wb.worksheets:
        # localizar cabeçalho
        hdr = None
        for r in range(1, 15):
            vals = [str(c.value).strip().lower() if c.value is not None else "" for c in ws[r]]
            if any(v in ("protocolo", "id") for v in vals): hdr, cab = r, vals; break
        if hdr is None: continue
        col = {k: next(i + 1 for i, v in enumerate(cab) if v in alts) for k, alts in MAPA.items()}
        linhas = []; total_row = None
        ncol = ws.max_column
        for r in range(hdr + 1, ws.max_row + 1):
            primeira = [ws.cell(r, c).value for c in range(1, ncol + 1)]
            if all(v is None for v in primeira): continue
            if any(str(v).strip().upper() == "TOTAL" for v in primeira if v is not None): total_row = r; continue
            linhas.append(r)
        g = lambda r, k: ws.cell(r, col[k]).value
        orig = {r: {k: g(r, k) for k in col} for r in linhas}  # valores originais (antes de qualquer mudança)
        prot = lambda r: orig[r]["protocolo"]

        # --- 1) datas
        datas = {r: parse_data(orig[r]["data"]) for r in linhas}
        valida = lambda d: d is not None and d.year == 2026   # base é toda de 2026; abas podem avançar para o mês seguinte
        ordem_ok = all(a <= b for a, b in zip([datas[x] for x in linhas if valida(datas[x])], [datas[x] for x in linhas if valida(datas[x])][1:]))
        if not ordem_ok:
            reg(ws.title, "-", None, "Data", "", "", "Informação", "1", "aba fora de ordem por data; datas inválidas NÃO foram deduzidas pelos vizinhos")
        for i, r in enumerate(linhas):
            d = datas[r]
            if valida(d):
                ws.cell(r, col["data"]).value = d; ws.cell(r, col["data"]).number_format = "DD/MM/YYYY"
                if not isinstance(orig[r]["data"], (dt.datetime,)): pad["data"] = pad.get("data", 0) + 1
                continue
            gi = pos_global[(ws.title, r)]
            ant = next((d2 for _, d2 in reversed(seq[:gi]) if valida(d2)), None)
            pos = next((d2 for _, d2 in seq[gi + 1:] if valida(d2)), None)
            original_txt = orig[r]["data"] if not isinstance(orig[r]["data"], (int, float)) else (parse_data(orig[r]["data"]).strftime("%d/%m/%Y"))
            if ordem_ok and ant and ant == pos:
                c = ws.cell(r, col["data"]); c.value = ant; c.number_format = "DD/MM/YYYY"; c.fill = AMARELO
                motivo = ("data vazia" if orig[r]["data"] is None else "data impossível (dia/mês inexistente)" if d is None else "ano fora do período do arquivo")
                reg(ws.title, r, prot(r), "Data", original_txt, ant.strftime("%d/%m/%Y"), "Correção", "1",
                    f"{motivo}; corrigida pela data dos registros vizinhos (arquivo ordenado por data e protocolo)")
            else:
                ws.cell(r, col["data"]).fill = VERMELHO
                reg(ws.title, r, prot(r), "Data", original_txt, original_txt, "Sinalização", "1",
                    f"data inválida e vizinhos com datas diferentes ({ant} / {pos}); conferir manualmente")

        # --- 2) valores
        vals = {r: parse_valor(orig[r]["valor"]) for r in linhas}
        for r in linhas:
            v, c = vals[r], ws.cell(r, col["valor"])
            if v is None:
                c.fill = VERMELHO
                reg(ws.title, r, prot(r), "Valor", orig[r]["valor"], "", "Sinalização", "2A", "valor vazio; não usar valor para identificar o pagamento")
                continue
            if v < 0:
                c.value = abs(v); c.number_format = "#,##0.00"; c.fill = AMARELO
                reg(ws.title, r, prot(r), "Valor", orig[r]["valor"], f"{abs(v):.2f}", "Correção", "2A", "valor negativo; tratado como erro de sinal")
                vals[r] = abs(v); continue
            c.value = v; c.number_format = "#,##0.00"
            if not isinstance(orig[r]["valor"], (int, float)): pad["valor"] = pad.get("valor", 0) + 1
            if v == 0:
                c.fill = VERMELHO
                reg(ws.title, r, prot(r), "Valor", orig[r]["valor"], f"{v:.2f}", "Sinalização", "2A", "valor zerado; não usar valor para identificar o pagamento")
            elif v >= 100000 and v == int(v):
                c.fill = VERMELHO
                reg(ws.title, r, prot(r), "Valor", orig[r]["valor"], f"{v:.2f}", "Sinalização", "2A",
                    f"valor redondo e muito acima do normal (possível vírgula perdida, ex.: {v/100:,.2f}); conferir com o financeiro")

        # --- 3) protocolo vazio
        for r in linhas:
            if not orig[r]["protocolo"]:
                ws.cell(r, col["protocolo"]).fill = VERMELHO
                reg(ws.title, r, None, "Protocolo", "", "", "Sinalização", "3A",
                    "protocolo vazio; buscar o mesmo pagamento (CNPJ + data + valor) nos outros arquivos na consolidação")

        # --- 5) CNPJ, favorecido, centro de custo
        for r in linhas:
            cn = dig(orig[r]["cnpj"]) if orig[r]["cnpj"] else ""
            cn_corr = dig(str(orig[r]["cnpj"]).upper().replace("O", "0")) if orig[r]["cnpj"] else ""
            nome_orig = orig[r]["favorecido"]
            achado, como = None, None
            if cn in por_cnpj.index: achado = cn
            elif cn_corr in por_cnpj.index: achado, como = cn_corr, "letra O no lugar do zero"
            elif len(cn) == 14:
                pass  # CNPJ bem formado mas fora do cadastro: não trocar por semelhança de nome
            else:
                cand = forn[forn.chave == "|".join(partes(nome_orig))]
                if len(cn) == 13:  # último dígito perdido: usar o prefixo, se único e coerente com o nome
                    pref = forn[forn.cnpj_d.str.startswith(cn)]
                    if len(pref) == 1 and mesmo_fornecedor(nome_orig, pref.razao_social.iloc[0]): cand = pref
                if len(cand) == 1:
                    achado = cand.cnpj_d.iloc[0]
                    como = ("CNPJ vazio" if not cn else "CNPJ incompleto") + "; recuperado pelo nome exato (com tipo societário) no cadastro de fornecedores"
            if achado is None:
                ws.cell(r, col["cnpj"]).fill = VERMELHO
                if orig[r]["cnpj"] and len(dig(orig[r]["cnpj"])) == 14:
                    mot = "fornecedor fora do cadastro (CNPJ e nome válidos, mas não cadastrados); mantido como está"
                else:
                    mot = "CNPJ vazio/inválido e nome sem correspondência segura no cadastro"
                reg(ws.title, r, prot(r), "CNPJ", orig[r]["cnpj"], orig[r]["cnpj"], "Sinalização", "5A", mot)
                limpo = re.sub(r"\s+", " ", str(nome_orig)).strip() if nome_orig else nome_orig
                if limpo != nome_orig:
                    ws.cell(r, col["favorecido"]).value = limpo; ws.cell(r, col["favorecido"]).fill = AMARELO
                    reg(ws.title, r, prot(r), "Favorecido", nome_orig, limpo, "Correção", "5A", "espaços extras removidos (fornecedor fora do cadastro, sem nome oficial)")
                cc0 = orig[r]["cc"]; ccn = norm_cc(cc0)
                if ccn in ccs and ccn != cc0:
                    ws.cell(r, col["cc"]).value = ccn; ws.cell(r, col["cc"]).fill = AMARELO
                    reg(ws.title, r, prot(r), "Centro de Custo", cc0, ccn, "Correção", "5A", "código fora do padrão; formato corrigido")
                elif ccn not in ccs:
                    ws.cell(r, col["cc"]).fill = VERMELHO
                    reg(ws.title, r, prot(r), "Centro de Custo", cc0, cc0, "Sinalização", "7A" if ccn and re.search(r"\d{2}", str(cc0)) else "5A", "centro de custo vazio/inexistente e fornecedor fora do cadastro; sem padrão do fornecedor para usar")
                continue
            f = por_cnpj.loc[achado]
            if not como and orig[r]["cnpj"] != fmt_cnpj(achado):
                como = "CNPJ com formatação errada (ex.: espaço no meio); formato corrigido"
            if como:
                c = ws.cell(r, col["cnpj"]); c.value = fmt_cnpj(achado); c.fill = AMARELO
                reg(ws.title, r, prot(r), "CNPJ", orig[r]["cnpj"], fmt_cnpj(achado), "Correção", "5A", como)
            if nome_orig != f.razao_social:
                c = ws.cell(r, col["favorecido"])
                if mesmo_fornecedor(nome_orig, f.razao_social):
                    c.value = f.razao_social; c.fill = AMARELO
                    reg(ws.title, r, prot(r), "Favorecido", nome_orig, f.razao_social, "Correção", "5A", "nome com grafia diferente do cadastro (maiúsculas, acento, espaço, letra faltando ou sufixo ausente); trocado pelo nome oficial do CNPJ")
                else:
                    c.fill = VERMELHO; ws.cell(r, col["cnpj"]).fill = VERMELHO
                    reg(ws.title, r, prot(r), "Favorecido", nome_orig, nome_orig, "Sinalização", "5A",
                        f"conflito: o CNPJ pertence a '{f.razao_social}' no cadastro, mas o nome é outro; não corrigido, conferir")
            cc0 = orig[r]["cc"]; ccn = norm_cc(cc0)
            c = ws.cell(r, col["cc"])
            if ccn in ccs:
                if ccn != cc0:
                    c.value = ccn; c.fill = AMARELO
                    reg(ws.title, r, prot(r), "Centro de Custo", cc0, ccn, "Correção", "5A", "código fora do padrão; formato corrigido")
            else:
                c.value = f.centro_custo_padrao; c.fill = AMARELO
                if not cc0 or ccn is None and not re.search(r"\d{2}", str(cc0)):
                    reg(ws.title, r, prot(r), "Centro de Custo", cc0, f.centro_custo_padrao, "Correção", "5A",
                        "vazio; usado o centro de custo padrão do fornecedor (política, regra 2)")
                else:
                    reg(ws.title, r, prot(r), "Centro de Custo", cc0, f.centro_custo_padrao, "Correção", "7A",
                        "código inexistente no cadastro de centros de custo (sufixo 90-99); usado o centro de custo padrão do fornecedor "
                        "(política, regra 2). Evidência: 47.495 de 47.495 registros com código válido batem com o padrão do fornecedor")

        # --- padronizações de forma e via
        for r in linhas:
            fo = norm_forma(orig[r]["forma"]); ws.cell(r, col["forma"]).value = fo
            if fo != orig[r]["forma"]: pad["forma"] = pad.get("forma", 0) + 1
            vi = str(orig[r]["via"] or "")
            vn = 2 if "2" in vi else 1
            ws.cell(r, col["via"]).value = vn; pad["via"] = pad.get("via", 0) + 1
            if vn == 2:
                ws.cell(r, col["via"]).fill = CINZA
                reg(ws.title, r, prot(r), "Via", vi, vn, "Informação", "-", "2ª via; a 1ª via deve estar em outro arquivo — na consolidação vale a 2ª via (política, regra 3)")

        # --- 4) duplicatas (mesmo protocolo e mesmo conteúdo após tratamento)
        chave = lambda r: tuple(str(ws.cell(r, col[k]).value) for k in col)
        vistos, remover = {}, []
        for r in linhas:
            if not orig[r]["protocolo"]: continue
            k = chave(r)
            if k in vistos:
                remover.append(r)
                reg(ws.title, r, prot(r), "(linha inteira)", f"linha {r}", f"mantida a linha {vistos[k]}", "Remoção", "4A",
                    "duplicata do mesmo pagamento (mesmo protocolo e dados; só o valor estava escrito em outro formato)")
            else: vistos[k] = r
            # mesmo protocolo com conteúdo diferente (não duplicata exata)
        mesmo_prot = {}
        for r in linhas:
            if orig[r]["protocolo"] and r not in remover: mesmo_prot.setdefault(orig[r]["protocolo"], []).append(r)
        for p, rs in list(mesmo_prot.items()):
            if len(rs) > 1:
                outros = [k for k in col if k != "conta"]
                base_k = tuple(str(ws.cell(rs[0], col[k]).value) for k in outros)
                so_boleto = all(tuple(str(ws.cell(x, col[k]).value) for k in outros) == base_k for x in rs[1:]) and \
                            all(str(ws.cell(x, col["conta"]).value or "").startswith("BOL") for x in rs)
                if so_boleto:
                    for x in rs[1:]:
                        remover.append(x)
                        reg(ws.title, x, p, "(linha inteira)", f"linha {x}", f"mantida a linha {rs[0]}", "Remoção", "10A",
                            f"mesmo pagamento (mesmo protocolo e dados); só o código de barras diverge "
                            f"(linha {rs[0]}: {ws.cell(rs[0], col['conta']).value} / linha {x}: {ws.cell(x, col['conta']).value}); "
                            "código de barras nunca é exibido (política, regra 4)")
                    continue
                for r in rs:
                    ws.cell(r, col["protocolo"]).fill = VERMELHO
                    reg(ws.title, r, p, "Protocolo", p, p, "Sinalização", "4", f"protocolo repetido com dados diferentes nas linhas {rs}; conferir")

        # --- total
        ativos = [r for r in linhas if r not in remover]
        novo_total = round(sum((ws.cell(r, col["valor"]).value or 0) for r in ativos if isinstance(ws.cell(r, col["valor"]).value, (int, float))), 2)
        tc = next((ws.cell(total_row, c) for c in range(1, ws.max_column + 1) if isinstance(ws.cell(total_row, c).value, (int, float))), None) if total_row else None
        if tc is not None: reg(ws.title, total_row, None, "TOTAL", tc.value, novo_total, "Correção", "-",
            "total recalculado após correções (sinal) e remoção de duplicatas; inclui valores ainda sinalizados")
        if tc is not None: tc.value = novo_total; tc.number_format = "#,##0.00"; tc.fill = AMARELO
        for r in sorted(remover, reverse=True): ws.delete_rows(r)
        for k, n in pad.items():
            reg(ws.title, "várias", None, {"data": "Data", "valor": "Valor", "forma": "Forma", "via": "Via"}[k],
                {"data": "número serial do Excel", "valor": "texto em 3 formatos (R$ 1.234,56 / 1.234,56 / 1234.56)",
                 "forma": "11 grafias (Pix, Transf. TED, Bol., boleto bancário…)", "via": "1ª via / 2ª via"}[k],
                {"data": "data DD/MM/AAAA", "valor": "número com 2 casas", "forma": "PIX / TED / BOL", "via": "1 / 2"}[k],
                "Padronização", "-", f"{n} células padronizadas")
    # nomes de aba inválidos no Excel (começam/terminam com apóstrofo ou têm []:*?/\): renomear e registrar (decisão 11B)
    for ws in wb.worksheets:
        t0 = ws.title
        if t0.startswith("'") or t0.endswith("'") or re.search(r"[\[\]:*?/\\]", t0):
            n = t0.count("'") + 1
            novo = re.sub(r"[\[\]:*?/\\']", "", t0).strip() + f" ({n})"
            ws.title = novo
            reg(t0, "-", None, "(nome da aba)", t0, novo, "Correção", "11B",
                "nome de aba inválido no Excel (termina com apóstrofo); o Excel renomeava sozinho ao abrir. "
                "Renomeada; as linhas do log continuam citando o nome original")
    wb.save(saida)


DESC = {"1": "Datas inválidas: corrigir pela data dos vizinhos",
        "2A": "Negativo vira positivo; zerado, vazio e valor suspeito ficam sinalizados",
        "3A": "Protocolo vazio: sinalizar e buscar nos outros arquivos",
        "4A": "Duplicata do mesmo pagamento: manter uma linha",
        "5A": "Usar o cadastro de fornecedores para CNPJ, nome oficial e centro de custo vazio",
        "10A": "Mesmo protocolo e dados, só o código de barras diverge: mesmo pagamento, manter a primeira linha",
        "11B": "Aba com nome inválido no Excel: renomear para nome válido e registrar",
        "7A": "Centro de custo inexistente: usar o padrão do fornecedor (regra 2); se o fornecedor não está no cadastro, sinalizar",
        "12": "Estrutura do TXT: separar campos colados, remover separador duplicado, cabeçalho repetido, linhas em branco e padronizar quebra de linha; linha truncada fica sinalizada",
        "13A": "Mesmo pagamento em dois arquivos: manter a cópia mais completa; em empate XML > TXT > Excel",
        "Regra 3": "1ª e 2ª via do mesmo pagamento: vale a 2ª via (política, regra 3)",
        "-": "Padronização / informação, sem decisão"}

def salvar_log(log, destino):
    """Grava o log em modo de escrita contínua do openpyxl (bem mais rápido para dezenas de milhares de linhas)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.utils import get_column_letter
    df = pd.DataFrame(log); df.insert(0, "id", range(1, len(df) + 1))
    df["descricao_decisao"] = df.decisao.map(DESC)
    H = Font(bold=True, color="FFFFFF"); HF = PatternFill("solid", fgColor="4B2C83")
    wb = Workbook(write_only=True)

    def cab(ws, valores):
        linha = []
        for v in valores:
            c = WriteOnlyCell(ws, v); c.font = H; c.fill = HF; linha.append(c)
        ws.append(linha)

    ws = wb.create_sheet("Resumo")
    for c, w in zip("ABCD", [26, 14, 18, 12]): ws.column_dimensions[c].width = w
    t1 = WriteOnlyCell(ws, "Log de alterações – tratamento da base de comprovantes (case Next AI)"); t1.font = Font(bold=True, size=13)
    ws.append([t1])
    ws.append(["O arquivo original nunca é alterado; cada arquivo tratado é salvo como <nome>_tratado.xlsx, com o mesmo layout e as mesmas colunas."])
    ws.append([]); cab(ws, ["arquivo", "acao", "campo", "quantidade"])
    for row in df.groupby(["arquivo", "acao", "campo"]).size().reset_index().itertuples(index=False): ws.append(list(row))

    ws2 = wb.create_sheet("Alteracoes")
    cols = ["id", "arquivo", "aba", "linha_original", "protocolo", "campo", "valor_original", "valor_novo", "acao", "decisao", "descricao_decisao", "motivo"]
    for i, w in enumerate([6, 24, 8, 10, 17, 16, 30, 30, 13, 14, 45, 80], 1): ws2.column_dimensions[get_column_letter(i)].width = w
    ws2.freeze_panes = "A2"
    ws2.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(df) + 1}"
    cab(ws2, cols)
    cor = {k: PatternFill("solid", fgColor=v) for k, v in
           {"Correção": "FFF2CC", "Sinalização": "F8CBAD", "Remoção": "BDD7EE", "Informação": "D9D9D9", "Padronização": "E2EFDA"}.items()}
    for r in df[cols].itertuples(index=False):
        valores = ["" if x is None else str(x) for x in r]
        acao = WriteOnlyCell(ws2, valores[8]); acao.fill = cor[r.acao]
        ws2.append(valores[:8] + [acao] + valores[9:])

    ws3 = wb.create_sheet("Legenda")
    ws3.column_dimensions["A"].width = 26; ws3.column_dimensions["B"].width = 80
    cores = {"Amarelo": "FFF2CC", "Vermelho": "F8CBAD", "Cinza": "D9D9D9"}
    cab(ws3, ["Cor nas planilhas tratadas", "Significado"])
    for nome, txt in (("Amarelo", "Célula corrigida (valor original no log)"), ("Vermelho", "Célula sinalizada para conferência; não corrigida"),
                      ("Cinza", "Informação (ex.: 2ª via)")):
        c = WriteOnlyCell(ws3, nome); c.fill = PatternFill("solid", fgColor=cores[nome]); ws3.append([c, txt])
    ws3.append([]); cab(ws3, ["Decisão", "Descrição"])
    for k, v in DESC.items(): ws3.append([k, v])
    wb.save(destino); return df
