from database.connection import get_connection
from services.auth_service import hash_password 

with get_connection() as conn:
    cursor = conn.cursor()
    #create a table
    cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                usuario INTEGER DEFAULT 1,
                setor TEXT NOT NULL
            )
        ''')
    conn.commit()

with get_connection() as conn:
    cursor = conn.cursor()
    #create a table
    cursor.execute('''
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                message TEXT NOT NULL,
                details TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
        ''')
    conn.commit()

with get_connection() as conn:
    cursor = conn.cursor()
    admin_exists = cursor.execute(
        "SELECT 1 FROM users WHERE usuario = 0"
    ).fetchone()

    if not admin_exists:
        cursor.execute("""
            INSERT INTO users (email, password, usuario, setor)
            VALUES ('Admin', ?, 0, 'Admin')
        """, (hash_password("Admin"),))