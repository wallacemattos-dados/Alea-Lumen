import os
import sys
from pathlib import Path

os.environ.setdefault("JWT_SECRET_KEY", "segredo-de-teste-com-mais-de-32-bytes!!")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest


@pytest.fixture
def db(tmp_path, monkeypatch):
    """Banco SQLite isolado por teste."""
    from database import connection

    monkeypatch.setattr(connection, "DB_PATH", tmp_path / "test.db")
    monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    return connection
