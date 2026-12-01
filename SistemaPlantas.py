import os
import re
import sqlite3
import base64
import urllib.parse
from datetime import datetime, date
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

try:
    import psycopg2
except ImportError:
    psycopg2 = None

# 1. Configuração da página
st.set_page_config(
    page_title="Bem Decor Artes | Gestão de Ateliê",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed"
)

from auth import verificar_login, encerrar_sessao, renderizar_gerenciamento_usuarios
if not verificar_login():
    st.stop()

PASTA_FOTOS = "fotos"
os.makedirs(PASTA_FOTOS, exist_ok=True)

# 2. DESIGN SYSTEM — ESTÉTICA BOUTIQUE BOTÂNICA DE ALTO PADRÃO
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,600;0,700;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    :root {
        --bg-primary: #F8F6F1;
        --bg-card: #FFFFFF;
        --accent-olive: #4E5B40;
        --accent-olive-dark: #37412C;
        --accent-sage: #E6ECE0;
        --accent-terracotta: #B85D43;
        --text-main: #1F241B;
        --text-muted: #686D61;
        --border-subtle: #E5E0D5;
    }

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
        color: var(--text-main);
    }

    .stApp {
        background-color: var(--bg-primary);
    }

    /* Ocultar marca d'água, barra lateral e cabeçalho técnico superior do Streamlit */
    #MainMenu, footer, header[data-testid="stHeader"],
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none !important;
    }

    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2rem !important;
        max-width: 1320px;
    }

    /* Barra de Navegação Superior Horizontal em Linha Única */
    div[data-testid="stHorizontalBlock"] .stRadio > div {
        flex-direction: row !important;
        flex-wrap: wrap;
        gap: 6px;
        background-color: #FFFFFF;
        padding: 8px 10px;
        border-radius: 14px;
        border: 1px solid #E5E0D5;
        box-shadow: 0 4px 14px rgba(31, 36, 27, 0.04);
        justify-content: space-between;
        width: 100%;
    }
    div[data-testid="stHorizontalBlock"] .stRadio label {
        background-color: transparent;
        padding: 8px 12px;
        border-radius: 10px;
        border: none;
        font-weight: 600;
        font-size: 0.84rem;
        color: #363B30;
        transition: all 0.2s ease;
        margin: 0 !important;
        cursor: pointer;
    }
    div[data-testid="stHorizontalBlock"] .stRadio label:hover {
        background-color: #F1EDE4;
        color: #37412C;
    }
    div[data-testid="stHorizontalBlock"] .stRadio label:has(input:checked) {
        background-color: #4E5B40 !important;
        color: #FFFFFF !important;
        box-shadow: 0 3px 10px rgba(78, 91, 64, 0.22);
    }
    div[data-testid="stHorizontalBlock"] .stRadio label > div:first-child,
    div[data-testid="stHorizontalBlock"] .stRadio input[type="radio"] {
        display: none !important;
    }

    /* Tipografia Editorial */
    h1, h2, h3 {
        font-family: 'Cormorant Garamond', serif !important;
        color: #1F241B;
        letter-spacing: -0.01em;
    }

    /* Cabeçalho Hero Executivo */
    .hero-banner {
        background: linear-gradient(120deg, #4E5B40 0%, #343E29 65%, #2B3322 100%);
        color: #FAF8F5;
        padding: 28px 34px;
        border-radius: 20px;
        margin-bottom: 24px;
        box-shadow: 0 12px 30px rgba(52, 62, 41, 0.16);
        position: relative;
        overflow: hidden;
    }
    .hero-banner::after {
        content: "🌿";
        position: absolute;
        right: 28px;
        bottom: -10px;
        font-size: 92px;
        opacity: 0.08;
        pointer-events: none;
    }
    .hero-banner .eyebrow {
        text-transform: uppercase;
        font-size: 11px;
        letter-spacing: 2.2px;
        color: #C9D4BD;
        font-weight: 700;
        margin-bottom: 6px;
        display: block;
    }
    .hero-banner h1 {
        color: #FAF8F5 !important;
        margin: 0 0 6px 0;
        font-size: 2.35rem;
        line-height: 1.15;
    }
    .hero-banner p {
        color: #E2E7DC;
        margin: 0;
        font-size: 0.96rem;
        max-width: 680px;
    }

    /* KPI Cards Customizados */
    .kpi-card {
        background: var(--bg-card);
        border: 1px solid var(--border-subtle);
        border-radius: 16px;
        padding: 20px 22px;
        box-shadow: 0 4px 16px rgba(31, 36, 27, 0.035);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        height: 100%;
    }
    .kpi-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 24px rgba(31, 36, 27, 0.07);
    }
    .kpi-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
    }
    .kpi-title {
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: var(--text-muted);
    }
    .kpi-icon {
        width: 34px;
        height: 34px;
        border-radius: 10px;
        background-color: var(--accent-sage);
        color: var(--accent-olive);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 16px;
    }
    .kpi-icon-alert {
        background-color: #FBEAE6;
        color: var(--accent-terracotta);
    }
    .kpi-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: var(--text-main);
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 12px;
        color: var(--text-muted);
        margin-top: 6px;
    }

    /* Botões Profissionais */
    div.stButton > button, div.stFormSubmitButton > button {
        background-color: var(--accent-olive);
        color: #FFFFFF;
        border-radius: 11px;
        border: none;
        padding: 0.6rem 1.4rem;
        font-weight: 600;
        font-size: 0.9rem;
        letter-spacing: 0.2px;
        box-shadow: 0 3px 10px rgba(78, 91, 64, 0.18);
        transition: all 0.2s ease;
    }
    div.stButton > button:hover, div.stFormSubmitButton > button:hover {
        background-color: var(--accent-olive-dark);
        box-shadow: 0 6px 18px rgba(55, 65, 44, 0.28);
        color: #FFFFFF;
        transform: translateY(-1px);
    }

    /* Cards Gerais */
    .botanic-card {
        background-color: #FFFFFF;
        border: 1px solid var(--border-subtle);
        border-radius: 16px;
        padding: 20px 22px;
        margin-bottom: 14px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.03);
        transition: all 0.2s ease;
    }
    .botanic-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 22px rgba(0,0,0,0.06);
    }

    /* Badges */
    .badge-verde {
        background-color: #E6ECE0;
        color: #354227;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
    }
    .badge-alerta {
        background-color: #FBEAE6;
        color: #A63A29;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
    }
    .badge-neutro {
        background-color: #F1EDE4;
        color: #5C584F;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        display: inline-block;
    }

    /* Expanders e Containers */
    div[data-testid="stExpander"] {
        background-color: #FFFFFF;
        border: 1px solid var(--border-subtle);
        border-radius: 14px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.02);
    }

    /* Abas */
    button[data-baseweb="tab"] {
        font-weight: 600;
        font-size: 0.92rem;
    }
    </style>
""", unsafe_allow_html=True)

def render_kpi(titulo, valor, subtitulo, icone, alerta=False):
    classe_icone = "kpi-icon kpi-icon-alert" if alerta else "kpi-icon"
    return f"""
        <div class="kpi-card">
            <div class="kpi-header">
                <span class="kpi-title">{titulo}</span>
                <div class="{classe_icone}">{icone}</div>
            </div>
            <div class="kpi-value">{valor}</div>
            <div class="kpi-sub">{subtitulo}</div>
        </div>
    """

# 3. Banco de Dados
def conectar_banco():
    if "DB_HOST" in st.secrets and psycopg2 is not None:
        conn = psycopg2.connect(
            host=st.secrets["DB_HOST"],
            port=st.secrets.get("DB_PORT", "6543"),
            dbname=st.secrets.get("DB_NAME", "postgres"),
            user=st.secrets["DB_USER"],
            password=st.secrets["DB_PASSWORD"],
            sslmode="require"
        )
        tipo = "postgres"
    elif "DATABASE_URL" in st.secrets and psycopg2 is not None:
        conn = psycopg2.connect(st.secrets["DATABASE_URL"])
        tipo = "postgres"
    else:
        conn = sqlite3.connect("plantas.db")
        tipo = "sqlite"

    cursor = conn.cursor()
    id_col = "SERIAL PRIMARY KEY" if tipo == "postgres" else "INTEGER PRIMARY KEY AUTOINCREMENT"
    num_col = "DOUBLE PRECISION" if tipo == "postgres" else "REAL"

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS insumos (
            id {id_col},
            nome TEXT NOT NULL,
            categoria TEXT NOT NULL,
            unidade TEXT NOT NULL,
            quantidade {num_col} NOT NULL,
            custo_unitario {num_col} NOT NULL,
            foto TEXT
        )
    """)

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS fornecedores (
            id {id_col},
            nome TEXT NOT NULL,
            telefone TEXT NOT NULL,
            tipo_produto TEXT NOT NULL
        )
    """)

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS eventos (
            id {id_col},
            nome_evento TEXT NOT NULL,
            data_evento TEXT NOT NULL,
            local_evento TEXT,
            observacoes TEXT
        )
    """)

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS vendas (
            id {id_col},
            data_venda TEXT NOT NULL,
            produto TEXT NOT NULL,
            quantidade {num_col} NOT NULL,
            valor_total {num_col} NOT NULL,
            forma_pagamento TEXT,
            insumo_id INTEGER
        )
    """)

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS ficha_tecnica (
            id {id_col},
            produto_final_id INTEGER NOT NULL,
            insumo_id INTEGER NOT NULL,
            quantidade_usada {num_col} NOT NULL
        )
    """)

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS pedidos (
            id {id_col},
            data_pedido TEXT NOT NULL,
            cliente TEXT NOT NULL,
            telefone_cliente TEXT,
            produto TEXT NOT NULL,
            quantidade {num_col} NOT NULL,
            data_entrega TEXT NOT NULL,
            valor_total {num_col} NOT NULL,
            status TEXT NOT NULL,
            observacoes TEXT
        )
    """)

    conn.commit()
    cursor.close()
    return conn, tipo

def ler_tabela(query, conn):
    cursor = conn.cursor()
    cursor.execute(query)
    colunas = [desc[0] for desc in cursor.description]
    dados = cursor.fetchall()
    cursor.close()
    return pd.DataFrame(dados, columns=colunas)

def salvar_imagem_banco(arquivo_upload):
    if arquivo_upload is None:
        return None
    extensao = os.path.splitext(arquivo_upload.name)[1].lower().replace(".", "")
    if extensao == "jpg":
        extensao = "jpeg"
    dados = base64.b64encode(arquivo_upload.getvalue()).decode()
    return f"data:image/{extensao};base64,{dados}"

def obter_src_imagem(valor_foto):
    if not valor_foto:
        return None
    if str(valor_foto).startswith("data:image"):
        return valor_foto
    if os.path.exists(str(valor_foto)):
        extensao = os.path.splitext(str(valor_foto))[1].lower().replace(".", "")
        if extensao == "jpg":
            extensao = "jpeg"
        with open(valor_foto, "rb") as f:
            dados = base64.b64encode(f.read()).decode()
        return f"data:image/{extensao};base64,{dados}"
    return None

conn, DB_TIPO = conectar_banco()
PH = "%s" if DB_TIPO == "postgres" else "?"

# 4. BARRA SUPERIOR PROFISSIONAL (TOP NAVBAR)
top_c1, top_c2, top_c3 = st.columns([2.2, 2.3, 1.3])

with top_c1:
    logo_col, title_col = st.columns([0.6, 3.4])
    with logo_col:
        if os.path.exists("logo.jpg"):
            st.image("logo.jpg", width=48)
        elif os.path.exists("logo.png"):
            st.image("logo.png", width=48)
    with title_col:
        st.markdown("""
            <div style="line-height:1.1; padding-top:2px;">
                <span style="font-family:'Cormorant Garamond', serif; font-size:1.55rem; font-weight:700; color:#1F241B;">BEM DECOR ARTES</span><br>
                <span style="font-size:10px; letter-spacing:2.4px; color:#4E5B40; font-weight:700;">ATELIÊ BOTÂNICO</span>
            </div>
        """, unsafe_allow_html=True)

with top_c2:
    df_ev_side = ler_tabela("SELECT nome_evento, data_evento FROM eventos ORDER BY data_evento ASC", conn)
    if not df_ev_side.empty:
        df_ev_side["dt"] = pd.to_datetime(df_ev_side["data_evento"]).dt.date
        futuros_side = df_ev_side[df_ev_side["dt"] >= date.today()]
        if not futuros_side.empty:
            prox = futuros_side.iloc[0]
            dias_p = (prox["dt"] - date.today()).days
            txt_dias = "Hoje!" if dias_p == 0 else f"em {dias_p}d"
            st.markdown(f"""
                <div style="background:#FFFFFF; border:1px solid #E5E0D5; border-radius:999px; padding:7px 16px; font-size:12px; text-align:center; margin-top:4px;">
                    🗓️ <strong>Próxima Feira ({txt_dias}):</strong> {prox['nome_evento']} ({prox['dt'].strftime('%d/%m')})
                </div>
            """, unsafe_allow_html=True)

with top_c3:
    u_col, s_col = st.columns([1.1, 1.2])
    with u_col:
        st.markdown(f"<div style='text-align:right; font-size:13px; color:#686D61; padding-top:9px;'>👤 <strong>{st.session_state.usuario_nome}</strong></div>", unsafe_allow_html=True)
    with s_col:
        if st.button("🚪 Sair", use_container_width=True):
            encerrar_sessao()
            st.rerun()

# Barra de Navegação Horizontal
nav_container = st.columns([1])[0]
with nav_container:
    menu = st.radio(
        "NAVEGAÇÃO",
        [
            "🏠 Visão Geral",
            "📦 Pedidos",
            "🌿 Catálogo",
            "🧱 Materiais",
            "🛠️ Engenharia",
            "💰 Finanças",
            "📅 Eventos",
            "🤝 Fornecedores",
            "🔐 Usuários"
        ],
        horizontal=True,
        label_visibility="collapsed"
    )

st.write("")

# ==============================================================================
# PÁGINA 0: VISÃO GERAL (DASHBOARD EXECUTIVO DO ATELIÊ)
# ==============================================================================
if menu == "🏠 Visão Geral":
    mes_atual_str = date.today().strftime("%Y-%m")
    st.markdown(f"""
        <div class="hero-banner">
            <span class="eyebrow">PAINEL EXECUTIVO • {date.today().strftime('%d/%m/%Y')}</span>
            <h1>Olá, {st.session_state.usuario_nome}</h1>
            <p>Acompanhe em tempo real o faturamento, a disponibilidade do catálogo e os materiais do ateliê.</p>
        </div>
    """, unsafe_allow_html=True)

    df_all_insumos = ler_tabela("SELECT id, nome, categoria, quantidade, custo_unitario FROM insumos", conn)
    df_all_vendas = ler_tabela("SELECT data_venda, produto, quantidade, valor_total, forma_pagamento FROM vendas", conn)
    df_all_eventos = ler_tabela("SELECT nome_evento, data_evento, local_evento FROM eventos ORDER BY data_evento ASC", conn)

    fat_mes = 0.0
    pecas_mes = 0
    if not df_all_vendas.empty:
        vendas_mes_atual = df_all_vendas[df_all_vendas["data_venda"].str.startswith(mes_atual_str)]
        fat_mes = vendas_mes_atual["valor_total"].sum()
        pecas_mes = int(vendas_mes_atual["quantidade"].sum())

    df_prod_prontos = df_all_insumos[df_all_insumos["categoria"] == "Arranjo / Produto Final"] if not df_all_insumos.empty else pd.DataFrame()
    df_mat_prima = df_all_insumos[df_all_insumos["categoria"] != "Arranjo / Produto Final"] if not df_all_insumos.empty else pd.DataFrame()

    qtd_prontos = int(df_prod_prontos["quantidade"].sum()) if not df_prod_prontos.empty else 0
    alertas_mat = df_mat_prima[df_mat_prima["quantidade"] <= 2] if not df_mat_prima.empty else pd.DataFrame()

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(render_kpi("Faturamento do Mês", f"R$ {fat_mes:,.2f}", "Receita bruta acumulada", "💰"), unsafe_allow_html=True)
    c2.markdown(render_kpi("Peças Vendidas", f"{pecas_mes} un", "Unidades saídas no mês", "🛍️"), unsafe_allow_html=True)
    c3.markdown(render_kpi("Pronta Entrega", f"{qtd_prontos} un", f"{len(df_prod_prontos)} modelos no catálogo", "🌿"), unsafe_allow_html=True)
    c4.markdown(render_kpi("Alerta de Reposição", f"{len(alertas_mat)} itens", "Materiais com saldo ≤ 2", "⚠️", alerta=len(alertas_mat) > 0), unsafe_allow_html=True)

    st.write("")
    st.write("")
    col_esq, col_dir = st.columns([3, 2])

    with col_esq:
        with st.container(border=True):
            st.subheader("📈 Evolução de Vendas Recentes")
            if df_all_vendas.empty:
                st.info("Nenhuma venda registrada ainda. Acesse 'Finanças' para lançar a primeira!")
            else:
                ultimas = df_all_vendas.tail(20).groupby("data_venda", as_index=False)["valor_total"].sum()
                ultimas["Data"] = pd.to_datetime(ultimas["data_venda"]).dt.strftime("%d/%m")
                fig_vendas = px.bar(
                    ultimas,
                    x="Data",
                    y="valor_total",
                    text_auto=".2s",
                    color_discrete_sequence=["#4E5B40"]
                )
                fig_vendas.update_traces(
                    marker_cornerradius=8,
                    hovertemplate="<b>Data:</b> %{x}<br><b>Faturamento:</b> R$ %{y:,.2f}<extra></extra>"
                )
                fig_vendas.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis_title="",
                    yaxis_title="Faturamento (R$)",
                    height=290,
                    margin=dict(l=10, r=10, t=10, b=10),
                    yaxis=dict(gridcolor="#EFECE4")
                )
                st.plotly_chart(fig_vendas, use_container_width=True)

        with st.container(border=True):
            st.subheader("⚠️ Lista de Reposição (Materiais Críticos)")
            if alertas_mat.empty:
                st.success("Estoque saudável! Nenhum insumo em nível crítico no momento.")
            else:
                for _, r in alertas_mat.iterrows():
                    st.markdown(f"""
                        <div style='padding:10px 14px; border-bottom:1px solid #EFECE4; display:flex; justify-content:space-between; align-items:center;'>
                            <div>
                                <strong style='color:#1F241B;'>{r['nome']}</strong>
                                <span class='badge-neutro' style='margin-left:8px;'>{r['categoria']}</span>
                            </div>
                            <span class='badge-alerta'>Saldo: {r['quantidade']:.0f}</span>
                        </div>
                    """, unsafe_allow_html=True)

    with col_dir:
        with st.container(border=True):
            st.subheader("🗓️ Próximas Feiras & Eventos")
            if df_all_eventos.empty:
                st.info("Nenhum evento agendado.")
            else:
                df_all_eventos["dt"] = pd.to_datetime(df_all_eventos["data_evento"]).dt.date
                fut = df_all_eventos[df_all_eventos["dt"] >= date.today()].head(4)
                if fut.empty:
                    st.info("Sem eventos futuros cadastrados.")
                else:
                    for _, ev in fut.iterrows():
                        dias = (ev["dt"] - date.today()).days
                        tag = "HOJE" if dias == 0 else f"Faltam {dias} dias"
                        st.markdown(f"""
                            <div style='background:#F8F6F1; border:1px solid #E5E0D5; border-radius:12px; padding:14px; margin-bottom:10px;'>
                                <span class='badge-verde'>{ev['dt'].strftime('%d/%m/%Y')} • {tag}</span>
                                <div style='font-weight:700; font-size:15px; margin-top:8px; color:#1F241B;'>{ev['nome_evento']}</div>
                                <div style='font-size:13px; color:#686D61; margin-top:2px;'>📍 {ev['local_evento'] or 'Local a definir'}</div>
                            </div>
                        """, unsafe_allow_html=True)

        if not df_all_vendas.empty:
            with st.container(border=True):
                st.subheader("💳 Mix de Pagamentos")
                df_pg = df_all_vendas.groupby("forma_pagamento", as_index=False)["valor_total"].sum()
                fig_pie = px.pie(
                    df_pg,
                    names="forma_pagamento",
                    values="valor_total",
                    hole=0.55,
                    color_discrete_sequence=["#4E5B40", "#7D8F69", "#B85D43", "#C7B299", "#37412C"]
                )
                fig_pie.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    height=240,
                    margin=dict(l=0, r=0, t=10, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=-0.2)
                )
                st.plotly_chart(fig_pie, use_container_width=True)

# ==============================================================================
# PÁGINA 1A: PEDIDOS & ENCOMENDAS (COM ALERTA WHATSAPP SUZANA)
# ==============================================================================
elif menu == "📦 Pedidos":
    WHATSAPP_SUZANA = "5511959927681"

    st.markdown("""
        <div class="hero-banner">
            <span class="eyebrow">ENCOMENDAS & PRODUÇÃO</span>
            <h1>Gestão de Pedidos</h1>
            <p>Registre encomendas de clientes, acompanhe prazos de entrega e dispare alertas imediatos para o WhatsApp da Suzana.</p>
        </div>
    """, unsafe_allow_html=True)

    df_ped = ler_tabela(
        "SELECT id AS \"ID\", data_pedido AS \"Data_Pedido\", cliente AS \"Cliente\", telefone_cliente AS \"WhatsApp_Cliente\", produto AS \"Produto\", quantidade AS \"Qtd\", data_entrega AS \"Entrega\", valor_total AS \"Valor\", status AS \"Status\", observacoes AS \"Observacoes\" FROM pedidos ORDER BY data_entrega ASC, id DESC",
        conn
    )

    p1, p2, p3 = st.columns(3)
    em_producao = len(df_ped[df_ped["Status"] == "🟡 Em Produção"]) if not df_ped.empty else 0
    prontos_ent = len(df_ped[df_ped["Status"] == "🟢 Pronto p/ Entrega"]) if not df_ped.empty else 0
    valor_aberto = df_ped[df_ped["Status"].isin(["🟡 Em Produção", "🟢 Pronto p/ Entrega"])]["Valor"].sum() if not df_ped.empty else 0.0

    p1.markdown(render_kpi("Em Produção", f"{em_producao} pedidos", "Aguardando montagem", "🛠️", alerta=em_producao > 0), unsafe_allow_html=True)
    p2.markdown(render_kpi("Prontos p/ Entrega", f"{prontos_ent} pedidos", "Finalizados no ateliê", "🟢"), unsafe_allow_html=True)
    p3.markdown(render_kpi("Valor em Carteira", f"R$ {valor_aberto:,.2f}", "Pedidos ativos a entregar", "💰"), unsafe_allow_html=True)

    st.write("")
    st.write("")

    df_cat_ped = ler_tabela("SELECT nome FROM insumos WHERE categoria = 'Arranjo / Produto Final' ORDER BY nome", conn)
    opcoes_prod_ped = ["Outro produto (digitar manualmente)"] + df_cat_ped["nome"].tolist()

    with st.expander("➕ Novo Pedido + Alerta WhatsApp Suzana", expanded=True):
        with st.form("form_novo_pedido", clear_on_submit=True):
            c1, c2, c3 = st.columns([2, 1.3, 1])
            ped_cliente = c1.text_input("Nome do Cliente *:")
            ped_tel_cli = c2.text_input("WhatsApp do Cliente (opcional):")
            ped_entrega = c3.date_input("Data de Entrega *:", value=date.today(), format="DD/MM/YYYY")

            c4, c5, c6, c7 = st.columns([2, 1.5, 0.8, 1])
            ped_prod_sel = c4.selectbox("Produto do Catálogo:", opcoes_prod_ped)
            ped_prod_man = c5.text_input("Ou digite o nome do produto:")
            ped_qtd = c6.number_input("Qtd:", min_value=1.0, step=1.0, value=1.0)
            ped_valor = c7.number_input("Valor Total (R$):", min_value=0.0, step=5.0, format="%.2f")

            ped_obs = st.text_input("Observações / Detalhes (cor do fio, cartão presente, local de entrega):")

            if st.form_submit_button("✅ Salvar Pedido e Alertar Suzana"):
                nome_produto_final = ped_prod_man.strip() if ped_prod_sel == "Outro produto (digitar manualmente)" else ped_prod_sel
                if not ped_cliente.strip() or not nome_produto_final:
                    st.error("Preencha o nome do cliente e o produto.")
                else:
                    cursor = conn.cursor()
                    cursor.execute(
                        f"""
                        INSERT INTO pedidos (data_pedido, cliente, telefone_cliente, produto, quantidade, data_entrega, valor_total, status, observacoes)
                        VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH}, {PH}, {PH}, {PH})
                        """,
                        (
                            date.today().strftime("%Y-%m-%d"),
                            ped_cliente.strip(),
                            ped_tel_cli.strip(),
                            nome_produto_final,
                            float(ped_qtd),
                            ped_entrega.strftime("%Y-%m-%d"),
                            float(ped_valor),
                            "🟡 Em Produção",
                            ped_obs.strip()
                        )
                    )
                    conn.commit()
                    cursor.close()

                    msg_zap = (
                        f"🌿 *NOVO PEDIDO - BEM DECOR ARTES*\n\n"
                        f"👤 *Cliente:* {ped_cliente.strip()}\n"
                        f"🪴 *Pedido:* {ped_qtd:g}x {nome_produto_final}\n"
                        f"📅 *Entrega:* {ped_entrega.strftime('%d/%m/%Y')}\n"
                        f"💰 *Valor:* R$ {ped_valor:,.2f}\n"
                        f"📝 *Obs:* {ped_obs.strip() or 'Sem observações'}"
                    )

                    enviado_auto = False
                    if "CALLMEBOT_APIKEY" in st.secrets:
                        try:
                            texto_url = urllib.parse.quote(msg_zap)
                            url_api = f"https://api.callmebot.com/whatsapp.php?phone={WHATSAPP_SUZANA}&text={texto_url}&apikey={st.secrets['CALLMEBOT_APIKEY']}"
                            resp = requests.get(url_api, timeout=8)
                            if resp.status_code == 200:
                                enviado_auto = True
                        except Exception:
                            enviado_auto = False

                    st.session_state["ultimo_alerta_zap"] = {
                        "mensagem": msg_zap,
                        "link": f"https://wa.me/{WHATSAPP_SUZANA}?text={urllib.parse.quote(msg_zap)}",
                        "auto": enviado_auto,
                        "cliente": ped_cliente.strip()
                    }
                    st.rerun()

    if "ultimo_alerta_zap" in st.session_state:
        alerta = st.session_state["ultimo_alerta_zap"]
        if alerta["auto"]:
            st.success(f"🚀 Pedido de **{alerta['cliente']}** salvo e alerta enviado automaticamente para o WhatsApp da Suzana!")
        else:
            st.success(f"✅ Pedido de **{alerta['cliente']}** salvo! Clique no botão verde abaixo para disparar o alerta no WhatsApp da Suzana:")

        st.markdown(
            f"""
            <a href="{alerta['link']}" target="_blank" style="display:inline-block; background:#25D366; color:#FFFFFF; padding:11px 22px; border-radius:12px; text-decoration:none; font-weight:700; font-size:14px; box-shadow:0 4px 14px rgba(37,211,102,0.3); margin-bottom:16px;">
                📲 Enviar Resumo no WhatsApp da Suzana (11 95992-7681)
            </a>
            """,
            unsafe_allow_html=True
        )

    st.subheader("📋 Lista de Pedidos (Edite o Status na Planilha)")
    if df_ped.empty:
        st.info("Nenhum pedido cadastrado ainda.")
    else:
        filtro_status = st.selectbox("Filtrar por Status:", ["Todos", "🟡 Em Produção", "🟢 Pronto p/ Entrega", "✅ Entregue", "❌ Cancelado"])
        df_ped_view = df_ped.copy()
        if filtro_status != "Todos":
            df_ped_view = df_ped_view[df_ped_view["Status"] == filtro_status]

        df_ped_view["Entrega"] = pd.to_datetime(df_ped_view["Entrega"]).dt.date
        df_ped_view["Excluir"] = False

        df_ped_editado = st.data_editor(
            df_ped_view[["ID", "Cliente", "Produto", "Qtd", "Entrega", "Valor", "Status", "Observacoes", "Excluir"]],
            use_container_width=True,
            hide_index=True,
            key="editor_planilha_pedidos",
            disabled=["ID"],
            column_config={
                "ID": st.column_config.NumberColumn("ID", width="small"),
                "Qtd": st.column_config.NumberColumn("Qtd", min_value=1.0, step=1.0),
                "Entrega": st.column_config.DateColumn("Data Entrega", format="DD/MM/YYYY"),
                "Valor": st.column_config.NumberColumn("Valor (R$)", format="R$ %.2f"),
                "Status": st.column_config.SelectboxColumn(
                    "Status",
                    options=["🟡 Em Produção", "🟢 Pronto p/ Entrega", "✅ Entregue", "❌ Cancelado"],
                    required=True
                ),
                "Observacoes": st.column_config.TextColumn("Observações"),
                "Excluir": st.column_config.CheckboxColumn("🗑️ Excluir", default=False, width="small"),
            }
        )

        if st.button("💾 Salvar Alterações nos Pedidos", key="btn_salvar_pedidos"):
            cursor = conn.cursor()
            orig_ped_map = df_ped_view.set_index("ID").to_dict(orient="index")
            alt_p = 0
            exc_p = 0

            for _, r in df_ped_editado.iterrows():
                pid = int(r["ID"])
                if r["Excluir"]:
                    cursor.execute(f"DELETE FROM pedidos WHERE id = {PH}", (pid,))
                    exc_p += 1
                else:
                    orig = orig_ped_map.get(pid)
                    nova_ent = r["Entrega"].strftime("%Y-%m-%d") if hasattr(r["Entrega"], "strftime") else str(r["Entrega"])
                    orig_ent = orig["Entrega"].strftime("%Y-%m-%d") if hasattr(orig["Entrega"], "strftime") else str(orig["Entrega"])
                    if orig and (
                        str(r["Cliente"]) != str(orig["Cliente"])
                        or str(r["Produto"]) != str(orig["Produto"])
                        or float(r["Qtd"]) != float(orig["Qtd"])
                        or nova_ent != orig_ent
                        or float(r["Valor"]) != float(orig["Valor"])
                        or str(r["Status"]) != str(orig["Status"])
                        or str(r["Observacoes"]) != str(orig["Observacoes"])
                    ):
                        cursor.execute(
                            f"""
                            UPDATE pedidos
                            SET cliente = {PH}, produto = {PH}, quantidade = {PH}, data_entrega = {PH}, valor_total = {PH}, status = {PH}, observacoes = {PH}
                            WHERE id = {PH}
                            """,
                            (
                                str(r["Cliente"]).strip(),
                                str(r["Produto"]).strip(),
                                float(r["Qtd"]),
                                nova_ent,
                                float(r["Valor"]),
                                str(r["Status"]),
                                str(r["Observacoes"]).strip(),
                                pid
                            )
                        )
                        alt_p += 1

            conn.commit()
            cursor.close()
            if alt_p > 0 or exc_p > 0:
                st.success(f"Pedidos atualizados! ({alt_p} alterado(s), {exc_p} excluído(s)).")
                st.rerun()
            else:
                st.info("Nenhuma alteração pendente.")

# ==============================================================================
# PÁGINA 1B: CATÁLOGO & PRODUTOS PRONTOS
# ==============================================================================
elif menu == "🌿 Catálogo":
    st.markdown("""
        <div class="hero-banner">
            <span class="eyebrow">VITRINE & PRONTA ENTREGA</span>
            <h1>Catálogo & Produtos Prontos</h1>
            <p>Gerencie suas peças finalizadas, fotos de apresentação e disponibilidade imediata para clientes e feiras.</p>
        </div>
    """, unsafe_allow_html=True)

    df_est = ler_tabela(
        "SELECT id AS \"ID\", foto AS \"Foto\", nome AS \"Item\", categoria AS \"Categoria\", quantidade AS \"Qtd\", unidade AS \"Unidade\", custo_unitario AS \"Custo\" FROM insumos WHERE categoria = 'Arranjo / Produto Final' ORDER BY id DESC",
        conn
    )

    k1, k2, k3 = st.columns(3)
    total_itens = len(df_est)
    capital_estoque = (df_est["Qtd"] * df_est["Custo"]).sum() if not df_est.empty else 0.0
    estoque_baixo = len(df_est[df_est["Qtd"] <= 2]) if not df_est.empty else 0

    k1.markdown(render_kpi("Modelos no Catálogo", f"{total_itens}", "Criações cadastradas", "🪴"), unsafe_allow_html=True)
    k2.markdown(render_kpi("Custo em Estoque", f"R$ {capital_estoque:,.2f}", "Capital investido em peças prontas", "🏷️"), unsafe_allow_html=True)
    k3.markdown(render_kpi("Reposição Necessária", f"{estoque_baixo} modelos", "Produtos com saldo ≤ 2 un", "🔔", alerta=estoque_baixo > 0), unsafe_allow_html=True)

    st.write("")
    st.write("")

    with st.expander("➕ Cadastrar Novo Produto Pronto no Catálogo", expanded=False):
        with st.form("form_cadastro_produto_final", clear_on_submit=True):
            col1, col2 = st.columns([2, 1])
            nome = col1.text_input("Nome do Produto Pronto (ex: Kokedama Jiboia)")
            unidade = col2.selectbox("Unidade", ["Unidade (un)", "Kit / Conjunto"])

            col4, col5, col6 = st.columns(3)
            quantidade = col4.number_input("Quantidade Pronta", min_value=0.0, step=1.0)
            custo = col5.number_input("Custo Unitário (R$)", min_value=0.0, step=0.50, format="%.2f")
            foto_upload = col6.file_uploader("Foto do Produto", type=["png", "jpg", "jpeg", "webp"])

            if st.form_submit_button("Salvar no Catálogo"):
                if nome.strip() == "":
                    st.error("Digite o nome do produto.")
                else:
                    foto_b64 = salvar_imagem_banco(foto_upload)
                    cursor = conn.cursor()
                    cursor.execute(
                        f"INSERT INTO insumos (nome, categoria, unidade, quantidade, custo_unitario, foto) VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH})",
                        (nome.strip(), "Arranjo / Produto Final", unidade, float(quantidade), float(custo), foto_b64)
                    )
                    conn.commit()
                    cursor.close()
                    st.success(f"'{nome}' adicionado ao catálogo!")
                    st.rerun()

    if df_est.empty:
        st.info("Seu catálogo de produtos prontos está vazio. Clique acima para cadastrar sua primeira peça!")
    else:
        f_col1, f_col2 = st.columns([2, 1])
        busca_prod = f_col1.text_input("🔍 Buscar produto pelo nome:", placeholder="Ex: Kokedama, Jiboia, Terrário...")
        modo_visao = f_col2.radio("Modo de exibição:", ["🖼️ Vitrine Boutique", "📋 Planilha"], horizontal=True)

        df_filtrado = df_est[df_est["Item"].str.contains(busca_prod, case=False, na=False)] if busca_prod else df_est

        if modo_visao == "🖼️ Vitrine Boutique":
            cols = st.columns(3)
            for idx, (_, row) in enumerate(df_filtrado.iterrows()):
                with cols[idx % 3]:
                    with st.container(border=True):
                        src_img = obter_src_imagem(row["Foto"])
                        if src_img:
                            st.markdown(
                                f"""
                                <div style="height:150px; background:#F8F6F1; border-radius:12px; padding:8px; display:flex; justify-content:center; align-items:center; overflow:hidden;">
                                    <img src="{src_img}" style="max-width:100%; max-height:100%; width:auto; height:auto; object-fit:contain; border-radius:8px;" />
                                </div>
                                """,
                                unsafe_allow_html=True
                            )
                        else:
                            st.markdown(
                                "<div style='height:150px; background:#F1EDE4; border-radius:12px; display:flex; flex-direction:column; align-items:center; justify-content:center; color:#8A857C; font-size:12px;'>📷<span style='margin-top:4px;'>Sem foto cadastrada</span></div>",
                                unsafe_allow_html=True
                            )
                        st.markdown(f"<h3 style='margin:10px 0 6px 0; font-size:1.35rem;'>{row['Item']}</h3>", unsafe_allow_html=True)
                        if row["Qtd"] == 0:
                            badge = "<span class='badge-alerta'>Esgotado (0 un)</span>"
                        elif row["Qtd"] <= 2:
                            badge = f"<span class='badge-alerta'>Últimas peças: {row['Qtd']:.0f} un</span>"
                        else:
                            badge = f"<span class='badge-verde'>Disponível: {row['Qtd']:.0f} un</span>"
                        st.markdown(badge, unsafe_allow_html=True)
                        st.markdown(
                            f"<div style='margin-top:12px; padding-top:10px; border-top:1px solid #EFECE4; display:flex; justify-content:space-between; font-size:13px; color:#686D61;'><span>Custo Unitário</span><strong style='color:#1F241B; font-size:14px;'>R$ {row['Custo']:,.2f}</strong></div>",
                            unsafe_allow_html=True
                        )
        else:
            df_tab = df_filtrado.copy()
            df_tab["Total (R$)"] = df_tab["Qtd"] * df_tab["Custo"]
            df_tab["Foto"] = df_tab["Foto"].apply(obter_src_imagem)
            st.dataframe(
                df_tab[["ID", "Foto", "Item", "Qtd", "Unidade", "Custo", "Total (R$)"]],
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Foto": st.column_config.ImageColumn("Foto", width="small"),
                    "Custo": st.column_config.NumberColumn("Custo Unit.", format="R$ %.2f"),
                    "Total (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                }
            )

        with st.expander("⚙️ Atualizar Quantidade, Custo ou Foto de Produto Pronto"):
            c_sel, c_act = st.columns([1, 2])
            with c_sel:
                opcoes = {f"{r['ID']} - {r['Item']}": r for _, r in df_est.iterrows()}
                esc = st.selectbox("Escolha o produto:", list(opcoes.keys()))
                item_sel = opcoes[esc]

            with c_act:
                ac1, ac2 = st.columns(2)
                nova_qtd = ac1.number_input("Nova Quantidade Pronta:", min_value=0.0, value=float(item_sel["Qtd"]), step=1.0)
                novo_custo = ac2.number_input("Custo Unitário (R$):", min_value=0.0, value=float(item_sel["Custo"]), step=0.50, format="%.2f")
                nova_foto = st.file_uploader("Trocar/Adicionar Foto:", type=["png", "jpg", "jpeg", "webp"], key="upd_f")
                if st.button("Salvar Alterações"):
                    cursor = conn.cursor()
                    if nova_foto is not None:
                        foto_b64 = salvar_imagem_banco(nova_foto)
                        cursor.execute(f"UPDATE insumos SET quantidade = {PH}, custo_unitario = {PH}, foto = {PH} WHERE id = {PH}", (float(nova_qtd), float(novo_custo), foto_b64, int(item_sel["ID"])))
                    else:
                        cursor.execute(f"UPDATE insumos SET quantidade = {PH}, custo_unitario = {PH} WHERE id = {PH}", (float(nova_qtd), float(novo_custo), int(item_sel["ID"])))
                    conn.commit()
                    cursor.close()
                    st.success("Produto atualizado!")
                    st.rerun()

# ==============================================================================
# PÁGINA 2: ESTOQUE DE MATERIAIS & COMPONENTES (EDIÇÃO DIRETA NA PLANILHA)
# ==============================================================================
elif menu == "🧱 Materiais":
    st.markdown("""
        <div class="hero-banner">
            <span class="eyebrow">ALMOXARIFADO & INSUMOS</span>
            <h1>Materiais & Componentes</h1>
            <p>Dê dois cliques em qualquer célula da planilha abaixo para editar nomes, categorias, saldos ou custos diretamente.</p>
        </div>
    """, unsafe_allow_html=True)

    df_mat = ler_tabela(
        "SELECT id AS \"ID\", nome AS \"Material\", categoria AS \"Categoria\", quantidade AS \"Qtd\", unidade AS \"Unidade\", custo_unitario AS \"Custo\" FROM insumos WHERE categoria != 'Arranjo / Produto Final' ORDER BY categoria, nome",
        conn
    )

    m1, m2, m3 = st.columns(3)
    total_mat = len(df_mat)
    capital_mat = (df_mat["Qtd"] * df_mat["Custo"]).sum() if not df_mat.empty else 0.0
    mat_baixo = len(df_mat[df_mat["Qtd"] <= 2]) if not df_mat.empty else 0

    m1.markdown(render_kpi("Componentes Ativos", f"{total_mat}", "Itens de matéria-prima", "🧱"), unsafe_allow_html=True)
    m2.markdown(render_kpi("Capital em Materiais", f"R$ {capital_mat:,.2f}", "Valor total armazenado", "📦"), unsafe_allow_html=True)
    m3.markdown(render_kpi("Materiais Acabando", f"{mat_baixo} itens", "Saldo igual ou menor a 2", "⚠️", alerta=mat_baixo > 0), unsafe_allow_html=True)

    st.write("")
    st.write("")

    with st.expander("➕ Cadastrar Novo Material ou Componente", expanded=False):
        with st.form("form_cadastro_material", clear_on_submit=True):
            c1, c2, c3 = st.columns([2, 1, 1])
            mat_nome = c1.text_input("Nome do Material (ex: Terra Vegetal, Vaso Cerâmica P, Embalagem Kraft):")
            mat_cat = c2.selectbox("Categoria:", ["Vaso", "Muda / Planta", "Substrato / Pedra", "Embalagem / Decoração"])
            mat_unid = c3.selectbox("Unidade:", ["Unidade (un)", "Gramas (g)", "Litros (L)", "Pacote"])

            c4, c5 = st.columns(2)
            mat_qtd = c4.number_input("Quantidade em Estoque:", min_value=0.0, step=1.0)
            mat_custo = c5.number_input("Custo Unitário (R$):", min_value=0.0, step=0.10, format="%.2f")

            if st.form_submit_button("Salvar Material"):
                if not mat_nome.strip():
                    st.error("Digite o nome do material.")
                else:
                    cursor = conn.cursor()
                    cursor.execute(
                        f"INSERT INTO insumos (nome, categoria, unidade, quantidade, custo_unitario, foto) VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH})",
                        (mat_nome.strip(), mat_cat, mat_unid, float(mat_qtd), float(mat_custo), None)
                    )
                    conn.commit()
                    cursor.close()
                    st.success(f"Material '{mat_nome}' cadastrado!")
                    st.rerun()

    if df_mat.empty:
        st.info("Nenhum material ou componente cadastrado ainda.")
    else:
        fc1, fc2 = st.columns([2, 1])
        busca_mat = fc1.text_input("🔍 Buscar material:", placeholder="Ex: Terra, Vaso, Musgo...")
        filtro_cat = fc2.selectbox("Filtrar por Categoria:", ["Todas"] + sorted(df_mat["Categoria"].unique().tolist()))

        df_mat_view = df_mat.copy()
        if filtro_cat != "Todas":
            df_mat_view = df_mat_view[df_mat_view["Categoria"] == filtro_cat]
        if busca_mat:
            df_mat_view = df_mat_view[df_mat_view["Material"].str.contains(busca_mat, case=False, na=False)]

        df_mat_view["Total (R$)"] = df_mat_view["Qtd"] * df_mat_view["Custo"]
        df_mat_view["Excluir"] = False

        st.caption("💡 **Dica:** Dê dois cliques sobre qualquer célula para editar diretamente na planilha e depois clique em **Salvar Alterações na Planilha**.")

        df_editado = st.data_editor(
            df_mat_view,
            use_container_width=True,
            hide_index=True,
            key="editor_planilha_materiais",
            disabled=["ID", "Total (R$)"],
            column_config={
                "ID": st.column_config.NumberColumn("ID", width="small"),
                "Material": st.column_config.TextColumn("Material", required=True),
                "Categoria": st.column_config.SelectboxColumn(
                    "Categoria",
                    options=["Vaso", "Muda / Planta", "Substrato / Pedra", "Embalagem / Decoração"],
                    required=True
                ),
                "Qtd": st.column_config.NumberColumn("Qtd", min_value=0.0, step=1.0, required=True),
                "Unidade": st.column_config.SelectboxColumn(
                    "Unidade",
                    options=["Unidade (un)", "Gramas (g)", "Litros (L)", "Pacote"],
                    required=True
                ),
                "Custo": st.column_config.NumberColumn("Custo Unit.", min_value=0.0, step=0.10, format="R$ %.2f", required=True),
                "Total (R$)": st.column_config.NumberColumn("Total (R$)", format="R$ %.2f"),
                "Excluir": st.column_config.CheckboxColumn("🗑️ Excluir", default=False, width="small"),
            }
        )

        st.write("")
        if st.button("💾 Salvar Alterações na Planilha", key="btn_salvar_planilha_mat"):
            cursor = conn.cursor()
            alterados = 0
            excluidos = 0

            orig_map = df_mat_view.set_index("ID").to_dict(orient="index")

            for _, row in df_editado.iterrows():
                item_id = int(row["ID"])
                if row["Excluir"]:
                    cursor.execute(f"DELETE FROM ficha_tecnica WHERE insumo_id = {PH}", (item_id,))
                    cursor.execute(f"DELETE FROM insumos WHERE id = {PH}", (item_id,))
                    excluidos += 1
                else:
                    orig = orig_map.get(item_id)
                    if orig and (
                        str(row["Material"]).strip() != str(orig["Material"]).strip()
                        or str(row["Categoria"]) != str(orig["Categoria"])
                        or float(row["Qtd"]) != float(orig["Qtd"])
                        or str(row["Unidade"]) != str(orig["Unidade"])
                        or float(row["Custo"]) != float(orig["Custo"])
                    ):
                        cursor.execute(
                            f"""
                            UPDATE insumos
                            SET nome = {PH}, categoria = {PH}, quantidade = {PH}, unidade = {PH}, custo_unitario = {PH}
                            WHERE id = {PH}
                            """,
                            (
                                str(row["Material"]).strip(),
                                str(row["Categoria"]),
                                float(row["Qtd"]),
                                str(row["Unidade"]),
                                float(row["Custo"]),
                                item_id,
                            ),
                        )
                        alterados += 1

            conn.commit()
            cursor.close()

            if alterados > 0 or excluidos > 0:
                st.success(f"Planilha atualizada! ({alterados} item(ns) editado(s), {excluidos} excluído(s)).")
                st.rerun()
            else:
                st.info("Nenhuma alteração pendente para salvar.")

# ==============================================================================
# PÁGINA 3: ENGENHARIA DE PRODUTO (FICHA TÉCNICA, PRODUÇÃO & SIMULADOR)
# ==============================================================================
elif menu == "🛠️ Engenharia":
    st.markdown("""
        <div class="hero-banner">
            <span class="eyebrow">FICHA TÉCNICA & PRECIFICAÇÃO</span>
            <h1>Engenharia de Produto & Produção</h1>
            <p>Monte a receita das peças, registre lotes produzidos com baixa automática de materiais e calcule sua margem real.</p>
        </div>
    """, unsafe_allow_html=True)

    df_finais = ler_tabela("SELECT id, nome, quantidade, custo_unitario FROM insumos WHERE categoria = 'Arranjo / Produto Final' ORDER BY nome", conn)
    df_materiais = ler_tabela("SELECT id, nome, categoria, unidade, quantidade, custo_unitario FROM insumos WHERE categoria != 'Arranjo / Produto Final' ORDER BY nome", conn)

    with st.expander("✨ Criar Novo Produto Final (ex: Kokedama Jiboia)", expanded=df_finais.empty):
        with st.form("form_novo_prod_final", clear_on_submit=True):
            np1, np2 = st.columns([2, 1])
            novo_pf_nome = np1.text_input("Nome do Produto Final:")
            novo_pf_qtd = np2.number_input("Qtd Pronta em Estoque (opcional):", min_value=0.0, step=1.0, value=0.0)
            if st.form_submit_button("Criar Produto Final"):
                if not novo_pf_nome.strip():
                    st.error("Digite o nome do produto.")
                else:
                    cursor = conn.cursor()
                    cursor.execute(
                        f"INSERT INTO insumos (nome, categoria, unidade, quantidade, custo_unitario, foto) VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH})",
                        (novo_pf_nome.strip(), "Arranjo / Produto Final", "Unidade (un)", float(novo_pf_qtd), 0.0, None)
                    )
                    conn.commit()
                    cursor.close()
                    st.success(f"Produto '{novo_pf_nome}' criado! Selecione-o abaixo.")
                    st.rerun()

    if df_finais.empty:
        st.info("Crie um Produto Final acima para começar a montar a ficha técnica.")
    else:
        opcoes_finais = {f"{r['id']} - {r['nome']} (Prontos: {r['quantidade']:.0f} un)": r for _, r in df_finais.iterrows()}
        prod_escolhido_str = st.selectbox("Selecione o Produto Final:", list(opcoes_finais.keys()))
        prod_final = opcoes_finais[prod_escolhido_str]
        prod_final_id = int(prod_final["id"])

        st.write("")

        df_ficha = ler_tabela(f"""
            SELECT 
                ft.id AS "ID_Ficha",
                i.id AS "Insumo_ID",
                i.nome AS "Componente",
                i.categoria AS "Categoria",
                ft.quantidade_usada AS "Qtd_Usada",
                i.unidade AS "Unidade",
                i.quantidade AS "Estoque_Atual",
                i.custo_unitario AS "Custo_Unit",
                (ft.quantidade_usada * i.custo_unitario) AS "Subtotal"
            FROM ficha_tecnica ft
            JOIN insumos i ON ft.insumo_id = i.id
            WHERE ft.produto_final_id = {prod_final_id}
            ORDER BY ft.id ASC
        """, conn)

        custo_materiais = df_ficha["Subtotal"].sum() if not df_ficha.empty else 0.0

        with st.expander("➕ Adicionar Componente / Material na Receita", expanded=df_ficha.empty):
            tab_novo_comp, tab_existente_comp = st.tabs(["🆕 Cadastrar Novo Componente na Hora", "🧱 Usar Material já Cadastrado"])

            with tab_novo_comp:
                with st.form("form_novo_componente_ficha", clear_on_submit=True):
                    nc1, nc2, nc3 = st.columns([2, 1, 1])
                    comp_nome = nc1.text_input("Nome do Componente (ex: Terra Vegetal, Vaso P, Embalagem):")
                    comp_cat = nc2.selectbox("Categoria:", ["Vaso", "Muda / Planta", "Substrato / Pedra", "Embalagem / Decoração"])
                    comp_unid = nc3.selectbox("Unidade:", ["Unidade (un)", "Gramas (g)", "Litros (L)", "Pacote"])

                    nc4, nc5, nc6 = st.columns(3)
                    comp_custo_unit = nc4.number_input("Custo Unitário do Material (R$):", min_value=0.0, step=0.10, format="%.2f")
                    comp_qtd_usada = nc5.number_input("Quantidade Usada nesta Peça:", min_value=0.01, step=0.5, value=1.0, format="%.2f")
                    comp_qtd_estoque = nc6.number_input("Qtd Comprada p/ Estoque Materiais:", min_value=0.0, step=1.0, value=0.0)

                    if st.form_submit_button("Salvar Componente e Incluir na Receita"):
                        if not comp_nome.strip():
                            st.error("Digite o nome do componente.")
                        else:
                            cursor = conn.cursor()
                            if DB_TIPO == "postgres":
                                cursor.execute(
                                    f"INSERT INTO insumos (nome, categoria, unidade, quantidade, custo_unitario, foto) VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH}) RETURNING id",
                                    (comp_nome.strip(), comp_cat, comp_unid, float(comp_qtd_estoque), float(comp_custo_unit), None)
                                )
                                novo_insumo_id = cursor.fetchone()[0]
                            else:
                                cursor.execute(
                                    f"INSERT INTO insumos (nome, categoria, unidade, quantidade, custo_unitario, foto) VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH})",
                                    (comp_nome.strip(), comp_cat, comp_unid, float(comp_qtd_estoque), float(comp_custo_unit), None)
                                )
                                novo_insumo_id = cursor.lastrowid

                            cursor.execute(
                                f"INSERT INTO ficha_tecnica (produto_final_id, insumo_id, quantidade_usada) VALUES ({PH}, {PH}, {PH})",
                                (prod_final_id, int(novo_insumo_id), float(comp_qtd_usada))
                            )
                            conn.commit()
                            cursor.close()
                            st.success(f"'{comp_nome}' salvo e incluído na receita!")
                            st.rerun()

            with tab_existente_comp:
                if df_materiais.empty:
                    st.info("Nenhum material cadastrado ainda. Use a aba ao lado para criar o primeiro.")
                else:
                    with st.form("form_add_componente", clear_on_submit=True):
                        c1, c2, c3 = st.columns([2, 1, 1])
                        opcoes_comp = {
                            f"{r['id']} - {r['nome']} (Est: {r['quantidade']:.1f} | R$ {r['custo_unitario']:,.2f})": r
                            for _, r in df_materiais.iterrows()
                        }
                        comp_str = c1.selectbox("Material do Estoque de Componentes:", list(opcoes_comp.keys()))
                        qtd_comp = c2.number_input("Quantidade Usada na Peça:", min_value=0.01, step=0.5, value=1.0, format="%.2f")
                        
                        comp_sel = opcoes_comp[comp_str]
                        c3.markdown(f"**Custo Unitário:**\n\nR$ {comp_sel['custo_unitario']:,.2f}")

                        if st.form_submit_button("Incluir na Ficha Técnica"):
                            cursor = conn.cursor()
                            cursor.execute(
                                f"INSERT INTO ficha_tecnica (produto_final_id, insumo_id, quantidade_usada) VALUES ({PH}, {PH}, {PH})",
                                (prod_final_id, int(comp_sel["id"]), float(qtd_comp))
                            )
                            conn.commit()
                            cursor.close()
                            st.success(f"'{comp_sel['nome']}' adicionado!")
                            st.rerun()

        st.subheader(f"📋 Composição de Materiais: {prod_final['nome']}")

        if df_ficha.empty:
            st.info("Nenhum componente adicionado ainda. Adicione os materiais acima para liberar a produção automática e o simulador de preço.")
        else:
            st.dataframe(
                df_ficha[["ID_Ficha", "Componente", "Categoria", "Qtd_Usada", "Unidade", "Estoque_Atual", "Custo_Unit", "Subtotal"]].rename(
                    columns={
                        "ID_Ficha": "ID",
                        "Qtd_Usada": "Qtd por Peça",
                        "Estoque_Atual": "Disponível Estoque",
                        "Custo_Unit": "Custo Unit. (R$)",
                        "Subtotal": "Custo na Peça (R$)"
                    }
                ),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Custo Unit. (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                    "Custo na Peça (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                }
            )

            with st.expander("🗑️ Remover um componente desta ficha"):
                opcoes_rem = {f"ID #{r['ID_Ficha']} - {r['Componente']} ({r['Qtd_Usada']} {r['Unidade']})": int(r["ID_Ficha"]) for _, r in df_ficha.iterrows()}
                rem_esc = st.selectbox("Selecione o componente para remover:", list(opcoes_rem.keys()))
                if st.button("Remover Componente"):
                    cursor = conn.cursor()
                    cursor.execute(f"DELETE FROM ficha_tecnica WHERE id = {PH}", (opcoes_rem[rem_esc],))
                    conn.commit()
                    cursor.close()
                    st.success("Componente removido!")
                    st.rerun()

            st.write("")
            st.subheader("🔨 Registrar Produção (Baixa Automática de Materiais)")
            with st.container(border=True):
                p_col1, p_col2 = st.columns([1, 2])
                with p_col1:
                    qtd_produzir = st.number_input(
                        "Quantas peças você montou agora?",
                        min_value=1,
                        step=1,
                        value=1,
                        key="inp_qtd_produzir"
                    )
                    st.caption(f"Estoque atual pronto: **{prod_final['quantidade']:.0f} un** → passará para **{prod_final['quantidade'] + qtd_produzir:.0f} un**")
                    permitir_zerar = st.checkbox("Permitir baixar mesmo se algum material ficar zerado", value=False)

                with p_col2:
                    st.markdown("**Prévia de Consumo dos Materiais:**")
                    faltando = []
                    for _, comp in df_ficha.iterrows():
                        necessario = float(comp["Qtd_Usada"]) * qtd_produzir
                        disponivel = float(comp["Estoque_Atual"])
                        restante = disponivel - necessario
                        if restante < 0:
                            faltando.append(f"{comp['Componente']} (precisa {necessario:g}, tem {disponivel:g})")
                            st.markdown(
                                f"- ❌ **{comp['Componente']}**: vai usar `{necessario:g}` | disponível `{disponivel:g}` → <span class='badge-alerta'>Faltam {abs(restante):g}</span>",
                                unsafe_allow_html=True
                            )
                        else:
                            st.markdown(
                                f"- ✅ **{comp['Componente']}**: vai usar `{necessario:g}` | disponível `{disponivel:g}` → restará `{restante:g}`"
                            )

                st.write("")
                if faltando and not permitir_zerar:
                    st.warning("Estoque insuficiente para alguns materiais acima. Reponha em 'Materiais' ou marque a opção 'Permitir baixar mesmo se algum material ficar zerado'.")
                else:
                    if st.button("✅ Confirmar Produção e Baixar Materiais", key="btn_confirmar_producao"):
                        cursor = conn.cursor()
                        func_min = "GREATEST" if DB_TIPO == "postgres" else "MAX"
                        for _, comp in df_ficha.iterrows():
                            consumo_total = float(comp["Qtd_Usada"]) * qtd_produzir
                            cursor.execute(
                                f"UPDATE insumos SET quantidade = {func_min}(0, quantidade - {PH}) WHERE id = {PH}",
                                (consumo_total, int(comp["Insumo_ID"]))
                            )

                        cursor.execute(
                            f"UPDATE insumos SET quantidade = quantidade + {PH} WHERE id = {PH}",
                            (float(qtd_produzir), prod_final_id)
                        )
                        conn.commit()
                        cursor.close()
                        st.success(f"Produção registrada! +{qtd_produzir} un de '{prod_final['nome']}' adicionadas ao Catálogo e materiais descontados!")
                        st.rerun()

            st.write("")
            st.subheader("💲 Simulador de Preço & Margem")
            with st.container(border=True):
                sim1, sim2, sim3 = st.columns(3)
                custo_mao_obra = sim1.number_input("Mão de Obra / Montagem (R$):", min_value=0.0, value=15.0, step=2.5, format="%.2f")
                custo_total_producao = custo_materiais + custo_mao_obra

                preco_sugerido = sim2.number_input(
                    "Preço de Venda ao Cliente (R$):",
                    min_value=0.0,
                    value=float(round(custo_total_producao * 2.0, 2)) if custo_total_producao > 0 else 50.0,
                    step=5.0,
                    format="%.2f"
                )
                taxa_cartao_pct = sim3.number_input("Taxa Maquininha / Plataforma (%):", min_value=0.0, max_value=50.0, value=4.0, step=0.5, format="%.1f")

                valor_taxa = preco_sugerido * (taxa_cartao_pct / 100)
                lucro_liquido = preco_sugerido - custo_total_producao - valor_taxa
                margem_pct = ((lucro_liquido / preco_sugerido) * 100) if preco_sugerido > 0 else 0.0

                st.write("")
                col_p1, col_p2, col_p3, col_p4 = st.columns(4)
                col_p1.markdown(render_kpi("Custo Materiais", f"R$ {custo_materiais:,.2f}", "Insumos da receita", "🧱"), unsafe_allow_html=True)
                col_p2.markdown(render_kpi("Custo Total", f"R$ {custo_total_producao:,.2f}", "Materiais + Mão de obra", "🛠️"), unsafe_allow_html=True)
                col_p3.markdown(render_kpi("Lucro Líquido", f"R$ {lucro_liquido:,.2f}", f"Descontando taxa de R$ {valor_taxa:,.2f}", "💵", alerta=lucro_liquido <= 0), unsafe_allow_html=True)
                col_p4.markdown(render_kpi("Margem Líquida", f"{margem_pct:.1f}%", "Rentabilidade real", "📈", alerta=margem_pct < 25), unsafe_allow_html=True)

                st.write("")
                if st.button("💾 Salvar Custo de Produção deste Produto no Catálogo"):
                    cursor = conn.cursor()
                    cursor.execute(
                        f"UPDATE insumos SET custo_unitario = {PH} WHERE id = {PH}",
                        (float(custo_total_producao), prod_final_id)
                    )
                    conn.commit()
                    cursor.close()
                    st.success(f"Custo unitário de '{prod_final['nome']}' atualizado para R$ {custo_total_producao:,.2f} no Catálogo!")
                    st.rerun()

# ==============================================================================
# PÁGINA 4: MINHAS FINANÇAS
# ==============================================================================
elif menu == "💰 Finanças":
    st.markdown("""
        <div class="hero-banner">
            <span class="eyebrow">FLUXO DE CAIXA & RECEITAS</span>
            <h1>Minhas Finanças & Vendas</h1>
            <p>Registre vendas com baixa automática no catálogo e acompanhe indicadores de desempenho mensal.</p>
        </div>
    """, unsafe_allow_html=True)

    df_itens_venda = ler_tabela("SELECT id, nome, quantidade FROM insumos WHERE categoria = 'Arranjo / Produto Final' ORDER BY nome", conn)
    lista_produtos = ["Outro item (digitar manualmente)"] + [f"{r['id']} - {r['nome']} (Disp: {r['quantidade']:.0f})" for _, r in df_itens_venda.iterrows()]

    with st.expander("➕ Registrar Nova Venda", expanded=True):
        with st.form("form_venda", clear_on_submit=True):
            v1, v2 = st.columns([2, 1])
            item_escolhido = v1.selectbox("Produto Vendido (baixa automática no estoque):", lista_produtos)
            produto_manual = v2.text_input("Nome do produto (se 'Outro item'):")

            v3, v4, v5, v6 = st.columns(4)
            v_data = v3.date_input("Data", value=date.today(), format="DD/MM/YYYY")
            v_qtd = v4.number_input("Quantidade", min_value=1.0, step=1.0, value=1.0)
            v_valor = v5.number_input("Valor Total (R$)", min_value=0.0, step=5.0, format="%.2f")
            v_pagto = v6.selectbox("Pagamento", ["Pix", "Cartão de Crédito", "Cartão de Débito", "Dinheiro", "Link"])

            if st.form_submit_button("Confirmar Venda"):
                cursor = conn.cursor()
                insumo_id_salvo = None
                if item_escolhido == "Outro item (digitar manualmente)":
                    nome_final = produto_manual.strip()
                    if not nome_final:
                        st.error("Informe o nome do produto.")
                        st.stop()
                else:
                    insumo_id_salvo = int(item_escolhido.split(" - ")[0])
                    nome_final = item_escolhido.split(" - ")[1].split(" (Disp:")[0]
                    cursor.execute(f"UPDATE insumos SET quantidade = GREATEST(0, quantidade - {PH}) WHERE id = {PH}" if DB_TIPO == "postgres" else f"UPDATE insumos SET quantidade = MAX(0, quantidade - {PH}) WHERE id = {PH}", (float(v_qtd), insumo_id_salvo))

                cursor.execute(
                    f"INSERT INTO vendas (data_venda, produto, quantidade, valor_total, forma_pagamento, insumo_id) VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH})",
                    (v_data.strftime("%Y-%m-%d"), nome_final, float(v_qtd), float(v_valor), v_pagto, insumo_id_salvo)
                )
                conn.commit()
                cursor.close()
                st.success(f"Venda de '{nome_final}' registrada!")
                st.rerun()

    df_vendas = ler_tabela("SELECT id, data_venda, produto, quantidade, valor_total, forma_pagamento, insumo_id FROM vendas ORDER BY id DESC", conn)

    if df_vendas.empty:
        st.info("Nenhuma venda registrada ainda.")
    else:
        df_vendas["Mes_Ano"] = pd.to_datetime(df_vendas["data_venda"]).dt.strftime("%m/%Y")
        meses = sorted(df_vendas["Mes_Ano"].unique(), reverse=True)
        mes_sel = st.selectbox("Filtrar por Mês/Ano:", meses)
        df_mes = df_vendas[df_vendas["Mes_Ano"] == mes_sel].copy()

        m1, m2, m3 = st.columns(3)
        m1.markdown(render_kpi(f"Faturamento ({mes_sel})", f"R$ {df_mes['valor_total'].sum():,.2f}", "Total vendido no período", "💰"), unsafe_allow_html=True)
        m2.markdown(render_kpi("Ticket Médio", f"R$ {df_mes['valor_total'].mean():,.2f}", "Valor médio por venda", "🧾"), unsafe_allow_html=True)
        m3.markdown(render_kpi("Peças Vendidas", f"{df_mes['quantidade'].sum():.0f} un", "Volume total de saída", "📦"), unsafe_allow_html=True)

        st.write("")
        st.write("")
        g1, g2 = st.columns([2, 1])
        with g1:
            with st.container(border=True):
                st.subheader("📈 Vendas por Dia no Mês")
                vendas_dia = df_mes.groupby("data_venda", as_index=False)["valor_total"].sum()
                vendas_dia["Dia"] = pd.to_datetime(vendas_dia["data_venda"]).dt.strftime("%d/%m")
                fig_mes = px.bar(vendas_dia, x="Dia", y="valor_total", text_auto=".2s", color_discrete_sequence=["#4E5B40"])
                fig_mes.update_traces(marker_cornerradius=8)
                fig_mes.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis_title="",
                    yaxis_title="Valor (R$)",
                    height=280,
                    margin=dict(l=10, r=10, t=10, b=10),
                    yaxis=dict(gridcolor="#EFECE4")
                )
                st.plotly_chart(fig_mes, use_container_width=True)

        with g2:
            with st.container(border=True):
                st.subheader("💳 Por Pagamento")
                pagto_grp = df_mes.groupby("forma_pagamento", as_index=False)["valor_total"].sum()
                fig_pg_mes = px.pie(
                    pagto_grp,
                    names="forma_pagamento",
                    values="valor_total",
                    hole=0.5,
                    color_discrete_sequence=["#4E5B40", "#7D8F69", "#B85D43", "#C7B299", "#37412C"]
                )
                fig_pg_mes.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    height=280,
                    margin=dict(l=0, r=0, t=10, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=-0.2)
                )
                st.plotly_chart(fig_pg_mes, use_container_width=True)

        st.subheader("Histórico Detalhado do Mês")
        df_mes["Data"] = pd.to_datetime(df_mes["data_venda"]).dt.strftime("%d/%m/%Y")
        st.dataframe(
            df_mes[["id", "Data", "produto", "quantidade", "valor_total", "forma_pagamento"]].rename(
                columns={"id": "ID", "produto": "Produto", "quantidade": "Qtd", "valor_total": "Valor (R$)", "forma_pagamento": "Pagamento"}
            ),
            use_container_width=True,
            hide_index=True,
            column_config={"Valor (R$)": st.column_config.NumberColumn(format="R$ %.2f")}
        )

        st.write("")
        with st.expander("✏️ Corrigir ou Cancelar uma Venda Lançada"):
            opcoes_vendas = {
                f"ID #{r['id']} | {pd.to_datetime(r['data_venda']).strftime('%d/%m/%Y')} — {r['produto']} ({r['quantidade']:.0f} un) — R$ {r['valor_total']:,.2f}": r
                for _, r in df_mes.iterrows()
            }
            venda_escolhida_str = st.selectbox("Selecione a venda:", list(opcoes_vendas.keys()))
            v_sel = opcoes_vendas[venda_escolhida_str]

            col_edit, col_cancel = st.columns([2, 1])

            with col_edit:
                st.markdown("**Corrigir Dados da Venda**")
                with st.form("form_editar_venda"):
                    e_prod = st.text_input("Nome do Produto:", value=v_sel["produto"])
                    ec1, ec2, ec3 = st.columns(3)
                    e_data = ec1.date_input("Data:", value=pd.to_datetime(v_sel["data_venda"]).date(), format="DD/MM/YYYY")
                    e_qtd = ec2.number_input("Quantidade:", min_value=1.0, step=1.0, value=float(v_sel["quantidade"]))
                    e_val = ec3.number_input("Valor Total (R$):", min_value=0.0, step=5.0, value=float(v_sel["valor_total"]), format="%.2f")

                    formas_pagto = ["Pix", "Cartão de Crédito", "Cartão de Débito", "Dinheiro", "Link"]
                    idx_pag = formas_pagto.index(v_sel["forma_pagamento"]) if v_sel["forma_pagamento"] in formas_pagto else 0
                    e_pag = st.selectbox("Forma de Pagamento:", formas_pagto, index=idx_pag)

                    if st.form_submit_button("💾 Salvar Correção"):
                        cursor = conn.cursor()
                        if pd.notna(v_sel["insumo_id"]):
                            diferenca_qtd = float(e_qtd) - float(v_sel["quantidade"])
                            if diferenca_qtd != 0:
                                func_min = "GREATEST" if DB_TIPO == "postgres" else "MAX"
                                cursor.execute(
                                    f"UPDATE insumos SET quantidade = {func_min}(0, quantidade - {PH}) WHERE id = {PH}",
                                    (diferenca_qtd, int(v_sel["insumo_id"]))
                                )

                        cursor.execute(f"""
                            UPDATE vendas
                            SET data_venda = {PH}, produto = {PH}, quantidade = {PH}, valor_total = {PH}, forma_pagamento = {PH}
                            WHERE id = {PH}
                        """, (e_data.strftime("%Y-%m-%d"), e_prod.strip(), float(e_qtd), float(e_val), e_pag, int(v_sel["id"])))
                        conn.commit()
                        cursor.close()
                        st.success("Venda corrigida com sucesso!")
                        st.rerun()

            with col_cancel:
                st.markdown("**Cancelar Venda (Estorno)**")
                st.warning("Ao cancelar, o registro é apagado e a quantidade volta ao estoque.")
                if st.button("🗑️ Cancelar esta Venda", key="btn_cancelar_venda"):
                    cursor = conn.cursor()
                    if pd.notna(v_sel["insumo_id"]):
                        cursor.execute(
                            f"UPDATE insumos SET quantidade = quantidade + {PH} WHERE id = {PH}",
                            (float(v_sel["quantidade"]), int(v_sel["insumo_id"]))
                        )
                    cursor.execute(f"DELETE FROM vendas WHERE id = {PH}", (int(v_sel["id"]),))
                    conn.commit()
                    cursor.close()
                    st.success("Venda cancelada e estoque estornado!")
                    st.rerun()

# ==============================================================================
# PÁGINA 5: MEUS EVENTOS
# ==============================================================================
elif menu == "📅 Eventos":
    st.markdown("""
        <div class="hero-banner">
            <span class="eyebrow">AGENDA & EXPOSIÇÕES</span>
            <h1>Calendário de Eventos & Feiras</h1>
            <p>Organize exposições, feiras criativas e datas de entrega com contagem regressiva.</p>
        </div>
    """, unsafe_allow_html=True)

    with st.expander("➕ Agendar Nova Data", expanded=True):
        with st.form("form_evento", clear_on_submit=True):
            e1, e2, e3 = st.columns([2, 1, 2])
            ev_nome = e1.text_input("Nome do Evento / Feira")
            ev_data = e2.date_input("Data", value=date.today(), format="DD/MM/YYYY")
            ev_local = e3.text_input("Local / Endereço")
            ev_obs = st.text_input("Observações (horário, taxa, itens para levar)")

            if st.form_submit_button("Salvar no Calendário"):
                if ev_nome.strip() == "":
                    st.error("Digite o nome do evento.")
                else:
                    cursor = conn.cursor()
                    cursor.execute(
                        f"INSERT INTO eventos (nome_evento, data_evento, local_evento, observacoes) VALUES ({PH}, {PH}, {PH}, {PH})",
                        (ev_nome.strip(), ev_data.strftime("%Y-%m-%d"), ev_local.strip(), ev_obs.strip())
                    )
                    conn.commit()
                    cursor.close()
                    st.success("Evento agendado!")
                    st.rerun()

    df_ev = ler_tabela("SELECT id, nome_evento, data_evento, local_evento, observacoes FROM eventos ORDER BY data_evento ASC", conn)

    if df_ev.empty:
        st.info("Nenhum evento marcado ainda.")
    else:
        df_ev["Data_dt"] = pd.to_datetime(df_ev["data_evento"]).dt.date
        hoje = date.today()
        proximos = df_ev[df_ev["Data_dt"] >= hoje]

        st.subheader("🗓️ Próximos Compromissos")
        if proximos.empty:
            st.info("Nenhum evento futuro cadastrado.")
        else:
            cols_ev = st.columns(2)
            for idx, (_, row) in enumerate(proximos.iterrows()):
                dias = (row["Data_dt"] - hoje).days
                badge_txt = "É HOJE!" if dias == 0 else ("Falta 1 dia" if dias == 1 else f"Faltam {dias} dias")
                obs_html = f"<div style='margin-top:8px; font-size:13px; color:#686D61;'>📝 {row['observacoes']}</div>" if row["observacoes"] else ""
                with cols_ev[idx % 2]:
                    st.markdown(f"""
                        <div class='botanic-card'>
                            <span class='badge-verde'>{row['Data_dt'].strftime('%d/%m/%Y')} • {badge_txt}</span>
                            <h3 style='margin: 10px 0 4px 0; font-size:1.5rem;'>{row['nome_evento']}</h3>
                            <p style='margin: 0; color: #363B30; font-size:14px;'>📍 {row['local_evento'] or 'Local a definir'}</p>
                            {obs_html}
                        </div>
                    """, unsafe_allow_html=True)

# ==============================================================================
# PÁGINA 6: MEUS FORNECEDORES
# ==============================================================================
elif menu == "🤝 Fornecedores":
    st.markdown("""
        <div class="hero-banner">
            <span class="eyebrow">PARCEIROS & COMPRAS</span>
            <h1>Meus Fornecedores</h1>
            <p>Contatos diretos de viveiros, ceramistas, substratos e embalagens com acesso rápido ao WhatsApp.</p>
        </div>
    """, unsafe_allow_html=True)

    with st.expander("➕ Cadastrar Novo Fornecedor", expanded=False):
        with st.form("form_fornecedor", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            f_nome = c1.text_input("Nome do Fornecedor")
            f_telefone = c2.text_input("WhatsApp / Telefone (com DDD)")
            f_produto = c3.text_input("Tipo de Produto")

            if st.form_submit_button("Salvar Fornecedor"):
                if f_nome.strip() == "":
                    st.error("Informe o nome do fornecedor.")
                else:
                    cursor = conn.cursor()
                    cursor.execute(
                        f"INSERT INTO fornecedores (nome, telefone, tipo_produto) VALUES ({PH}, {PH}, {PH})",
                        (f_nome.strip(), f_telefone.strip(), f_produto.strip())
                    )
                    conn.commit()
                    cursor.close()
                    st.success("Fornecedor cadastrado!")
                    st.rerun()

    df_forn = ler_tabela("SELECT id, nome, telefone, tipo_produto FROM fornecedores ORDER BY nome", conn)

    if df_forn.empty:
        st.info("Nenhum fornecedor cadastrado ainda.")
    else:
        cols_f = st.columns(3)
        for idx, row in df_forn.iterrows():
            numeros_zap = re.sub(r"\D", "", row["telefone"])
            link_zap = f"https://wa.me/55{numeros_zap}" if len(numeros_zap) >= 10 else ""
            botao_zap = f"<a href='{link_zap}' target='_blank' style='display:inline-block; margin-top:14px; background:#4E5B40; color:white; padding:8px 16px; border-radius:10px; text-decoration:none; font-size:13px; font-weight:600; box-shadow: 0 3px 10px rgba(78,91,64,0.2);'>💬 Chamar no WhatsApp</a>" if link_zap else ""

            with cols_f[idx % 3]:
                st.markdown(f"""
                    <div class='botanic-card'>
                        <span class='badge-verde'>{row['tipo_produto'] or 'Geral'}</span>
                        <h3 style='margin: 12px 0 4px 0; font-size:1.45rem;'>{row['nome']}</h3>
                        <p style='margin: 0; color: #686D61; font-size:14px;'>📞 {row['telefone'] or 'Sem telefone'}</p>
                        {botao_zap}
                    </div>
                """, unsafe_allow_html=True)

# ==============================================================================
# PÁGINA 7: GERENCIAMENTO DE USUÁRIOS (APENAS LOGADO)
# ==============================================================================
elif menu == "🔐 Usuários":
    renderizar_gerenciamento_usuarios()

conn.close()
