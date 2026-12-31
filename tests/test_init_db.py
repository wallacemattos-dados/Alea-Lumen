import pytest

from database.init_db import init_db


def tables(conn):
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def test_cria_todas_as_tabelas(db):
    init_db()
    with db.get_connection() as conn:
        assert {"users", "logs", "user_audit", "interactions"} <= tables(conn)


def test_nao_cria_admin_padrao(db):
    init_db()
    with db.get_connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_cria_admin_pelo_ambiente(db, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "admin@exemplo.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "uma-senha-forte")
    init_db()
    init_db()  # idempotente
    with db.get_connection() as conn:
        rows = conn.execute("SELECT email, nivel, password FROM users").fetchall()
    assert len(rows) == 1
    assert rows[0]["email"] == "admin@exemplo.com" and rows[0]["nivel"] == 0
    assert rows[0]["password"] != "uma-senha-forte"


def test_rejeita_senha_curta(db, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "admin@exemplo.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "curta")
    with pytest.raises(SystemExit):
        init_db()
