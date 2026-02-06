"""Theme helpers shared across pages."""

from __future__ import annotations

import streamlit as st

from ui.chat_markup import build_theme_css


_DARK_MODE_KEY = "dark_mode"


def init_theme_state() -> None:
    """Ensure the theme preference exists in session state."""
    if _DARK_MODE_KEY not in st.session_state:
        st.session_state[_DARK_MODE_KEY] = False


def apply_theme(dark_mode: bool) -> None:
    """Render theme CSS based on the selected mode."""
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

    css = build_theme_css(colors)
    st.markdown(css, unsafe_allow_html=True)


def render_theme_toggle() -> None:
    """Render the dark mode toggle in the main area (not sidebar)."""
    init_theme_state()
    spacer, toggle_col = st.columns([6, 1], gap="small")
    with toggle_col:
        st.toggle("Modo escuro", key=_DARK_MODE_KEY)
