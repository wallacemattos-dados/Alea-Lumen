import streamlit as st
import time
from services.document_service import process_uploaded_file
from services.llm_service import get_ai_response

def exibir_chat():
    st.header("🦁 Alea-Lumen | Corporate AI")

    # --- 1. BARRA LATERAL (Upload de Arquivos) ---
    with st.sidebar:
        st.header("📂 Base de Conhecimento")
        st.write("Envie PDFs para a IA estudar.")
        
        uploaded_file = st.file_uploader("Escolha um arquivo PDF", type=["pdf"])
        
        # Botão para processar o arquivo
        if uploaded_file and st.button("Processar Arquivo"):
            with st.spinner("Lendo e vetorizando..."):
                resultado = process_uploaded_file(uploaded_file)
                
                if resultado["status"] == "success":
                    st.success("✅ Arquivo aprendido com sucesso!")
                    st.toast(resultado["details"]) # Notificação flutuante
                else:
                    st.error(f"❌ Erro: {resultado['message']}")

        st.divider()
        if st.button("🧹 Limpar Memória da IA"):
            from database.vector_store import clear_database
            clear_database()
            st.success("Memória limpa!")
            time.sleep(1)
            st.rerun()

    # --- 2. GESTÃO DO ESTADO DO CHAT (Memória da Sessão) ---
    # Se não tiver histórico ainda, cria uma lista vazia
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # --- 3. EXIBIR MENSAGENS ANTIGAS ---
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # --- 4. CAIXA DE PERGUNTA (Input do Usuário) ---
    if prompt := st.chat_input("Pergunte sobre os documentos enviados..."):
        # 4.1. Exibe a pergunta do usuário
        st.chat_message("user").markdown(prompt)
        # Salva no histórico
        st.session_state.messages.append({"role": "user", "content": prompt})

        # 4.2. Gera a resposta da IA
        with st.chat_message("assistant"):
            with st.spinner("Pensando..."):
                # Chama nosso Backend (Service)
                resposta = get_ai_response(prompt)
                st.markdown(resposta)
        
        # Salva a resposta no histórico
        st.session_state.messages.append({"role": "assistant", "content": resposta})