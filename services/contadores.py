import json
from collections import defaultdict
import datetime
import os
import sys
from pathlib import Path
#Para ler contexto---------------------------------------------------------------------
from database.vector_store import get_vectorstore, search_context

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import get_connection
from services.llm_service import get_ai_response

# ====== FUNÇÕES PARA OBTER DADOS DOS USUÁRIOS ======

def get_user_info(user_id):
    """
    Retorna informações do usuário pelo ID.
   
    Args:
        user_id: ID do usuário
       
    Returns:
        dict com 'id', 'nome', 'email' e 'setor', ou None se não encontrado
    """
    conn = get_connection()
    if not conn:
        return None
        
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, email, setor FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
   
    if user:
        return {
            "id": user[0],
            "nome": user[1],
            "email": user[2],
            "setor": user[3]
        }
    return None




def get_all_users():
    """
    Retorna todos os usuários do banco de dados.
   
    Returns:
        Lista de dicts com 'id', 'nome' (email) e 'setor'
    """
    conn = get_connection()
    if not conn:
        return []
        
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, email, setor FROM users")
    users = cursor.fetchall()
    conn.close()
   
    return [
        {"id": u[0], "nome": u[1], "email": u[2], "setor": u[3]} for u in users
    ]


def get_users_name_sector_email():
    """
    Retorna apenas nome, setor e email dos usuarios.

    Returns:
        Lista de dicts com 'nome', 'setor' e 'email'
    """
    conn = get_connection()
    if not conn:
        return []

    cursor = conn.cursor()
    cursor.execute("SELECT nome, setor, email FROM users")
    users = cursor.fetchall()
    conn.close()

    return [{"nome": u[0], "setor": u[1], "email": u[2]} for u in users]


#--------------------------------------------------------------------------------------------------------------------------
# Rankeando os setores com mais usuários da Alea-Lumen
# Vamos mostar em uma tabela os setores com mais usuários da Alea-Lumen


def get_users_by_sector_ranking():
    """
    Retorna ranking dos setores com mais usuários.
   
    Returns:
        Lista de dicts com 'setor', 'total_usuarios' e 'ranking'
    """
    users = get_users_name_sector_email()
    if not users:
        return []

    sector_counts = {}
    for user in users:
        setor = user.get("setor")
        if setor:
            sector_counts[setor] = sector_counts.get(setor, 0) + 1

    sectors = sorted(sector_counts.items(), key=lambda item: item[1], reverse=True)

    return [
        {
            "ranking": idx + 1,
            "setor": setor,
            "total_usuarios": total
        }
        for idx, (setor, total) in enumerate(sectors)
    ]




def show_sector_users_table():
    """
    Exibe tabela formatada dos setores com mais usuários.
    """
    ranking = get_users_by_sector_ranking()
   
    print("\n" + "=" * 70)
    print("RANKING DE USUÁRIOS POR SETOR")
    print("=" * 70)
    print(f"{'RANKING':<10} {'SETOR':<30} {'TOTAL DE USUÁRIOS':<20}")
    print("-" * 70)
   
    for item in ranking:
        print(f"{item['ranking']:<10} {item['setor']:<30} {item['total_usuarios']:<20}")
   
    print("=" * 70)
    print("=" * 70 + "\n")
   
    return ranking

#--------------------------------------------------------------------------------------------------------------------------------
#Total de usuários da Alea-Lumen

def show_total_users_table():
    """
    Exibe tabela com o total de usuarios.
    """
    users = get_users_name_sector_email()
    total_users = len(users)

    print("=" * 40)
    print("TOTAL DE USUARIOS")
    print("=" * 40)
    print(f"{'TOTAL':<10} {'USUARIOS':<20}")
    print("-" * 40)
    print(f"{'':<10} {total_users:<20}")
    print("=" * 40 + "\n")
#----------------------------------------------------------------------------------------------------------------------------

# ====== SISTEMA DE AUDITORIA E ANALYTICS ======


#Aqui nesse arquivo está sendo criado o banco de dados, ao qual as informações
#para a auditoria estão sendo gravados.

#----------------------------------------------------------------------------------------------------------------------------


def log_interaction(user_id=None, context=None, response=None, attachments=None):
    """
    Registra os dados de interação para fins de observabilidade.
    """


    log_entry = {
        "timestamp": datetime.datetime.now().isoformat(),
        "user_id": user_id, #Usuário que está usando
        "context_summary": context[:100] if context else "", # Contexto do usuário
        "full_context": context,           # Para investigação
        "attachments": attachments or [],
        "flagged_inappropriate": False
    }
    # Banco de dados
   
    return log_entry
#-----------------------------------------------------------------------------------------------------------------


if __name__ == "__main__":
    show_sector_users_table()
    show_total_users_table()


#-----------------------------------------------------------------------------------------------------------------
# Nessa parte do código estamos mostrando a tabela de atualizações que foram feitas nos cadastros dos usuários 
# importando a tabela audit_users do arquivo init_db.py e mostrando ela formatada para o usuário, mostrando o que foi atualizado, quem fez a atualização e quando foi feita a atualização


def get_audit_users():
    """
    Retorna todos os registros da tabela audit_users.

    Returns:
        Lista de dicts com todas as colunas da tabela audit_users.
    """
    conn = get_connection()
    if not conn:
        return []

    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, user_id_admin, user_id_target, action, details, created_at
        FROM audit_users
        ORDER BY created_at DESC
        """
    )
    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "id": row[0],
            "user_id_admin": row[1],
            "user_id_target": row[2],
            "action": row[3],
            "details": row[4],
            "created_at": row[5],
        }
        for row in rows
    ]


def show_audit_users_table():
    """
    Exibe a tabela audit_users com todas as colunas.
    """
    rows = get_audit_users()

    print("\n" + "=" * 110)
    print("AUDITORIA DE USUARIOS (audit_users)")
    print("=" * 110)
    print(
        f"{'ID':<6} {'ADMIN':<10} {'ALVO':<10} {'ACAO':<20} {'DETALHES':<40} {'CRIADO EM':<20}"
    )
    print("-" * 110)

    for item in rows:
        details = item["details"] if item["details"] is not None else ""
        print(
            f"{item['id']:<6} {item['user_id_admin']:<10} {item['user_id_target']:<10} "
            f"{item['action']:<20} {details:<40} {item['created_at']:<20}"
        )

    print("=" * 110 + "\n")

    return rows

if __name__ == "__main__":
    show_audit_users_table()

#-----------------------------------------------------------------------------------------------------------------------
# Nessa parte do código estamos exportando os contexto 

CONTEXT_USAGE_FILE = PROJECT_ROOT / "config" / "context_usage.json"


def _normalize_context_text(context_text):
    if not context_text:
        return ""
    return " ".join(context_text.split())


def _load_context_usage():
    if not CONTEXT_USAGE_FILE.exists():
        return {}
    try:
        with open(CONTEXT_USAGE_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_context_usage(data):
    CONTEXT_USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CONTEXT_USAGE_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=True, indent=2)


def _build_context_text(user_query, k=4):
    docs = search_context(user_query, k=k)
    if not docs:
        return "Nenhum documento específico encontrado no banco de dados."
    return "\n\n".join([doc.page_content for doc in docs])


def record_context_usage(user_query, user_id=None, k=4):
    context_text = _build_context_text(user_query, k=k)
    entry = record_context_text_usage(context_text, user_id=user_id)
    return context_text, entry


def record_context_text_usage(context_text, user_id=None):
    normalized = _normalize_context_text(context_text)
    if not normalized:
        return None

    data = _load_context_usage()
    entry = data.get(normalized, {
        "count": 0,
        "last_seen": None,
        "sample": context_text,
        "user_ids": []
    })

    entry["count"] += 1
    entry["last_seen"] = datetime.datetime.now().isoformat()
    if user_id and user_id not in entry["user_ids"]:
        entry["user_ids"].append(user_id)

    data[normalized] = entry
    _save_context_usage(data)
    return entry


def get_contexts_ranking(limit=20):
    data = _load_context_usage()
    ordered = sorted(data.items(), key=lambda item: item[1].get("count", 0), reverse=True)
    ranking = []
    for idx, (context_key, entry) in enumerate(ordered[:limit]):
        sample = entry.get("sample", "")
        preview = sample if len(sample) <= 90 else f"{sample[:87]}..."
        ranking.append({
            "ranking": idx + 1,
            "total": entry.get("count", 0),
            "contexto": preview,
            "last_seen": entry.get("last_seen")
        })
    return ranking


def show_contexts_ranking_table(limit=20):
    ranking = get_contexts_ranking(limit=limit)
    print("\n" + "=" * 110)
    print("RANKING DOS 20 CONTEXTOS MAIS ACESSADOS")
    print("=" * 110)
    print(f"{'RANKING':<10} {'TOTAL':<10} {'ULTIMO USO':<24} {'CONTEXTO (PREVIEW)':<60}")
    print("-" * 110)

    for item in ranking:
        last_seen = item["last_seen"] or "-"
        print(
            f"{item['ranking']:<10} {item['total']:<10} {last_seen:<24} {item['contexto']:<60}"
        )

    print("=" * 110 + "\n")
    return ranking


def get_ai_response_with_context_tracking(user_query, user_id=None, system_instruction=None, k=4):
    response = get_ai_response(user_query, system_instruction=system_instruction)
    context_text, entry = record_context_usage(user_query, user_id=user_id, k=k)
    return response, context_text, entry








