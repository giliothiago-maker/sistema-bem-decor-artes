import os
import re
import sqlite3
import base64
from datetime import datetime, date
import pandas as pd
import streamlit as st

try:
    import psycopg2
except ImportError:
    psycopg2 = None

# 1. Configuração da página
st.set_page_config(
    page_title="Bem Decor Artes | Ateliê Digital",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

from auth import verificar_login
if not verificar_login():
    st.stop()

PASTA_FOTOS = "fotos"
os.makedirs(PASTA_FOTOS, exist_ok=True)

# 2. CSS Personalizado para visual moderno
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    h1, h2, h3, .titulo-marca {
        font-family: 'Cormorant Garamond', serif !important;
        color: #2D312A;
    }

    div[data-testid="stMetric"] {
        background-color: #FAF8F5;
        border: 1px solid #E6DFD7;
        border-left: 5px solid #556147;
        padding: 16px 20px;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(45, 49, 42, 0.04);
    }

    div.stButton > button, div.stFormSubmitButton > button {
        background-color: #556147;
        color: #FFFFFF;
        border-radius: 8px;
        border: none;
        padding: 0.5rem 1.2rem;
        font-weight: 500;
        transition: all 0.2s ease;
    }
    div.stButton > button:hover, div.stFormSubmitButton > button:hover {
        background-color: #3F4934;
        box-shadow: 0 4px 12px rgba(85, 97, 71, 0.25);
        color: #FFFFFF;
    }

    .botanic-card {
        background-color: #FAF8F5;
        border: 1px solid #E6DFD7;
        border-radius: 14px;
        padding: 18px;
        margin-bottom: 14px;
        box-shadow: 0 3px 10px rgba(0,0,0,0.03);
    }
    .badge-verde {
        background-color: #E8EDE4;
        color: #3F4934;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
    }
    .badge-alerta {
        background-color: #F9E6E2;
        color: #9E3B2B;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
    }
    </style>
""", unsafe_allow_html=True)

# 3. Banco de Dados (Supabase PostgreSQL na nuvem ou SQLite local)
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

# 4. BARRA LATERAL (SIDEBAR)
with st.sidebar:
    col_l1, col_l2, col_l3 = st.columns([1, 3, 1])
    with col_l2:
        if os.path.exists("logo.jpg"):
            st.image("logo.jpg", use_container_width=True)
        elif os.path.exists("logo.png"):
            st.image("logo.png", use_container_width=True)

    st.markdown("<h2 style='text-align: center; margin-bottom: 0;'>BEM DECOR ARTES</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #556147; font-size: 12px; letter-spacing: 2px;'>DECORAÇÃO NATURAL</p>", unsafe_allow_html=True)
    st.divider()

    menu = st.radio(
        "NAVEGAÇÃO",
        ["🌿 Estoque & Catálogo", "🛠️ Engenharia de Produto", "💰 Minhas Finanças", "📅 Meus Eventos", "🤝 Meus Fornecedores"],
        label_visibility="collapsed"
    )

    st.divider()
    df_ev_side = ler_tabela("SELECT nome_evento, data_evento FROM eventos ORDER BY data_evento ASC", conn)
    if not df_ev_side.empty:
        df_ev_side["dt"] = pd.to_datetime(df_ev_side["data_evento"]).dt.date
        futuros_side = df_ev_side[df_ev_side["dt"] >= date.today()]
        if not futuros_side.empty:
            prox = futuros_side.iloc[0]
            st.caption("PRÓXIMO EVENTO")
            st.markdown(f"**{prox['nome_evento']}**\n\n🗓️ {prox['dt'].strftime('%d/%m/%Y')}")
            st.divider()

    st.caption(f"👤 Olá, {st.session_state.usuario_nome}")
    if st.button("🚪 Sair do Sistema", use_container_width=True):
        st.session_state.logado = False
        st.session_state.usuario_nome = ""
        st.rerun()

# ==============================================================================
# PÁGINA 1: ESTOQUE & CATÁLOGO VISUAL
# ==============================================================================
if menu == "🌿 Estoque & Catálogo":
    st.markdown("<h1>🌿 Estoque & Catálogo do Ateliê</h1>", unsafe_allow_html=True)
    st.caption("Gerencie seus arranjos prontos, vasos, mudas e insumos com visualização fotográfica.")

    df_est = ler_tabela(
        "SELECT id AS \"ID\", foto AS \"Foto\", nome AS \"Item\", categoria AS \"Categoria\", quantidade AS \"Qtd\", unidade AS \"Unidade\", custo_unitario AS \"Custo\" FROM insumos ORDER BY id DESC",
        conn
    )

    k1, k2, k3 = st.columns(3)
    total_itens = len(df_est)
    capital_estoque = (df_est["Qtd"] * df_est["Custo"]).sum() if not df_est.empty else 0.0
    estoque_baixo = len(df_est[df_est["Qtd"] <= 2]) if not df_est.empty else 0

    k1.metric("Itens Cadastrados", f"{total_itens}")
    k2.metric("Capital em Estoque", f"R$ {capital_estoque:,.2f}")
    k3.metric("Alerta Estoque Baixo (≤ 2)", f"{estoque_baixo} itens")

    st.write("")

    with st.expander("➕ Cadastrar Novo Produto ou Insumo", expanded=False):
        with st.form("form_cadastro", clear_on_submit=True):
            col1, col2, col3 = st.columns(3)
            nome = col1.text_input("Nome do Item (ex: Kokedama Jiboia)")
            categoria = col2.selectbox("Categoria", ["Arranjo / Produto Final", "Vaso", "Muda / Planta", "Substrato / Pedra", "Embalagem / Decoração"])
            unidade = col3.selectbox("Unidade", ["Unidade (un)", "Gramas (g)", "Litros (L)", "Pacote"])

            col4, col5, col6 = st.columns(3)
            quantidade = col4.number_input("Quantidade", min_value=0.0, step=1.0)
            custo = col5.number_input("Custo Unitário (R$)", min_value=0.0, step=0.50, format="%.2f")
            foto_upload = col6.file_uploader("Foto do Produto", type=["png", "jpg", "jpeg", "webp"])

            if st.form_submit_button("Salvar no Estoque"):
                if nome.strip() == "":
                    st.error("Digite o nome do item.")
                else:
                    foto_b64 = salvar_imagem_banco(foto_upload)
                    cursor = conn.cursor()
                    cursor.execute(
                        f"INSERT INTO insumos (nome, categoria, unidade, quantidade, custo_unitario, foto) VALUES ({PH}, {PH}, {PH}, {PH}, {PH}, {PH})",
                        (nome.strip(), categoria, unidade, float(quantidade), float(custo), foto_b64)
                    )
                    conn.commit()
                    cursor.close()
                    st.success(f"'{nome}' adicionado ao catálogo!")
                    st.rerun()

    if df_est.empty:
        st.info("Seu catálogo está vazio. Clique acima para cadastrar seu primeiro produto!")
    else:
        modo_visao = st.radio("Modo de Visualização:", ["🖼️ Vitrine Visual (Cards)", "📋 Tabela Detalhada"], horizontal=True)

        if modo_visao == "🖼️ Vitrine Visual (Cards)":
            cols = st.columns(3)
            for idx, row in df_est.iterrows():
                with cols[idx % 3]:
                    with st.container(border=True):
                        src_img = obter_src_imagem(row["Foto"])
                        if src_img:
                            st.image(src_img, use_container_width=True)
                        else:
                            st.markdown(
                                "<div style='height:180px; background:#F2EFE9; border-radius:8px; display:flex; align-items:center; justify-content:center; color:#8A857C;'>Sem foto cadastrada</div>",
                                unsafe_allow_html=True
                            )
                        st.markdown(f"### {row['Item']}")
                        badge = f"<span class='badge-alerta'>Estoque baixo: {row['Qtd']:.0f}</span>" if row["Qtd"] <= 2 else f"<span class='badge-verde'>Em estoque: {row['Qtd']:.0f} {row['Unidade']}</span>"
                        st.markdown(f"{badge} • **{row['Categoria']}**", unsafe_allow_html=True)
                        st.markdown(f"Custo unitário: **R$ {row['Custo']:,.2f}**")
        else:
            df_tab = df_est.copy()
            df_tab["Total (R$)"] = df_tab["Qtd"] * df_tab["Custo"]
            df_tab["Foto"] = df_tab["Foto"].apply(obter_src_imagem)
            st.dataframe(
                df_tab,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Foto": st.column_config.ImageColumn("Foto", width="small"),
                    "Custo": st.column_config.NumberColumn("Custo Unit.", format="R$ %.2f"),
                    "Total (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                }
            )

        with st.expander("⚙️ Atualizar Quantidade ou Foto de Item Existente"):
            c_sel, c_act = st.columns([1, 2])
            with c_sel:
                opcoes = {f"{r['ID']} - {r['Item']}": r for _, r in df_est.iterrows()}
                esc = st.selectbox("Escolha o item:", list(opcoes.keys()))
                item_sel = opcoes[esc]

            with c_act:
                nova_qtd = st.number_input("Nova Quantidade em Estoque:", min_value=0.0, value=float(item_sel["Qtd"]), step=1.0)
                nova_foto = st.file_uploader("Trocar/Adicionar Foto:", type=["png", "jpg", "jpeg", "webp"], key="upd_f")
                if st.button("Atualizar Item"):
                    cursor = conn.cursor()
                    if nova_foto is not None:
                        foto_b64 = salvar_imagem_banco(nova_foto)
                        cursor.execute(f"UPDATE insumos SET quantidade = {PH}, foto = {PH} WHERE id = {PH}", (float(nova_qtd), foto_b64, int(item_sel["ID"])))
                    else:
                        cursor.execute(f"UPDATE insumos SET quantidade = {PH} WHERE id = {PH}", (float(nova_qtd), int(item_sel["ID"])))
                    conn.commit()
                    cursor.close()
                    st.success("Item atualizado!")
                    st.rerun()

# ==============================================================================
# PÁGINA 2: ENGENHARIA DE PRODUTO (FICHA TÉCNICA & CUSTOS)
# ==============================================================================
elif menu == "🛠️ Engenharia de Produto":
    st.markdown("<h1>🛠️ Engenharia de Produto & Ficha Técnica</h1>", unsafe_allow_html=True)
    st.caption("Monte a composição de cada arranjo ou kokedama cadastrando componentes novos na hora ou puxando itens já existentes.")

    df_insumos_all = ler_tabela("SELECT id, nome, categoria, unidade, custo_unitario FROM insumos ORDER BY nome", conn)

    with st.expander("✨ Criar Novo Produto Final (ex: Kokedama Jiboia)", expanded=df_insumos_all.empty):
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
                    st.success(f"Produto '{novo_pf_nome}' criado! Selecione-o abaixo para montar a receita.")
                    st.rerun()

    if not df_insumos_all.empty:
        df_finais = df_insumos_all[df_insumos_all["categoria"] == "Arranjo / Produto Final"]
        if df_finais.empty:
            df_finais = df_insumos_all

        opcoes_finais = {f"{r['id']} - {r['nome']}": r for _, r in df_finais.iterrows()}
        prod_escolhido_str = st.selectbox("Selecione o Produto Final para gerenciar a receita:", list(opcoes_finais.keys()))
        prod_final = opcoes_finais[prod_escolhido_str]
        prod_final_id = int(prod_final["id"])

        st.divider()

        df_ficha = ler_tabela(f"""
            SELECT 
                ft.id AS "ID_Ficha",
                i.nome AS "Componente",
                i.categoria AS "Categoria",
                ft.quantidade_usada AS "Qtd_Usada",
                i.unidade AS "Unidade",
                i.custo_unitario AS "Custo_Unit",
                (ft.quantidade_usada * i.custo_unitario) AS "Subtotal"
            FROM ficha_tecnica ft
            JOIN insumos i ON ft.insumo_id = i.id
            WHERE ft.produto_final_id = {prod_final_id}
            ORDER BY ft.id ASC
        """, conn)

        custo_total_producao = df_ficha["Subtotal"].sum() if not df_ficha.empty else 0.0

        with st.expander("➕ Adicionar Componente / Insumo na Receita", expanded=True):
            tab_novo_comp, tab_existente_comp = st.tabs(["🆕 Cadastrar Novo Componente na Hora", "📦 Usar Componente já Cadastrado"])

            with tab_novo_comp:
                with st.form("form_novo_componente_ficha", clear_on_submit=True):
                    nc1, nc2, nc3 = st.columns([2, 1, 1])
                    comp_nome = nc1.text_input("Nome do Componente (ex: Terra Vegetal, Vaso P, Embalagem):")
                    comp_cat
