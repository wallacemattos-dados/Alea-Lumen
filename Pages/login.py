"""Login page entrypoint."""

from __future__ import annotations

import json

import streamlit as st

from Pages.routes import DEFAULT_ROUTE
from database.init_db import init_db
from services.auth_service import login as auth_login, require_auth
from utils.debug import log, time_block
from utils.rerun import safe_rerun


def _get_query_param(name: str) -> str:
    try:
        value = st.query_params.get(name)
    except Exception:
        value = st.experimental_get_query_params().get(name)
    if isinstance(value, list):
        return value[0] if value else ""
    return value or ""


def _clear_auth_state() -> None:
    for key in ("token", "user", "role"):
        st.session_state.pop(key, None)
    st.session_state["authenticated"] = False


def _is_authenticated() -> bool:
    token = st.session_state.get("token")
    if not token:
        st.session_state["authenticated"] = False
        return False

    try:
        result = json.loads(require_auth(token))
    except Exception:
        st.session_state["authenticated"] = False
        return False

    authenticated = bool(result.get("success"))
    st.session_state["authenticated"] = authenticated
    return authenticated


def _set_query_param(name: str, value: str) -> None:
    try:
        if value:
            st.query_params[name] = value
        else:
            if name in st.query_params:
                del st.query_params[name]
    except Exception:
        params = st.experimental_get_query_params()
        if value:
            params[name] = value
        else:
            params.pop(name, None)
        st.experimental_set_query_params(**params)


def _redirect_to(page: str) -> None:
    _set_query_param("page", page)
    _set_query_param("next", "")
    safe_rerun()
    st.stop()


def _logout() -> None:
    _clear_auth_state()
    _set_query_param("next", "")
    _set_query_param("page", "login")
    safe_rerun()
    st.stop()


def _hide_sidebar() -> None:
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] { display: none; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    _hide_sidebar()
    with time_block("login: init_db"):
        init_db()

    st.title("Login")

    if _is_authenticated():
        log("login: user already authenticated")
        st.success("Voce ja esta logado.")
        next_page = _get_query_param("next") or DEFAULT_ROUTE
        col_primary, col_secondary = st.columns([1, 1])
        with col_primary:
            if st.button("Ir para o app", type="primary"):
                _redirect_to(next_page)
        with col_secondary:
            if st.button("Logout", type="secondary"):
                _logout()
        return

    email = st.text_input("Email", placeholder="email@empresa.com")
    password = st.text_input("Senha", type="password")

    if st.button("Entrar", type="primary"):
        if not email or not password:
            st.warning("Informe email e senha.")
            return

        try:
            with time_block("login: auth_login"):
                result = json.loads(auth_login(email, password))
        except Exception:
            st.error("Erro interno ao processar login.")
            return
        if not result.get("success"):
            log("login: invalid credentials")
            st.error(result.get("message", "Falha ao realizar login."))
            return

        st.session_state["token"] = result.get("token")
        st.session_state["user"] = result.get("user")
        st.session_state["role"] = result.get("role")
        st.session_state["authenticated"] = True

        log("login: success")
        next_page = _get_query_param("next") or DEFAULT_ROUTE
        _redirect_to(next_page)


if __name__ == "__main__":
    main()
