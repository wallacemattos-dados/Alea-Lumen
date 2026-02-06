from database.connection import get_connection

print("🔧 Atualizando estrutura do banco de dados...")

with get_connection() as conn:
    try:
        conn.execute("ALTER TABLE interactions ADD COLUMN topic_category TEXT")
        print("✅ Coluna 'topic_category' adicionada.")
    except Exception as e:
        print(f"ℹ️ Coluna 'topic_category' já existe ou erro: {e}")

    try:
        conn.execute("ALTER TABLE interactions ADD COLUMN attached_files TEXT")
        print("✅ Coluna 'attached_files' adicionada.")
    except Exception as e:
        print(f"ℹ️ Coluna 'attached_files' já existe ou erro: {e}")
    
    conn.commit()
    print("🏁 Banco de dados pronto para Compliance!")