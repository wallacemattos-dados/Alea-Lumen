# ui/admin_ui.py
import streamlit as st

from ui.common import guard_role, parse, NIVEL_LABEL
from services.auth_service import listar_usuarios, criar_usuario, atualizar_usuario, deletar_usuario
from services.agent_service import create_agent, load_agents, delete_agent, set_agent_sectors, normalize_sectors
from services.document_service import process_uploaded_file
from database.vector_store import clear_collection


def _users_table(data: list[dict]):
    if not data:
        st.info("Nenhum usuário encontrado.")
        return

    rows = []
    for u in data:
        rows.append({
            "ID": u.get("id"),
            "Usuário": u.get("usuario"),
            "Email": u.get("email"),
            "Setor": u.get("setor"),
            "Nível": u.get("nivel"),
            "Role": {0: "ADMIN", 1: "NORMAL", 2: "COMPLIANCE"}.get(u.get("nivel"), "NORMAL"),
        })
    rows.sort(key=lambda x: (x["ID"] is None, x["ID"]))
    st.dataframe(rows, use_container_width=True, hide_index=True)


def exibir_admin():
    guard_role("ADMIN")
    token = st.session_state["token"]

    st.title("🧩 Gerenciar Usuários & Agentes")
    st.caption("Área administrativa: CRUD de usuários + fábrica de agentes (IA).")

    tab_users, tab_agents = st.tabs(["👥 Usuários", "🛠️ Agentes"])

    # ------------------ TAB: USUÁRIOS (CRUD) ------------------
    with tab_users:
        st.header("👥 Gerenciar Usuários")
        st.divider()

        resp = parse(listar_usuarios(token))
        if resp.get("success"):
            _users_table(resp.get("data", []))
        else:
            st.error(resp.get("message", "Erro ao listar usuários"))

        st.divider()
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("➕ Criar usuário")
            with st.form("create_user", clear_on_submit=True):
                usuario = st.text_input("Usuário (nome)")
                email = st.text_input("Email")
                password = st.text_input("Senha", type="password")
                nivel = st.selectbox("Nível", [0, 1, 2], format_func=lambda x: {0:"ADMIN",1:"NORMAL",2:"COMPLIANCE"}[x])
                setor = st.text_input("Setor")

                if st.form_submit_button("Criar", type="primary"):
                    r = parse(criar_usuario(token, usuario, email, password, int(nivel), setor))
                    (st.success if r.get("success") else st.error)(r.get("message", "Sem mensagem"))
                    st.rerun()

        with col2:
            st.subheader("✏️ Atualizar usuário (parcial)")
            st.caption("Deixe em branco o que NÃO quer alterar.")
            with st.form("update_user"):
                target_id = st.number_input("ID", min_value=1, step=1)
                usuario_opt = st.text_input("Usuário (opcional)")
                email_opt = st.text_input("Email (opcional)")
                setor_opt = st.text_input("Setor (opcional)")
                senha_opt = st.text_input("Senha (opcional)", type="password")
                nivel_opt = st.selectbox(
                    "Nível (opcional)", ["manter", 0, 1, 2],
                    format_func=lambda x: "manter" if x == "manter" else {0:"ADMIN",1:"NORMAL",2:"COMPLIANCE"}[x]
                )

                if st.form_submit_button("Atualizar", type="primary"):
                    nivel_val = None if nivel_opt == "manter" else int(nivel_opt)
                    r = parse(atualizar_usuario(
                        token,
                        int(target_id),
                        usuario=usuario_opt or None,
                        email=email_opt or None,
                        password=senha_opt or None,
                        nivel=nivel_val,
                        setor=setor_opt or None
                    ))
                    (st.success if r.get("success") else st.error)(r.get("message", "Sem mensagem"))
                    st.rerun()

            st.subheader("🗑️ Deletar usuário")
            del_id = st.number_input("ID para deletar", min_value=1, step=1, key="del_user_id")
            st.warning("Ação irreversível.")
            if st.button("Deletar", type="primary"):
                r = parse(deletar_usuario(token, int(del_id)))
                (st.success if r.get("success") else st.error)(r.get("message", "Sem mensagem"))
                st.rerun()

    # ------------------ TAB: AGENTES ------------------
    with tab_agents:
        st.header("🛠️ Fábrica de Agentes")
        st.markdown("Crie bots especialistas com suas próprias bases de conhecimento.")

        with st.expander("➕ Criar Novo Especialista", expanded=False):
            with st.form("new_agent_form"):
                col1, col2 = st.columns(2)
                new_name = col1.text_input("Nome do Agente", placeholder="Ex: Jurídico Bot")
                new_id = col2.text_input("ID único (sem espaços)", placeholder="juridico_01")
                new_role = st.text_input("Função", placeholder="Ex: Especialista em Contratos")
                new_prompt = st.text_area(
                    "Persona / Instruções (Prompt do Sistema)",
                    placeholder="Você é um advogado sênior. Responda apenas baseando-se nas cláusulas..."
                )
                new_sectors = st.text_input(
                    "Setores com acesso (separados por vírgula)",
                    placeholder="Jurídico, Diretoria. Vazio = todos os usuários",
                )

                submitted = st.form_submit_button("Criar Agente", type="primary")
                if submitted:
                    if new_name and new_id and new_prompt:
                        create_agent(new_id, new_name, new_role, new_prompt, new_sectors)
                        st.success(f"Agente {new_name} criado!")
                        st.rerun()
                    else:
                        st.error("Preencha todos os campos.")

        st.divider()

        agents = load_agents()
        if not agents:
            st.info("Nenhum agente encontrado.")
            return

        agent_options = {id: data['name'] for id, data in agents.items()}
        selected_agent_id = st.selectbox(
            "Selecione um Agente para Gerenciar:",
            list(agent_options.keys()),
            format_func=lambda x: agent_options[x]
        )

        if selected_agent_id:
            agent_data = agents[selected_agent_id]
            collection = agent_data['collection_name']

            st.info(f"🤖 **{agent_data['name']}** - {agent_data['role']}")
            st.caption(f"Prompt: {agent_data['system_prompt'][:100]}...")

            current_sectors = normalize_sectors(agent_data.get("allowed_sectors"))
            sectors_input = st.text_input(
                "Setores com acesso (separados por vírgula; vazio = todos)",
                value=", ".join(current_sectors),
                key=f"sectors_{selected_agent_id}",
            )
            if st.button("Salvar acesso", key=f"save_sectors_{selected_agent_id}"):
                set_agent_sectors(selected_agent_id, sectors_input)
                st.success("Acesso atualizado.")
                st.rerun()

            col_train, col_danger = st.columns(2)

            with col_train:
                st.subheader("📚 Treinamento")
                uploaded_file = st.file_uploader(
                    f"Adicionar PDF à mente de {agent_data['name']}",
                    type=["pdf"],
                    key=f"uploader_{selected_agent_id}"
                )

                if uploaded_file and st.button("Processar Documento", key=f"proc_{selected_agent_id}", type="primary"):
                    with st.spinner("Lendo e aprendendo..."):
                        res = process_uploaded_file(uploaded_file, collection_name=collection)
                        if res.get("status") == "success":
                            st.success("Documento assimilado!")
                        else:
                            st.error(res.get("message", "Falha ao processar documento"))

            with col_danger:
                st.subheader("⚠️ Ações")
                if st.button("Limpar Memória deste Agente", type="primary"):
                    clear_collection(collection)
                    st.success("Memória apagada.")

                if selected_agent_id != "default":
                    if st.button("🗑️ Excluir Agente", type="primary"):
                        delete_agent(selected_agent_id)
                        st.rerun()