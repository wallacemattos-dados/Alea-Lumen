from __future__ import annotations

import importlib
import inspect
import json
import sys
from pathlib import Path

import streamlit as st

from Pages.routes import DEFAULT_ROUTE, ROUTES
from database.init_db import init_db
from services.auth_service import require_auth
from ui.theme import apply_theme, init_theme_state, render_theme_toggle
from utils.debug import log, time_block
from utils.rerun import reset_rerun_guard, safe_rerun


def _ensure_project_root_on_path() -> None:
    root = Path(__file__).resolve().parent
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def _get_query_param(name: str) -> str:
    try:
        value = st.query_params.get(name)
    except Exception:
        value = st.experimental_get_query_params().get(name)
    if isinstance(value, list):
        return value[0] if value else ""
    return value or ""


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


def _set_sidebar_visibility(show: bool) -> None:
    if show:
        return
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"] { display: none; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _clear_auth_state() -> None:
    for key in ("token", "user", "role"):
        st.session_state.pop(key, None)
    st.session_state["authenticated"] = False


def _is_authenticated() -> bool:
    token = st.session_state.get("token")
    if not token:
        log("auth: missing token")
        st.session_state["authenticated"] = False
        return False

    try:
        with time_block("auth: require_auth"):
            result = json.loads(require_auth(token))
    except Exception as exc:
        log(f"auth: require_auth error: {exc}")
        _clear_auth_state()
        return False

    if not result.get("success"):
        log("auth: token invalid or expired")
        _clear_auth_state()
        return False

    st.session_state["user"] = result.get("user")
    st.session_state["role"] = result.get("user", {}).get("role")
    st.session_state["authenticated"] = True
    log("auth: ok")
    return True


def _render_navigation(current: str, authenticated: bool) -> str:
    if not authenticated:
        return "login"

    keys = [key for key in ROUTES.keys() if key != "login"]
    if current not in keys:
        current = DEFAULT_ROUTE if DEFAULT_ROUTE in keys else keys[0]
    index = keys.index(current) if current in keys else 0
    with st.sidebar:
        st.header("Paginas")
        st.session_state["nav_page"] = current
        selected = st.radio(
            "Ir para",
            options=keys,
            index=index,
            format_func=lambda k: ROUTES[k]["title"],
            key="nav_page",
        )
    return selected


def _dispatch_route(route_name: str) -> None:
    route = ROUTES.get(route_name)
    if not route:
        st.error(f"Rota nao encontrada: {route_name}")
        return

    if route_name != "login" and not _is_authenticated():
        log("route: blocked, redirecting to login")
        _set_query_param("page", "login")
        try:
            st.rerun()
        except Exception:
            st.experimental_rerun()
        return
    
    try:
        with time_block(f"route: import {route['module']}"):
            module = importlib.import_module(route["module"])
    except Exception as exc:
        st.error(f"Falha ao carregar modulo: {route['module']}. Erro: {exc}")
        return

    handler = getattr(module, route["callable"], None)
    if not callable(handler):
        st.error(
            f"Handler invalido: {route['module']}.{route['callable']}"
        )
        return

    signature = inspect.signature(handler)
    with time_block(f"route: handler {route['module']}.{route['callable']}"):
        if "set_page_config" in signature.parameters:
            handler(set_page_config=False)
        else:
            handler()



def main() -> None:
    _ensure_project_root_on_path()
    reset_rerun_guard()
    log("app: start")
    with time_block("app: set_page_config"):
        st.set_page_config(page_title="Alea Lumen", layout="wide")

    init_theme_state()
    apply_theme(st.session_state.get("dark_mode", False))
    render_theme_toggle()

    current = _get_query_param("page") or DEFAULT_ROUTE

    with time_block("app: auth_check"):
        authenticated = _is_authenticated()

    if not authenticated:
        current = "login"
        _set_query_param("page", "login")

    if not authenticated and current != "login":
        log(f"app: redirect to login (from {current})")
        _set_query_param("next", current)
        _set_query_param("page", "login")
        safe_rerun()
        return

    show_sidebar = authenticated and current != "login"
    _set_sidebar_visibility(show_sidebar)

    if authenticated:
        with time_block("app: init_db"):
            init_db()

    selected = current if show_sidebar else "login"
    if show_sidebar:
        with time_block("app: render_navigation"):
            selected = _render_navigation(current, authenticated)
        if selected != current:
            log(f"app: navigation change {current} -> {selected}")
            _set_query_param("page", selected)
            safe_rerun()
            return

    with time_block("app: dispatch_route"):
        _dispatch_route(selected)


if __name__ == "__main__":
    main()
