import streamlit as st
import time
from services.llm_service import get_ai_response
from services.agent_service import load_agents

def exibir_chat():
    st.header("🦁 Alea-Lumen | Multi-Agent Chat")

    # --- 1. SELEÇÃO DO ESPECIALISTA ---
    # Carrega os agentes criados no Admin
    agents = load_agents()
    
    # Se não houver agentes (arquivo vazio ou erro), previne crash
    if not agents:
        st.error("Nenhum agente encontrado. Vá em 'Admin' e crie um especialista.")
        return

    # Mapeia ID -> Nome para exibir bonito no Selectbox
    agent_options = {agent_id: data['name'] for agent_id, data in agents.items()}
    
    # Layout do cabeçalho
    col_sel, col_info = st.columns([3, 1])
    
    with col_sel:
        selected_agent_id = st.selectbox(
            "Com quem você quer falar hoje?", 
            options=list(agent_options.keys()), 
            format_func=lambda x: agent_options[x]
        )
    
    # Pega os dados completos do agente selecionado
    current_agent = agents[selected_agent_id]
    
    with col_info:
        st.info(f"Cargo:\n**{current_agent.get('role', 'Assistente')}**")

    st.divider()

    # --- 2. GERENCIAMENTO DE ESTADO (Histórico) ---
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Botãozinho na sidebar para limpar a tela
    with st.sidebar:
        st.markdown("### Controles")
        if st.button("🗑️ Limpar Conversa"):
            st.session_state.messages = []
            st.rerun()

    # --- 3. EXIBIÇÃO DO CHAT ---
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # --- 4. INPUT E RESPOSTA ---
    if prompt := st.chat_input(f"Digite sua dúvida para {current_agent['name']}..."):
        
        # 4.1. Usuário fala
        st.chat_message("user").markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        # 4.2. Agente responde
        with st.chat_message("assistant"):
            with st.spinner(f"{current_agent['name']} está consultando a base de conhecimento..."):
                
                # --- O PULO DO GATO ---
                # Aqui passamos a 'collection_name' específica deste agente.
                # O Jurídico só busca na coleção 'juridico', o RH na 'rh', etc.
                resposta = get_ai_response(
                    user_query=prompt,
                    system_instruction=current_agent['system_prompt'],
                    collection_name=current_agent['collection_name']
                )
                
                st.markdown(resposta)
        
        # 4.3. Salva resposta no histórico
        st.session_state.messages.append({"role": "assistant", "content": resposta})
