import streamlit as st
from services.llm_service import get_ai_response
from services.agent_service import load_agents

def exibir_chat():
    st.header("💬 Chat Corporativo")

    # --- SIMULAÇÃO DE LOGIN (SIDEBAR) ---
    with st.sidebar:
        st.divider()
        st.subheader("👤 Identificação")
        user_name = st.text_input("Seu Nome", "Colaborador", key="user_name")
        user_sector = st.selectbox("Seu Setor", ["TI", "RH", "Financeiro", "Jurídico", "Vendas"], key="user_sector")
        st.caption("Isso será registrado na auditoria.")

    # ... (Seletor de Agentes igual ao anterior) ...
    agents = load_agents()
    if not agents:
        st.error("Nenhum agente configurado.")
        return

    agent_options = {id: data['name'] for id, data in agents.items()}
    
    col1, col2 = st.columns([3, 1])
    with col1:
        selected_agent_id = st.selectbox("Falar com:", list(agent_options.keys()), format_func=lambda x: agent_options[x])
    
    current_agent = agents[selected_agent_id]
    
    # ... (Histórico e Chat Display igual) ...
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Digite sua mensagem..."):
        st.chat_message("user").markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("assistant"):
            with st.spinner("Processando..."):
                # --- MUDANÇA: Passamos os dados do usuário para o log ---
                resposta = get_ai_response(
                    user_query=prompt,
                    system_instruction=current_agent['system_prompt'],
                    collection_name=current_agent['collection_name'],
                    user_id=user_name,       # <--- NOVO
                    sector=user_sector,      # <--- NOVO
                    agent_name=current_agent['name'] # <--- NOVO
                )
                st.markdown(resposta)
        
        st.session_state.messages.append({"role": "assistant", "content": resposta})