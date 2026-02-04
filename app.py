import streamlit as st
from ui.chat_ui import exibir_chat

# Configuração da Página (Título, Ícone, Layout)
st.set_page_config(
    page_title="Alea-Lumen AI",
    page_icon="🦁",
    layout="wide"
)

# Roteamento Simples (Para teste manual)
def main():
    # Aqui futuramente entra a lógica de Login
    # Por enquanto, vamos direto para o chat
    exibir_chat()

if __name__ == "__main__":
    main()