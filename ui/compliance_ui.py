##------------------------------------------------------------------------------------------------------------
import streamlit as st
import pandas as pd
import plotly.express as px
import sys
from pathlib import Path

# Adicionar o diretório raiz ao path para imports
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.contadores import (
    show_sector_users_table,
    show_total_users_table,
    show_audit_users_table
)
from services.log_service import get_logs_dataframe, get_top_topics_text
from services.llm_service import get_ai_response


def main():
    """Função principal da tela de compliance"""
    st.set_page_config(
        page_title="Compliance e Governança",
        page_icon="🔐",
        layout="wide"
    )
    
    st.title("🛡️ Painel de Compliance e Governança")
    st.markdown("---")
    
    # ===== SEÇÃO 1: KPIs PRINCIPAIS =====
    st.subheader("📊 KPIs Principais")
    
    # Buscar dados dos logs
    df_logs = get_logs_dataframe()
    
    if not df_logs.empty:
        total_tokens = df_logs['total_tokens'].sum()
        total_chats = len(df_logs)
        top_sector = df_logs['sector'].mode()[0] if 'sector' in df_logs.columns else "N/A"
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total de Tokens", f"{total_tokens:,.0f}")
        col2.metric("Interações", total_chats)
        col3.metric("Setor Mais Ativo", top_sector)
    else:
        st.warning("Ainda não há interações registradas no sistema.")
    
    st.markdown("---")
    
    # ===== SEÇÃO 2: USUÁRIOS POR SETOR =====
    st.subheader("👥 Usuários por Setor")
    try:
        sector_data = show_sector_users_table()
        if sector_data:
            df_sectors = pd.DataFrame(sector_data)
            st.dataframe(df_sectors, use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum dado de setores disponível")
    except Exception as e:
        st.error(f"Erro ao carregar tabela de setores: {e}")
    
    st.markdown("---")
    
    # ===== SEÇÃO 3: TOTAL DE USUÁRIOS =====
    st.subheader("👤 Total de Usuários")
    try:
        sector_data = show_sector_users_table()
        if sector_data:
            total = sum(item['total_usuarios'] for item in sector_data)
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Total de Usuários", total)
            with col2:
                st.metric("Ativos", total)
    except Exception as e:
        st.error(f"Erro ao carregar total de usuários: {e}")
    
    st.markdown("---")
    
    # ===== SEÇÃO 4: GRÁFICOS DE ANÁLISE =====
    st.subheader("📈 Análise de Consumo")
    
    if not df_logs.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            # Gráfico: Consumo de Tokens por Setor
            if 'sector' in df_logs.columns:
                try:
                    fig_sector = px.pie(df_logs, names='sector', values='total_tokens', 
                                       title='Consumo de Tokens por Setor')
                    st.plotly_chart(fig_sector, use_container_width=True)
                except Exception as e:
                    st.warning(f"Erro ao carregar gráfico de setores: {e}")
        
        with col2:
            # Gráfico: Tokens por Agente
            if 'agent_name' in df_logs.columns:
                try:
                    df_agent = df_logs.groupby('agent_name')['total_tokens'].sum().reset_index()
                    fig_agent = px.bar(df_agent, x='agent_name', y='total_tokens', 
                                      color='agent_name', title='Volume por Agente')
                    st.plotly_chart(fig_agent, use_container_width=True)
                except Exception as e:
                    st.warning(f"Erro ao carregar gráfico de agentes: {e}")
    
    st.markdown("---")
    
    # ===== SEÇÃO 5: ANÁLISE DE TÓPICOS =====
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
                try:
                    analise = get_ai_response(
                        user_query=text_data, 
                        system_instruction=prompt_auditoria, 
                        user_id=None, 
                        agent_name="AUDITOR_SISTEMA"
                    )
                    st.markdown(analise)
                except Exception as e:
                    st.error(f"Erro ao gerar relatório: {e}")
        else:
            st.info("Dados insuficientes para análise de tendências.")
    
    st.markdown("---")
    
    # ===== SEÇÃO 6: AUDITORIA DE USUÁRIOS =====
    st.subheader("🔍 Auditoria de Usuários")
    try:
        audit_data = show_audit_users_table()
        if audit_data:
            df_audit = pd.DataFrame(audit_data)
            df_audit = df_audit.rename(columns={
                'id': 'ID',
                'user_id_admin': 'Admin ID',
                'user_id_target': 'Usuário ID',
                'action': 'Ação',
                'details': 'Detalhes',
                'created_at': 'Data/Hora'
            })
            st.dataframe(df_audit, use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum registro de auditoria disponível")
    except Exception as e:
        st.error(f"Erro ao carregar auditoria de usuários: {e}")
    
    st.markdown("---")
    
    # ===== SEÇÃO 7: REGISTRO DETALHADO =====
    st.subheader("📋 Registro Detalhado de Interações")
    if not df_logs.empty:
        try:
            cols_to_show = [col for col in ['created_at', 'user_name', 'sector', 'agent_name', 'user_query', 'total_tokens'] 
                          if col in df_logs.columns]
            st.dataframe(df_logs[cols_to_show], use_container_width=True)
        except Exception as e:
            st.error(f"Erro ao carregar registro detalhado: {e}")
    else:
        st.info("Nenhuma interação registrada ainda")


if __name__ == "__main__":
    main()

#------------------------------------------------------------------------------------------------------------






























