# Arquivo: reset_db.py
from database.connection import get_connection

print("🔧 Iniciando Manutenção do Banco de Dados...")

# SQL para recriar a tabela com a estrutura COMPLETA para Compliance
sql_structure = '''
    CREATE TABLE interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        user_name TEXT,
        sector TEXT,
        agent_name TEXT,
        
        -- DADOS DA CONVERSA (AUDITORIA)
        user_query TEXT,         -- Pergunta do Usuário
        ai_response TEXT,        -- Resposta da IA
        topic_category TEXT,     -- Categoria (ex: Jurídico, TI)
        attached_files TEXT,     -- Arquivos usados no contexto
        
        -- DADOS DE CUSTO (GASTOS)
        input_tokens INTEGER,
        output_tokens INTEGER,
        total_tokens INTEGER,
        
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
'''

try:
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # 1. Remove a tabela antiga para evitar conflitos de coluna
        print("🗑️  Removendo tabela de logs antiga...")
        cursor.execute("DROP TABLE IF EXISTS interactions")
        
        # 2. Cria a nova tabela limpa
        print("🔨 Criando nova tabela de auditoria...")
        cursor.execute(sql_structure)
        
        conn.commit()
        print("✅ Sucesso! O banco de dados está pronto para auditoria completa.")
        print("🚀 Agora execute 'streamlit run app.py'")

except Exception as e:
    print(f"❌ Erro ao reparar banco: {e}")