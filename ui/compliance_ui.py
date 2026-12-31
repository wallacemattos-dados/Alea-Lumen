import streamlit as st
import plotly.express as px
import pandas as pd
from services.log_service import get_compliance_dataframe, get_top_topics_text
from services.llm_service import get_ai_response

def exibir_compliance():
    st.title("🛡️ Painel de Auditoria e Custos")
    st.info("Visão completa de gastos e conversas realizadas.")

    # 1. Carrega Dados
    df = get_compliance_dataframe()

    if df.empty:
        st.warning("Nenhum dado registrado ainda.")
        return

    # 2. Métricas de Custo (KPIs)
    # Usamos os nomes exatos definidos no log_service
    total_tokens = df['Custo (Tokens)'].sum()
    total_chats = len(df)
    
    # Custo estimado (ex: $0.35 por milhão de tokens input+output misto)
    custo_usd = (total_tokens / 1_000_000) * 0.35
    
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Tokens", f"{total_tokens:,.0f}")
    c2.metric("Custo Estimado", f"${custo_usd:.4f}")
    c3.metric("Interações", total_chats)

    st.divider()

    # 3. Gráficos
    c1, c2 = st.columns(2)
    with c1:
        # Gastos por Setor
        if 'Setor' in df.columns:
            df_setor = df.groupby('Setor')['Custo (Tokens)'].sum().reset_index()
            fig = px.pie(df_setor, names='Setor', values='Custo (Tokens)', title='Gastos por Setor')
            st.plotly_chart(fig, use_container_width=True)
            
    with c2:
        # Gastos por Agente
        if 'Agente' in df.columns:
            df_agente = df.groupby('Agente')['Custo (Tokens)'].sum().reset_index()
            fig = px.bar(df_agente, x='Agente', y='Custo (Tokens)', title='Gastos por Agente')
            st.plotly_chart(fig, use_container_width=True)

    #st.divider()

    # 4. Tabela Detalhada (O que foi conversado)
    #st.subheader("🕵️ Detalhes das Conversas")
    #st.dataframe(df, use_container_width=True, hide_index=True)
    
    # 5. Botão de Análise IA
    st.divider()
    if st.button("🤖 Analisar Riscos com IA"):
        texto = get_top_topics_text()
        if texto:
            with st.spinner("Auditando..."):
                resp = get_ai_response(
                    user_query=texto,
                    system_instruction="Analise essas conversas e aponte riscos de compliance.",
                    agent_name="AUDITOR_IA" # Impede log recursivo
                )
                st.markdown(resp)