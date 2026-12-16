"""Roda o projeto de ponta a ponta.

    python src/pipeline.py                 # tudo: tratamento -> consolidação -> agente
    python src/pipeline.py --etapa agente  # só o agente (usa results/base_consolidada.pkl)

Entradas: data/base_candidato (descompactar base_candidato.zip aqui).
Saídas em results/: arquivos tratados, log_alteracoes.xlsx, base_consolidada.csv, predicoes.csv, validacao_treino.csv."""
import argparse, os, sys
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from config import BASE, RESULTADOS, TRATADOS
if not (BASE / "centros_de_custo.xlsx").exists():
    sys.exit(f"Base do case não encontrada em {BASE}. Descompacte base_candidato.zip (original) dentro de data/.")
from tratamento import tratar_excel, tratar_txt, tratar_xml, carregar_tratados, consolidar
from agente import pedidos, regras as agente

COLS = ["id_pedido", "acao", "protocolo", "arquivo", "justificativa", "resposta_rascunho"]


def etapa_tratamento(progresso=None):
    """progresso(fração, texto) é opcional: usado pela interface para mostrar o andamento."""
    log = []
    total = sum(len(os.listdir(BASE / "comprovantes" / f)) for f in ("excel", "txt", "xml")); feitos = 0
    for fmt, func, ext in (("excel", tratar_excel.tratar, ".xlsx"), ("txt", tratar_txt.tratar_txt, ".txt"), ("xml", tratar_xml.tratar_xml, ".xml")):
        origem, destino = BASE / "comprovantes" / fmt, TRATADOS / fmt
        destino.mkdir(parents=True, exist_ok=True)
        arquivos = sorted(os.listdir(origem))
        for f in arquivos:
            func(str(origem / f), str(destino / (f[: -len(ext)] + "_tratado" + ext)), log)
            feitos += 1
            if progresso: progresso(feitos / total, f"Tratando {f}")
        print(f"  {fmt}: {len(arquivos)} arquivos tratados")
    return log


def etapa_consolidacao(log):
    unica = carregar_tratados.carregar()
    base = consolidar.consolidar(unica, log)
    base.to_pickle(RESULTADOS / "base_consolidada.pkl")
    csv = base.copy(); csv["data"] = csv.data.dt.strftime("%d/%m/%Y")
    csv.to_csv(RESULTADOS / "base_consolidada.csv", sep=";", index=False, encoding="utf-8-sig", decimal=",")
    tratar_excel.salvar_log(log, RESULTADOS / "log_alteracoes.xlsx")
    print(f"  {len(unica)} registros -> {len(base)} pagamentos ({base.sem_protocolo.sum()} sem protocolo)")
    return base


def etapa_agente(base):
    ped = pedidos.carregar()
    ag = agente.Agente(base)
    res = pd.DataFrame([ag.decidir(r) for r in ped.itertuples()])[COLS]
    treino = pd.read_csv(BASE / "treino" / "respostas_treino.csv")
    res[~res.id_pedido.isin(treino.id_pedido)].sort_values("id_pedido").to_csv(RESULTADOS / "predicoes.csv", index=False, encoding="utf-8")
    v = treino.merge(res, on="id_pedido", suffixes=("_gabarito", ""))
    v.to_csv(RESULTADOS / "validacao_treino.csv", index=False, encoding="utf-8-sig", sep=";")
    acerto = (v.acao == v.acao_gabarito).mean()
    env = v[v.acao_gabarito == "enviar"]
    env_ok = ((env.protocolo == env.protocolo_gabarito) & (env.arquivo == env.arquivo_gabarito)).mean()
    grave = ((v.acao == "enviar") & (v.acao_gabarito != "enviar")).sum()
    print(f"  treino (200): ação certa {acerto:.1%} | envio com protocolo e arquivo certos {env_ok:.1%} | envios indevidos: {grave}")
    print(pd.crosstab(v.acao_gabarito, v.acao).to_string())
    print(f"  predicoes.csv: {(~res.id_pedido.isin(treino.id_pedido)).sum()} pedidos")
    return dict(acerto=acerto, envio_ok=env_ok, envios_indevidos=int(grave), matriz=pd.crosstab(v.acao_gabarito, v.acao))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--etapa", choices=["tudo", "agente"], default="tudo")
    a = ap.parse_args()
    RESULTADOS.mkdir(exist_ok=True)
    consolidada = RESULTADOS / "base_consolidada.pkl"
    if a.etapa == "agente" and not consolidada.exists():
        print("Base consolidada ainda não existe: rodando o pipeline completo primeiro.")
        a.etapa = "tudo"
    if a.etapa == "tudo":
        print("1/3 Tratamento"); log = etapa_tratamento()
        print("2/3 Consolidação"); base = etapa_consolidacao(log)
    else:
        base = pd.read_pickle(consolidada)
    print("3/3 Agente"); etapa_agente(base)
