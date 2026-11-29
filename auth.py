import os
import sqlite3
import hashlib
import secrets
import streamlit as st

try:
    import psycopg2
except ImportError:
    psycopg2 = None


def _hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()


def _conectar_auth():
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

    cursor.execute(f"""
        CREATE TABLE IF NOT EXISTS usuarios (
            id {id_col},
            usuario TEXT UNIQUE NOT NULL,
            nome TEXT NOT NULL,
            senha_hash TEXT NOT NULL,
            session_token TEXT
        )
    """)

    # Garante a coluna session_token caso a tabela já exista
    try:
        if tipo == "postgres":
            cursor.execute("ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS session_token TEXT")
        else:
            cursor.execute("ALTER TABLE usuarios ADD COLUMN session_token TEXT")
    except Exception:
        conn.rollback()

    # Cria usuário padrão Suzana caso a tabela esteja vazia
    cursor.execute("SELECT COUNT(*) FROM usuarios")
    if cursor.fetchone()[0] == 0:
        ph = "%s" if tipo == "postgres" else "?"
        senha_inicial = st.secrets.get("APP_PASSWORD", "123456")
        cursor.execute(
            f"INSERT INTO usuarios (usuario, nome, senha_hash) VALUES ({ph}, {ph}, {ph})",
            ("suzana", "Suzana", _hash_senha(senha_inicial))
        )

    conn.commit()
    cursor.close()
    return conn, tipo


def encerrar_sessao():
    token = st.query_params.get("token", None)
    if token:
        conn, tipo = _conectar_auth()
        ph = "%s" if tipo == "postgres" else "?"
        cursor = conn.cursor()
        cursor.execute(f"UPDATE usuarios SET session_token = NULL WHERE session_token = {ph}", (token,))
        conn.commit()
        cursor.close()
        conn.close()

    st.query_params.clear()
    st.session_state.logado = False
    st.session_state.usuario_nome = ""


def verificar_login() -> bool:
    if "logado" not in st.session_state:
        st.session_state.logado = False
    if "usuario_nome" not in st.session_state:
        st.session_state.usuario_nome = ""

    # 1. Se já está logado na memória atual, libera direto
    if st.session_state.logado:
        return True

    # 2. Se recarregou a página (F5), verifica se existe token válido na URL
    token_url = st.query_params.get("token", None)
    if token_url:
        conn, tipo = _conectar_auth()
        ph = "%s" if tipo == "postgres" else "?"
        cursor = conn.cursor()
        cursor.execute(f"SELECT nome FROM usuarios WHERE session_token = {ph}", (token_url,))
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if row:
            st.session_state.logado = True
            st.session_state.usuario_nome = row[0]
            return True
        else:
            st.query_params.clear()

    # 3. Tela de Login
    st.markdown("""
        <style>
        .stApp { background-color: #F7F5F0; }
        div.stFormSubmitButton > button {
            background-color: #556147;
            color: #FFFFFF;
            border-radius: 10px;
            border: none;
            font-weight: 600;
            width: 100%;
        }
        div.stFormSubmitButton > button:hover {
            background-color: #3B4430;
            color: #FFFFFF;
        }
        </style>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.write("")
        st.write("")
        with st.container(border=True):
            c_img1, c_img2, c_img3 = st.columns([1, 1.5, 1])
            with c_img2:
                if os.path.exists("logo.jpg"):
                    st.image("logo.jpg", use_container_width=True)
                elif os.path.exists("logo.png"):
                    st.image("logo.png", use_container_width=True)

            st.markdown("<h2 style='text-align:center; margin-bottom:2px;'>BEM DECOR ARTES</h2>", unsafe_allow_html=True)
            st.markdown("<p style='text-align:center; color:#556147; font-size:12px; letter-spacing:2px;'>ACESSO AO ATELIÊ</p>", unsafe_allow_html=True)

            with st.form("form_login"):
                usuario_in = st.text_input("Usuário", placeholder="Ex: suzana").strip().lower()
                senha_in = st.text_input("Senha", type="password")
                manter_conectado = st.checkbox("Manter conectado ao atualizar a página", value=True)

                if st.form_submit_button("Entrar"):
                    conn, tipo = _conectar_auth()
                    ph = "%s" if tipo == "postgres" else "?"
                    cursor = conn.cursor()
                    cursor.execute(
                        f"SELECT id, nome FROM usuarios WHERE LOWER(usuario) = {ph} AND senha_hash = {ph}",
                        (usuario_in, _hash_senha(senha_in))
                    )
                    user_row = cursor.fetchone()

                    if user_row:
                        st.session_state.logado = True
                        st.session_state.usuario_nome = user_row[1]

                        if manter_conectado:
                            novo_token = secrets.token_urlsafe(24)
                            cursor.execute(
                                f"UPDATE usuarios SET session_token = {ph} WHERE id = {ph}",
                                (novo_token, user_row[0])
                            )
                            conn.commit()
                            st.query_params["token"] = novo_token

                        cursor.close()
                        conn.close()
                        st.rerun()
                    else:
                        cursor.close()
                        conn.close()
                        st.error("Usuário ou senha incorretos.")

    return False
