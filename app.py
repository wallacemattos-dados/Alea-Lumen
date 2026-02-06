import streamlit as st
from ui.chat_ui import exibir_chat
from ui.admin_ui import exibir_admin
from ui.compliance_ui import exibir_compliance # <--- NOVO IMPORT

st.set_page_config(page_title="Alea-Lumen", page_icon="🦁", layout="wide")

def main():
    st.sidebar.title("🦁 Alea-Lumen")
    page = st.sidebar.radio("Navegação", [
        "💬 Chat Corporativo", 
        "⚙️ Admin / Agentes", 
        "🛡️ Compliance & Logs" # <--- NOVA OPÇÃO
    ])

    if page == "💬 Chat Corporativo":
        exibir_chat()
    elif page == "⚙️ Admin / Agentes":
        exibir_admin()
    else:
        exibir_compliance()

if __name__ == "__main__":
    main()