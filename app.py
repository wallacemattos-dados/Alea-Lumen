import streamlit as st
from ui.common import is_logged_in, require_session, render_session_sidebar, current_role
from ui import login_page, admin_ui, compliance_ui, chat_ui

st.set_page_config(page_title="Alea Lumen", page_icon="🔐", layout="wide")
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False
if not is_logged_in():
    login_page.render()
else:
    if require_session():
        render_session_sidebar()
        role = current_role()
        st.sidebar.markdown("### Navegação")
        if role == "ADMIN":
            options = ["Gerenciar Usuários & Agentes", "Chat IA"]
        elif role == "COMPLIANCE":
            options = ["Compliance (Auditoria)"]
        else:
            options = ["Chat IA"]
        page = st.sidebar.radio("Ir para", options)
        if page == "Gerenciar Usuários & Agentes":
            admin_ui.exibir_admin()
        elif page == "Compliance (Auditoria)":
            compliance_ui.main()
        else:
            chat_ui.exibir_chat()  # chama sua UI funcional