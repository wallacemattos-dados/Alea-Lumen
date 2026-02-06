import streamlit as st
from services.agent_service import create_agent, load_agents, delete_agent
from services.document_service import process_uploaded_file
from database.vector_store import clear_collection

def exibir_admin():
    st.header("🛠️ Fábrica de Agentes")
    st.markdown("Crie bots especialistas com suas próprias bases de conhecimento.")

    # --- 1. CRIAR NOVO AGENTE ---
    with st.expander("➕ Criar Novo Especialista", expanded=False):
        with st.form("new_agent_form"):
            col1, col2 = st.columns(2)
            new_name = col1.text_input("Nome do Agente", placeholder="Ex: Jurídico Bot")
            new_id = col2.text_input("ID único (sem espaços)", placeholder="juridico_01")
            new_role = st.text_input("Função", placeholder="Ex: Especialista em Contratos")
            new_prompt = st.text_area("Persona / Instruções (Prompt do Sistema)", 
                                      placeholder="Você é um advogado sênior. Responda apenas baseando-se nas cláusulas...")
            
            submitted = st.form_submit_button("Criar Agente")
            if submitted:
                if new_name and new_id and new_prompt:
                    create_agent(new_id, new_name, new_role, new_prompt)
                    st.success(f"Agente {new_name} criado!")
                    st.rerun()
                else:
                    st.error("Preencha todos os campos.")

    st.divider()

    # --- 2. GERENCIAR AGENTES EXISTENTES ---
    agents = load_agents()
    
    # Selecionar Agente para Editar/Treinar
    agent_options = {id: data['name'] for id, data in agents.items()}
    selected_agent_id = st.selectbox("Selecione um Agente para Gerenciar:", list(agent_options.keys()), format_func=lambda x: agent_options[x])
    
    if selected_agent_id:
        agent_data = agents[selected_agent_id]
        collection = agent_data['collection_name']

        st.info(f"🤖 **{agent_data['name']}** - {agent_data['role']}")
        st.caption(f"Prompt: {agent_data['system_prompt'][:100]}...")

        col_train, col_danger = st.columns(2)

        # --- TREINAMENTO (UPLOAD) ---
        with col_train:
            st.subheader("📚 Treinamento")
            uploaded_file = st.file_uploader(f"Adicionar PDF à mente de {agent_data['name']}", type=["pdf"], key=f"uploader_{selected_agent_id}")
            
            if uploaded_file and st.button("Processar Documento", key=f"proc_{selected_agent_id}"):
                with st.spinner("Lendo e aprendendo..."):
                    # AQUI ESTÁ O SEGREDO: Mandamos para a coleção específica
                    res = process_uploaded_file(uploaded_file, collection_name=collection)
                    if res["status"] == "success":
                        st.success("Documento assimilado!")
                    else:
                        st.error(res["message"])

        # --- ZONA DE PERIGO ---
        with col_danger:
            st.subheader("⚠️ Ações")
            if st.button("Limpar Memória deste Agente", type="primary"):
                clear_collection(collection)
                st.success("Memória apagada.")
            
            if selected_agent_id != "default":
                if st.button("🗑️ Excluir Agente", type="primary"):
                    delete_agent(selected_agent_id)
                    st.rerun()
