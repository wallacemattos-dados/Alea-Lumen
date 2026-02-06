"""Menu page entrypoint."""

from __future__ import annotations

import streamlit as st

from Pages.auth_guard import ensure_authenticated


def main() -> None:
    if not ensure_authenticated("menu"):
        return
    try:
        from ui.menu_ui import main as menu_main
    except Exception:
        st.title("Menu")
        st.info("Tela de menu ainda nao implementada.")
        return

    menu_main(set_page_config=False)


if __name__ == "__main__":
    main()
