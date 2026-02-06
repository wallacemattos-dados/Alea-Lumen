import pandas as pd
import datetime
from database import connection

def init_interaction_db():
    # A inicialização real agora é feita pelo reset_db.py para garantir,
    # mas mantemos aqui para novas instalações.
    pass 

def log_interaction(user_id, user_name, sector, agent_name, query, response, topic="Geral", files=""):
    """
    Registra a conversa completa e calcula os custos (tokens).
    """
    # Estimativa de tokens (1 token ~= 4 caracteres)
    input_tokens = len(query) // 4
    output_tokens = len(response) // 4
    total_tokens = input_tokens + output_tokens
    
    timestamp = datetime.datetime.now()

    # Se user_id for None (usuário não logado), tentamos salvar mesmo assim com NULL
    try:
        with connection.get_connection() as conn:
            conn.execute('''
                INSERT INTO interactions 
                (user_id, user_name, sector, agent_name, user_query, ai_response, topic_category, attached_files, input_tokens, output_tokens, total_tokens, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, user_name, sector, agent_name, query, response, topic, files, input_tokens, output_tokens, total_tokens, timestamp))
            conn.commit()
    except Exception as e:
        print(f"⚠️ Erro ao salvar log: {e}")

def get_compliance_dataframe():
    """
    Retorna a tabela para o painel de Compliance.
    Traz: Quem, Quando, O Que (Pergunta/Resposta) e Quanto (Tokens).
    """
    query = """
        SELECT 
            created_at as 'Data', 
            user_name as 'Usuário', 
            sector as 'Setor', 
            agent_name as 'Agente', 
            user_query as 'Pergunta',        -- AGORA VISÍVEL
            ai_response as 'Resposta IA',    -- AGORA VISÍVEL
            attached_files as 'Contexto',
            total_tokens as 'Custo (Tokens)'
        FROM interactions 
        ORDER BY id DESC
    """
    with connection.get_connection() as conn:
        try:
            return pd.read_sql_query(query, conn)
        except Exception:
            return pd.DataFrame()

def get_top_topics_text():
    """Texto para IA analisar tendências"""
    try:
        with connection.get_connection() as conn:
            cursor = conn.execute("SELECT user_query FROM interactions ORDER BY id DESC LIMIT 50")
            rows = cursor.fetchall()
            if rows: return "\n".join([row[0] for row in rows])
            return ""
    except:
        return ""