import os
import re
import sqlite3
import base64
from datetime import datetime, date
import pandas as pd
import streamlit as st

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

# 3. Banco de Dados SQLite
def conectar_banco():
    conn = sqlite3.connect("plantas.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS insumos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            categoria TEXT NOT NULL,
            unidade TEXT NOT NULL,
            quantidade REAL NOT NULL,
            custo_unitario REAL NOT NULL,
            foto TEXT
        )
    """)
    cursor.execute("PRAGMA table_info(insumos)")
    if "foto" not in [col[1] for col in cursor.fetchall()]:
        cursor.execute("ALTER TABLE insumos ADD COLUMN foto TEXT")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fornecedores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            telefone TEXT NOT NULL,
            tipo_produto TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS eventos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_evento TEXT NOT NULL,
            data_evento TEXT NOT NULL,
            local_evento TEXT,
            observacoes TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vendas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_venda TEXT NOT NULL,
            produto TEXT NOT NULL,
            quantidade REAL NOT NULL,
            valor_total REAL NOT NULL,
            forma_pagamento TEXT,
            insumo_id INTEGER
        )
    """)
    # Garante que bancos antigos recebam a coluna insumo_id para estorno automático
    cursor.execute("PRAGMA table_info(vendas)")
    if "insumo_id" not in [col[1] for col in cursor.fetchall()]:
        cursor.execute("ALTER TABLE vendas ADD COLUMN insumo_id INTEGER")

    conn.commit()
    return conn

def salvar_imagem(arquivo_upload):
    if arquivo_upload is None:
        return None
    extensao = os.path.splitext(arquivo_upload.name)[1]
    nome_arquivo = f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}{extensao}"
    caminho = os.path.join(PASTA_FOTOS, nome_arquivo)
    with open(caminho, "wb") as f:
        f.write(arquivo_upload.getbuffer())
    return caminho

def imagem_para_base64(caminho):
    if not caminho or not os.path.exists(caminho):
        return None
    extensao = os.path.splitext(caminho)[1].lower().replace(".", "")
    if extensao == "jpg":
        extensao = "jpeg"
    with open(caminho, "rb") as f:
        dados = base64.b64encode(f.read()).decode()
    return f"data:image/{extensao};base64,{dados}"

conn = conectar_banco()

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
        ["🌿 Estoque & Catálogo", "💰 Minhas Finanças", "📅 Meus Eventos", "🤝 Meus Fornecedores"],
        label_visibility="collapsed"
    )

    st.divider()
    df_ev_side = pd.read_sql_query("SELECT nome_evento, data_evento FROM eventos ORDER BY data_evento ASC", conn)
    if not df_ev_side.empty:
        df_ev_side["dt"] = pd.to_datetime(df_ev_side["data_evento"]).dt.date
        futuros_side = df_ev_side[df_ev_side["dt"] >= date.today()]
        if not futuros_side.empty:
            prox = futuros_side.iloc[0]
            st.caption("PRÓXIMO EVENTO")
            st.markdown(f"**{prox['nome_evento']}**\n\n🗓️ {prox['dt'].strftime('%d/%m/%Y')}")

# ==============================================================================
# PÁGINA 1: ESTOQUE & CATÁLOGO VISUAL
# ==============================================================================
if menu == "🌿 Estoque & Catálogo":
    st.markdown("<h1>🌿 Estoque & Catálogo do Ateliê</h1>", unsafe_allow_html=True)
    st.caption("Gerencie seus arranjos prontos, vasos, mudas e insumos com visualização fotográfica.")

    df_est = pd.read_sql_query(
        "SELECT id AS ID, foto AS Foto, nome AS Item, categoria AS Categoria, quantidade AS Qtd, unidade AS Unidade, custo_unitario AS Custo FROM insumos ORDER BY id DESC",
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
                    caminho_foto = salvar_imagem(foto_upload)
                    cursor = conn.cursor()
                    cursor.execute(
                        "INSERT INTO insumos (nome, categoria, unidade, quantidade, custo_unitario, foto) VALUES (?, ?, ?, ?, ?, ?)",
                        (nome.strip(), categoria, unidade, quantidade, custo, caminho_foto)
                    )
                    conn.commit()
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
                        if row["Foto"] and os.path.exists(row["Foto"]):
                            st.image(row["Foto"], use_container_width=True)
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
            df_tab["Foto"] = df_tab["Foto"].apply(imagem_para_base64)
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
                        cam = salvar_imagem(nova_foto)
                        cursor.execute("UPDATE insumos SET quantidade = ?, foto = ? WHERE id = ?", (nova_qtd, cam, int(item_sel["ID"])))
                    else:
                        cursor.execute("UPDATE insumos SET quantidade = ? WHERE id = ?", (nova_qtd, int(item_sel["ID"])))
                    conn.commit()
                    st.success("Item atualizado!")
                    st.rerun()

# ==============================================================================
# PÁGINA 2: MINHAS FINANÇAS (COM CORREÇÃO E CANCELAMENTO DE VENDA)
# ==============================================================================
elif menu == "💰 Minhas Finanças":
    st.markdown("<h1>💰 Minhas Finanças & Vendas</h1>", unsafe_allow_html=True)
    st.caption("Acompanhe o faturamento mensal, registre vendas e corrija ou cancele lançamentos com estorno automático.")

    df_itens_venda = pd.read_sql_query("SELECT id, nome, quantidade FROM insumos ORDER BY nome", conn)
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
                    cursor.execute("UPDATE insumos SET quantidade = MAX(0, quantidade - ?) WHERE id = ?", (v_qtd, insumo_id_salvo))

                cursor.execute(
                    "INSERT INTO vendas (data_venda, produto, quantidade, valor_total, forma_pagamento, insumo_id) VALUES (?, ?, ?, ?, ?, ?)",
                    (v_data.strftime("%Y-%m-%d"), nome_final, v_qtd, v_valor, v_pagto, insumo_id_salvo)
                )
                conn.commit()
                st.success(f"Venda de '{nome_final}' registrada!")
                st.rerun()

    df_vendas = pd.read_sql_query("SELECT id, data_venda, produto, quantidade, valor_total, forma_pagamento, insumo_id FROM vendas ORDER BY id DESC", conn)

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

        # --- SEÇÃO PARA CORRIGIR OU CANCELAR UMA VENDA ---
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
                            diferenca_qtd = e_qtd - float(v_sel["quantidade"])
                            if diferenca_qtd != 0:
                                cursor.execute(
                                    "UPDATE insumos SET quantidade = MAX(0, quantidade - ?) WHERE id = ?",
                                    (diferenca_qtd, int(v_sel["insumo_id"]))
                                )

                        cursor.execute("""
                            UPDATE vendas
                            SET data_venda = ?, produto = ?, quantidade = ?, valor_total = ?, forma_pagamento = ?
                            WHERE id = ?
                        """, (e_data.strftime("%Y-%m-%d"), e_prod.strip(), e_qtd, e_val, e_pag, int(v_sel["id"])))
                        conn.commit()
                        st.success("Venda corrigida com sucesso!")
                        st.rerun()

            with col_cancel:
                st.markdown("**Cancelar Venda (Estorno)**")
                st.warning("Ao cancelar, o registro é apagado e a quantidade volta ao estoque automaticamente.")
                if st.button("🗑️ Cancelar esta Venda", key="btn_cancelar_venda"):
                    cursor = conn.cursor()
                    if pd.notna(v_sel["insumo_id"]):
                        cursor.execute(
                            "UPDATE insumos SET quantidade = quantidade + ? WHERE id = ?",
                            (float(v_sel["quantidade"]), int(v_sel["insumo_id"]))
                        )
                    cursor.execute("DELETE FROM vendas WHERE id = ?", (int(v_sel["id"]),))
                    conn.commit()
                    st.success("Venda cancelada e estoque estornado!")
                    st.rerun()

# ==============================================================================
# PÁGINA 3: MEUS EVENTOS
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
                        "INSERT INTO eventos (nome_evento, data_evento, local_evento, observacoes) VALUES (?, ?, ?, ?)",
                        (ev_nome.strip(), ev_data.strftime("%Y-%m-%d"), ev_local.strip(), ev_obs.strip())
                    )
                    conn.commit()
                    st.success("Evento agendado!")
                    st.rerun()

    df_ev = pd.read_sql_query("SELECT id, nome_evento, data_evento, local_evento, observacoes FROM eventos ORDER BY data_evento ASC", conn)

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
# PÁGINA 4: MEUS FORNECEDORES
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
                    "INSERT INTO fornecedores (nome, telefone, tipo_produto) VALUES (?, ?, ?)",
                    (f_nome.strip(), f_telefone.strip(), f_produto.strip())
                )
                conn.commit()
                st.success("Fornecedor cadastrado!")
                st.rerun()

    df_forn = pd.read_sql_query("SELECT id, nome, telefone, tipo_produto FROM fornecedores ORDER BY nome", conn)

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