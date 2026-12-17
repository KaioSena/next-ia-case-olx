"""Agente de comprovantes: para cada pedido decide enviar, pedir_informacao ou escalar, seguindo a política.
As regras de permissão ficam em código; a interpretação do texto usa regras e busca aproximada de nomes."""
import re, difflib, datetime as dt
import pandas as pd
from tratamento import tratar_excel as t

MESES = {m: i + 1 for i, m in enumerate(["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"])}
AUTORIZADAS_FOLHA = {"RH", "Finanças"}
SUFIXO = r"(?:Ltda|S\.A\.|ME|EPP)"


def sem_acento(s): return t.unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


class Agente:
    def __init__(self, base):
        self.base = base.copy()
        self.base["cnpj_d"] = self.base.cnpj.str.replace(r"\D", "", regex=True)
        self.base["mes"] = self.base.data.dt.month
        # nome canônico por fornecedor: o do cadastro; fora dele, a grafia mais comum com acentos
        cad = t.forn.set_index("cnpj_d").razao_social
        nomes = {}
        for cn, g in self.base[self.base.cnpj_d != ""].groupby("cnpj_d"):
            if cn in cad.index: nomes[cn] = cad[cn]
            else:
                cand = g.favorecido[g.favorecido.str.upper() != g.favorecido]
                nomes[cn] = (cand if len(cand) else g.favorecido).mode().iloc[0]
        self.nome_por_cnpj = nomes
        self.fornecedores = pd.DataFrame([dict(cnpj_d=c, nome=n, chave=t.norm(n)) for c, n in nomes.items()])
        self.chaves = sorted(self.fornecedores.chave, key=len, reverse=True)
        self.por_chave = self.fornecedores.set_index("chave").cnpj_d.to_dict()
        self.folha = set(self.base[self.base.folha].cnpj_d)
        # índices montados uma vez só: cada pedido busca só nos pagamentos do fornecedor, sem varrer a base inteira
        self.base = self.base.reset_index(drop=True)
        self.por_cnpj = self.base.groupby("cnpj_d", sort=False).indices                 # cnpj -> posições na base
        self.por_protocolo = {p: i for i, p in enumerate(self.base.protocolo) if p}     # protocolo -> posição
        self.base_folha = self.base[self.base.folha]
        self._parecidos = {}                                                           # cache da busca aproximada de nomes

    # ---------- leitura do pedido ----------
    @staticmethod
    def corpo(texto):
        if "\n" in texto: texto = texto.split("\n", 1)[1]
        texto = re.sub(r"Olá, time financeiro,\s*", "", texto)
        return re.sub(r"\s*Obrigad[oa],.*$", "", texto, flags=re.S).strip()

    def fornecedor(self, txt):
        if re.search(r"\bfolha\b", txt, re.I): return "folha", "folha de pagamento", 1.0
        n = " " + t.norm(txt) + " "
        for ch in self.chaves:
            if f" {ch} " in n: return self.por_chave[ch], ch, 1.0
        m = re.search(rf"(?:para a|para|pra|da|fornecedor)\s+([A-ZÁÂÃÉÊÍÓÔÕÚÇ][^,?(]*?{SUFIXO})(?=[\s,?.(]|$)", txt) or \
            re.search(r"(?:para a|para|pra|da|fornecedor)\s+([A-ZÁÂÃÉÊÍÓÔÕÚÇ][\wÀ-ÿ&\s]+?)(?=\?|,|\(| do \d| de \w| paga| referente| que | no valor|$)", txt)
        if not m: return None, None, 0
        citado = m.group(1).strip()
        alvo = t.norm(citado)
        suf = t.partes(citado)[1]
        best, score = None, 0
        if alvo not in self._parecidos:
            self._parecidos[alvo] = difflib.get_close_matches(alvo, self.chaves, n=3, cutoff=0.85)
        for ch in self._parecidos[alvo]:
            if suf and t.partes(ch)[1] != suf: continue
            r = difflib.SequenceMatcher(None, alvo, ch).ratio()
            if r > score: best, score = ch, r
        if best: return self.por_chave[best], best, score
        if not suf:   # nome curto, sem tipo societário (ex.: "NuvemBR"): vale se for o início de um único fornecedor
            ini = [ch for ch in self.chaves if ch.startswith(alvo + " ")]
            if len(ini) == 1: return self.por_chave[ini[0]], ini[0], 0.9
        return None, citado, 0

    @staticmethod
    def protocolo(txt):
        m = re.search(r"\bPAG[\s-]?(\d{4})[\s-]?(\d{6})\b", txt, re.I)
        return f"PAG-{m.group(1)}-{m.group(2)}" if m else None

    @staticmethod
    def valor(txt):
        m = re.search(r"(?:R\$\s*)?(\d+(?:,\d)?)\s*mil\b", txt)
        if m: return ("aprox", float(m.group(1).replace(",", ".")))
        m = re.search(r"(?:R\$\s*)?(\d{1,3}(?:\.\d{3})+,\d{2}|\d+,\d{2})(?!\d)", txt)
        if m: return ("exato", float(m.group(1).replace(".", "").replace(",", ".")))
        return None

    @staticmethod
    def data(txt, quando):
        s = sem_acento(txt.lower())
        if re.search(r"\bontem\b", s): return ("dia", (quando - pd.Timedelta(days=1)).date())
        if re.search(r"\bhoje\b", s): return ("dia", quando.date())
        m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
        if m: return ("dia", dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
        m = re.search(r"(?<![\d/])(\d{2})/(\d{4})(?!\d)", s)
        if m: return ("mes", int(m.group(1)))
        m = re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?(?![\d/])", s)
        if m:
            a = int(m.group(3)) if m.group(3) else 2026
            a = a + 2000 if a < 100 else a
            try: return ("dia", dt.date(a, int(m.group(2)), int(m.group(1))))
            except ValueError: return None
        m = re.search(r"(\d{1,2}) de (" + "|".join(MESES) + r")", s)
        if m: return ("dia", dt.date(2026, MESES[m.group(2)], int(m.group(1))))
        m = re.search(r"\b(" + "|".join(MESES) + r")\b", s)
        if m: return ("mes", MESES[m.group(1)])
        return None

    @staticmethod
    def forma(txt):
        s = txt.lower()
        return "PIX" if " pix" in s else "TED" if " ted" in s else "BOL" if "boleto" in s else None

    # ---------- busca ----------
    def candidatos(self, cnpj, data, valor, forma):
        if cnpj == "folha": c = self.base_folha
        else: c = self.base.take(self.por_cnpj.get(cnpj, []))
        def filtra(c, coringa):
            if data:
                ok = (c.data.dt.date == data[1]) if data[0] == "dia" else (c.mes == data[1])
                c = c[ok | (~c.data_ok if coringa else False)]
            if valor:
                ok = (c.valor - valor[1]).abs() < 0.005 if valor[0] == "exato" else ((c.valor / 1000).round(1) == valor[1])
                c = c[ok | (~c.valor_confiavel if coringa else False)]
            return c
        r = filtra(c, False)
        if r.empty: r = filtra(c, True)          # valor/data não confiáveis não excluem o pagamento
        if len(r) > 1 and forma and (r.forma == forma).any(): r = r[r.forma == forma]
        return r

    # ---------- decisão ----------
    def decidir(self, ped):
        txt = self.corpo(ped.texto)
        out = dict(id_pedido=ped.id_pedido, acao="", protocolo="", arquivo="", justificativa="", resposta_rascunho="")
        if not ped.area:
            return self._escalar(out, "Solicitante não está no cadastro de solicitantes; escalar para o financeiro.")
        proto = self.protocolo(txt)
        if proto:
            c = self.base.take([self.por_protocolo[proto]] if proto in self.por_protocolo else [])
            if c.empty:
                return self._escalar(out, f"Protocolo {proto} não encontrado nos arquivos; escalar para o financeiro.")
            return self._um_pagamento(out, c.iloc[0], ped, txt, None, por_protocolo=True)
        cnpj, nome, _ = self.fornecedor(txt)
        data, valor, forma = self.data(txt, ped.quando), self.valor(txt), self.forma(txt)
        if cnpj is None:
            if nome: return self._escalar(out, "Nenhum comprovante correspondente nos arquivos; escalar para o financeiro.")
            return self._pedir(out, [], "Pedido não identifica o fornecedor; perguntar fornecedor, data ou valor.", "o nome do fornecedor e a data ou o valor do pagamento")
        c = self.candidatos(cnpj, data, valor, forma)
        protos = sorted(set(p for p in c.protocolo if p))
        if c.empty:
            return self._escalar(out, "Nenhum comprovante correspondente nos arquivos; escalar para o financeiro.")
        if cnpj == "folha" and ped.area not in AUTORIZADAS_FOLHA:
            out["protocolo"] = " | ".join(p for p in protos if p)
            return self._escalar(out, "Folha: solicitante não é de RH ou Finanças.")
        if len(c) > 1:
            if not data and not valor:
                return self._pedir(out, [], "Pedido só cita o fornecedor, que tem vários pagamentos; perguntar data ou valor.", "a data ou o valor do pagamento")
            return self._pedir(out, protos, "Dois pagamentos diferentes do mesmo fornecedor no período; perguntar data ou valor.", "a data exata ou o valor do pagamento")
        return self._um_pagamento(out, c.iloc[0], ped, txt, valor)

    def _um_pagamento(self, out, p, ped, txt, valor, por_protocolo=False):
        """Regras da política quando já se chegou a um único pagamento."""
        if p.sem_protocolo:
            return self._escalar(out, "Pagamento encontrado sem protocolo nos arquivos; escalar para o financeiro.")
        out["protocolo"], out["arquivo"] = p.protocolo, p.arquivo
        if p.folha:
            if ped.area in AUTORIZADAS_FOLHA:
                return self._enviar(out, p, "Folha: solicitante é de RH ou Finanças, áreas autorizadas.")
            return self._escalar(out, "Folha: solicitante não é de RH ou Finanças.")
        if pd.isna(p.area_dona):
            return self._escalar(out, "Centro de custo do pagamento sem área dona no cadastro; escalar para o financeiro.")
        if p.area_dona != ped.area:
            return self._escalar(out, f"Solicitante da área {ped.area}; o centro de custo {p.cc} pertence a {p.area_dona}.")
        if por_protocolo:
            return self._enviar(out, p, "Pagamento localizado pelo protocolo informado; solicitante é da área dona do centro de custo.")
        aprox = (valor and valor[0] == "aprox") or self.fornecedor(txt)[2] < 1.0
        mot = "Pagamento identificado apesar de erro de grafia ou valor aproximado; área dona." if aprox else \
              ("Há duas vias do mesmo pagamento; vale a mais recente (2ª via)." if p.via == 2 else
               "Pagamento único identificado; solicitante é da área dona do centro de custo.")
        return self._enviar(out, p, mot)

    # ---------- respostas (até 5 linhas) ----------
    def _enviar(self, out, p, mot):
        conta = str(p.conta or "")
        if conta.startswith("BOL:") or p.forma == "BOL": destino = "pago por boleto (código de barras omitido)"
        else:
            via = {"PIX": "Pix", "TED": "TED"}.get(p.forma, "transferência")
            final = re.sub(r"[^0-9]", "", conta.split("/")[-1])[-4:] if conta else ""
            destino = f"pago via {via} para a conta final {final}" if final else f"pago via {via}"
        nome = self.nome_por_cnpj.get(p.cnpj.replace(".", "").replace("/", "").replace("-", ""), p.favorecido)
        data = p.data.strftime("%d/%m/%Y") if pd.notna(p.data) else "data não informada"
        val = f"R$ {p.valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") if pd.notna(p.valor) else "valor não informado"
        out.update(acao="enviar", justificativa=mot, resposta_rascunho=(
            f"Olá! Segue o comprovante do pagamento a {nome}, de {data}, no valor de {val}, {destino}. "
            f"Protocolo {p.protocolo}. Qualquer dúvida, estamos à disposição."))
        return out

    def _pedir(self, out, protos, mot, falta):
        out.update(acao="pedir_informacao", justificativa=mot,
                   protocolo=" | ".join(protos[:6]) + (" | ..." if len(protos) > 6 else ""),
                   resposta_rascunho=f"Olá! Para localizar o comprovante certo, pode nos informar {falta}? Assim que recebermos, enviamos o comprovante.")
        return out

    def _escalar(self, out, mot):
        out.update(acao="escalar", justificativa=mot,
                   resposta_rascunho="Olá! Recebemos seu pedido e ele foi encaminhado ao time financeiro, que vai retornar em breve.")
        return out
