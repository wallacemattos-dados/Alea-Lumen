import streamlit as st
import time
from services.llm_service import get_ai_response
from services.agent_service import load_agents

def exibir_chat():
    st.header("💬 Chat Corporativo")

    # --- 1. IDENTIFICAÇÃO DO USUÁRIO (CONTEXTO) ---
    # Tenta pegar os dados reais do login (se auth estiver implementado)
    user_session = st.session_state.get("user", {})
    
    # Se não houver login real, usamos valores de "Convidado" para não quebrar o log
    # (Ou você pode manter os inputs na sidebar para teste manual, como deixei comentado abaixo)
    user_id = user_session.get("id", None) 
    user_name = user_session.get("usuario", "Convidado")
    user_sector = user_session.get("role", "Geral") # Ou 'setor' se estiver no dict do user

    # --- DEBUG/SIMULAÇÃO (Opcional: Descomente se quiser testar setores sem fazer login) ---
    # with st.sidebar:
    #     st.divider()
    #     st.caption("👤 Simulação de Identidade")
    #     user_name = st.text_input("Nome", user_name)
    #     user_sector = st.selectbox("Setor", ["TI", "RH", "Financeiro", "Jurídico"], index=0)
    # -------------------------------------------------------------------------------------

    # --- 2. SELEÇÃO DO AGENTE ---
    agents = load_agents()
    if not agents:
        st.error("⚠️ Nenhum agente configurado. Vá na aba 'Admin' para criar um.")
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