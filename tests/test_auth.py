import json

from database.init_db import init_db
from services import auth_service


def criar_usuario(db, email="ana@exemplo.com", senha="senha-da-ana-123", nivel=1, setor="Jurídico"):
    init_db()
    with db.get_connection() as conn:
        conn.execute(
            "INSERT INTO users (usuario, email, password, nivel, setor) VALUES (?, ?, ?, ?, ?)",
            ("Ana", email, auth_service.hash_password(senha), nivel, setor),
        )
        conn.commit()


def test_login_devolve_setor_e_token_com_setor(db):
    criar_usuario(db)
    resp = json.loads(auth_service.login("ana@exemplo.com", "senha-da-ana-123"))
    assert resp["success"] is True
    assert resp["user"]["setor"] == "Jurídico"
    assert resp["user"]["role"] == "NORMAL"
    payload = auth_service.decode_token(resp["token"])
    assert payload["setor"] == "Jurídico"
    auth = json.loads(auth_service.require_auth(resp["token"]))
    assert auth["user"]["setor"] == "Jurídico"


def test_login_rejeita_senha_errada_e_admin_admin(db):
    criar_usuario(db)
    assert json.loads(auth_service.login("ana@exemplo.com", "errada"))["success"] is False
    assert json.loads(auth_service.login("Admin", "Admin"))["success"] is False


def test_audit_event_grava_em_user_audit(db):
    init_db()
    auth_service.audit_event("users.create", 1, {"x": 1}, user_id_admin=7)
    with db.get_connection() as conn:
        row = conn.execute("SELECT user_id_admin, action FROM user_audit").fetchone()
    assert (row["user_id_admin"], row["action"]) == (7, "users.create")
