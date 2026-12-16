"""Une os 8.000 pedidos (CSV, Slack e e-mail) numa tabela e identifica quem pediu pelo cadastro oficial de solicitantes."""
import os, json, email, email.policy, email.utils, datetime as dt
import pandas as pd

from config import BASE as _B, RESULTADOS
BASE = str(_B)


def carregar():
    rows = []
    c = pd.read_csv(f"{BASE}/pedidos/pedidos.csv")
    for r in c.itertuples():
        rows.append(dict(id_pedido=r.id_pedido, canal="CSV", quando=pd.to_datetime(r.data_hora), chave=r.email.lower(), texto=r.texto))
    for m in json.load(open(f"{BASE}/pedidos/slack_export.json", encoding="utf-8"))["messages"]:
        rows.append(dict(id_pedido=m["pedido_id"], canal="Slack", quando=pd.Timestamp(dt.datetime.fromtimestamp(float(m["ts"]), dt.timezone(dt.timedelta(hours=-3))).replace(tzinfo=None)),
                         chave=m["user"], texto=m["text"]))
    for f in sorted(os.listdir(f"{BASE}/pedidos/emails")):
        msg = email.message_from_bytes(open(f"{BASE}/pedidos/emails/{f}", "rb").read(), policy=email.policy.default)
        corpo = msg.get_body(preferencelist=("plain",)).get_content()
        quando = email.utils.parsedate_to_datetime(msg["Date"]).astimezone(dt.timezone(dt.timedelta(hours=-3))).replace(tzinfo=None)
        rows.append(dict(id_pedido=f[:-4], canal="E-mail", quando=pd.Timestamp(quando), chave=email.utils.parseaddr(str(msg["From"]))[1].lower(),
                         texto=f"{msg['Subject']}\n{corpo}"))
    p = pd.DataFrame(rows)
    sol = pd.read_excel(f"{BASE}/centros_de_custo.xlsx", sheet_name="solicitantes")
    por_email = sol.assign(chave=sol.email.str.lower()).set_index("chave")
    por_slack = sol.set_index("id_slack")
    def quem(k):
        if k in por_email.index: return por_email.loc[k, "nome"], por_email.loc[k, "area"]
        if k in por_slack.index: return por_slack.loc[k, "nome"], por_slack.loc[k, "area"]
        return None, None
    p[["solicitante", "area"]] = p.chave.apply(lambda k: pd.Series(quem(k)))
    return p.sort_values("id_pedido").reset_index(drop=True)


if __name__ == "__main__":
    p = carregar()
    print(p.shape, p.canal.value_counts().to_dict(), "sem cadastro:", p.area.isna().sum(), "ids únicos:", p.id_pedido.nunique())
    p.to_pickle(RESULTADOS / "pedidos.pkl")
