from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

from services.export_data import (
    export_csv_extract_to_csv_bytes,
    export_csv_extract_to_json_bytes,
)

APP_TITLE = "Alea Lumen - Chat"


def init_session_state() -> None:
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
    if "dark_mode" not in st.session_state:
        st.session_state.dark_mode = False


def apply_theme(dark_mode: bool) -> None:
    if dark_mode:
        colors = {
            "app_bg": "#0b0f17",
            "panel_bg": "#111827",
            "panel_strong": "#0f172a",
            "text": "#ffffff",
            "muted": "#ffffff",
            "border": "#1f2937",
            "accent": "#3b82f6",
            "accent_soft": "rgba(59, 130, 246, 0.12)",
            "user_bg": "#2563eb",
            "user_text": "#ffffff",
            "assistant_bg": "rgba(15, 23, 42, 0.6)",
            "assistant_text": "#ffffff",
            "input_bg": "#0f172a",
        }
    else:
        colors = {
            "app_bg": "#f8fafc",
            "panel_bg": "#ffffff",
            "panel_strong": "#ffffff",
            "text": "#0f172a",
            "muted": "#64748b",
            "border": "#e2e8f0",
            "accent": "#3b82f6",
            "accent_soft": "rgba(59, 130, 246, 0.12)",
            "user_bg": "#2563eb",
            "user_text": "#ffffff",
            "assistant_bg": "#ffffff",
            "assistant_text": "#0f172a",
            "input_bg": "#ffffff",
        }

    css = f"""
    <style>
      :root {{
        --app-bg: {colors["app_bg"]};
        --panel-bg: {colors["panel_bg"]};
        --panel-strong: {colors["panel_strong"]};
        --text: {colors["text"]};
        --muted: {colors["muted"]};
        --border: {colors["border"]};
        --accent: {colors["accent"]};
        --accent-soft: {colors["accent_soft"]};
        --user-bg: {colors["user_bg"]};
        --user-text: {colors["user_text"]};
        --assistant-bg: {colors["assistant_bg"]};
        --assistant-text: {colors["assistant_text"]};
        --input-bg: {colors["input_bg"]};
      }}

      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

      html, body, [class*="css"] {{
        font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
      }}

      .stApp {{
        background-color: var(--app-bg);
        color: var(--text);
      }}

      section[data-testid="stSidebar"] > div {{
        background-color: var(--panel-bg);
        color: var(--text);
        border-right: 1px solid var(--border);
        padding-top: 1.25rem;
      }}

      section[data-testid="stSidebar"] h2,
      section[data-testid="stSidebar"] h3 {{
        color: var(--text);
      }}

      section[data-testid="stSidebar"] .stTextArea textarea,
      section[data-testid="stSidebar"] input,
      section[data-testid="stSidebar"] select,
      section[data-testid="stSidebar"] [data-baseweb="select"] > div {{
        background-color: var(--input-bg);
        color: var(--text);
        border: 1px solid var(--border);
        border-radius: 10px;
      }}

      section[data-testid="stSidebar"] .stButton > button,
      section[data-testid="stSidebar"] .stDownloadButton > button {{
        border-radius: 10px;
        border: 1px solid var(--border);
        background: var(--panel-strong);
        color: var(--text);
      }}

      div[data-testid="stFileUploader"] {{
        border: 1px dashed var(--border);
        border-radius: 10px;
        padding: 8px;
      }}

      div[data-testid="stChatInput"] {{
        background: var(--panel-bg);
        border-top: 1px solid var(--border);
        padding: 0.75rem 1rem;
      }}

      div[data-testid="stChatInput"] textarea {{
        background-color: var(--input-bg);
        color: var(--text);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 0.85rem 1rem;
      }}

      textarea,
      input,
      [data-baseweb="textarea"] textarea,
      [data-baseweb="input"] input {{
        color: var(--text);
        caret-color: var(--text);
        -webkit-text-fill-color: var(--text);
      }}

      textarea::placeholder,
      input::placeholder,
      [data-baseweb="textarea"] textarea::placeholder,
      [data-baseweb="input"] input::placeholder {{
        color: var(--muted);
        opacity: 1;
      }}

      .block-container {{
        padding-top: 1.5rem;
      }}

      .al-header {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: 1rem 1.5rem;
        background: var(--panel-bg);
        border: 1px solid var(--border);
        border-radius: 14px;
        position: sticky;
        top: 0.75rem;
        z-index: 5;
        backdrop-filter: blur(8px);
      }}

      .al-header h1 {{
        font-size: 1.25rem;
        margin: 0;
        font-weight: 700;
        letter-spacing: -0.01em;
      }}

      .al-header h1 span {{
        color: var(--accent);
        font-weight: 500;
      }}

      .al-header p {{
        margin: 0.1rem 0 0 0;
        font-size: 0.75rem;
        color: var(--muted);
      }}

      .al-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.35rem 0.75rem;
        border-radius: 999px;
        border: 1px solid color-mix(in srgb, var(--accent), transparent 70%);
        background: var(--accent-soft);
        color: var(--accent);
        font-size: 0.7rem;
        font-weight: 600;
      }}

      .al-chat-body {{
        max-width: 1100px;
        margin: 0.5rem auto 0;
        padding: 1.5rem 1rem 0;
        display: flex;
        flex-direction: column;
        gap: 1rem;
      }}

      .al-chat-row {{
        display: flex;
        width: 100%;
      }}

      .al-chat-row.user {{
        justify-content: flex-end;
      }}

      .al-chat-bubble {{
        display: flex;
        gap: 0.75rem;
        max-width: 85%;
        align-items: flex-start;
      }}

      .al-chat-bubble.user {{
        flex-direction: row-reverse;
        text-align: right;
      }}

      .al-avatar {{
        width: 32px;
        height: 32px;
        border-radius: 999px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.7rem;
        font-weight: 700;
        flex-shrink: 0;
      }}

      .al-avatar.user {{
        background: var(--user-bg);
        color: var(--user-text);
      }}

      .al-avatar.assistant {{
        background: color-mix(in srgb, var(--panel-bg), var(--border) 35%);
        color: var(--muted);
      }}

      .al-chat-content {{
        padding: 0.9rem 1rem;
        border-radius: 16px;
        font-size: 0.9rem;
        line-height: 1.5;
        white-space: pre-wrap;
        word-break: break-word;
        box-shadow: 0 6px 18px rgba(15, 23, 42, 0.08);
      }}

      .al-chat-bubble.user .al-chat-content {{
        background: var(--user-bg);
        color: var(--user-text);
        border-top-right-radius: 4px;
      }}

      .al-chat-bubble.assistant .al-chat-content {{
        background: var(--assistant-bg);
        color: var(--assistant-text);
        border: 1px solid var(--border);
        border-top-left-radius: 4px;
      }}

      .al-empty {{
        text-align: center;
        padding: 3rem 1rem;
        color: var(--muted);
      }}

      .al-empty-title {{
        font-size: 1rem;
        font-weight: 600;
        color: var(--text);
        margin-bottom: 0.35rem;
      }}

      .al-banner {{
        margin: 0.75rem auto 0;
        max-width: 1100px;
        padding: 0.6rem 1rem;
        border-top: 1px solid color-mix(in srgb, #f59e0b, transparent 70%);
        background: color-mix(in srgb, #f59e0b, transparent 88%);
        color: #f59e0b;
        font-size: 0.7rem;
        display: flex;
        gap: 0.5rem;
        align-items: center;
      }}

      .al-footer {{
        margin: 0.5rem auto 1.25rem;
        max-width: 1100px;
        text-align: center;
        font-size: 0.65rem;
        color: var(--muted);
      }}

      .al-card {{
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 0.75rem;
        background: var(--panel-bg);
      }}

      .al-card.success {{
        border-color: rgba(34, 197, 94, 0.35);
        background: rgba(34, 197, 94, 0.08);
        color: #22c55e;
      }}

      .al-card-title {{
        font-size: 0.65rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.35rem;
      }}

      .al-card-row {{
        font-size: 0.75rem;
        color: var(--text);
      }}

      a {{
        color: var(--accent);
      }}
    </style>
    """

    st.markdown(css, unsafe_allow_html=True)


def render_header() -> None:
    meta = st.session_state.csv_meta
    pill_html = ""
    if meta:
        pill_html = f'<div class="al-pill">{meta.get("rows", 0)} linhas ativas</div>'

    st.markdown(
        f"""
        <div class="al-header">
          <div>
            <h1>Alea Lumen <span>Chat</span></h1>
            <p>Analise seu CSV com o poder da IA.</p>
          </div>
          {pill_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state() -> None:
    st.markdown(
        """
        <div class="al-empty">
          <div class="al-empty-title">Bem-vindo ao Alea Lumen</div>
          <div>Suba um arquivo CSV para comecar a explorar seus dados.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_messages(is_loading: bool = False) -> None:
    messages = st.session_state.messages
    if not messages:
        render_empty_state()
        return

    parts = ['<div class="al-chat-body">']
    for message in messages:
        role = message.get("role", "assistant")
        role_class = "user" if role == "user" else "assistant"
        avatar = "U" if role_class == "user" else "A"
        safe_content = html.escape(str(message.get("content", ""))).replace("\n", "<br>")
        parts.append(
            f"""
            <div class="al-chat-row {role_class}">
              <div class="al-chat-bubble {role_class}">
                <div class="al-avatar {role_class}">{avatar}</div>
                <div class="al-chat-content">{safe_content}</div>
              </div>
            </div>
            """
        )

    if is_loading:
        parts.append(
            """
            <div class="al-chat-row assistant">
              <div class="al-chat-bubble assistant">
                <div class="al-avatar assistant">A</div>
                <div class="al-chat-content">Pensando...</div>
              </div>
            </div>
            """
        )

    parts.append("</div>")
    st.markdown("\n".join(parts), unsafe_allow_html=True)


def render_info_banner() -> None:
    st.markdown(
        """
        <div class="al-banner">
          Nenhum CSV carregado. O chat esta operando sem contexto de dados.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    st.markdown(
        """
        <div class="al-footer">
          A IA pode cometer erros em calculos e interpretacoes. Verifique os dados.
        </div>
        """,
        unsafe_allow_html=True,
    )


def load_csv(
    uploaded_file: st.runtime.uploaded_file_manager.UploadedFile,
    sep: str,
    encoding: str,
    decimal: str,
) -> pd.DataFrame:
    uploaded_file.seek(0)
    return pd.read_csv(uploaded_file, sep=sep, encoding=encoding, decimal=decimal)


def maybe_update_csv(
    uploaded_file: Optional[st.runtime.uploaded_file_manager.UploadedFile],
    sep: str,
    encoding: str,
    decimal: str,
) -> None:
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
    st.session_state.messages = []


def clear_csv() -> None:
    st.session_state.csv_df = None
    st.session_state.csv_cache_key = None
    st.session_state.csv_context = ""
    st.session_state.csv_meta = {}


def call_llm(payload: Dict[str, Any]) -> Tuple[Optional[str], Optional[Exception]]:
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
    with st.sidebar:
        st.header("Configuracoes")
        st.text_area(
            "Instrucao base do assistente",
            key="system_prompt",
            height=120,
            placeholder="Ex: responda em portugues e cite dados do CSV quando possivel.",
        )

        st.subheader("Aparencia e sessao")
        st.toggle("Modo escuro", key="dark_mode")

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
            f"""
            <div class="al-card success">
              <div class="al-card-title">Carregado</div>
              <div class="al-card-row">Linhas: {row_count}</div>
              <div class="al-card-row">Colunas: {len(df.columns)}</div>
            </div>
            """,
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


def main() -> None:
    st.set_page_config(page_title=APP_TITLE, layout="wide")
    init_session_state()
    apply_theme(st.session_state.dark_mode)
    render_sidebar()
    render_chat()


if __name__ == "__main__":
    main()
