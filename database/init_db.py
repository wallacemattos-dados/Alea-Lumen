import os
import sys

from database.connection import get_connection
from services.auth_service import hash_password

MIN_ADMIN_PASSWORD_LENGTH = 8


def init_db() -> None:
    """Cria o esquema SQLite e, se configurado por variáveis de ambiente, o admin inicial.

    O admin só é criado quando ADMIN_EMAIL e ADMIN_PASSWORD estão definidas.
    Não existe usuário nem senha padrão.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                nivel INTEGER DEFAULT 1,
                setor TEXT NOT NULL,
                created_at DATETIME NOT NULL DEFAULT (CURRENT_TIMESTAMP),
                updated_at DATETIME NOT NULL DEFAULT (CURRENT_TIMESTAMP)
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                message TEXT NOT NULL,
                details TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Auditoria das ações de administração sobre usuários (usada por audit_event).
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS user_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id_admin INTEGER,
                user_id_target INTEGER,
                action TEXT NOT NULL,
                details TEXT,
                created_at DATETIME NOT NULL DEFAULT (CURRENT_TIMESTAMP)
            )
            """
        )
        # Interações com a IA (usada por log_service e pelo painel de compliance).
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                user_name TEXT,
                sector TEXT,
                agent_name TEXT,
                user_query TEXT,
                ai_response TEXT,
                topic_category TEXT,
                attached_files TEXT,
                input_tokens INTEGER,
                output_tokens INTEGER,
                total_tokens INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        cursor.execute(
            """
            CREATE TRIGGER IF NOT EXISTS trg_users_set_updated_at
            AFTER UPDATE ON users
            FOR EACH ROW
            BEGIN
                UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END;
            """
        )
        conn.commit()

    _create_initial_admin()


def _create_initial_admin() -> None:
    email = (os.getenv("ADMIN_EMAIL") or "").strip()
    password = os.getenv("ADMIN_PASSWORD") or ""

    with get_connection() as conn:
        admin_exists = conn.execute("SELECT 1 FROM users WHERE nivel = 0").fetchone()
        if admin_exists:
            return

        if not email or not password:
            print(
                "Nenhum administrador existe. Defina ADMIN_EMAIL e ADMIN_PASSWORD no .env "
                "e rode novamente, ou use: python -m database.create_user --nivel 0 "
                "--usuario NOME --email EMAIL --setor SETOR"
            )
            return

        if len(password) < MIN_ADMIN_PASSWORD_LENGTH:
            raise SystemExit(
                f"ADMIN_PASSWORD deve ter ao menos {MIN_ADMIN_PASSWORD_LENGTH} caracteres."
            )

        conn.execute(
            """
            INSERT INTO users (usuario, email, password, nivel, setor)
            VALUES ('Admin', ?, ?, 0, 'Admin')
            """,
            (email, hash_password(password)),
        )
        conn.commit()
        print(f"Administrador criado: {email}")


if __name__ == "__main__":
    init_db()
    sys.exit(0)
