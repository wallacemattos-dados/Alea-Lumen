import streamlit as st
from ui.chat_ui import exibir_chat
from ui.admin_ui import exibir_admin

st.set_page_config(page_title="Alea-Lumen Multi-Agent", page_icon="🦁", layout="wide")

def main():
    # Sidebar de Navegação
    st.sidebar.title("🦁 Alea-Lumen")
    page = st.sidebar.radio("Navegação", ["💬 Chat com Agentes", "⚙️ Admin / Treinamento"])

    if page == "💬 Chat com Agentes":
        exibir_chat()
    else:
        exibir_admin()

if __name__ == "__main__":
    main()