"""Consolidação: uma linha por pagamento, com a origem escolhida e as demais origens guardadas.
Regras: 1ª + 2ª via -> vale a 2ª via (política, regra 3); mesmo pagamento em dois formatos -> cópia mais completa
(conta e data preenchidas), em empate XML > TXT > Excel (decisão 13A); data faltando numa cópia -> completada pela outra;
registro sem protocolo idêntico (CNPJ, data, valor) a um pagamento com protocolo -> cópia desse pagamento."""
import pandas as pd
from tratamento import tratar_excel as t

PRIOR = {"XML": 0, "TXT": 1, "Excel": 2}


def consolidar(df, log):
    def reg(arquivo, posicao, prot, campo, antes, depois, acao, decisao, motivo):
        log.append(dict(arquivo=arquivo, aba="-", linha_original=posicao, protocolo=prot or "(vazio)", campo=campo,
                        valor_original=str(antes), valor_novo=str(depois), acao=acao, decisao=decisao, motivo=motivo))
    df = df.copy()
    df["cnpj_d"] = df.cnpj.str.replace(r"\D", "", regex=True)
    df["origem"] = df.formato + " | " + df.arquivo + (" | aba " + df.aba).where(df.aba != "-", "") + " | " + df.posicao

    # registros sem protocolo idênticos a um pagamento com protocolo
    com = df[df.protocolo != ""]
    chave = ["cnpj_d", "data", "valor"]
    sem = df[df.protocolo == ""].reset_index().merge(com[chave + ["protocolo"]].rename(columns={"protocolo": "p_achado"}), on=chave)
    for _, r in sem.iterrows():
        df.loc[r["index"], "protocolo"] = r.p_achado
        reg(r.arquivo, r.posicao, r.p_achado, "Protocolo", "(vazio)", r.p_achado, "Correção", "3A",
            "sem protocolo, mas idêntico (CNPJ, data e valor) a um pagamento com protocolo em outro registro; tratado como cópia dele")

    # protocolo que aparece uma vez só passa direto (a grande maioria); o laço trata só os repetidos
    cp = df[df.protocolo != ""].copy()
    cp["_ordem"] = cp.groupby("protocolo", sort=False).ngroup()          # mantém a ordem de 1ª aparição
    repetido = cp.protocolo.duplicated(keep=False)
    unicos = cp[~repetido].assign(outras_origens="")
    linhas = []
    for prot, g in cp[repetido].groupby("protocolo", sort=False):
        g = g.copy()
        if g.via.max() == 2 and g.via.min() == 1:
            esc = g[g.via == 2].iloc[0]; motivo, dec = "1ª e 2ª via do mesmo pagamento; vale a 2ª via (política, regra 3)", "Regra 3"
        else:
            g["_compl"] = (g.conta != "").astype(int) + g.data.notna().astype(int) + g.valor.notna().astype(int)
            g["_pri"] = g.formato.map(PRIOR)
            esc = g.sort_values(["_compl", "_pri"], ascending=[False, True]).iloc[0]
            motivo, dec = "mesmo pagamento em dois arquivos; mantida a cópia mais completa (em empate XML > TXT > Excel)", "13A"
        v = esc.to_dict()
        for c in ("data", "valor", "conta", "cc", "cnpj"):
            vazio = pd.isna(v[c]) or v[c] == ""
            if vazio:
                outro = g[c].dropna(); outro = outro[outro != ""]
                if len(outro):
                    v[c] = outro.iloc[0]
                    reg(esc.arquivo, esc.posicao, prot, c.capitalize(), "(vazio)", v[c], "Correção", "13A", "campo vazio nesta cópia, completado pela outra cópia do mesmo pagamento")
        outras = [o for o in g.origem if o != esc.origem]
        v["outras_origens"] = " || ".join(outras)
        reg(esc.arquivo, esc.posicao, prot, "(consolidação)", " || ".join(g.origem), esc.origem, "Informação", dec, motivo)
        linhas.append(v)
    # sem protocolo: registros idênticos (CNPJ, data e valor) entre si viram um só; continuam sem protocolo (o agente escala)
    sp = df[df.protocolo == ""].copy()
    sp["_ordem"] = len(cp) + sp.groupby(chave, dropna=False, sort=False).ngroup()
    rep_sp = sp.duplicated(chave, keep=False)
    semp_unicos = sp[~rep_sp].assign(outras_origens="")
    semp = []
    for _, g in sp[rep_sp].groupby(chave, dropna=False, sort=False):
        g = g.copy()
        g["_compl"] = (g.conta != "").astype(int) + g.data.notna().astype(int) + g.valor.notna().astype(int)
        g["_pri"] = g.formato.map(PRIOR)
        esc = g.sort_values(["_compl", "_pri"], ascending=[False, True]).iloc[0]
        v = esc.to_dict(); v["outras_origens"] = " || ".join(o for o in g.origem if o != esc.origem)
        reg(esc.arquivo, esc.posicao, None, "(consolidação)", " || ".join(g.origem), esc.origem, "Informação", "13A",
            "pagamento sem protocolo repetido (mesmo CNPJ, data e valor); unido na cópia mais completa, continua sem protocolo e será escalado")
        semp.append(v)
    base = (pd.concat([unicos, pd.DataFrame(linhas), semp_unicos, pd.DataFrame(semp)], ignore_index=True)
            .sort_values("_ordem", kind="stable").drop(columns="_ordem").reset_index(drop=True))

    # enriquecimento com o cadastro (só leitura) e marcas de qualidade para o agente
    cad = t.forn.set_index("cnpj_d")
    cc = pd.read_excel(t.CAD, sheet_name="centros_de_custo").set_index("codigo")
    base["fornecedor_cadastrado"] = base.cnpj_d.isin(cad.index)
    base["area_dona"] = base.cc.map(cc.area_dona)
    base["folha"] = base.cc.eq("CC-RH-02")
    base["valor_confiavel"] = base.valor.notna() & (base.valor > 0) & ~((base.valor >= 100000) & (base.valor % 1 == 0))
    base["data_ok"] = base.data.notna()
    base["sem_protocolo"] = base.protocolo.eq("")
    cols = ["protocolo", "data", "valor", "favorecido", "cnpj", "cc", "area_dona", "folha", "forma", "conta", "via",
            "formato", "arquivo", "aba", "posicao", "outras_origens", "fornecedor_cadastrado", "valor_confiavel", "data_ok", "sem_protocolo"]
    return base[cols]
