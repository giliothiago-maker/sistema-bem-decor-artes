import os
import sqlite3
import hashlib
import secrets
import pandas as pd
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
    conn.commit()

    # Garante que todas as colunas necessárias existam (caso exista tabela antiga)
    for col_sql in [
        "ALTER TABLE usuarios ADD COLUMN usuario TEXT",
        "ALTER TABLE usuarios ADD COLUMN nome TEXT",
        "ALTER TABLE usuarios ADD COLUMN senha_hash TEXT",
        "ALTER TABLE usuarios ADD COLUMN session_token TEXT",
    ]:
        try:
            cursor.execute(col_sql)
            conn.commit()
        except Exception:
            conn.rollback()

    # Garante que os usuários principais existam mesmo que a tabela já tivesse outros registros antigos
    ph = "%s" if tipo == "postgres" else "?"
    senha_inicial = str(st.secrets.get("APP_PASSWORD", "123456"))
    hash_inicial = _hash_senha(senha_inicial)

    for u_login, u_nome in [("suzana", "Suzana"), ("thiago", "Thiago")]:
        cursor.execute(f"SELECT id, senha_hash FROM usuarios WHERE LOWER(usuario) = {ph}", (u_login,))
        existente = cursor.fetchone()
        if existente is None:
            cursor.execute(
                f"INSERT INTO usuarios (usuario, nome, senha_hash) VALUES ({ph}, {ph}, {ph})",
                (u_login, u_nome, hash_inicial)
            )
        elif not existente[1]:
            cursor.execute(
                f"UPDATE usuarios SET senha_hash = {ph}, nome = {ph} WHERE id = {ph}",
                (hash_inicial, u_nome, existente[0])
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

    if st.session_state.logado:
        return True

    # Verifica token salvo na URL para manter conectado ao dar F5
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

    # Tela exclusiva de Login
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
            st.markdown("<p style='text-align:center; color:#556147; font-size:12px; letter-spacing:2px;'>ACESSO RESTRITO AO ATELIÊ</p>", unsafe_allow_html=True)

            with st.form("form_login"):
                usuario_in = st.text_input("Usuário", placeholder="Ex: suzana ou thiago").strip().lower()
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


def renderizar_gerenciamento_usuarios():
    """Tela interna (acessível apenas quando logado) para criar, editar senha e remover usuários."""
    st.markdown("""
        <div class="hero-banner">
            <h1>🔐 Usuários & Acessos</h1>
            <p>Gerencie quem pode acessar o sistema do ateliê (disponível apenas para usuários autenticados).</p>
        </div>
    """, unsafe_allow_html=True)

    conn, tipo = _conectar_auth()
    ph = "%s" if tipo == "postgres" else "?"

    with st.expander("➕ Cadastrar Novo Usuário", expanded=True):
        with st.form("form_novo_usuario_interno", clear_on_submit=True):
            u1, u2 = st.columns(2)
            novo_nome = u1.text_input("Nome de Exibição (ex: Maria):")
            novo_login = u2.text_input("Login de Acesso (sem espaços, ex: maria):").strip().lower()

            u3, u4 = st.columns(2)
            nova_senha = u3.text_input("Senha:", type="password")
            conf_senha = u4.text_input("Confirmar Senha:", type="password")

            if st.form_submit_button("Criar Usuário"):
                if not novo_nome.strip() or not novo_login or not nova_senha:
                    st.error("Preencha todos os campos.")
                elif " " in novo_login:
                    st.error("O login não pode conter espaços.")
                elif nova_senha != conf_senha:
                    st.error("As senhas não conferem.")
                else:
                    cursor = conn.cursor()
                    cursor.execute(f"SELECT id FROM usuarios WHERE LOWER(usuario) = {ph}", (novo_login,))
                    if cursor.fetchone() is not None:
                        st.error("Já existe um usuário com esse login.")
                    else:
                        cursor.execute(
                            f"INSERT INTO usuarios (usuario, nome, senha_hash) VALUES ({ph}, {ph}, {ph})",
                            (novo_login, novo_nome.strip(), _hash_senha(nova_senha))
                        )
                        conn.commit()
                        st.success(f"Usuário '{novo_nome}' ({novo_login}) criado com sucesso!")
                    cursor.close()
                    st.rerun()

    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, usuario FROM usuarios ORDER BY id ASC")
    rows = cursor.fetchall()
    cursor.close()

    st.subheader("👥 Usuários Cadastrados")
    df_users = pd.DataFrame(rows, columns=["ID", "Nome", "Login"])
    st.dataframe(df_users, use_container_width=True, hide_index=True)

    st.write("")
    col_s, col_d = st.columns(2)

    with col_s:
        with st.expander("🔑 Redefinir Senha de um Usuário"):
            opcoes_u = {f"{r[0]} - {r[1]} ({r[2]})": r[0] for r in rows}
            u_esc = st.selectbox("Selecione o usuário:", list(opcoes_u.keys()), key="sel_reset_u")
            s_nova = st.text_input("Nova senha:", type="password", key="inp_reset_s")
            if st.button("Salvar Nova Senha"):
                if not s_nova:
                    st.error("Digite a nova senha.")
                else:
                    cursor = conn.cursor()
                    cursor.execute(
                        f"UPDATE usuarios SET senha_hash = {ph}, session_token = NULL WHERE id = {ph}",
                        (_hash_senha(s_nova), int(opcoes_u[u_esc]))
                    )
                    conn.commit()
                    cursor.close()
                    st.success("Senha atualizada com sucesso!")

    with col_d:
        with st.expander("🗑️ Remover Usuário"):
            if len(rows) <= 1:
                st.info("É necessário manter pelo menos 1 usuário ativo no sistema.")
            else:
                opcoes_del = {f"{r[0]} - {r[1]} ({r[2]})": r[0] for r in rows}
                u_del = st.selectbox("Usuário a remover:", list(opcoes_del.keys()), key="sel_del_u")
                if st.button("Excluir Acesso"):
                    cursor = conn.cursor()
                    cursor.execute(f"DELETE FROM usuarios WHERE id = {ph}", (int(opcoes_del[u_del]),))
                    conn.commit()
                    cursor.close()
                    st.success("Acesso removido!")
                    st.rerun()

    conn.close()
