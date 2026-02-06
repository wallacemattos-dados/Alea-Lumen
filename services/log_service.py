import pandas as pd
import datetime
from database import connection

def init_interaction_db():
    """
    Creates the specific table for chat auditing (Compliance).
    Links to the existing 'users' table found in db_users.db.
    """
    with connection.get_connection() as conn:
        # We use the existing connection structure
        conn.execute('''
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                user_name TEXT,         -- Denormalized for easier display
                sector TEXT,            -- Denormalized for easier display
                agent_name TEXT,
                user_query TEXT,
                ai_response TEXT,
                input_tokens INTEGER,
                output_tokens INTEGER,
                total_tokens INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        ''')
        conn.commit()

def log_interaction(user_id: int, user_name: str, sector: str, agent_name: str, query: str, response: str):
    """
    Logs a chat interaction into the database.
    """
    # Token estimation (approx. 4 chars per token)
    input_tokens = len(query) // 4
    output_tokens = len(response) // 4
    total_tokens = input_tokens + output_tokens
    
    timestamp = datetime.datetime.now()

    try:
        with connection.get_connection() as conn:
            conn.execute('''
                INSERT INTO interactions 
                (user_id, user_name, sector, agent_name, user_query, ai_response, input_tokens, output_tokens, total_tokens, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, user_name, sector, agent_name, query, response, input_tokens, output_tokens, total_tokens, timestamp))
            conn.commit()
    except Exception as e:
        # Fallback print, as we shouldn't break the chat flow
        print(f"Error saving chat interaction: {e}")

def get_logs_dataframe():
    """
    Returns interaction data formatted for the Dashboard (Pandas).
    """
    with connection.get_connection() as conn:
        try:
            # Reads directly from the DB into a DataFrame
            df = pd.read_sql_query("SELECT * FROM interactions ORDER BY id DESC", conn)
            return df
        except Exception:
            return pd.DataFrame()

def get_top_topics_text():
    """
    Retrieves the last 50 questions for AI semantic analysis.
    """
    try:
        with connection.get_connection() as conn:
            cursor = conn.execute("SELECT user_query FROM interactions ORDER BY id DESC LIMIT 50")
            rows = cursor.fetchall()
        
        if not rows:
            return ""
        
        # Joins the questions (row[0] is the user_query column)
        return "\n".join([row[0] for row in rows])
    except Exception:
        return ""

# Ensures the table exists upon import
init_interaction_db()