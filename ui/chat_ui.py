import streamlit as st
import time
from services.llm_service import get_ai_response
from services.agent_service import agents_for_user, can_access_agent

def exibir_chat():
    st.header("💬 Chat Corporativo")

    # --- 1. IDENTIFICAÇÃO DO USUÁRIO (CONTEXTO) ---
    # O login grava os dados em st.session_state["user_info"] (ver ui/login_page.py).
    user_session = st.session_state.get("user_info") or {}
    user_id = user_session.get("id")
    user_name = user_session.get("usuario", "Convidado")
    user_role = user_session.get("role")
    user_sector = user_session.get("setor") or "Geral"

    # --- 2. SELEÇÃO DO AGENTE (somente os liberados para o setor do usuário) ---
    agents = agents_for_user(user_role, user_sector)
    if not agents:
        st.error("⚠️ Nenhum agente disponível para o seu setor. Peça a um administrador.")
        return

    # Mapeia ID -> Nome para o Selectbox
    agent_options = {agent_id: data['name'] for agent_id, data in agents.items()}
    
    col_sel, col_info = st.columns([3, 1])
    
    with col_sel:
        # O usuário escolhe com quem quer falar
        selected_agent_id = st.selectbox(
            "Falar com:", 
            options=list(agent_options.keys()), 
            format_func=lambda x: agent_options[x]
        )
    
    # Recupera os dados completos do agente escolhido
    current_agent = agents[selected_agent_id]
    if not can_access_agent(current_agent, user_role, user_sector):
        st.error("Acesso negado a este agente.")
        return
    
    with col_info:
        # Mostra cargo/função do agente
        st.info(f"**{current_agent.get('role', 'Assistente')}**")

    st.divider()

    # --- 3. HISTÓRICO DE MENSAGENS ---
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Botão para limpar histórico visual (não apaga o banco de logs)
    if st.sidebar.button("🗑️ Limpar Conversa Atual"):
        st.session_state.messages = []
        st.rerun()

    # Renderiza mensagens anteriores
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # --- 4. INPUT E RESPOSTA ---
    if prompt := st.chat_input(f"Digite sua dúvida para {current_agent['name']}..."):
        
        # 4.1. Exibe e salva mensagem do usuário
        st.chat_message("user").markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        # 4.2. Gera resposta da IA
        with st.chat_message("assistant"):
            with st.spinner(f"{current_agent['name']} está analisando..."):
                
                # CHAMADA AO LLM SERVICE
                # Passamos TODOS os dados necessários para o RAG e para o LOG
                resposta = get_ai_response(
                    user_query=prompt,
                    
                    # Cérebro do Agente
                    system_instruction=current_agent['system_prompt'],
                    collection_name=current_agent['collection_name'],
                    
                    # Dados para Auditoria/Compliance
                    user_id=user_id,
                    user_name=user_name,
                    sector=user_sector,
                    agent_name=current_agent['name']
                )
                
                st.markdown(resposta)
        
        # 4.3. Salva resposta no histórico
        st.session_state.messages.append({"role": "assistant", "content": resposta})