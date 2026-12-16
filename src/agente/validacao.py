"""Confere se data, valor e protocolo escritos pelo solicitante estão num formato que o agente entende.

Se a pessoa tentou informar um desses dados e o formato não é reconhecido, o chat pede o dado de novo
mostrando um exemplo, em vez de seguir com uma busca que daria resultado errado."""
import re
import datetime as dt
from agente.regras import Agente, MESES, sem_acento

EXEMPLOS = {
    "data": "14/10/2026, 14/10 ou 10/2026 (mês)",
    "valor": "R$ 8.165,88",
    "protocolo": "PAG-2026-139293",
}

RE_DATA = re.compile(r"(?<![\d.,$])\d{1,4}[/\-.]\d{1,2}(?:[/\-.]\d{1,4})?(?!\d|,\d)")
RE_VALOR = re.compile(r"R\$\s*[\d.,]+(?:\s*mil\b)?|[\d.,]*\d\s*(?:mil\b|reais\b)", re.I)
RE_PROTO_TENTATIVA = re.compile(r"\bPAG(?![a-zà-ú])[\w\s-]{0,14}\d|\bprotocolo\s*(?:n[º°o.]*\s*)?[:#]?\s*[\w-]*\d[\w-]*", re.I)


def data_valida(tok):
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", tok):
            dt.date(*map(int, tok.split("-")))
            return True
        if re.fullmatch(r"\d{2}/\d{4}", tok):
            return 1 <= int(tok[:2]) <= 12
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{2}|\d{4}))?", tok)
        if m:
            a = int(m.group(3)) if m.group(3) else 2026
            dt.date(a + 2000 if a < 100 else a, int(m.group(2)), int(m.group(1)))
            return True
    except ValueError:
        pass
    return False


def problemas(texto):
    """Lista de (campo, trecho) que a pessoa tentou informar e não estão num formato aceito."""
    achados = []
    for m in RE_PROTO_TENTATIVA.finditer(texto):
        if not Agente.protocolo(m.group(0)):
            achados.append(("protocolo", m.group(0).strip()))
    sem_proto = RE_PROTO_TENTATIVA.sub(" ", texto)
    for m in RE_VALOR.finditer(sem_proto):
        if not Agente.valor(m.group(0)):
            achados.append(("valor", m.group(0).strip()))
    sem_valor = RE_VALOR.sub(" ", sem_proto)
    for m in RE_DATA.finditer(sem_valor):
        if not data_valida(m.group(0)):
            achados.append(("data", m.group(0)))
    s = sem_acento(sem_valor.lower())
    for m in re.finditer(r"\b(\d{1,2}) de ([a-z]+)", s):
        if m.group(2) not in MESES or not data_valida(f"{m.group(1)}/{MESES[m.group(2)]}"):
            achados.append(("data", m.group(0)))
    return achados
