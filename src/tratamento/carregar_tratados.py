"""Lê os 175 arquivos tratados (Excel, TXT e XML) numa tabela única, com a origem de cada registro."""
import os, re, datetime as dt
import xml.etree.ElementTree as ET
import pandas as pd
from openpyxl import load_workbook
from tratamento import tratar_excel as t
from tratamento import tratar_txt as tt

from config import TRATADOS
SAIDA = str(TRATADOS)
COLS = ["protocolo", "data", "valor", "favorecido", "cnpj", "cc", "forma", "conta", "via", "formato", "arquivo", "aba", "posicao"]


def _num(v):
    if isinstance(v, (int, float)): return float(v)
    try: return float(str(v)) if str(v).strip() else None
    except ValueError: return None


def _data(v):
    if isinstance(v, dt.datetime): return v.date()
    if isinstance(v, dt.date): return v
    return tt.parse_data_txt(str(v)) if v else None


def excel():
    for f in sorted(os.listdir(f"{SAIDA}/excel")):
        orig = f.replace("_tratado.xlsx", ".xlsx")
        wb = load_workbook(f"{SAIDA}/excel/{f}", read_only=True)
        for ws in wb.worksheets:
            dados = list(ws.iter_rows(values_only=True))
            h = next((i for i, r in enumerate(dados[:15]) if any(str(c).strip().lower() in ("protocolo", "id") for c in r if c)), None)
            if h is None: continue
            cab = [str(c).strip().lower() if c else "" for c in dados[h]]
            col = {k: next(i for i, v in enumerate(cab) if v in alts) for k, alts in t.MAPA.items()}
            for i, r in enumerate(dados[h + 1:], h + 2):
                if all(c is None for c in r) or any(str(c).strip().upper() == "TOTAL" for c in r if c is not None): continue
                g = {k: r[c] for k, c in col.items()}
                yield dict(protocolo=g["protocolo"] or "", data=_data(g["data"]), valor=_num(g["valor"]), favorecido=g["favorecido"] or "",
                           cnpj=g["cnpj"] or "", cc=g["cc"] or "", forma=g["forma"] or "", conta=str(g["conta"] or ""), via=int(g["via"] or 1),
                           formato="Excel", arquivo=orig, aba=ws.title, posicao=f"linha {i} (arquivo tratado)")


def txt():
    for f in sorted(os.listdir(f"{SAIDA}/txt")):
        orig = f.replace("_tratado.txt", ".txt")
        b = open(f"{SAIDA}/txt/{f}", "rb").read()
        try: s = b.decode("utf-8")
        except UnicodeDecodeError: s = b.decode("latin-1")
        L = s.splitlines()
        lay = "pv" if L[0].startswith("protocolo;") else ("pipe" if "|" in L[0] else "fixo")
        for i, x in enumerate(L, 1):
            if not x.strip() or x.startswith(("TOTAL", "99999999", "protocolo;")): continue
            if lay == "pv": r = dict(zip(tt.PV, x.split(";")))
            elif lay == "pipe": r = dict(zip(tt.PIPE, x.split("|")))
            else:
                r, _ = tt.parse_fixo(x)
                r["valor"] = str(int(r["valor"]) / 100) if re.fullmatch(r"\d+", r["valor"] or "") else ""
                p = r["protocolo"]; r["protocolo"] = f"PAG-2026-{p[7:]}" if re.fullmatch(r"PAG2026\d{6}", p or "") else ""
                if r["cnpj"] and r["cnpj"].isdigit() and len(r["cnpj"]) == 14: r["cnpj"] = t.fmt_cnpj(r["cnpj"])
                r["conta"] = ""
            yield dict(protocolo=r["protocolo"], data=_data(r["data"]), valor=_num(r["valor"]), favorecido=r["favorecido"], cnpj=r["cnpj"],
                       cc=r["cc"], forma=r["forma"], conta=r.get("conta", ""), via=int(r["via"] or 1), formato="TXT", arquivo=orig, aba="-",
                       posicao=f"linha {i} (arquivo tratado)")


def xml():
    for f in sorted(os.listdir(f"{SAIDA}/xml")):
        orig = f.replace("_tratado.xml", ".xml")
        raiz = ET.parse(f"{SAIDA}/xml/{f}").getroot()
        for k, e in enumerate(raiz, 1):
            if e.tag == "pagamento":
                cd = e.find("contaDestino"); cb = e.findtext("codigoBarras")
                conta = ("BOL:" + cb) if cb else ("/".join(cd.get(a) for a in ("banco", "agencia", "conta")) if cd is not None else "")
                yield dict(protocolo=e.findtext("protocolo") or "", data=_data(e.findtext("dataPagamento")), valor=_num(e.findtext("valor")),
                           favorecido=e.find("favorecido").findtext("nome") or "", cnpj=e.find("favorecido").findtext("cnpj") or "",
                           cc=e.findtext("centroCusto") or "", forma=e.findtext("tipo") or "", conta=conta,
                           via=2 if e.find("segundaVia") is not None else 1, formato="XML", arquivo=orig, aba="-", posicao=f"registro {k}")
            else:
                fav = e.find("Fav"); cd = e.find("Conta"); cb = e.findtext("CodBarras")
                conta = ("BOL:" + cb) if cb else ("/".join(cd.get(a) for a in "bac") if cd is not None else "")
                yield dict(protocolo=e.get("protocolo") or "", data=_data(e.get("data")), valor=_num(e.get("vlr")),
                           favorecido=fav.text or "" if fav is not None else "", cnpj=fav.get("cnpj") if fav is not None else "",
                           cc=e.findtext("CC") or "", forma=e.get("forma") or "", conta=conta, via=int(e.get("via") or 1),
                           formato="XML", arquivo=orig, aba="-", posicao=f"registro {k}")


def carregar():
    df = pd.DataFrame([*excel(), *txt(), *xml()], columns=COLS)
    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    for c in ("protocolo", "favorecido", "cnpj", "cc", "forma", "conta"): df[c] = df[c].fillna("").astype(str).str.strip()
    return df


if __name__ == "__main__":
    df = carregar()
    df.to_pickle(f"{SAIDA}/base_unica.pkl")
    print(df.shape); print(df.formato.value_counts().to_dict()); print(df.isna().sum().to_dict())
