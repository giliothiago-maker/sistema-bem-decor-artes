import os
import sqlite3
import hashlib
import streamlit as st

def gerar_hash_senha(senha):
    salt = "bem_decor_artes_2026"
    return hashlib.sha256((senha + salt).encode("utf-8")).hexdigest()

def inicializar_tabela_usuarios():
    conn = sqlite3.connect("plantas.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            usuario TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def autenticar_usuario(usuario, senha):
    conn = sqlite3.connect("plantas.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, nome, usuario FROM usuarios WHERE usuario = ? AND senha_hash = ?",
        (usuario.strip().lower(), gerar_hash_senha(senha))
    )
    resultado = cursor.fetchone()
    conn.close()
    return resultado

def cadastrar_usuario(nome, usuario, senha):
    conn = sqlite3.connect("plantas.db")
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO usuarios (nome, usuario, senha_hash) VALUES (?, ?, ?)",
            (nome.strip(), usuario.strip().lower(), gerar_hash_senha(senha))
        )
        conn.commit()
        return True, "Usuário cadastrado com sucesso! Agora faça login na aba 'Entrar'."
    except sqlite3.IntegrityError:
        return False, "Este nome de usuário já existe. Escolha outro."
    finally:
        conn.close()

def verificar_login():
    inicializar_tabela_usuarios()

    if "logado" not in st.session_state:
        st.session_state.logado = False
        st.session_state.usuario_nome = ""

    # Se já estiver logado, libera o acesso ao sistema
    if st.session_state.logado:
        return True

    # Tela centralizada de Login e Cadastro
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