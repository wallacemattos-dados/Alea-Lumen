from database.connection import get_connection

print("🔧 Iniciando reparo no esquema do banco de dados...")

# SQL correto com TODAS as colunas necessárias
create_table_sql = '''
    CREATE TABLE interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        user_name TEXT,         -- Coluna que estava faltando
        sector TEXT,            -- Coluna que estava faltando
        agent_name TEXT,
        user_query TEXT,
        ai_response TEXT,
        input_tokens INTEGER,
        output_tokens INTEGER,
        total_tokens INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
'''

try:
    with get_connection() as conn:
        # conn.cursor() não é estritamente necessário se usar o execute direto da conexão 
        # (dependendo da implementação do sqlite3), mas é mais seguro.
        cursor = conn.cursor()
        
        # 1. Apaga a tabela antiga (que está incompleta)
        print("🗑️  Excluindo tabela 'interactions' antiga...")
        cursor.execute("DROP TABLE IF EXISTS interactions")
        
        # 2. Cria a tabela nova do zero
        print("🔨 Criando nova tabela 'interactions' completa...")
        cursor.execute(create_table_sql)
        
        conn.commit()
        print("✅ Sucesso! O banco de dados foi atualizado.")
        print("🚀 Pode rodar o 'streamlit run app.py' agora.")

except Exception as e:
    print(f"❌ Erro ao reparar banco: {e}")