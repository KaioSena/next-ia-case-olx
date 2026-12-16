"""Chat do assistente de comprovantes.  Para abrir:  streamlit run app.py  (ou dois cliques em "Abrir agente.bat")"""
import html, io, re, sys, time, types, zipfile
from pathlib import Path
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
from config import BASE, RESULTADOS

st.set_page_config(page_title="Assistente de comprovantes", page_icon="🧾", layout="centered", initial_sidebar_state="expanded")

CONSOLIDADA = RESULTADOS / "base_consolidada.pkl"
PREDICOES = RESULTADOS / "predicoes.csv"
SELO = {"enviar": ("Comprovante enviado", "ok", "✓"),
        "pedir_informacao": ("Preciso de mais informações", "info", "?"),
        "escalar": ("Encaminhado ao financeiro", "alerta", "!")}
RE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")

# ---------------------------------------------------------------- visual
st.markdown("""<style>
:root { color-scheme: light only; }
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stButton button, textarea { font-family: 'Inter', system-ui, sans-serif !important; }
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stAppDeployButton"], [data-testid="stStatusWidget"] { display: none !important; }
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"] { display:flex !important; visibility:visible !important; color:#6d28d9 !important; }
[data-testid="stHeader"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent !important; }
.stApp { background: linear-gradient(180deg, #f5f3ff 0%, #fafafa 320px) fixed; }
.block-container { padding-top: 1.6rem; padding-bottom: 7rem; max-width: 780px; }

.topo { display:flex; align-items:center; gap:14px; padding:18px 22px; border-radius:18px; margin-bottom:22px;
        background: linear-gradient(135deg, #5b21b6, #7c3aed 55%, #a78bfa); color:#fff; box-shadow:0 10px 30px -12px #6d28d980; }
.topo .ic { width:46px; height:46px; border-radius:14px; background:#ffffff26; display:flex; align-items:center; justify-content:center; font-size:24px; }
.topo h1 { font-size:1.3rem; margin:0; font-weight:700; color:#fff; padding:0; }
.topo p { margin:2px 0 0; font-size:.88rem; opacity:.85; }
.topo .on { margin-left:auto; font-size:.78rem; background:#ffffff26; padding:5px 11px; border-radius:999px; white-space:nowrap; }
.topo .on::before { content:""; display:inline-block; width:7px; height:7px; border-radius:50%; background:#4ade80; margin-right:6px; }

.linha { display:flex; gap:10px; margin:10px 0; align-items:flex-end; animation: surge .25s ease-out; }
.linha.voce { justify-content:flex-end; }
.av { width:34px; height:34px; border-radius:50%; flex:0 0 34px; display:flex; align-items:center; justify-content:center; font-size:.8rem; font-weight:600; }
.av.bot { background:#ede9fe; color:#6d28d9; font-size:17px; }
.av.voce { background:#6d28d9; color:#fff; }
.balao { max-width:80%; padding:12px 16px; border-radius:18px; font-size:.95rem; line-height:1.5; }
.bot .balao { background:#fff; color:#1f2937; border:1px solid #ede9fe; border-bottom-left-radius:6px; box-shadow:0 2px 8px -4px #0000001a; }
.voce .balao { background:#6d28d9; color:#fff; border-bottom-right-radius:6px; }
@keyframes surge { from { opacity:0; transform:translateY(6px);} to { opacity:1; transform:none; } }

.selo { display:inline-flex; align-items:center; gap:6px; font-size:.75rem; font-weight:600; padding:3px 10px 3px 4px; border-radius:999px; margin-bottom:8px; }
.selo b { width:18px; height:18px; border-radius:50%; color:#fff; display:inline-flex; align-items:center; justify-content:center; font-size:.7rem; }
.selo.ok { background:#dcfce7; color:#166534; } .selo.ok b { background:#16a34a; }
.selo.info { background:#fef3c7; color:#92400e; } .selo.info b { background:#d97706; }
.selo.alerta { background:#fee2e2; color:#991b1b; } .selo.alerta b { background:#dc2626; }

.recibo { margin-top:12px; border:1px dashed #c4b5fd; border-radius:14px; padding:12px 14px; background:#faf8ff; }
.recibo .t { font-size:.72rem; letter-spacing:.06em; text-transform:uppercase; color:#7c3aed; font-weight:600; margin-bottom:6px; }
.recibo .forn { font-weight:600; font-size:1rem; }
.recibo .valor { font-size:1.35rem; font-weight:700; color:#4c1d95; margin:2px 0 6px; }
.recibo .g { display:grid; grid-template-columns:1fr 1fr; gap:4px 16px; font-size:.82rem; color:#4b5563; }
.recibo .g span { color:#9ca3af; display:block; font-size:.7rem; }

code.p { background:#ede9fe; color:#5b21b6; padding:1px 6px; border-radius:6px; font-size:.78rem; }

.digitando span { display:inline-block; width:7px; height:7px; margin:0 2px; border-radius:50%; background:#a78bfa; animation: pula 1s infinite; }
.digitando span:nth-child(2){animation-delay:.15s} .digitando span:nth-child(3){animation-delay:.3s}

.dica { margin-top:10px; padding:9px 12px; border-radius:12px; background:#f5f3ff; border:1px solid #ede9fe; font-size:.83rem; color:#4b5563; line-height:1.6; }
.dica b { color:#5b21b6; }
.stMainBlockContainer .stButton button { border-radius:999px; border:1px solid #ddd6fe; background:#fff; color:#5b21b6; font-weight:600; }
.stMainBlockContainer .stButton button[kind="primary"] { background:#6d28d9; color:#fff; border-color:#6d28d9; }
.stMainBlockContainer .stButton button:hover { border-color:#a78bfa; }
.cursor { color:#a78bfa; animation: pisca 1s steps(2) infinite; margin-left:1px; } @keyframes pisca { 50% { opacity:0 } }
[data-testid="stSidebar"] *, .stMarkdown, .stCaption { color:#1f2937; }
[data-testid="stSidebar"] .stButton button, [data-testid="stSidebar"] .stDownloadButton button { background:#fff; color:#5b21b6 !important; border:1px solid #ddd6fe; border-radius:10px; }
[data-testid="stSidebar"] .stButton button:hover, [data-testid="stSidebar"] .stDownloadButton button:hover { background:#f5f3ff; border-color:#a78bfa; }
[data-testid="stSidebar"] details { border:1px solid #ede9fe !important; border-radius:12px !important; background:#fff; }
div[data-testid="stPills"] button { background:#fff !important; color:#5b21b6 !important; border:1px solid #ddd6fe !important; }
div[data-testid="stPills"] button:hover { background:#f5f3ff !important; border-color:#a78bfa !important; }
[data-testid="stChatInput"] { background:#fff !important; }
[data-testid="stChatInput"] div, [data-testid="stChatInput"] textarea { background:transparent !important; box-shadow:none !important; }
[data-testid="stChatInput"] textarea { color:#1f2937 !important; }
@keyframes pula { 0%,60%,100%{ transform:translateY(0); opacity:.5 } 30%{ transform:translateY(-5px); opacity:1 } }

[data-testid="stChatInput"] { border-radius:16px !important; border:1px solid #ddd6fe !important; box-shadow:0 6px 20px -10px #6d28d955; }
[data-testid="stSidebar"] { background:#fff; border-right:1px solid #f0edff; }
.perfil { display:flex; gap:12px; align-items:center; padding:14px; border-radius:14px; background:#f5f3ff; margin-bottom:10px; }
.perfil .av { width:42px; height:42px; flex-basis:42px; font-size:.95rem; }
.perfil .n { font-weight:600; } .perfil .s { font-size:.78rem; color:#6b7280; word-break:break-all; }
.tag { display:inline-block; background:#ede9fe; color:#6d28d9; font-size:.72rem; font-weight:600; padding:2px 8px; border-radius:999px; margin-top:3px; }
</style>""", unsafe_allow_html=True)

st.markdown("""<div class="topo"><div class="ic">🧾</div><div><h1>Assistente de comprovantes</h1>
<p>Financeiro</p></div><div class="on">online</div></div>""", unsafe_allow_html=True)


ESCURO = """<style>
.stApp { background: linear-gradient(180deg, #1c1830 0%, #110f19 320px) fixed !important; }
[data-testid="stSidebar"] { background:#15121f !important; border-right:1px solid #2a2540 !important; }
[data-testid="stSidebar"] *, .stMarkdown, .stCaption, [data-testid="stCaptionContainer"] { color:#e5e7eb !important; }
.topo { box-shadow:0 10px 30px -12px #000; }
.bot .balao { background:#1f1b2e !important; color:#e5e7eb !important; border-color:#2e2747 !important; box-shadow:none !important; }
.bot .balao b, .bot .balao div { color:inherit; }
.av.bot { background:#2e2747 !important; }
.recibo { background:#191527 !important; border-color:#4c3a8a !important; }
.recibo .forn { color:#f3f4f6; } .recibo .valor { color:#c4b5fd !important; } .recibo .g { color:#cbd5e1 !important; } .recibo .t { color:#a78bfa !important; }
.dica { background:#221d33 !important; border-color:#2e2747 !important; color:#cbd5e1 !important; } .dica b { color:#c4b5fd !important; }
.selo.ok { background:#14532d !important; color:#bbf7d0 !important; }
.selo.info { background:#713f12 !important; color:#fde68a !important; }
.selo.alerta { background:#7f1d1d !important; color:#fecaca !important; }
.perfil { background:#221d33 !important; } .perfil .s { color:#9ca3af !important; }
.tag { background:#2e2747 !important; color:#c4b5fd !important; }
[data-testid="stSidebar"] .stButton button, [data-testid="stSidebar"] .stDownloadButton button {
    background:#1f1b2e !important; color:#c4b5fd !important; border-color:#3b3260 !important; }
[data-testid="stSidebar"] details, [data-testid="stSidebar"] summary { background:#1f1b2e !important; border-color:#2e2747 !important; }
[data-testid="stSidebar"] pre, [data-testid="stSidebar"] code { background:#221d33 !important; color:#e5e7eb !important; }
.stMainBlockContainer .stButton button { background:#1f1b2e; color:#c4b5fd; border-color:#3b3260; }
.stMainBlockContainer .stButton button[kind="primary"] { background:#7c3aed; color:#fff; border-color:#7c3aed; }
[data-testid="stChatInput"] { background:#1f1b2e !important; border-color:#3b3260 !important; box-shadow:0 6px 20px -10px #000 !important; }
[data-testid="stChatInput"] textarea { color:#e5e7eb !important; }
[data-testid="stChatInput"] textarea::placeholder { color:#8b8aa3 !important; }
[data-testid="stChatInput"] button { background:#2e2747 !important; color:#c4b5fd !important; }
[data-testid="stChatInput"] button svg { color:#c4b5fd !important; fill:#c4b5fd !important; }
[data-testid="stExpandSidebarButton"] { color:#c4b5fd !important; }
</style>"""


def iniciais(nome):
    p = nome.split()
    return (p[0][0] + (p[-1][0] if len(p) > 1 else "")).upper()


def balao_bot(conteudo):
    st.markdown(f'<div class="linha bot"><div class="av bot">🧾</div><div class="balao">{conteudo}</div></div>', unsafe_allow_html=True)


def balao_voce(texto, sigla):
    st.markdown(f'<div class="linha voce"><div class="balao">{html.escape(texto)}</div><div class="av voce">{sigla}</div></div>', unsafe_allow_html=True)


def brl(v):
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- base do case
def instalar_zip(arquivo):
    """Descompacta base_candidato.zip em data/, com ou sem a pasta base_candidato dentro do zip."""
    z = zipfile.ZipFile(io.BytesIO(arquivo.getvalue()))
    nomes = [n for n in z.namelist() if not n.endswith("/") and "__MACOSX" not in n]
    raiz = next(n for n in nomes if n.endswith("centros_de_custo.xlsx"))[: -len("centros_de_custo.xlsx")]
    for n in nomes:
        if n.startswith(raiz):
            destino = BASE / n[len(raiz):]
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(z.read(n))


if not (BASE / "centros_de_custo.xlsx").exists():
    balao_bot("Olá! 👋 Antes de começar, preciso da base do case. Envie o arquivo <b>base_candidato.zip</b> (o original).")
    up = st.file_uploader("base_candidato.zip", type="zip", label_visibility="collapsed")
    if up:
        with st.spinner("Descompactando..."):
            instalar_zip(up)
        st.rerun()
    st.stop()

import pipeline
from agente import regras as agente, validacao  # noqa: E402  (só depois de garantir que a base existe)


def processar():
    barra = st.progress(0.0, "Preparando...")
    RESULTADOS.mkdir(exist_ok=True)
    log = pipeline.etapa_tratamento(lambda f, t: barra.progress(f * 0.8, f"Lendo e corrigindo os comprovantes — {t}"))
    barra.progress(0.82, "Juntando os pagamentos numa base única...")
    base = pipeline.etapa_consolidacao(log)
    barra.progress(0.9, "Respondendo os 8.000 pedidos do case...")
    pipeline.etapa_agente(base)
    barra.progress(1.0, "Pronto!")
    carregar_agente.clear()


@st.cache_resource(show_spinner="Carregando os pagamentos...")
def carregar_agente(_versao):
    return agente.Agente(pd.read_pickle(CONSOLIDADA))


@st.cache_data
def solicitantes():
    s = pd.read_excel(BASE / "centros_de_custo.xlsx", sheet_name="solicitantes")
    return s.assign(chave=s.email.str.lower())


if not CONSOLIDADA.exists():
    balao_bot("Olá! 👋 Na primeira vez eu preciso ler e organizar todos os comprovantes de pagamento (Excel, TXT e XML). "
              "Leva cerca de 1 minuto e não precisa ser repetido.")
    if st.button("Preparar a base", type="primary"):
        processar()
        st.rerun()
    st.stop()

ag = carregar_agente(CONSOLIDADA.stat().st_mtime)
sol = solicitantes()

# ---------------------------------------------------------------- estado
ss = st.session_state
ss.setdefault("noturno", st.query_params.get("tema") == "escuro")
ss.setdefault("msgs", [])          # {"de": "bot"|"voce", "html"|"texto"}
ss.setdefault("pendente", "")      # pedido incompleto aguardando complemento
ss.setdefault("pensando", False)
if "usuario" not in ss:            # e-mail fica salvo no endereço da página: recarregar não perde o cadastro
    ss.usuario = None
    salvo = st.query_params.get("email")
    if salvo and salvo.lower() in set(sol.chave):
        r = sol[sol.chave == salvo.lower()].iloc[0]
        ss.usuario = dict(email=r.email, nome=r.nome, area=r.area)
        ss.msgs.append(dict(de="bot", html=f"Bem-vindo de volta, <b>{r.nome.split()[0]}</b>! 😊 De qual pagamento você precisa do comprovante?"))
if not ss.msgs:
    ss.msgs.append(dict(de="bot", html="Oi! 👋 Eu sou o assistente de comprovantes do Financeiro.<br>"
                                       "Pra começar, me passa seu <b>e-mail corporativo</b>?"))
u = ss.usuario


def sair():
    ss.usuario, ss.msgs, ss.pendente = None, [], ""
    st.query_params.pop("email", None)


# ---------------------------------------------------------------- lateral
with st.sidebar:
    noturno = st.toggle("🌙 Modo noturno", key="noturno")
    if noturno: st.query_params["tema"] = "escuro"
    else: st.query_params.pop("tema", None)
    if u:
        st.markdown(f'<div class="perfil"><div class="av voce">{iniciais(u["nome"])}</div><div><div class="n">{u["nome"]}</div>'
                    f'<div class="s">{u["email"]}</div><span class="tag">{u["area"] or "fora do cadastro"}</span></div></div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        if c1.button("Nova conversa", width="stretch"):
            ss.msgs = [dict(de="bot", html="Vamos lá! De qual pagamento você precisa do comprovante?")]; ss.pendente = ""
            st.rerun()
        if c2.button("Trocar e-mail", width="stretch"):
            sair(); st.rerun()
    else:
        st.markdown("**Ainda não identificado**  \nInforme seu e-mail no chat.")

    with st.expander("🧪 E-mails para testar"):
        st.caption("Um por área. A regra: só a área dona do centro de custo recebe o comprovante; folha só RH e Finanças.")
        for _, r in sol.groupby("area").first().reset_index().iterrows():
            st.code(r.email, language=None)
            st.caption(f"{r.nome} · {r.area}")

    with st.expander("📊 Resultado nos 8.000 pedidos do case"):
        if PREDICOES.exists():
            pred = pd.read_csv(PREDICOES)
            for a, (rotulo, _, _) in SELO.items():
                st.write(f"{rotulo}: **{(pred.acao == a).sum():,}**".replace(",", "."))
            val = RESULTADOS / "validacao_treino.csv"
            if val.exists():
                v = pd.read_csv(val, sep=";")
                indevido = int(((v.acao == "enviar") & (v.acao_gabarito != "enviar")).sum())
                st.write(f"Nas 200 respostas de referência: **{(v.acao == v.acao_gabarito).mean():.0%}** de acerto e "
                         f"**{indevido}** comprovantes enviados a quem não podia.")
            st.download_button("Baixar predicoes.csv", PREDICOES.read_bytes(), "predicoes.csv", width="stretch")
        log_x = RESULTADOS / "log_alteracoes.xlsx"
        if log_x.exists():
            st.download_button("Baixar registro de correções", log_x.read_bytes(), "log_alteracoes.xlsx", width="stretch")

    with st.expander("⚙️ Reprocessar a base"):
        st.caption("Só é necessário se a base original mudar.")
        if st.button("Reprocessar", width="stretch"):
            processar(); st.rerun()


if ss.noturno:
    st.markdown(ESCURO, unsafe_allow_html=True)

# ---------------------------------------------------------------- respostas
def recibo(protocolo):
    linhas = ag.base[ag.base.protocolo == protocolo]
    if linhas.empty: return ""
    p = linhas.iloc[0]
    nome = ag.nome_por_cnpj.get(p.cnpj_d, p.favorecido)
    forma = {"PIX": "Pix", "TED": "TED", "BOL": "Boleto"}.get(p.forma, p.forma or "—")
    data = p.data.strftime("%d/%m/%Y") if pd.notna(p.data) else "—"
    return (f'<div class="recibo"><div class="t">Comprovante de pagamento</div><div class="forn">{html.escape(nome)}</div>'
            f'<div class="valor">{brl(p.valor) if pd.notna(p.valor) else "—"}</div><div class="g">'
            f'<div><span>Data</span>{data}</div><div><span>Forma</span>{forma}</div>'
            f'<div><span>Protocolo</span>{p.protocolo}</div><div><span>Centro de custo</span>{p.cc}</div></div></div>')


def nome_fornecedor(r, texto):
    if r["protocolo"] and " | " not in r["protocolo"]:
        linhas = ag.base[ag.base.protocolo == r["protocolo"]]
        if len(linhas):
            if linhas.iloc[0].folha: return "a folha de pagamento"
            return ag.nome_por_cnpj.get(linhas.iloc[0].cnpj_d, linhas.iloc[0].favorecido)
    cnpj, nome, _ = ag.fornecedor(ag.corpo(texto))
    if cnpj == "folha": return "a folha de pagamento"
    return ag.nome_por_cnpj.get(cnpj, nome) if cnpj else nome


def mensagem(r, texto):
    """Traduz a decisão do agente numa resposta de conversa."""
    j, forn = r["justificativa"], nome_fornecedor(r, texto)
    de = f" para a <b>{html.escape(forn)}</b>" if forn and forn != "a folha de pagamento" else (" da folha de pagamento" if forn else "")
    if r["acao"] == "enviar":
        return f"Achei! 🎉 Aqui está o comprovante do pagamento{de}:"
    if r["acao"] == "pedir_informacao":
        if "não identifica o fornecedor" in j:
            return ("Claro, te ajudo com isso! 😊 Só preciso saber <b>qual foi o fornecedor</b>. "
                    "Se lembrar a data ou o valor, me passa também, que eu encontro mais rápido.")
        n = len([p for p in r["protocolo"].split(" | ") if p.startswith("PAG")])
        qtd = f"{n} pagamentos" if n and "..." not in r["protocolo"] else "vários pagamentos"
        periodo = " nesse período" if r["protocolo"] else ""
        return (f"Encontrei {qtd}{de}{periodo}, então quero ter certeza de mandar o certo. "
                "Você lembra <b>a data</b> ou <b>o valor</b> do pagamento?")
    fim = " Já passei seu pedido para o time financeiro, e eles te respondem em breve. 🙂"
    if "não está no cadastro" in j:
        return "Como seu e-mail não está no nosso cadastro, não consigo enviar comprovantes diretamente." + fim
    if "Folha" in j:
        return "Comprovantes da folha de pagamento só podem ser enviados para as áreas de RH e Finanças." + fim
    if "pertence a" in j:
        dona = j.split("pertence a ")[-1].rstrip(".")
        return (f"Encontrei o pagamento{de}, mas ele é do centro de custo da área <b>{html.escape(dona)}</b>, "
                "e pela nossa política só a área dona pode receber o comprovante." + fim)
    if "Nenhum comprovante" in j:
        return f"Procurei aqui e não encontrei nenhum pagamento{de} com esses dados." + fim
    return f"Encontrei o pagamento{de}, mas ele precisa de uma conferência antes do envio." + fim


NOMES = {"data": "📅 Data", "valor": "💰 Valor", "protocolo": "🔖 Protocolo"}
DICA = ('<div class="dica">Formatos que eu entendo:<br>' +
        "<br>".join(f"{NOMES[k]}: <b>{v}</b>" for k, v in validacao.EXEMPLOS.items()) + "</div>")


def pedir_de_novo(probs):
    vistos = {}
    for campo, trecho in probs: vistos.setdefault(campo, trecho)
    itens = [f"{'a' if c == 'data' else 'o'} {c} <b>“{html.escape(t)}”</b>" for c, t in vistos.items()]
    lista = itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]
    exemplos = "<br>".join(f"{NOMES[c]}: <b>{validacao.EXEMPLOS[c]}</b>" for c in vistos)
    return (f"Não consegui entender {lista}. 🤔 Pode mandar de novo neste formato?"
            f'<div class="dica">{exemplos}</div>')


def resposta_agente(r, texto):
    rotulo, classe, ic = SELO[r["acao"]]
    h = f'<div class="selo {classe}"><b>{ic}</b>{rotulo}</div><div>{mensagem(r, texto)}</div>'
    if r["acao"] == "pedir_informacao":
        h += DICA
    if r["acao"] == "enviar":
        h += recibo(r["protocolo"])
    if r["acao"] != "pedir_informacao":
        h += '<div style="margin-top:10px">Posso ajudar com mais algum comprovante?</div>'
        ss.pergunta_sn = True
    return h


def responder(texto):
    """Decide o que o assistente responde à mensagem."""
    global u
    t = texto.strip().lower()
    if not u:                                     # 1º passo: identificar pelo e-mail
        m = RE_EMAIL.search(texto)
        if not m and re.fullmatch(r"(oi+|ol[aá]|e a[ií]|bom dia|boa tarde|boa noite)[!,. ]*", t):
            return "Oi! 👋 Para eu te identificar, me passa seu <b>e-mail corporativo</b>?"
        if not m:
            return "Não consegui reconhecer um e-mail aí 🤔 Pode digitar no formato <b>nome.sobrenome@empresa</b>?"
        email = m.group(0).lower()
        achado = sol[sol.chave == email]
        if achado.empty:
            ss.usuario = u = dict(email=email, nome=email.split("@")[0], area=None)
            return ("Hmm, não encontrei esse e-mail no nosso cadastro. 🤔 Você pode seguir com o pedido, "
                    "mas, por segurança, vou encaminhá-lo para o time financeiro. Se digitou errado, é só clicar em <b>Trocar e-mail</b> na lateral.")
        r = achado.iloc[0]
        ss.usuario = u = dict(email=r.email, nome=r.nome, area=r.area)
        st.query_params["email"] = r.email
        return (f"Prazer, <b>{r.nome.split()[0]}</b>! 😊 Encontrei você no cadastro: área <span class='tag'>{r.area}</span>. "
                "Já deixei seu e-mail salvo, então nas próximas vezes não precisa informar de novo.<br><br>"
                "Me conta: de qual pagamento você precisa do comprovante? Pode ser pelo fornecedor, data e valor, ou direto pelo número do protocolo."
                + DICA)
    if ss.msgs[-2].get("sn") if len(ss.msgs) > 1 else False:
        if re.fullmatch(r"(sim|s|quero|claro|pode ser|preciso)[!. ]*", t):
            return "Ótimo! 😊 De qual pagamento você precisa agora?"
        if re.fullmatch(r"(n[aã]o|n|nao,? obrigad[oa]|n[aã]o,? obrigad[oa]|s[oó] isso)[!. ]*", t):
            return f"Combinado, {u['nome'].split()[0]}! Se precisar de outro comprovante, é só chamar. Tenha um ótimo dia! 👋"
    if re.fullmatch(r"(obrigad[oa]|valeu|vlw|brigad[oa]|show|perfeito|ok|beleza)[!. ]*( demais| mesmo)?[!. ]*", t):
        return "Por nada! 😊 Se precisar de outro comprovante, é só pedir."
    if re.fullmatch(r"(oi+|ol[aá]|e a[ií]|bom dia|boa tarde|boa noite|tudo bem\??)[!,. ]*(tudo bem\??)?[!. ]*", t):
        return f"Oi, {u['nome'].split()[0]}! De qual pagamento você precisa do comprovante?"
    probs = validacao.problemas(texto)
    if probs:                                     # formato não reconhecido: pede de novo, sem perder o pedido anterior
        return pedir_de_novo(probs)
    completo = (ss.pendente + " " + texto).strip()   # numa linha só: o agente lê a 1ª linha de e-mail como assunto
    r = ag.decidir(types.SimpleNamespace(id_pedido="CHAT", texto="Chat\n" + completo, area=u["area"], quando=pd.Timestamp.now()))
    ss.pendente = completo if r["acao"] == "pedir_informacao" else ""
    return resposta_agente(r, completo)


# ---------------------------------------------------------------- conversa
sigla = iniciais(u["nome"]) if u else "?"
for m in ss.msgs:
    if m["de"] == "bot": balao_bot(m["html"])
    else: balao_voce(m["texto"], sigla)

if ss.pensando:
    espera = st.empty()
    with espera.container():
        balao_bot('<span class="digitando"><span></span><span></span><span></span></span>')
    resposta = responder(ss.msgs[-1]["texto"])
    time.sleep(1.4)                                   # "digitando..." antes de responder
    # a resposta aparece palavra por palavra; cartão e detalhes entram no final
    corte = min([i for i in (resposta.find('<div class="recibo"'), resposta.find('<div class="dica"')) if i >= 0] or [len(resposta)])
    selo = (re.search(r'<div class="selo[^>]*>.*?</div>', resposta) or [""])[0]
    corpo = resposta[:corte].replace(selo, "")
    palavras = re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", " ¶ ", corpo)).split()
    for i in range(1, len(palavras) + 1, 2):
        espera.empty()
        with espera.container():
            balao_bot(selo + "<div>" + " ".join(palavras[:i]).replace("¶", "<br>") + '<span class="cursor">▍</span></div>')
        time.sleep(0.045)
    ss.msgs.append(dict(de="bot", html=resposta, sn=ss.pop("pergunta_sn", False)))
    ss.pensando = False
    st.rerun()

clique = None
if ss.msgs[-1].get("sn") and not ss.pensando:
    _, c1, c2, _ = st.columns([0.45, 1, 1, 5])
    if c1.button("Sim", key=f"sim{len(ss.msgs)}", type="primary", width="stretch"): clique = "Sim"
    if c2.button("Não", key=f"nao{len(ss.msgs)}", width="stretch"): clique = "Não"

texto = st.chat_input("Digite seu e-mail para começar..." if not u else "Escreva seu pedido...")
texto = texto or clique
if texto:
    ss.msgs.append(dict(de="voce", texto=texto))
    ss.pensando = True
    st.rerun()
