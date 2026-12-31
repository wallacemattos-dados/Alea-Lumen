from database.connection import get_connection

print("🔧 Recriando tabela de Logs para suportar Compliance...")

sql_drop = "DROP TABLE IF EXISTS interactions"

sql_create = '''
    CREATE TABLE interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        user_name TEXT,
        sector TEXT,
        agent_name TEXT,
        user_query TEXT,
        ai_response TEXT,
        topic_category TEXT,     -- Nova Coluna
        attached_files TEXT,     -- Nova Coluna
        input_tokens INTEGER,
        output_tokens INTEGER,
        total_tokens INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
'''

try:
    with get_connection() as conn:
        conn.execute(sql_drop)
        print("🗑️ Tabela antiga removida.")
        
        conn.execute(sql_create)
        print("✨ Nova tabela 'interactions' criada com colunas de Compliance.")
        
        conn.commit()
        print("✅ Sucesso! Reinicie o Streamlit e teste o chat.")
        
except Exception as e:
    print(f"❌ Erro: {e}")