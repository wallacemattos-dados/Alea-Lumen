"""UI do chat do Alea Lumen.

Responsabilidades principais:
- Gerenciar estado de sessao e preferencias do usuario.
- Aplicar o tema via CSS (gerado em ui.chat_markup).
- Renderizar sidebar, chat e avisos.
- Carregar CSV e montar contexto.
- Encaminhar mensagens para o LLM quando disponivel.

O HTML/CSS esta centralizado em ui/chat_markup.py.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

from ui.chat_markup import (
    csv_loaded_card_html,
    empty_state_html,
    footer_html,
    header_html,
    info_banner_html,
    messages_html,
)
from ui.theme import apply_theme, init_theme_state
from services.export_data import (
    export_csv_extract_to_csv_bytes,
    export_csv_extract_to_json_bytes,
)

APP_TITLE = "Alea Lumen - Chat"
ADMIN_URL = os.getenv("ADMIN_URL", "?page=admin")


def init_session_state() -> None:
    """Initialize Streamlit session state defaults."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "csv_df" not in st.session_state:
        st.session_state.csv_df = None
    if "csv_cache_key" not in st.session_state:
        st.session_state.csv_cache_key = None
    if "csv_context" not in st.session_state:
        st.session_state.csv_context = ""
    if "csv_meta" not in st.session_state:
        st.session_state.csv_meta = {}
    if "system_prompt" not in st.session_state:
        st.session_state.system_prompt = ""


def render_header() -> None:
    """Render the top header with summary pill when available."""
    st.markdown(header_html(st.session_state.csv_meta), unsafe_allow_html=True)


def render_empty_state() -> None:
    """Render the empty-state panel when there are no messages."""
    st.markdown(empty_state_html(), unsafe_allow_html=True)


def render_messages(is_loading: bool = False) -> None:
    """Render the chat message list."""
    messages = st.session_state.messages
    if not messages:
        render_empty_state()
        return

    st.markdown(
        messages_html(messages, is_loading=is_loading),
        unsafe_allow_html=True,
    )


def render_info_banner() -> None:
    """Render a warning banner when no CSV context is loaded."""
    st.markdown(info_banner_html(), unsafe_allow_html=True)


def render_footer() -> None:
    """Render the footer disclaimer."""
    st.markdown(footer_html(), unsafe_allow_html=True)


def load_csv(
    uploaded_file: st.runtime.uploaded_file_manager.UploadedFile,
    sep: str,
    encoding: str,
    decimal: str,
) -> pd.DataFrame:
    """Read an uploaded CSV into a DataFrame."""
    uploaded_file.seek(0)
    return pd.read_csv(uploaded_file, sep=sep, encoding=encoding, decimal=decimal)


def maybe_update_csv(
    uploaded_file: Optional[st.runtime.uploaded_file_manager.UploadedFile],
    sep: str,
    encoding: str,
    decimal: str,
) -> None:
    """Load and cache CSV data only when file or settings change."""
    if uploaded_file is None:
        return

    cache_key = f"{uploaded_file.name}:{uploaded_file.size}:{sep}:{encoding}:{decimal}"
    if st.session_state.csv_cache_key == cache_key:
        return

    try:
        df = load_csv(uploaded_file, sep=sep, encoding=encoding, decimal=decimal)
    except Exception as exc:  # pragma: no cover - UI feedback
        st.sidebar.error(f"Falha ao ler CSV: {exc}")
        return

    st.session_state.csv_df = df
    st.session_state.csv_cache_key = cache_key


def build_csv_context(
    df: Optional[pd.DataFrame],
    selected_columns: List[str],
    max_rows: int,
    mode: str,
) -> Tuple[str, Dict[str, Any]]:
    """Build a context payload (CSV or JSON) for the LLM."""
    if df is None:
        return "", {}

    active_columns = selected_columns or list(df.columns)
    work_df = df[active_columns].copy()
    sample_df = work_df.head(max_rows)

    if mode == "json":
        context = json.dumps(
            sample_df.to_dict(orient="records"), ensure_ascii=False, indent=2
        )
    else:
        context = sample_df.to_csv(index=False)

    meta = {
        "rows": len(df),
        "columns": list(df.columns),
        "selected_columns": active_columns,
        "context_rows": len(sample_df),
        "context_mode": mode,
    }
    return context, meta


def clear_chat() -> None:
    """Clear the chat history."""
    st.session_state.messages = []


def clear_csv() -> None:
    """Clear CSV data and related cached state."""
    st.session_state.csv_df = None
    st.session_state.csv_cache_key = None
    st.session_state.csv_context = ""
    st.session_state.csv_meta = {}


def call_llm(payload: Dict[str, Any]) -> Tuple[Optional[str], Optional[Exception]]:
    """Call the LLM service if available, returning response and error."""
    try:
        from services import llm_service
    except Exception:
        return None, None

    for name in ("chat", "generate", "run"):
        fn = getattr(llm_service, name, None)
        if callable(fn):
            try:
                return fn(payload), None
            except Exception as exc:
                return None, exc

    return None, None


def fallback_response(user_message: str, csv_meta: Dict[str, Any]) -> str:
    """Return a local fallback response when LLM is unavailable."""
    if csv_meta:
        columns = ", ".join(csv_meta.get("selected_columns", []))
        summary = (
            f"CSV com {csv_meta.get('rows', 0)} linhas e "
            f"{len(csv_meta.get('columns', []))} colunas. "
            f"Colunas ativas: {columns}. "
            f"Linhas no contexto: {csv_meta.get('context_rows', 0)}."
        )
    else:
        summary = "Nenhum CSV enviado."

    return (
        "Integracao pendente. Esta e uma resposta de exemplo.\n\n"
        f"Mensagem recebida: {user_message}\n"
        f"Resumo do contexto: {summary}"
    )


def run_chat(user_message: str) -> str:
    """Prepare payload and return the chat response."""
    payload = {
        "message": user_message,
        "history": st.session_state.messages,
        "csv_context": st.session_state.csv_context,
        "csv_meta": st.session_state.csv_meta,
        "system_prompt": st.session_state.system_prompt,
    }

    response, error = call_llm(payload)
    if error is not None:
        return f"Erro ao chamar o LLM: {error}"
    if response is not None:
        return response
    return fallback_response(user_message, st.session_state.csv_meta)


def render_sidebar() -> None:
    """Render sidebar controls for settings and CSV context."""
    with st.sidebar:
        st.header("Navegacao")
        st.markdown(
            f'<a href="{ADMIN_URL}" target="_blank" rel="noopener">Abrir Admin SQL</a>',
            unsafe_allow_html=True,
        )
        st.divider()
        st.header("Configuracoes")
        st.text_area(
            "Instrucao base do assistente",
            key="system_prompt",
            height=120,
            placeholder="Ex: responda em portugues e cite dados do CSV quando possivel.",
        )

        st.subheader("Sessao")

        action_col1, action_col2 = st.columns(2)
        with action_col1:
            if st.button("Limpar chat"):
                clear_chat()

        with action_col2:
            if st.button("Limpar CSV"):
                clear_csv()

        st.divider()
        st.subheader("Dados do CSV")

        sep = st.selectbox("Separador", options=[",", ";", "\t", "|"], index=0)
        encoding = st.selectbox("Encoding", options=["utf-8", "latin-1"], index=0)
        decimal = st.selectbox("Decimal", options=[".", ","], index=0)

        uploaded_file = st.file_uploader("Envie um arquivo CSV", type=["csv"])
        maybe_update_csv(uploaded_file, sep=sep, encoding=encoding, decimal=decimal)

        df = st.session_state.csv_df
        if df is None:
            st.caption("Nenhum CSV carregado.")
            return

        row_count = len(df)
        st.markdown(
            csv_loaded_card_html(row_count, len(df.columns)),
            unsafe_allow_html=True,
        )

        selected_columns = st.multiselect(
            "Colunas para usar no contexto", options=list(df.columns), default=list(df.columns)
        )

        if row_count == 0:
            st.warning("CSV sem linhas. Envie outro arquivo para gerar contexto.")
            max_rows = 0
        else:
            max_rows = st.slider(
                "Max linhas para contexto",
                min_value=1,
                max_value=min(200, row_count),
                value=min(20, row_count),
            )

        mode = st.radio(
            "Modo de contexto",
            options=["json", "csv"],
            horizontal=True,
            index=0,
        )

        context, meta = build_csv_context(df, selected_columns, max_rows, mode)
        st.session_state.csv_context = context
        st.session_state.csv_meta = meta

        with st.expander("Visualizar contexto"):
            if st.session_state.csv_context:
                st.code(st.session_state.csv_context, language="json" if mode == "json" else "text")
            else:
                st.caption("Contexto desativado.")

        export_name = "dados_extraidos.csv"
        if uploaded_file is not None:
            base_name = Path(uploaded_file.name).stem or "dados"
            export_name = f"{base_name}_extraido.csv"

        if mode == "json":
            export_bytes = export_csv_extract_to_json_bytes(
                df,
                selected_columns=selected_columns,
                max_rows=max_rows,
                encoding=encoding,
            )
            export_name = export_name.replace(".csv", ".json")
            export_label = "Exportar dados extraidos (JSON)"
            export_mime = "application/json"
        else:
            export_bytes = export_csv_extract_to_csv_bytes(
                df,
                selected_columns=selected_columns,
                max_rows=max_rows,
                encoding=encoding,
            )
            export_label = "Exportar dados extraidos (CSV)"
            export_mime = "text/csv"

        st.download_button(
            export_label,
            data=export_bytes,
            file_name=export_name,
            mime=export_mime,
            disabled=df.empty,
        )


def render_chat() -> None:
    """Render the main chat area."""
    render_header()

    message_container = st.container()
    banner_container = st.container()
    input_container = st.container()
    footer_container = st.container()

    with input_container:
        user_message = st.chat_input("Pergunte algo sobre seus dados...")

    if user_message:
        st.session_state.messages.append({"role": "user", "content": user_message})
        with st.spinner("Processando..."):
            response = run_chat(user_message)
        st.session_state.messages.append({"role": "assistant", "content": response})

    with message_container:
        render_messages(is_loading=False)

    with banner_container:
        if not st.session_state.csv_meta and st.session_state.messages:
            render_info_banner()

    with footer_container:
        render_footer()


def main(set_page_config: bool = True) -> None:
    """Streamlit entrypoint."""
    if set_page_config:
        st.set_page_config(page_title=APP_TITLE, layout="wide")
    init_session_state()
    init_theme_state()
    if set_page_config:
        apply_theme(st.session_state.get("dark_mode", False))
    render_sidebar()
    render_chat()


if __name__ == "__main__":
    main()
