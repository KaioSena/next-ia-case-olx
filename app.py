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
.block-container { padding-top: 1.6rem; padding-bottom: 9rem; max-width: 780px; }

.topo { display:flex; align-items:center; gap:14px; padding:18px 22px; border-radius:18px; margin-bottom:22px;
        background: linear-gradient(135deg, #5b21b6, #7c3aed 55%, #a78bfa); color:#fff; box-shadow:0 10px 30px -12px #6d28d980; }
.topo .ic { width:46px; height:46px; border-radius:14px; background:#ffffff26; display:flex; align-items:center; justify-content:center; font-size:24px; }
.topo h1 { font-size:1.3rem; margin:0; font-weight:700; color:#fff; padding:0; }
.topo p { margin:2px 0 0; font-size:.88rem; opacity:.85; }
.topo .on { margin-left:auto; font-size:.78rem; background:#ffffff26; padding:5px 11px; border-radius:999px; white-space:nowrap; }
.topo .on::before { content:""; display:inline-block; width:7px; height:7px; border-radius:50%; background:#4ade80; margin-right:6px; }

.linha { display:flex; gap:10px; margin:10px 0; align-items:flex-end; }
.linha.voce, .linha.entra { animation: surge .25s ease-out; }   /* só na entrada: repetir a cada palavra fazia a tela tremer */
.oculto { visibility:hidden; }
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
.cursor { color:#a78bfa; animation: pisca 1s steps(2) infinite; display:inline-block; width:0; overflow:visible; }   /* largura zero: não muda a quebra de linha */ @keyframes pisca { 50% { opacity:0 } }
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
.area-email { font-size:.85rem; margin:10px 0 -6px; color:#4b5563; } .area-email b { color:#5b21b6; font-weight:700; }
[data-testid="stSidebar"] [data-testid="stCode"] button { background:#ede9fe !important; color:#5b21b6 !important; border:1px solid #ddd6fe !important; }
[data-testid="stSidebar"] [data-testid="stCode"] button:hover { background:#ddd6fe !important; }
[data-testid="stSidebar"] [data-testid="stCode"] div:has(> [data-testid="stElementToolbarButton"]) { background:transparent !important; box-shadow:none !important; padding:0 !important; }
.regra-teste { font-size:.85rem; font-weight:700; line-height:1.45; }
[data-testid="stSidebar"] [data-testid="stCode"] button svg { fill:currentColor !important; color:inherit !important; }
/* campo de texto: a área de digitar ocupa a caixa inteira (antes, clicar na borda não focava) */
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] > div > div { padding:0 !important; gap:0 !important; align-items:center; }
[data-testid="stChatInputTextArea"] { padding:16px 20px !important; min-height:58px !important; cursor:text; }
[data-testid="stChatInputTextArea"]::placeholder { user-select:none; }
[data-testid="stChatInput"] button { margin-right:10px; }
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
.area-email { color:#cbd5e1 !important; } .area-email b { color:#c4b5fd !important; }
[data-testid="stSidebar"] [data-testid="stCode"] button { background:#2e2747 !important; color:#c4b5fd !important; border-color:#3b3260 !important; }
[data-testid="stSidebar"] [data-testid="stCode"] button:hover { background:#3b3260 !important; }
[data-testid="stSidebar"] [data-testid="stCode"] div:has(> [data-testid="stElementToolbarButton"]) { background:#1f1b2e !important; box-shadow:none !important; }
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


def base_fora_do_lugar():
    """Se a base foi copiada para data/ num nível diferente do esperado, a pasta onde ela está."""
    if not BASE.parent.exists(): return None
    for achado in sorted(BASE.parent.rglob("centros_de_custo.xlsx"), key=lambda p: len(p.parts)):
        if "__MACOSX" not in achado.parts and achado.parent != BASE:
            return achado.parent
    return None


def mover_base(origem):
    """Leva o conteúdo da pasta encontrada para data/base_candidato/ (sem apagar nada que já esteja lá)."""
    import shutil
    BASE.mkdir(parents=True, exist_ok=True)
    for item in list(origem.iterdir()):
        destino = BASE / item.name
        if destino.exists() or item == BASE or item.name == "LEIA-ME.md": continue
        shutil.move(str(item), str(destino))
    if origem != BASE.parent and not any(origem.iterdir()):
        origem.rmdir()                                  # a pasta que sobrou vazia


if not (BASE / "centros_de_custo.xlsx").exists():
    fora = base_fora_do_lugar()
    if fora is not None:   # a pessoa colocou a pasta, mas num nível diferente (ex.: data/base_candidato/base_candidato/)
        rel = fora.relative_to(BASE.parent.parent).as_posix()
        balao_bot(f"Olá! 👋 Encontrei a base do case em <code class='p'>{html.escape(rel)}/</code>, mas ela precisa ficar em "
                  "<code class='p'>data/base_candidato/</code> (com o arquivo <b>centros_de_custo.xlsx</b> direto dentro dela). "
                  "Posso organizar isso para você?")
        if st.button("Organizar a pasta para mim", type="primary"):
            mover_base(fora)
            st.rerun()
        st.stop()
    balao_bot("Olá! 👋 Antes de começar, preciso da base do case. Coloque a pasta descompactada em "
              "<code class='p'>data/base_candidato/</code> (com o <b>centros_de_custo.xlsx</b> direto dentro dela) "
              "ou envie aqui o arquivo <b>base_candidato.zip</b> (o original).")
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


# ---------------------------------------------------------------- sugestão de fornecedor (só no chat)
# Quando a pessoa escreve só parte do nome ("Midia hori"), o chat sugere até 3 fornecedores da área dela
# e espera a confirmação. O agente (src/agente) não muda: ele só recebe o pedido depois do "é esse".
MAX_SUGESTOES = 3
IGNORAR = set("""COMPROVANTE COMPROVANTES PAGAMENTO PAGAMENTOS PRECISO PRECISA PODE PODEM PODERIA MANDAR ENVIAR
MANDA ENVIA PASSAR CONSIGO QUERO GOSTARIA CERCA VALOR DATA DIA MES MIL REAIS FORNECEDOR EMPRESA PARA PRA COM
POR FAVOR OBRIGADO OBRIGADA QUE ESSE ESSA DESTE DESTA DOS DAS NOS NAS FOI FEITO PAGO PAGA PAGOS UMA UNS UMAS
PIX TED BOLETO OLA BOM TARDE NOITE JANEIRO FEVEREIRO MARCO ABRIL MAIO JUNHO JULHO AGOSTO SETEMBRO OUTUBRO
NOVEMBRO DEZEMBRO LTDA EPP EIRELI""".split())


@st.cache_data
def fornecedores_por_area(_versao):
    """Fornecedores de cada área: pelo centro de custo padrão do cadastro e pelos pagamentos já feitos."""
    t = agente.t
    cc_area = pd.read_excel(BASE / "centros_de_custo.xlsx", sheet_name="centros_de_custo").set_index("codigo").area_dona
    cad = t.forn.assign(area=t.forn.centro_custo_padrao.map(cc_area))[["cnpj_d", "area"]]
    pag = ag.base.loc[~ag.base.folha & ag.base.area_dona.notna(), ["cnpj_d", "area_dona"]].rename(columns={"area_dona": "area"})
    ligacao = pd.concat([cad, pag]).dropna().drop_duplicates()
    f = ag.fornecedores[~ag.fornecedores.cnpj_d.isin(ag.folha)].merge(ligacao, on="cnpj_d")
    f["palavras"] = f.chave.map(lambda c: [w for w in c.split() if w not in IGNORAR and w not in ("SA", "ME")])
    return {a: g[["nome", "palavras"]].drop_duplicates("nome").to_dict("records") for a, g in f.groupby("area")}


def sugerir_fornecedores(texto, area):
    """Até 3 nomes da área de quem pede que combinam com trechos do texto. Mais que 3 empatados: nenhum (pede o nome)."""
    if not area: return []
    termos = [w for w in agente.t.norm(texto).split() if len(w) >= 3 and not w.isdigit() and w not in IGNORAR]
    if not termos: return []
    def bate(termo, palavra):
        return palavra.startswith(termo) or (len(termo) >= 4 and agente.difflib.SequenceMatcher(None, termo, palavra[:len(termo) + 1]).ratio() >= 0.8)
    notas = []
    for f in fornecedores_por_area(CONSOLIDADA.stat().st_mtime).get(area, []):
        n = sum(any(bate(tm, w) for w in f["palavras"]) for tm in termos)
        if n: notas.append((n, f["nome"]))
    if not notas: return []
    melhor = max(n for n, _ in notas)
    nomes = sorted(nome for n, nome in notas if n == melhor)
    return nomes if len(nomes) <= MAX_SUGESTOES else []


def existe_em_outra_area(texto):
    """O nome citado bate com algum fornecedor do cadastro (de qualquer área)? Usado só para não dizer
    "não está no cadastro" quando está; o nome encontrado nunca é mostrado para quem não é da área."""
    termos = [w for w in agente.t.norm(texto).split() if len(w) >= 3 and not w.isdigit() and w not in IGNORAR]
    if not termos: return False
    def bate(termo, palavra):
        return palavra.startswith(termo) or (len(termo) >= 4 and agente.difflib.SequenceMatcher(None, termo, palavra[:len(termo) + 1]).ratio() >= 0.8)
    for lista in fornecedores_por_area(CONSOLIDADA.stat().st_mtime).values():
        for f in lista:
            if all(any(bate(tm, w) for w in f["palavras"]) for tm in termos):
                return True
    return False

# ---------------------------------------------------------------- estado
ss = st.session_state
def tema_do_sistema():
    """Escuro se o navegador/sistema da pessoa estiver no modo escuro (Streamlit 1.46+; antes disso, claro)."""
    try: return st.context.theme.type == "dark"
    except Exception: return False


_tema = st.query_params.get("tema")              # escolha manual fica no endereço; sem escolha, segue o sistema
ss.setdefault("noturno", _tema == "escuro" if _tema in ("escuro", "claro") else tema_do_sistema())
ss.setdefault("msgs", [])          # {"de": "bot"|"voce", "html"|"texto"}
ss.setdefault("pendente", "")      # pedido incompleto aguardando complemento
ss.setdefault("pensando", False)
ss.setdefault("sugestao", None)    # {"texto", "opcoes", "decisao"} enquanto espera a pessoa escolher um fornecedor
ss.setdefault("conflito", None)    # {"novo": texto} enquanto pergunta se descarta o pedido em andamento
ss.setdefault("coleta", None)      # {"nome", "texto"}: fornecedor fora do cadastro, juntando dia e valor antes de escalar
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
    ss.usuario, ss.msgs, ss.pendente, ss.sugestao, ss.conflito, ss.coleta = None, [], "", None, None, None
    st.query_params.pop("email", None)


# ---------------------------------------------------------------- lateral
with st.sidebar:
    noturno = st.toggle("🌙 Modo noturno", key="noturno")
    if noturno != tema_do_sistema(): st.query_params["tema"] = "escuro" if noturno else "claro"
    else: st.query_params.pop("tema", None)        # igual ao sistema: volta a acompanhar o sistema
    if u:
        st.markdown(f'<div class="perfil"><div class="av voce">{iniciais(u["nome"])}</div><div><div class="n">{u["nome"]}</div>'
                    f'<div class="s">{u["email"]}</div><span class="tag">{u["area"] or "fora do cadastro"}</span></div></div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        if c1.button("Nova conversa", width="stretch"):
            ss.msgs = [dict(de="bot", html="Vamos lá! De qual pagamento você precisa do comprovante?")]; ss.pendente = ""; ss.sugestao = None; ss.conflito = None; ss.coleta = None
            st.rerun()
        if c2.button("Trocar e-mail", width="stretch"):
            sair(); st.rerun()
    else:
        st.markdown("**Ainda não identificado**  \nInforme seu e-mail no chat.")

    with st.expander("🧪 E-mails para testar"):
        st.markdown('<div class="regra-teste">Um por área. A regra: só a área dona do centro de custo recebe o comprovante; folha só RH e Finanças.</div>', unsafe_allow_html=True)
        for _, r in sol.groupby("area").first().reset_index().iterrows():
            st.markdown(f'<div class="area-email"><b>{r.area}</b> · {r.nome}</div>', unsafe_allow_html=True)
            st.code(r.email, language=None)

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


def mensagem(r, texto, oculto=False):
    """Traduz a decisão do agente numa resposta de conversa."""
    if oculto:   # pagamento achado só por dia + valor: quem pediu não citou o fornecedor, então não o revelamos
        return ("Encontrei um pagamento com essa data e esse valor, mas pela nossa política ele não pode ser enviado "
                "diretamente para você. Já passei seu pedido para o time financeiro, e eles te respondem em breve. 🙂")
    j, forn = r["justificativa"], nome_fornecedor(r, texto)
    de = f" para a <b>{html.escape(forn)}</b>" if forn and forn != "a folha de pagamento" else (" da folha de pagamento" if forn else "")
    if r["acao"] == "enviar":
        return f"Achei! 🎉 Aqui está o comprovante do pagamento{de}:"
    if r["acao"] == "pedir_informacao":
        tem = ja_informado(texto)
        if "não identifica o fornecedor" in j:
            anotado = [(f"a data (<b>{tem['txt_data']}</b>)" if tem["data"] == "dia" else f"o mês (<b>{tem['txt_data']}</b>)")] if tem["data"] else []
            anotado += [f"o valor (<b>{tem['txt_valor']}</b>)"] if tem["valor"] else []
            extra = ([] if tem["data"] == "dia" else ["o dia" if tem["data"] else "a data"]) + ([] if tem["valor"] else ["o valor"])
            h = "Claro, te ajudo com isso! 😊 "
            if anotado: h += f"Já anotei {' e '.join(anotado)}. "
            h += "Só preciso saber <b>qual foi o fornecedor</b>."
            if extra: h += f" Se lembrar {' ou '.join(extra)}, me passa também, que eu encontro mais rápido."
            return h
        n = len([p for p in r["protocolo"].split(" | ") if p.startswith("PAG")])
        qtd = f"{n} pagamentos" if n and "..." not in r["protocolo"] else "vários pagamentos"
        periodo = " nesse período" if r["protocolo"] else ""
        if tem["data"] == "dia" and not tem["valor"]: falta = "<b>o valor</b>"
        elif tem["valor"] and not tem["data"]: falta = "<b>a data</b>"
        elif tem["valor"]: falta = "<b>a data exata</b>"
        elif tem["data"] == "mes": falta = "<b>o dia</b> ou <b>o valor</b>"
        else: falta = "<b>a data</b> ou <b>o valor</b>"
        return (f"Encontrei {qtd}{de}{periodo}, então quero ter certeza de mandar o certo. "
                f"Você lembra {falta} do pagamento?")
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
        if forn and ag.fornecedor(ag.corpo("Chat\n" + texto))[0] is None:
            return f"Não encontrei <b>{html.escape(forn)}</b> no nosso cadastro de fornecedores." + fim
        return f"Procurei aqui e não encontrei nenhum pagamento{de} com esses dados." + fim
    return f"Encontrei o pagamento{de}, mas ele precisa de uma conferência antes do envio." + fim


NOMES = {"data": "📅 Data", "valor": "💰 Valor", "protocolo": "🔖 Protocolo"}


def dica(sem=()):
    """Exemplos de formato, sem os campos que a pessoa já informou."""
    itens = [f"{NOMES[k]}: <b>{v}</b>" for k, v in validacao.EXEMPLOS.items() if k not in sem]
    return '<div class="dica">Formatos que eu entendo:<br>' + "<br>".join(itens) + "</div>" if itens else ""


DICA = dica()


def ja_informado(texto):
    """O que a pessoa já disse no pedido: data ("dia" ou "mes"), valor e protocolo."""
    corpo = ag.corpo("Chat\n" + texto)
    d, v = ag.data(corpo, pd.Timestamp.now()), ag.valor(corpo)
    meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
    txt_d = (d[1].strftime("%d/%m/%Y") if d[0] == "dia" else meses[d[1] - 1]) if d else ""
    txt_v = (brl(v[1]) if v[0] == "exato" else f"cerca de {v[1]:g} mil".replace(".", ",")) if v else ""
    return dict(data=d[0] if d else None, valor=bool(v), protocolo=bool(ag.protocolo(corpo)), txt_data=txt_d, txt_valor=txt_v)


def pedir_de_novo(probs):
    vistos = {}
    for campo, trecho in probs: vistos.setdefault(campo, trecho)
    itens = [f"{'a' if c == 'data' else 'o'} {c} <b>“{html.escape(t)}”</b>" for c, t in vistos.items()]
    lista = itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]
    exemplos = "<br>".join(f"{NOMES[c]}: <b>{validacao.EXEMPLOS[c]}</b>" for c in vistos)
    return (f"Não consegui entender {lista}. 🤔 Pode mandar de novo neste formato?"
            f'<div class="dica">{exemplos}</div>')


def resposta_agente(r, texto, oculto=False):
    rotulo, classe, ic = SELO[r["acao"]]
    h = f'<div class="selo {classe}"><b>{ic}</b>{rotulo}</div><div>{mensagem(r, texto, oculto)}</div>'
    if r["acao"] == "pedir_informacao":
        tem = ja_informado(texto)
        h += dica([k for k in ("data", "valor", "protocolo") if (tem[k] == "dia" if k == "data" else tem[k])])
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
    texto = normalizar_valores(numeros_por_extenso(texto))
    t = texto.strip().lower()
    conf, ss.conflito = ss.conflito, None
    sug_aberta = ss.sugestao
    if conf:                                      # respondeu se descarta o pedido em andamento
        if texto == DESCARTAR or re.fullmatch(r"(sim|s|pode|pode descartar|descarta|descartar|quero)[!. ]*", t):
            ss.pendente, ss.sugestao = "", None
            return decidir(conf["novo"], conf["novo"])
        if texto == MANTER or re.fullmatch(r"(n[aã]o|n|mant[eé]m|manter|continuar|continua)[!. ]*", t):
            return "Certo, continuo com o pedido anterior. 😊 " + resumo_pendente() + " Me passa o que falta para eu encontrar o comprovante."
    if texto == ENCERRAR or re.fullmatch(INTENCAO_ENCERRAR, t):
        ss.pendente, ss.sugestao, ss.coleta = "", None, None
        return f"Combinado, {u['nome'].split()[0]}! Encerrei por aqui. Se precisar de um comprovante, é só chamar. 👋"
    if texto == OUTRO or re.fullmatch(INTENCAO_OUTRO, t):
        havia = bool(ss.pendente or sug_aberta or ss.coleta)
        ss.pendente, ss.sugestao, ss.coleta = "", None, None
        return ("Sem problemas, descartei o pedido anterior. 😊 " if havia else "Claro! 😊 ") + "De qual pagamento você precisa do comprovante agora?"
    if ss.msgs[-2].get("sn") if len(ss.msgs) > 1 else False:
        if re.fullmatch(r"(sim|s|quero|claro|pode ser|preciso)[!. ]*", t):
            return "Ótimo! 😊 De qual pagamento você precisa agora?"
        if re.fullmatch(r"(n[aã]o|n|nao,? obrigad[oa]|n[aã]o,? obrigad[oa]|s[oó] isso)[!. ]*", t):
            return f"Combinado, {u['nome'].split()[0]}! Se precisar de outro comprovante, é só chamar. Tenha um ótimo dia! 👋"
    if re.fullmatch(r"(obrigad[oa]|valeu|vlw|brigad[oa]|show|perfeito|ok|beleza)[!. ]*( demais| mesmo)?[!. ]*", t):
        return "Por nada! 😊 Se precisar de outro comprovante, é só pedir."
    if re.fullmatch(r"(oi+|ol[aá]|e a[ií]|bom dia|boa tarde|boa noite|tudo bem\??)[!,. ]*(tudo bem\??)?[!. ]*", t):
        return f"Oi, {u['nome'].split()[0]}! De qual pagamento você precisa do comprovante?"
    sug, ss.sugestao = ss.sugestao, None
    if sug and texto in sug["opcoes"]:            # escolheu um fornecedor sugerido: agora o agente decide com o nome completo
        return decidir(f'{sug["texto"]} da {texto}')
    if sug and texto == NENHUM:
        if sug["decisao"]["acao"] == "escalar":
            return resposta_agente(sug["decisao"], sug["texto"])
        ss.pendente = sug["texto"]
        return "Sem problemas! 😊 Me passa o <b>nome completo do fornecedor</b>, do jeito que aparece na nota, que eu procuro de novo."
    probs = validacao.problemas(texto)
    if probs:                                     # formato não reconhecido: pede de novo, sem perder o pedido anterior
        return pedir_de_novo(probs)
    texto = completar_dia(texto, (ss.coleta or {}).get("texto") or ss.pendente or (sug["texto"] if sug else ""))
    futura = data_futura(texto)
    if futura:                                    # comprovante só existe de pagamento já feito: pede a data de novo
        return (f"A data <b>{html.escape(futura)}</b> ainda não chegou. 🤔 Só tenho comprovantes de pagamentos já feitos. "
                f"Pode conferir a data e me mandar de novo?" + dica(("valor", "protocolo")))
    if ss.coleta:                                 # juntando dia e valor de um fornecedor fora do cadastro
        col = ss.coleta
        novo = chave_pedido(texto)
        if novo["cnpj"] or novo["protocolo"]:     # citou um fornecedor cadastrado ou um protocolo: é outro pedido
            ss.coleta = None
            return decidir(texto, texto)
        return coletar(col["nome"], f'{col["texto"]} {texto}')
    pend = ss.pendente or (sug["texto"] if sug else "")
    if pend and parece_outro_pedido(pend, texto):  # nova data ou novo protocolo: confirma antes de descartar o pedido atual
        ss.pendente = pend
        ss.conflito = dict(novo=texto)
        return ("Parece que este é um comprovante diferente do que estávamos procurando. 🤔 " + resumo_pendente()
                + "<br>Quer <b>descartar o pedido anterior</b> e procurar este novo?")
    return decidir((ss.pendente + " " + texto).strip(), texto)   # numa linha só: o agente lê a 1ª linha de e-mail como assunto


NENHUM = "Nenhum desses"
OUTRO, ENCERRAR = "🔄 Procurar outro comprovante", "✖ Encerrar"
DESCARTAR, MANTER = "Sim, descartar", "Não, continuar"
INTENCAO_ENCERRAR = (r"(encerrar|encerra|finalizar|finaliza|sair|tchau|at[eé] mais|cancelar|cancela|"
                     r"esquece|esque[cç]a|deixa pra l[aá]|deixa para l[aá]|n[aã]o preciso mais|pode encerrar)[!. ]*")
INTENCAO_OUTRO = (r"((quero |preciso de |procurar |buscar |ver )?(um |o )?outro( comprovante| pagamento| pedido)?|"
                  r"nov[oa] (busca|pedido|comprovante|consulta)|come[cç]ar de novo|recome[cç]ar|mudar de pedido)[!.? ]*")


def data_futura(texto):
    """O trecho de data no futuro que a pessoa digitou (dia depois de hoje, ou ano/mês que ainda não chegou), ou ""."""
    hoje = pd.Timestamp.now().normalize()
    s = agente.sem_acento(texto.lower())
    for m in re.finditer(r"(?<![\d/])(\d{1,2})/(\d{1,2})/(\d{4})(?![\d/])|(\d{4})-(\d{2})-(\d{2})|(?<![\d/])(\d{1,2})/(\d{4})(?![\d/])", s):
        g = m.groups()
        try:
            if g[0]: d = pd.Timestamp(int(g[2]), int(g[1]), int(g[0]))
            elif g[3]: d = pd.Timestamp(int(g[3]), int(g[4]), int(g[5]))
            else: d = pd.Timestamp(int(g[7]), int(g[6]), 1)      # mês/ano: futuro se o mês ainda não começou
        except ValueError:
            continue
        if d > hoje: return m.group(0)
    d = ag.data(ag.corpo("Chat\n" + texto), hoje)                # "20/12", "25 de dezembro": o agente assume o ano atual
    if d and d[0] == "dia" and pd.Timestamp(d[1]) > hoje:
        return d[1].strftime("%d/%m/%Y")
    if d and d[0] == "mes" and d[1] > hoje.month:
        return ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"][d[1] - 1]
    return ""


def chave_pedido(texto):
    """Fornecedor, data e protocolo que um texto de pedido cita (para comparar pedidos)."""
    corpo = ag.corpo("Chat\n" + texto)
    return dict(cnpj=ag.fornecedor(corpo)[0], data=ag.data(corpo, pd.Timestamp.now()), protocolo=ag.protocolo(corpo))


def parece_outro_pedido(pendente, novo):
    """Nova data que não completa a anterior, ou protocolo diferente / de outro fornecedor."""
    a, b = chave_pedido(pendente), chave_pedido(novo)
    if b["protocolo"]:
        if a["protocolo"]: return b["protocolo"] != a["protocolo"]
        linha = ag.por_protocolo.get(b["protocolo"])
        return bool(a["cnpj"]) and linha is not None and ag.base.cnpj_d.iat[linha] != a["cnpj"]
    if a["data"] and b["data"]:
        (ta, va), (tb, vb) = a["data"], b["data"]
        mes = lambda tipo, v: v.month if tipo == "dia" else v
        if mes(ta, va) != mes(tb, vb): return True          # mês diferente
        return ta == tb == "dia" and va != vb               # dois dias diferentes; dia dentro do mês informado completa
    return False


def resumo_pendente():
    """Uma linha com o que já foi informado no pedido em andamento."""
    pend = ss.pendente
    if not pend: return ""
    k, tem = chave_pedido(pend), ja_informado(pend)
    partes = []
    if k["cnpj"]: partes.append("a folha de pagamento" if k["cnpj"] == "folha" else html.escape(ag.nome_por_cnpj.get(k["cnpj"], "")))
    if k["protocolo"]: partes.append(f"protocolo {k['protocolo']}")
    if tem["txt_data"]: partes.append(tem["txt_data"])
    if tem["txt_valor"]: partes.append(tem["txt_valor"])
    return f"O pedido anterior era: <b>{' · '.join(p for p in partes if p) or html.escape(pend)}</b>." if partes or pend else ""


def pagamento_por_data_e_valor(completo):
    """Sem fornecedor no pedido, mas com dia e valor exatos: o pagamento, se só um bater com os dois. Sem aproximação."""
    corpo = ag.corpo("Chat\n" + completo)
    d, v = ag.data(corpo, pd.Timestamp.now()), ag.valor(corpo)
    if not (d and d[0] == "dia" and v and v[0] == "exato"): return None
    b = ag.base
    c = b[(b.data.dt.date == d[1]) & ((b.valor - v[1]).abs() < 0.005)]
    if len(c) != 1: return None
    p = c.iloc[0]
    citado = ag.fornecedor(corpo)[1]   # se a pessoa citou um nome ("Horizonte"), ele tem que estar no nome do pagamento achado
    if citado:
        nome = agente.t.norm(ag.nome_por_cnpj.get(p.cnpj_d, p.favorecido)).split()
        if not all(any(w.startswith(x) for w in nome) for x in agente.t.norm(citado).split() if x not in IGNORAR):
            return None
    return p


NUM_PALAVRAS = {
    "zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7, "oito": 8,
    "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14, "quinze": 15, "dezesseis": 16,
    "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60,
    "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100, "cento": 100, "duzentos": 200, "duzentas": 200, "trezentos": 300,
    "trezentas": 300, "quatrocentos": 400, "quatrocentas": 400, "quinhentos": 500, "quinhentas": 500, "seiscentos": 600,
    "seiscentas": 600, "setecentos": 700, "setecentas": 700, "oitocentos": 800, "oitocentas": 800, "novecentos": 900,
    "novecentas": 900, "mil": 1000, "milhao": 10**6, "milhoes": 10**6}
_PAL = "|".join(sorted(NUM_PALAVRAS, key=len, reverse=True))
_NUM = rf"(?:\b(?:{_PAL})\b(?:\s+(?:e\s+)?\b(?:{_PAL})\b)*)"
_MES = "janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro"


def numero_por_extenso(frase):
    """ "dois mil e vinte seis" -> 2026; "quarenta e três mil e trinta e dois" -> 43032."""
    total, grupo = 0, 0
    for p in frase.split():
        if p == "e": continue
        v = NUM_PALAVRAS[p]
        if v >= 1000:
            total += (grupo or 1) * v; grupo = 0
        else:
            grupo += v
    return total + grupo


def numeros_por_extenso(texto):
    """Datas e valores escritos por extenso viram números:
    "dois de outubro de dois mil e vinte seis" -> "02/10/2026"; "outubro de dois mil e vinte e seis" -> "10/2026";
    "mil e quinhentos reais e cinquenta centavos" -> "R$ 1.500,50"."""
    s = agente.sem_acento(texto).lower()
    if len(s) != len(texto): return texto
    if not re.search(rf"\b(?:{_PAL}|primeiro)\b", s): return texto
    trocas = []
    def ano(g):
        if not g: return None
        a = int(g) if g.isdigit() else numero_por_extenso(g)
        return a if 2000 <= a <= 2100 else None
    for m in re.finditer(rf"\b(?:dia\s+)?(primeiro|\d{{1,2}}|{_NUM})\s+de\s+({_MES})(?:\s+de\s+(\d{{4}}|{_NUM}))?\b", s):
        dia = 1 if m.group(1) == "primeiro" else int(m.group(1)) if m.group(1).isdigit() else numero_por_extenso(m.group(1))
        if not 1 <= dia <= 31: continue
        mes = _MES.split("|").index(m.group(2)) + 1
        a = ano(m.group(3))
        if m.group(3) and not a: continue
        trocas.append((m.start(), m.end(), f"{dia:02d}/{mes:02d}" + (f"/{a}" if a else "")))
    for m in re.finditer(rf"\b({_MES})\s+de\s+({_NUM})\b", s):
        a = ano(m.group(2))
        if a and not any(i <= m.start() < f for i, f, _ in trocas):
            trocas.append((m.start(), m.end(), f"{_MES.split('|').index(m.group(1)) + 1:02d}/{a}"))
    for m in re.finditer(rf"\b({_NUM})\s+reais\b(?:\s+e\s+({_NUM})\s+centavos?\b)?", s):
        if any(i <= m.start() < f for i, f, _ in trocas): continue
        reais, cent = numero_por_extenso(m.group(1)), numero_por_extenso(m.group(2)) if m.group(2) else 0
        if cent < 100:
            trocas.append((m.start(), m.end(), "R$ " + f"{reais:,}".replace(",", ".") + f",{cent:02d}"))
    for i, f, novo in sorted(trocas, reverse=True):
        texto = texto[:i] + novo + texto[f:]
    return texto


def normalizar_valores(texto):
    """Aceita valores com ponto decimal ("43032.00", "43,032.00") ou sem centavos ("R$ 43032", "R$ 43.032")
    e reescreve no formato que o agente lê: "43.032,00"."""
    br = lambda inteiro, cent="00": f"{int(inteiro):,}".replace(",", ".") + "," + cent
    texto = re.sub(r"(?<![\d.,/])(\d{1,3}(?:,\d{3})+)\.(\d{2})(?![\d.,/])", lambda m: br(m.group(1).replace(",", ""), m.group(2)), texto)
    texto = re.sub(r"(?<![\d.,/])(\d{3,})\.(\d{2})(?![\d.,/])", lambda m: br(m.group(1), m.group(2)), texto)
    texto = re.sub(r"(R\$\s*)(\d{1,3}(?:\.\d{3})+|\d+)(?![\d.,]|\s*mil\b)", lambda m: m.group(1) + br(m.group(2).replace(".", "")), texto)
    return texto


def completar_dia(texto, contexto):
    """Responde "dia 12" (ou só "12") a um pedido que já tem o mês: vira "12/08"."""
    pal = re.fullmatch(rf"\s*(?:(?:no |o )?dia\s+)?({_NUM}|primeiro)\s*[.!]?\s*", agente.sem_acento(texto).lower())
    if pal: texto = str(1 if pal.group(1) == "primeiro" else numero_por_extenso(pal.group(1)))   # "dia doze" -> "12"
    m = re.fullmatch(r"\s*(?:(?:no |o )?dia\s*)?(\d{1,2})\s*[.!]?\s*", texto, re.I)
    if not (m and contexto): return texto
    d = ag.data(ag.corpo("Chat\n" + contexto), pd.Timestamp.now())
    if d and d[0] == "mes" and 1 <= int(m.group(1)) <= 31:
        return f"{int(m.group(1)):02d}/{d[1]:02d}"
    return texto


def coletar(nome, completo):
    """Fornecedor fora do cadastro: pede o que falta (dia e valor) e só então escala, com o pedido completo."""
    tem = ja_informado(completo)
    falta = ([] if tem["data"] == "dia" else ["o dia" if tem["data"] else "a data"]) + ([] if tem["valor"] else ["o valor"])
    ss.pendente = ""
    if falta:
        ss.coleta = dict(nome=nome, texto=completo)
        rotulo, classe, ic = SELO["pedir_informacao"]
        pedido = " e ".join(f"<b>{f}</b>" for f in falta)
        return (f'<div class="selo {classe}"><b>{ic}</b>{rotulo}</div><div>Não encontrei <b>{html.escape(nome)}</b> no nosso cadastro de fornecedores, '
                f"então vou passar seu pedido para o time financeiro. Antes, me passa {pedido} do pagamento, para eles já receberem tudo completo.</div>"
                + dica(["protocolo"] + (["data"] if tem["data"] == "dia" else []) + (["valor"] if tem["valor"] else [])))
    ss.coleta = None
    ss.pergunta_sn = True
    rotulo, classe, ic = SELO["escalar"]
    return (f'<div class="selo {classe}"><b>{ic}</b>{rotulo}</div><div>Não encontrei <b>{html.escape(nome)}</b> no nosso cadastro de fornecedores, '
            "então passei seu pedido para o time financeiro com estas informações. Eles te respondem em breve. 🙂</div>"
            f'<div class="recibo"><div class="t">Pedido encaminhado</div><div class="forn">{html.escape(nome)}</div>'
            f'<div class="g"><div><span>Data</span>{tem["txt_data"]}</div><div><span>Valor</span>{tem["txt_valor"]}</div>'
            f'<div><span>Solicitante</span>{html.escape(u["nome"])}</div><div><span>Área</span>{html.escape(u["area"] or "fora do cadastro")}</div></div></div>'
            '<div style="margin-top:10px">Posso ajudar com mais algum comprovante?</div>')


PALAVRAS_DE_FRASE = {"O", "A", "OS", "AS", "EU", "VOCE", "MEU", "MINHA", "QUAL", "QUE", "COMO", "ONDE", "QUANDO", "SIM", "NAO",
                     "NO", "NA", "UM", "UMA", "ESTE", "ESTA", "AQUELE", "AQUELA", "TEM", "TENHO", "SEI", "LEMBRO", "AJUDA"}


def so_um_nome(texto):
    """Mensagem curta que é só um nome ("Arara", "Mídia Horizonte"), sem verbo, número ou palavra de pedido."""
    pal = agente.t.norm(texto).split()
    return (0 < len(pal) <= 6 and not re.search(r"\d", texto)
            and not any(p in IGNORAR or p in PALAVRAS_DE_FRASE for p in pal if p not in ("DA", "DE", "DO", "DOS", "DAS", "E")))


def parece_nome(texto):
    """O texto parece um nome de fornecedor: tem tipo societário (Ltda, S.A., ME, EPP) ou responde à pergunta "qual foi o fornecedor"."""
    if not texto: return False
    tem_tipo = re.search(r"\b(ltda|s\.?\s?a\.?|me|epp|eireli)\b\.?\s*$", texto.strip(), re.I)
    perguntou = len(ss.msgs) > 1 and "fornecedor</b>" in ss.msgs[-2].get("html", "")
    if not (tem_tipo or perguntou or so_um_nome(texto)): return False
    termos = [w for w in agente.t.norm(texto).split() if len(w) >= 3 and not w.isdigit() and w not in IGNORAR]
    return bool(termos)


def consultar(completo):
    return ag.decidir(types.SimpleNamespace(id_pedido="CHAT", texto="Chat\n" + completo, area=u["area"], quando=pd.Timestamp.now()))


def decidir(completo, ultima=""):
    """Pede a decisão ao agente; se ele não reconheceu o fornecedor, o chat tenta achar pelo dia + valor
    ou sugere nomes antes de seguir."""
    r = consultar(completo)
    corpo = ag.corpo("Chat\n" + completo)
    if ag.fornecedor(corpo)[0] is None and not ag.protocolo(corpo):
        p = pagamento_por_data_e_valor(completo)
        if p is not None:   # o agente decide com o nome do fornecedor do pagamento encontrado: todas as regras valem
            nome = "folha de pagamento" if p.folha else ag.nome_por_cnpj.get(p.cnpj_d, p.favorecido)
            r2 = consultar(f"{completo} da {nome}")
            if r2["acao"] == "enviar" and r2["protocolo"] == p.protocolo:
                ss.pendente = ""
                return resposta_agente(r2, f"{completo} da {nome}")
            if r2["acao"] == "escalar":   # não é da área (ou exige conferência): escala sem revelar de quem é o pagamento
                ss.pendente = ""
                return resposta_agente(r2, completo, oculto=True)
        opcoes = sugerir_fornecedores(completo, u["area"]) or sugerir_fornecedores(ultima, u["area"])
        citado = ag.fornecedor(corpo)[1] or (ultima.strip() if parece_nome(ultima) else None)
        if not opcoes and citado and citado != "folha de pagamento":
            ja_pediu_nome = len(ss.msgs) > 1 and "nome completo do fornecedor" in ss.msgs[-2].get("html", "")
            if not ja_pediu_nome and existe_em_outra_area(citado):
                # parecido com um fornecedor de outra área: não sugerimos o nome (é de outra área), pedimos o nome completo
                ss.pendente = completo.replace(citado, " ").strip()
                rotulo, classe, ic = SELO["pedir_informacao"]
                return (f'<div class="selo {classe}"><b>{ic}</b>{rotulo}</div><div>Não consegui identificar o fornecedor só por '
                        f'<b>{html.escape(citado)}</b>. 🤔 Me passa o <b>nome completo do fornecedor</b>, do jeito que aparece na nota?</div>')
            # o "fornecedor" citado não está no cadastro: antes de escalar, junta dia e valor para o financeiro
            return coletar(citado, completo)
        if opcoes:
            ss.pendente = ""
            ss.sugestao = dict(texto=completo, opcoes=opcoes, decisao=r)
            rotulo, classe, ic = SELO["pedir_informacao"]
            return (f'<div class="selo {classe}"><b>{ic}</b>{rotulo}</div><div>Não encontrei um fornecedor com exatamente esse nome. 🤔 '
                    f'Você quis dizer {"este" if len(opcoes) == 1 else "um destes"}?</div>')
    ss.pendente = completo if r["acao"] == "pedir_informacao" else ""
    return resposta_agente(r, completo)


# ---------------------------------------------------------------- conversa
sigla = iniciais(u["nome"]) if u else "?"
for m in ss.msgs:
    if m["de"] == "bot": balao_bot(m["html"])
    else: balao_voce(m["texto"], sigla)

# botões em 3 áreas fixas, criadas sempre: enquanto o assistente responde elas ficam vazias,
# então os botões da resposta anterior não continuam na tela
clique = None
zona_sug, zona_acoes, zona_sn = st.empty(), st.empty(), st.empty()
livre = not ss.pensando
if ss.sugestao and livre and not ss.msgs[-1].get("sn"):
    with zona_sug.container():
        _, col = st.columns([0.45, 6])
        with col:
            for i, nome in enumerate(ss.sugestao["opcoes"] + [NENHUM]):
                if st.button(nome, key=f"forn{len(ss.msgs)}_{i}", type="primary" if nome != NENHUM else "secondary"): clique = nome
if ss.conflito and livre:
    with zona_acoes.container():
        _, c1, c2, _ = st.columns([0.45, 1.4, 1.4, 4])
        if c1.button(DESCARTAR, key=f"desc{len(ss.msgs)}", type="primary", width="stretch"): clique = DESCARTAR
        if c2.button(MANTER, key=f"mant{len(ss.msgs)}", width="stretch"): clique = MANTER
elif (ss.pendente or ss.sugestao or ss.coleta) and livre and not ss.msgs[-1].get("sn"):
    with zona_acoes.container():
        _, c1, c2, _ = st.columns([0.45, 2.2, 1.2, 3])     # pedido em andamento: dá para trocar de comprovante ou encerrar
        if c1.button(OUTRO, key=f"outro{len(ss.msgs)}", width="stretch"): clique = OUTRO
        if c2.button(ENCERRAR, key=f"fim{len(ss.msgs)}", width="stretch"): clique = ENCERRAR
if ss.msgs[-1].get("sn") and livre:
    with zona_sn.container():
        _, c1, c2, _ = st.columns([0.45, 1, 1, 5])
        if c1.button("Sim", key=f"sim{len(ss.msgs)}", type="primary", width="stretch"): clique = "Sim"
        if c2.button("Não", key=f"nao{len(ss.msgs)}", width="stretch"): clique = "Não"

if ss.pensando:
    espera = st.empty()
    espera.markdown('<div class="linha bot entra"><div class="av bot">🧾</div><div class="balao">'
                    '<span class="digitando"><span></span><span></span><span></span></span></div></div>', unsafe_allow_html=True)
    resposta = responder(ss.msgs[-1]["texto"])
    time.sleep(1.4)                                   # "digitando..." antes de responder
    # A resposta já entra no tamanho final, com o texto invisível, e as palavras vão aparecendo.
    # Assim o balão não cresce a cada palavra: a tela não treme e o campo de texto não cobre a mensagem.
    corte = min([i for i in (resposta.find('<div class="recibo"'), resposta.find('<div class="dica"')) if i >= 0] or [len(resposta)])
    corpo, resto = resposta[:corte], resposta[corte:]
    pedacos = re.split(r"(<[^>]+>)", corpo)
    total = sum(len(p.split()) for p in pedacos if p and not p.startswith("<"))
    def revelar(n):
        saida, vistos = [], 0
        for p in pedacos:
            if not p or p.startswith("<"):
                saida.append(p); continue
            for w in re.split(r"(\s+)", p):
                if not w.strip(): saida.append(w); continue
                vistos += 1
                saida.append(w if vistos <= n else f'<span class="oculto">{w}</span>')
                if vistos == n and n < total: saida.append('<span class="cursor">▍</span>')
        return "".join(saida)
    for n in list(range(2, total, 3)) + [total]:
        oculto = f'<div class="oculto">{resto}</div>' if resto and n < total else resto
        espera.markdown(f'<div class="linha bot"><div class="av bot">🧾</div><div class="balao">{revelar(n)}{oculto}</div></div>',
                        unsafe_allow_html=True)
        time.sleep(0.06)
    ss.msgs.append(dict(de="bot", html=resposta, sn=ss.pop("pergunta_sn", False)))
    ss.pensando = False
    st.rerun()

texto = st.chat_input("Digite seu e-mail para começar..." if not u else "Escreva seu pedido...", key="entrada")
texto = texto or clique
if texto:
    ss.msgs.append(dict(de="voce", texto=texto))
    ss.pensando = True
    st.rerun()
