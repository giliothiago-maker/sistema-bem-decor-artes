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
                    comp_cat = nc2.selectbox("Categoria:", ["Vaso", "Muda / Planta", "Substrato / Pedra", "Embalagem / Decoração"])
                    comp_unid = nc3.selectbox("Unidade:", ["Unidade (un)", "Gramas (g)", "Litros (L)", "Pacote"])

                    nc4, nc5, nc6 = st.columns(3)
                    comp_custo_unit = nc4.number_input("Custo Unitário do Insumo (R$):", min_value=0.0, step=0.10, format="%.2f")
                    comp_qtd_usada = nc5.number_input("Quantidade Usada nesta Peça:", min_value=0.01, step=0.5, value=1.0, format="%.2f")
                    comp_qtd_estoque = nc6.number_input("Qtd Comprada p/ Estoque (opcional):", min_value=0.0, step=1.0, value=0.0)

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
                            st.success(f"'{comp_nome}' cadastrado e incluído na receita de '{prod_final['nome']}'!")
                            st.rerun()

            with tab_existente_comp:
                df_componentes_disp = df_insumos_all[df_insumos_all["id"] != prod_final_id]
                if df_componentes_disp.empty:
                    st.info("Nenhum outro item cadastrado ainda. Use a aba ao lado para criar o primeiro componente.")
                else:
                    with st.form("form_add_componente", clear_on_submit=True):
                        c1, c2, c3 = st.columns([2, 1, 1])
                        opcoes_comp = {
                            f"{r['id']} - {r['nome']} (R$ {r['custo_unitario']:,.2f} / {r['unidade']})": r
                            for _, r in df_componentes_disp.iterrows()
                        }
                        comp_str = c1.selectbox("Componente já cadastrado:", list(opcoes_comp.keys()))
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
                            st.success(f"'{comp_sel['nome']}' adicionado à composição de '{prod_final['nome']}'!")
                            st.rerun()

        st.subheader(f"📋 Composição de Custos: {prod_final['nome']}")

        if df_ficha.empty:
            st.info("Nenhum componente adicionado ainda. Use o formulário acima para montar a lista de materiais desta peça.")
        else:
            st.dataframe(
                df_ficha[["ID_Ficha", "Componente", "Categoria", "Qtd_Usada", "Unidade", "Custo_Unit", "Subtotal"]].rename(
                    columns={
                        "ID_Ficha": "ID",
                        "Qtd_Usada": "Qtd Usada",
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

            st.divider()

            st.subheader("💲 Formação de Preço & Margem")
            col_p1, col_p2, col_p3, col_p4 = st.columns(4)

            col_p1.metric("Custo Total de Produção", f"R$ {custo_total_producao:,.2f}")
            preco_sugerido = col_p2.number_input(
                "Preço de Venda Pretendido (R$):",
                min_value=0.0,
                value=float(round(custo_total_producao * 2.5, 2)) if custo_total_producao > 0 else 50.0,
                step=5.0,
                format="%.2f"
            )
            lucro_liquido = preco_sugerido - custo_total_producao
            margem_pct = ((lucro_liquido / preco_sugerido) * 100) if preco_sugerido > 0 else 0.0

            col_p3.metric("Lucro Líquido por Peça", f"R$ {lucro_liquido:,.2f}")
            col_p4.metric("Margem de Lucro", f"{margem_pct:.1f}%")

            st.write("")
            if st.button("💾 Atualizar Custo Unitário deste Produto no Estoque"):
                cursor = conn.cursor()
                cursor.execute(
                    f"UPDATE insumos SET custo_unitario = {PH} WHERE id = {PH}",
                    (float(custo_total_producao), prod_final_id)
                )
                conn.commit()
                cursor.close()
                st.success(f"Custo unitário de '{prod_final['nome']}' atualizado para R$ {custo_total_producao:,.2f} no Estoque!")
                st.rerun()

# ==============================================================================
# PÁGINA 3: MINHAS FINANÇAS (COM CORREÇÃO E CANCELAMENTO DE VENDA)
# ==============================================================================
elif menu == "💰 Minhas Finanças":
    st.markdown("<h1>💰 Minhas Finanças & Vendas</h1>", unsafe_allow_html=True)
    st.caption("Acompanhe o faturamento mensal, registre vendas e corrija ou cancele lançamentos com estorno automático.")

    df_itens_venda = ler_tabela("SELECT id, nome, quantidade FROM insumos ORDER BY nome", conn)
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
        m1.metric(f"Faturamento ({mes_sel})", f"R$ {df_mes['valor_total'].sum():,.2f}")
        m2.metric("Ticket Médio", f"R$ {df_mes['valor_total'].mean():,.2f}")
        m3.metric("Peças Vendidas", f"{df_mes['quantidade'].sum():.0f}")

        st.write("")
        g1, g2 = st.columns([2, 1])
        with g1:
            st.subheader("📈 Vendas por Dia no Mês")
            vendas_dia = df_mes.groupby("data_venda")["valor_total"].sum()
            st.bar_chart(vendas_dia, color="#556147")

        with g2:
            st.subheader("💳 Por Forma de Pagamento")
            pagto_grp = df_mes.groupby("forma_pagamento")["valor_total"].sum().reset_index()
            st.dataframe(pagto_grp, use_container_width=True, hide_index=True, column_config={"valor_total": st.column_config.NumberColumn("Total", format="R$ %.2f")})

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
            venda_escolhida_str = st.selectbox("Selecione a venda que deseja alterar ou cancelar:", list(opcoes_vendas.keys()))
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
                st.warning("Ao cancelar, o registro é apagado e a quantidade volta ao estoque automaticamente.")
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
# PÁGINA 4: MEUS EVENTOS
# ==============================================================================
elif menu == "📅 Meus Eventos":
    st.markdown("<h1>📅 Calendário de Eventos & Feiras</h1>", unsafe_allow_html=True)
    st.caption("Organize suas datas de exposição, feiras de artesanato e entregas especiais.")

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
            for _, row in proximos.iterrows():
                dias = (row["Data_dt"] - hoje).days
                badge_txt = "É HOJE!" if dias == 0 else ("Falta 1 dia" if dias == 1 else f"Faltam {dias} dias")
                obs_html = f"<br><small style='color:#666;'>📝 {row['observacoes']}</small>" if row["observacoes"] else ""
                st.markdown(f"""
                    <div class='botanic-card'>
                        <span class='badge-verde'>{row['Data_dt'].strftime('%d/%m/%Y')} • {badge_txt}</span>
                        <h3 style='margin: 8px 0 4px 0;'>{row['nome_evento']}</h3>
                        <p style='margin: 0; color: #4A4E47;'>📍 {row['local_evento'] or 'Local a definir'}</p>
                        {obs_html}
                    </div>
                """, unsafe_allow_html=True)

# ==============================================================================
# PÁGINA 5: MEUS FORNECEDORES
# ==============================================================================
elif menu == "🤝 Meus Fornecedores":
    st.markdown("<h1>🤝 Meus Fornecedores</h1>", unsafe_allow_html=True)
    st.caption("Base de contatos de viveiros, ceramistas, substratos e embalagens.")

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
            botao_zap = f"<a href='{link_zap}' target='_blank' style='display:inline-block; margin-top:10px; background:#556147; color:white; padding:6px 12px; border-radius:6px; text-decoration:none; font-size:13px;'>💬 Chamar no WhatsApp</a>" if link_zap else ""

            with cols_f[idx % 3]:
                st.markdown(f"""
                    <div class='botanic-card'>
                        <span class='badge-verde'>{row['tipo_produto'] or 'Geral'}</span>
                        <h3 style='margin: 8px 0 4px 0;'>{row['nome']}</h3>
                        <p style='margin: 0; color: #4A4E47;'>📞 {row['telefone'] or 'Sem telefone'}</p>
                        {botao_zap}
                    </div>
                """, unsafe_allow_html=True)

conn.close()
