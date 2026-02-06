import pandas as pd
import datetime
from database import connection

def init_interaction_db():
    """
    Cria a tabela de interações com colunas para Auditoria (Tópico e Anexos).
    """
    with connection.get_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                user_name TEXT,
                sector TEXT,
                agent_name TEXT,
                user_query TEXT,         -- Conteúdo restrito
                ai_response TEXT,        -- Conteúdo restrito
                topic_category TEXT,     -- NOVO: Teor para Compliance
                attached_files TEXT,     -- NOVO: Rastreabilidade de arquivos
                input_tokens INTEGER,
                output_tokens INTEGER,
                total_tokens INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')
        conn.commit()

def log_interaction(user_id, user_name, sector, agent_name, query, response, topic="Geral", files=""):
    """
    Registra a interação completa.
    Os parâmetros 'topic' e 'files' são opcionais para compatibilidade, mas ideais para compliance.
    """
    # Estimativa de tokens
    input_tokens = len(query) // 4
    output_tokens = len(response) // 4
    total_tokens = input_tokens + output_tokens
    
    timestamp = datetime.datetime.now()

    try:
        with connection.get_connection() as conn:
            conn.execute('''
                INSERT INTO interactions 
                (user_id, user_name, sector, agent_name, user_query, ai_response, topic_category, attached_files, input_tokens, output_tokens, total_tokens, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, user_name, sector, agent_name, query, response, topic, files, input_tokens, output_tokens, total_tokens, timestamp))
            conn.commit()
    except Exception as e:
        print(f"⚠️ Erro ao salvar log de interação: {e}")

def get_compliance_dataframe():
    """
    Retorna o DataFrame 'Blindado' para o Compliance.
    Renomeia as colunas para ficar bonito na tela e NÃO traz o texto cru.
    """
    query = """
        SELECT created_at, user_name, sector, agent_name, 
               topic_category as 'Teor da Conversa', 
               attached_files as 'Anexos Usados', 
               total_tokens 
        FROM interactions ORDER BY id DESC
    """
    with connection.get_connection() as conn:
        try:
            df = pd.read_sql_query(query, conn)
            return df
        except Exception as e:
            print(f"Erro ao ler logs: {e}")
            return pd.DataFrame()

def get_logs_dataframe():
    """Retorna todos os dados (para uso Admin/Debug se necessário)"""
    with connection.get_connection() as conn:
        try:
            return pd.read_sql_query("SELECT * FROM interactions ORDER BY id DESC", conn)
        except:
            return pd.DataFrame()

def get_top_topics_text():
    """Recupera textos para a IA fazer a análise de tendências"""
    try:
        with connection.get_connection() as conn:
            cursor = conn.execute("SELECT user_query FROM interactions ORDER BY id DESC LIMIT 50")
            rows = cursor.fetchall()
            if not rows: return ""
            return "\n".join([row[0] for row in rows])
    except:
        return ""

# Garante que a tabela exista
init_interaction_db()