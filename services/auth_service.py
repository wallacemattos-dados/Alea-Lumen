import bcrypt
import json
from database import connection

current_user = None

def log_error(action: str, message: str, details: str = None):
    try:
        user = current_user_info()
        user_id = user["id"] if user else None

        with connection.get_connection() as conn:
            conn.execute("""
                INSERT INTO logs (user_id, action, message, details)
                VALUES (?, ?, ?, ?)
            """, (user_id, action, message, details))
            conn.commit()

    except Exception:
        # log nunca pode derrubar o sistema
        pass

def hash_password(password: str) -> str:
    '''
    Essa função recebe uma senha em texto simples e retorna a senha
    hasheada usando o algoritmo bcrypt.

    Argumentos:
    password -- A senha em texto simples a ser hasheada.
    Retorna:
    A senha hasheada como uma string.
    '''
    hashed = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    )
    return hashed.decode("utf-8")

def verificar_password(password: str, hashed: str) -> bool:
    '''
    Essa função verifica se a senha em texto simples corresponde à
    senha hasheada.

    Argumentos:
    password -- A senha em texto simples a ser verificada.
    hashed -- A senha hasheada para comparação.
    Retorna:
    True se a senha corresponder, False caso contrário.
    '''
    return bcrypt.checkpw(
        password.encode("utf-8"),
        hashed.encode("utf-8")
    )

def login(email: str, password: str):
    '''
    Essa função verifica as credenciais do usuário para login.

    Argumentos:
    email -- O email do usuário.
    password -- A senha em texto simples do usuário.
    Retorna:
    Um dicionário com os dados do usuário se as credenciais forem válidas, None caso contrário.
    '''
    global current_user
    try: 
        with connection.get_connection() as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

        # Não revela se foi email ou senha
        if not user:
            return json.dumps({
                "success": False,
                "message": "Email ou senha inválidos"
            })

        if not verificar_password(password, user["password"]):
            return json.dumps({
                "success": False,
                "message": "Senha inválida"
            })

        # Permissões e front
        if user["usuario"] == 0:
            role = "ADMIN"
            front = "/admin"
            can_write = True
        elif user["usuario"] == 1:
            role = "NORMAL"
            front = "/user"
            can_write = True
        elif user["usuario"] == 2:
            role = "COMPLIANCE"
            front = "/compliance"
            can_write = False
        else:
            return json.dumps({
                "success": False,
                "message": "Nível de usuário inválido"
            })

        current_user = user["email"]
        return json.dumps({
            "success": True,
            "id": user["id"],
            "email": user["email"],
            "setor": user["setor"],
            "role": role,
            "can_write": can_write,
            "front": front
        })
    except Exception as e:
        log_error(
            action="login",
            message="Erro ao realizar login",
            details=str(e))
        return json.dumps({
            "success": False,
            "message": "Erro interno ao realizar login"
        })

def logout():
    '''
    Essa função realiza o logout do usuário atualmente logado.

    Retorna:
    None -- Limpa a variável global que armazena o usuário logado.
    '''
    global current_user
    current_user = None

def current_user_info():
    '''
    Essa função retorna as informações do usuário atualmente logado.

    Retorna:
    Um dicionário com as informações do usuário logado, ou None se nenhum usuário estiver logado.
    '''
    if not current_user:
        return None

    with connection.get_connection() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (current_user,)
        ).fetchone()

    if not user:
        return None

    return json.dumps({
        "id": user["id"],
        "email": user["email"],
        "setor": user["setor"],
        "usuario": user["usuario"]
    })

def require_login():
    try:
        user = current_user_info()
        if not user:
            return json.dumps({
                "success": False,
                "message": "Usuário não autenticado"
            })

        return json.dumps({
            "success": True,
            "user": user
        })

    except Exception as e:
        log_error(
            action="REQUIRE_LOGIN",
            message="Erro ao validar usuário logado",
            details=str(e)
        )
        return json.dumps({
            "success": False,
            "message": "Erro interno de autenticação"
        })

def require_admin():
    try:
        login_result = json.loads(require_login())
        if not login_result["success"]:
            return json.dumps(login_result)

        user = json.loads(login_result["user"])
        if user["usuario"] != 0:
            return json.dumps({
                "success": False,
                "message": "Acesso permitido apenas para ADMIN"
            })

        return json.dumps({
            "success": True,
            "user": user
        })

    except Exception as e:
        log_error(
            action="REQUIRE_ADMIN",
            message="Erro ao validar permissão de admin",
            details=str(e)
        )
        return json.dumps({
            "success": False,
            "message": "Erro interno de autorização"
        })

def criar_usuario(email: str, password: str, usuario: int, setor: str):
    '''
    Essa função verifica se o email já está cadastrado e cria um novo usuário
    no banco de dados com a senha hasheada.

    Argumentos:
    email -- O email do usuário.
    password -- A senha em texto simples do usuário.
    usuario -- O nível do usuário (0 para admin, 1 para usuário normal e 2 para compliance).
    setor -- O setor do usuário.
    Retorna:
    None -- Insere o novo usuário no banco de dados.
    '''
    auth = json.loads(require_admin())
    if not auth["success"]:
        return json.dumps(auth)
    
    try: 
        with connection.get_connection() as conn:
                cursor = conn.cursor()

                # 🔍 Verifica se o email já existe
                cursor.execute(
                    "SELECT 1 FROM users WHERE email = ?",
                    (email,)
                )
                if cursor.fetchone():
                    return json.dumps({
                        "success": False,
                        "message": "Usuário já está cadastrado"
                    })

                hashed_password = hash_password(password)
                cursor.execute("""
                    INSERT INTO users (email, password, usuario, setor)
                    VALUES (?, ?, ?, ?)
                """, (email, hashed_password, usuario, setor))
                conn.commit()
                return json.dumps({
                    "success": True,
                    "message": "Usuário criado com sucesso"
                })
    except Exception as e:
        log_error(
            action="criar_usuario",
            message="Erro ao criar usuário",
            details=str(e))
        return json.dumps({
            "success": False,
            "message": "Erro interno ao criar usuário"
        })

def listar_usuarios():
    '''
    Essa função retorna uma lista de todos os usuários cadastrados no banco de dados.

    Retorna:
    Uma lista de dicionários, cada um contendo as informações de um usuário.
    '''
    auth = json.loads(require_login())
    if not auth["success"]:
        return json.dumps(auth)
    
    try:
        with connection.get_connection() as conn:
            users = conn.execute(
                "SELECT id, email, setor, usuario FROM users"
                ).fetchall()

        return json.dumps({
            "success": True,
            "data": [dict(u) for u in users]
        })
    except Exception as e:
        log_error(
            action="listar_usuarios",
            message="Erro ao listar usuários",
            details=str(e))
        return json.dumps({
            "success": False,
            "message": "Erro interno ao buscar usuários"
        })

def atualizar_usuario(target_user_id: int, email: str, password: str, usuario: int, setor: str):
    '''
    Essa função atualiza as informações de um usuário existente no banco de dados.

    Argumentos:
    target_user_id -- O ID do usuário a ser atualizado.
    email -- O novo email do usuário.
    usuario -- O novo nível do usuário (0 para admin, 1 para usuário normal e 2 para compliance).
    setor -- O novo setor do usuário.
    Retorna:
    None -- Atualiza as informações do usuário no banco de dados.
    '''
    auth = json.loads(require_admin())
    if not auth["success"]:
        return json.dumps(auth)
    try:
        with connection.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE users
                SET email = ?, password = ?, usuario = ?, setor = ?
                WHERE id = ?
            """, (email, hash_password(password), usuario, setor, target_user_id))
            conn.commit()
        return json.dumps({
            "success": True,
            "message": "Usuário atualizado com sucesso"
        })
    except Exception as e:
        log_error(
            action="atualizar_usuario",
            message="Erro ao atualizar usuário",
            details=str(e))
        return json.dumps({
            "success": False,
            "message": "Erro interno ao atualizar usuário"
        })

def verificar_deletar_usuario(target_user_id: int) -> bool:
    '''
    Essa função verifica se um usuário pode ser deletado.

    Argumentos:
    target_user_id -- O ID do usuário a ser verificado.
    Retorna:
    True se o usuário puder ser deletado, False caso contrário.
    '''
    try: 
        with connection.get_connection() as conn:
            total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if total_users <= 1:
                return False
            
            user_to_exclude = conn.execute(
                "SELECT usuario FROM users WHERE id = ?",
                (target_user_id,)
            ).fetchone()

            if not user_to_exclude:
                return False
            
            is_admin = user_to_exclude["usuario"] == 0

            if is_admin:
                admin_count = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE usuario = 0"
                ).fetchone()[0]
                if admin_count <= 1:
                    return False
        return True
    except Exception as e:
        log_error(
            action="verificar_deletar_usuario",
            message=f"Erro ao verificar se o usuário {target_user_id} pode ser deletado",
            details=str(e))
        return False

def deletar_usuario(target_user_id: int):
    '''
    Essa função deleta um usuário existente no banco de dados.

    Argumentos:
    target_user_id -- O ID do usuário a ser deletado.
    Retorna:
    None -- Deleta o usuário do banco de dados.
    '''
    auth = json.loads(require_admin())
    if not auth["success"]:
        return json.dumps(auth)
    try: 
        if not verificar_deletar_usuario(target_user_id):
            return json.dumps({
                "success": False,
                "message": "Não é permitido deletar este usuário"
            })
        
        with connection.get_connection() as conn:
            conn.execute("""
                DELETE FROM users
                WHERE id = ?
            """, (target_user_id,))
            conn.commit()
        return json.dumps({
            "success": True,
            "message": "Usuário deletado com sucesso"
        })
    except Exception as e:
        log_error(
            action="deletar_usuario",
            message=f"Erro ao deletar usuário {target_user_id}",
            details=str(e))
        return json.dumps({
            "success": False,
            "message": "Erro interno ao deletar usuário"
        })