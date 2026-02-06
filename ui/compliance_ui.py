import streamlit as st
import pandas as pd
import plotly.express as px
import sys
from pathlib import Path

# Adicionar o diretório raiz ao path para imports (boas práticas)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Tenta importar serviços existentes (Contadores de Usuários)
# Se não existirem, o código não quebra.
try:
    from services.contadores import (
        show_sector_users_table,
        show_total_users_table,
        show_audit_users_table
    )
except ImportError:
    # Fallback caso o arquivo contadores.py não exista ainda
    def show_sector_users_table(): return []
    def show_total_users_table(): return []
    def show_audit_users_table(): return []

# Importações dos Novos Serviços Refatorados
from services.log_service import get_compliance_dataframe, get_top_topics_text
from services.llm_service import get_ai_response


def exibir_compliance():
    """
    Renderiza o Painel de Compliance.
    Nota: Removemos st.set_page_config pois esta função é chamada pelo app.py principal.
    """
    
    st.title("🛡️ Painel de Compliance e Governança")
    st.markdown("### Monitoramento de uso, auditoria ética e proteção de dados (LGPD)")
    
    # Aviso de Privacidade
    st.info("🔒 **Visualização Restrita:** O conteúdo integral das conversas (prompts e respostas) está oculto. "
            "Este painel exibe apenas metadados, classificação de tópicos e anexos utilizados.")
    
    st.markdown("---")
    
    # ===== BUSCAR DADOS (BLINDADOS) =====
    # DataFrame seguro: Sem colunas de texto cru, mas com 'Teor' e 'Anexos'
    df_logs = get_compliance_dataframe()
    
    # ===== SEÇÃO 1: KPIs DO CHAT =====
    st.subheader("📊 KPIs de Interação (Chat)")
    
    if not df_logs.empty:
        total_tokens = df_logs['total_tokens'].sum()
        total_chats = len(df_logs)
        # Moda estatística para pegar o setor mais frequente
        top_sector = df_logs['sector'].mode()[0] if 'sector' in df_logs.columns else "N/A"
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total de Tokens Consumidos", f"{total_tokens:,.0f}")
        col2.metric("Total de Interações", total_chats)
        col3.metric("Setor Mais Ativo", top_sector)
    else:
        st.warning("Ainda não há interações de chat registradas no sistema.")
    
    st.markdown("---")
    
    # ===== SEÇÃO 2: ANÁLISE VISUAL (GRÁFICOS) =====
    st.subheader("📈 Análise de Comportamento e Riscos")
    
    if not df_logs.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            # Gráfico 1: Uso por Setor
            if 'sector' in df_logs.columns:
                try:
                    fig_sector = px.pie(df_logs, names='sector', values='total_tokens', 
                                     title='Distribuição de Custo (Tokens) por Setor', hole=0.4)
                    st.plotly_chart(fig_sector, use_container_width=True)
                except Exception as e:
                    st.error(f"Erro no gráfico de setores: {e}")
        
        with col2:
            # Gráfico 2: Tópicos Mais Recorrentes (NOVO)
            # A coluna 'Teor da Conversa' vem do SQL renomeada
            if 'Teor da Conversa' in df_logs.columns:
                try:
                    # Conta a frequência dos tópicos
                    top_topics = df_logs['Teor da Conversa'].value_counts().head(10).reset_index()
                    top_topics.columns = ['Teor', 'Qtd']
                    
                    fig_topic = px.bar(top_topics, x='Teor', y='Qtd', 
                                     title='Top 10 Temas/Teores Abordados', color='Qtd')
                    st.plotly_chart(fig_topic, use_container_width=True)
                except Exception as e:
                    st.error(f"Erro no gráfico de tópicos: {e}")

        # Gráfico 3: Uso por Agente (Full Width)
        if 'agent_name' in df_logs.columns:
            try:
                df_agent = df_logs.groupby('agent_name')['total_tokens'].sum().reset_index()
                fig_agent = px.bar(df_agent, x='agent_name', y='total_tokens', 
                                 color='agent_name', title='Consumo por Agente Especialista')
                st.plotly_chart(fig_agent, use_container_width=True)
            except Exception as e:
                st.warning(f"Erro ao carregar gráfico de agentes: {e}")

    st.markdown("---")
    
    # ===== SEÇÃO 3: AUDITORIA IA (TENDÊNCIAS) =====
    st.subheader("🔥 Relatório de Inteligência (Auditoria IA)")
    st.caption("A IA analisa as perguntas (em ambiente seguro) e gera um resumo executivo para o Compliance.")
    
    col_btn, col_res = st.columns([1, 4])
    
    with col_btn:
        btn_analise = st.button("Gerar Relatório de Riscos", type="primary")
        
    if btn_analise:
        text_data = get_top_topics_text()
        if text_data:
            with st.spinner("🤖 O Auditor Virtual está analisando os logs..."):
                prompt_auditoria = (
                    "Você é um Auditor de Compliance Sênior. Analise as perguntas dos usuários fornecidas. "
                    "1. Liste os 5 principais assuntos corporativos discutidos. "
                    "2. Indique se há algum tema sensível, vazamento de dados ou uso indevido. "
                    "3. Sugira uma ação de mitigação se necessário. "
                    "Seja direto, formal e use bullet points."
                )
                try:
                    # Chamada atualizada para a nova assinatura do llm_service
                    analise = get_ai_response(
                        user_query=text_data, 
                        system_instruction=prompt_auditoria,
                        collection_name="corporate_docs", # Padrão
                        user_id=None, # Usuário sistema
                        user_name="SYSTEM_AUDIT",
                        sector="Compliance",
                        agent_name="AUDITOR_IA"
                    )
                    with col_res:
                        st.success("Análise Concluída")
                        st.markdown(analise)
                except Exception as e:
                    st.error(f"Erro ao gerar relatório: {e}")
        else:
            st.info("Dados insuficientes para análise de tendências.")
    
    st.markdown("---")

    # ===== SEÇÃO 4: TABELA DETALHADA (LGPD SAFE) =====
    st.subheader("📋 Registro Detalhado de Interações (Anonimizado)")
    
    if not df_logs.empty:
        # Mostra a tabela que veio do get_compliance_dataframe()
        # Ela já contém: Data, Usuário, Setor, Agente, Teor, Anexos, Tokens
        st.dataframe(df_logs, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhuma interação registrada ainda.")

    st.markdown("---")

    # ===== SEÇÃO 5: GESTÃO DE USUÁRIOS (LEGADO/ADMIN) =====
    # Mantido do seu código original para mostrar dados de cadastro
    with st.expander("👤 Dados de Cadastro e Ações Administrativas (Admin)"):
        st.subheader("Usuários por Setor")
        try:
            sector_data = show_sector_users_table()
            if sector_data:
                st.dataframe(pd.DataFrame(sector_data), use_container_width=True)
            else:
                st.write("Sem dados de setores.")
        except Exception:
            st.write("Módulo de contadores não disponível.")

        st.divider()

        st.subheader("Logs de Ações Administrativas")
        try:
            audit_data = show_audit_users_table()
            if audit_data:
                df_audit = pd.DataFrame(audit_data)
                # Renomear para ficar bonito
                rename_map = {
                    'id': 'ID', 'user_id_admin': 'Admin', 'user_id_target': 'Alvo',
                    'action': 'Ação', 'details': 'Detalhes', 'created_at': 'Data'
                }
                # Renomeia apenas colunas que existem
                df_audit = df_audit.rename(columns={k:v for k,v in rename_map.items() if k in df_audit.columns})
                st.dataframe(df_audit, use_container_width=True)
            else:
                st.write("Sem ações administrativas registradas.")
        except Exception:
            st.write("Logs administrativos indisponíveis.")

# Bloco para teste isolado (opcional)
if __name__ == "__main__":
    # Simula o app.py chamando a função
    st.set_page_config(layout="wide")
    exibir_compliance()