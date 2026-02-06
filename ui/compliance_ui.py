import streamlit as st
import plotly.express as px
from services.log_service import get_logs_dataframe, get_top_topics_text
from services.llm_service import get_ai_response

def exibir_compliance():
    st.header("🛡️ Painel de Governança e Compliance")
    
    # Busca dados do banco via log_service
    df = get_logs_dataframe()

    if df.empty:
        st.warning("Ainda não há interações registradas no sistema.")
        return

    # --- KPIs ---
    total_tokens = df['total_tokens'].sum()
    total_chats = len(df)
    
    # Layout de Métricas
    col1, col2, col3 = st.columns(3)
    col1.metric("Total de Tokens", f"{total_tokens:,.0f}")
    col2.metric("Interações", total_chats)
    
    # Setor mais ativo
    top_sector = df['sector'].mode()[0] if not df.empty else "N/A"
    col3.metric("Setor + Ativo", top_sector)

    st.divider()

    # --- GRÁFICOS ---
    c1, c2 = st.columns(2)
    
    with c1:
        # Gráfico: Consumo de Tokens por Setor
        # Agrupa pelo nome da coluna 'sector' (conforme criado no log_service)
        if 'sector' in df.columns:
            fig_sector = px.pie(df, names='sector', values='total_tokens', title='Consumo de Tokens por Setor')
            st.plotly_chart(fig_sector, use_container_width=True)
    
    with c2:
        # Gráfico: Tokens por Agente
        if 'agent_name' in df.columns:
            # Agrupa para somar tokens por agente
            df_agent = df.groupby('agent_name')['total_tokens'].sum().reset_index()
            fig_agent = px.bar(df_agent, x='agent_name', y='total_tokens', color='agent_name', title='Volume por Agente')
            st.plotly_chart(fig_agent, use_container_width=True)

    # --- ANÁLISE DE TÓPICOS (IA sobre IA) ---
    st.subheader("🔥 Análise de Tópicos (Compliance)")
    st.caption("A IA analisa as últimas 50 mensagens para identificar tendências de risco ou interesse.")
    
    if st.button("Gerar Relatório de Tópicos"):
        text_data = get_top_topics_text()
        if text_data:
            with st.spinner("O Auditor Virtual está lendo os logs..."):
                prompt_auditoria = (
                    "Você é um Auditor de Compliance. Analise as perguntas dos usuários abaixo. "
                    "1. Liste os 5 principais assuntos corporativos discutidos. "
                    "2. Indique se há algum tema sensível ou fora do padrão. "
                    "Seja direto e use bullet points."
                )
                # O próprio sistema usa o LLM para analisar os logs
                analise = get_ai_response(
                    user_query=text_data, 
                    system_instruction=prompt_auditoria, 
                    # Passamos IDs fictícios para não gerar loop infinito de log
                    user_id=None, 
                    agent_name="AUDITOR_SISTEMA"
                )
                st.markdown(analise)
        else:
            st.info("Dados insuficientes para análise de tendências.")

    st.divider()
    
    # --- TABELA DE AUDITORIA ---
    st.subheader("🕵️ Registro Detalhado")
    # Exibe colunas relevantes para auditoria
    cols_to_show = ['created_at', 'user_name', 'sector', 'agent_name', 'user_query', 'total_tokens']
    st.dataframe(df[cols_to_show], use_container_width=True)
