import json

import pytest

from services import agent_service


@pytest.fixture
def agentes(tmp_path, monkeypatch):
    arquivo = tmp_path / "agents.json"
    monkeypatch.setattr(agent_service, "AGENTS_FILE", str(arquivo))
    arquivo.write_text(
        json.dumps(
            {
                "geral": {"name": "Geral", "role": "r", "system_prompt": "p", "collection_name": "c1"},
                "juridico": {
                    "name": "Jurídico", "role": "r", "system_prompt": "p",
                    "collection_name": "c2", "allowed_sectors": ["Jurídico", "Diretoria"],
                },
            }
        ),
        encoding="utf-8",
    )
    return arquivo


def ids(role, setor):
    return set(agent_service.agents_for_user(role, setor))


def test_usuario_do_setor_ve_agente_restrito(agentes):
    assert ids("NORMAL", "Jurídico") == {"geral", "juridico"}
    assert ids("NORMAL", "jurídico") == {"geral", "juridico"}


def test_outro_setor_nao_ve_agente_restrito(agentes):
    assert ids("NORMAL", "RH") == {"geral"}
    assert ids("NORMAL", None) == {"geral"}


def test_admin_ve_todos(agentes):
    assert ids("ADMIN", "Admin") == {"geral", "juridico"}


def test_criar_agente_com_setores_e_alterar(agentes):
    agent_service.create_agent("fin", "Financeiro", "r", "p", "Financeiro, Financeiro , ")
    assert agent_service.load_agents()["fin"]["allowed_sectors"] == ["Financeiro"]
    assert ids("NORMAL", "RH") == {"geral"}
    assert agent_service.set_agent_sectors("fin", [])
    assert "fin" in ids("NORMAL", "RH")
    assert not agent_service.set_agent_sectors("nao-existe", ["X"])
