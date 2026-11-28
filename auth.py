import os
import sqlite3
import hashlib
import streamlit as st

try:
    import psycopg2
except ImportError:
    psycopg2 = None

def conectar_auth():
    try:
        if "DB_HOST" in st.secrets and psycopg2 is not None:
            conn = psycopg2.connect(
                host=st.secrets["DB_HOST"],
                port=st.secrets.get("DB_PORT", "6543"),
                dbname=st.secrets.get("DB_NAME", "postgres"),
                user=st.secrets["DB_USER"],
                password=st.secrets["DB_PASSWORD"],
                sslmode="require"
            )
            return conn, "postgres"
        elif "DATABASE_URL" in st.secrets and psycopg2 is not None:
            return psycopg2.connect(st.secrets["DATABASE_URL"]), "postgres"
    except Exception as e:
        st.error(f"Erro ao conectar no Supabase: {e}")
    return sqlite3.connect("plantas.db"), "sqlite"

def gerar_hash_senha(senha):
    salt = "bem_decor_artes_2026"
    return hashlib.sha256((senha + salt).encode("utf-8")).hexdigest()

def inicializar_tabela_usuarios():
    conn, tipo = conectar_auth()
    cursor = conn.cursor()
    if tipo == "postgres":
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id SERIAL PRIMARY KEY,
                nome TEXT NOT NULL,
                usuario TEXT UNIQUE NOT NULL,
                senha_hash TEXT NOT NULL
            )
        """)
    else:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                usuario TEXT UNIQUE NOT NULL,
                senha_hash TEXT NOT NULL
            )
        """)
    conn.commit()
    cursor.close()
    conn.close()

def autenticar_usuario(usuario, senha):
    conn, tipo = conectar_auth()
    cursor = conn.cursor()
    ph = "%s" if tipo == "postgres" else "?"
    cursor.execute(
        f"SELECT id, nome, usuario FROM usuarios WHERE usuario = {ph} AND senha_hash = {ph}",
        (usuario.strip().lower(), gerar_hash_senha(senha))
    )
    resultado = cursor.fetchone()
    cursor.close()
    conn.close()
    return resultado

def cadastrar_usuario(nome, usuario, senha):
    conn, tipo = conectar_auth()
    cursor = conn.cursor()
    ph = "%s" if tipo == "postgres" else "?"
    try:
        cursor.execute(
            f"INSERT INTO usuarios (nome, usuario, senha_hash) VALUES ({ph}, {ph}, {ph})",
            (nome.strip(), usuario.strip().lower(), gerar_hash_senha(senha))
        )
        conn.commit()
        return True, "Usuário cadastrado com sucesso! Agora faça login na aba 'Entrar'."
    except Exception as e:
        conn.rollback()
        if "unique" in str(e).lower() or "duplicate" in str(e).lower():
            return False, "Este nome de usuário já existe. Escolha outro."
        return False, f"Erro ao cadastrar: {e}"
    finally:
        cursor.close()
        conn.close()

def verificar_login():
    inicializar_tabela_usuarios()

    if "logado" not in st.session_state:
        st.session_state.logado = False
        st.session_state.usuario_nome = ""

    if st.session_state.logado:
        return True

    col_esq, col_centro, col_dir = st.columns([1, 1.4, 1])

    with col_centro:
        st.write("")
        c_l1, c_l2, c_l3 = st.columns([1, 1.2, 1])
        with c_l2:
            if os.path.exists("logo.jpg"):
                st.image("logo.jpg", use_container_width=True)
            elif os.path.exists("logo.png"):
                st.image("logo.png", use_container_width=True)

        st.markdown("<h2 style='text-align:center; margin-bottom:0;'>BEM DECOR ARTES</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align:center; color:#556147; font-size:12px; letter-spacing:2px;'>ACESSO RESTRITO AO ATELIÊ</p>", unsafe_allow_html=True)
        st.write("")

        aba_entrar, aba_cadastrar = st.tabs(["🔐 Entrar", "➕ Cadastrar Novo Usuário"])

        with aba_entrar:
            with st.form("form_login"):
                u_login = st.text_input("Usuário")
                s_login = st.text_input("Senha", type="password")
                if st.form_submit_button("Acessar Sistema", use_container_width=True):
                    dados_user = autenticar_usuario(u_login, s_login)
                    if dados_user:
                        st.session_state.logado = True
                        st.session_state.usuario_nome = dados_user[1]
                        st.rerun()
                    else:
                        st.error("Usuário ou senha incorretos.")

        with aba_cadastrar:
            with st.form("form_novo_usuario", clear_on_submit=True):
                novo_nome = st.text_input("Seu Nome (ex: Thiago)")
                novo_user = st.text_input("Nome de Usuário para login (ex: thiago)")
                nova_senha = st.text_input("Crie uma Senha", type="password")
                conf_senha = st.text_input("Confirme a Senha", type="password")

                if st.form_submit_button("Criar Conta", use_container_width=True):
                    if not novo_nome.strip() or not novo_user.strip() or not nova_senha:
                        st.warning("Preencha todos os campos.")
                    elif len(nova_senha) < 4:
                        st.warning("A senha deve ter pelo menos 4 caracteres.")
                    elif nova_senha != conf_senha:
                        st.error("As senhas não coincidem.")
                    else:
                        ok, msg = cadastrar_usuario(novo_nome, novo_user, nova_senha)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)

    return False
