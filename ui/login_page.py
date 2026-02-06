import streamlit as st
from ui.common import parse
from services.auth_service import login as auth_login

def render():
    st.title("🔐 Login")
    col1, col2 = st.columns(2)
    with col1:
        email = st.text_input("Email")
    with col2:
        password = st.text_input("Senha", type="password")

    if st.button("Entrar", type="primary"):
        resp = parse(auth_login(email, password))
        if resp.get("success"):
            st.session_state["token"] = resp["token"]
            st.session_state["user_info"] = resp.get("user", {})
            st.session_state["logged_in"] = True
            st.success("Login OK.")
            st.rerun()
        else:
            st.error(resp.get("message", "Falha no login"))