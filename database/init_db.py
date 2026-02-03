from connection import get_connection 

with get_connection() as conn:
    cursor = conn.cursor()
    #create a table
    cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                email TEXT NOT NULL,
                password TEXT NOT NULL,
                usuario INTEGER DEFAULT 1,
                setor TEXT NOT NULL
            )
        ''')
    conn.commit()
