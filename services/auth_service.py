import bcrypt
import json
import jwt
import datetime
from database import connection

# Em produção, mova isso para o seu config/settings.py (carregando do .env)
SECRET_KEY = "sua_chave_secreta_super_segura_123"
ALGORITHM = "HS256"

def create_token(user: dict) -> str:
    """Gera um token JWT válido por 24 horas"""
    payload = {
        "id": user["id"],
        "email": user["email"],
        "role": user["role"],
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str):
    """Valida o token e retorna os dados ou None se inválido/expirado"""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None

def log_error(action: str, message: str, details: str = None, token: str = None):
    try:
        user_id = None
        if token:
            data = decode_token(token)
            if data:
                user_id = data["id"]

        with connection.get_connection() as conn:
            conn.execute("""
                INSERT INTO logs (user_id, action, message, details, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, action, message, details, datetime.datetime.now()))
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
        
        # Mapeamento de Role
        role_map = {0: "ADMIN", 1: "NORMAL", 2: "COMPLIANCE"}
        role = role_map.get(user["usuario"], "NORMAL")
        
        user_data = {
            "id": user["id"],
            "email": user["email"],
            "role": role
        }

        # Criamos o TOKEN
        token = create_token(user_data)

        return json.dumps({
            "success": True,
            "token": token,
            "role": role,
            "user": user_data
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
    
def require_auth(token: str, required_role: str = None):
    """Função mestre para proteger rotas no Streamlit"""
    data = decode_token(token)
    
    if not data:
        return json.dumps({
            "success": False,
            "message": "Sessão expirada ou inválida"
        })
    
    if required_role and data["role"] != required_role:
        return json.dumps({
            "success": False,
            "message": f"Acesso negado: Requer {required_role}"
        })
    
    return json.dumps({
        "success": True,
        "user": data
        })

def criar_usuario(token: str, email: str, password: str, usuario: int, setor: str):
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
    auth = json.loads(require_auth(token,"ADMIN"))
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
            details=str(e),
            token=token)
        return json.dumps({
            "success": False,
            "message": "Erro interno ao criar usuário"
        })

def listar_usuarios(token: str):
    '''
    Essa função retorna uma lista de todos os usuários cadastrados no banco de dados.

    Retorna:
    Uma lista de dicionários, cada um contendo as informações de um usuário.
    '''
    auth = json.loads(require_auth(token,"ADMIN"))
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
            details=str(e),
            token=token)
        return json.dumps({
            "success": False,
            "message": "Erro interno ao buscar usuários"
        })

def atualizar_usuario(token: str, target_user_id: int, email: str, password: str, usuario: int, setor: str):
    '''
    Essa função atualiza as informações de um usuário existente no banco de dados.

    Argumentos:
    token -- O token do usuário que está tentando atualizar o outro usuário.
    target_user_id -- O ID do usuário a ser atualizado.
    email -- O novo email do usuário.
    usuario -- O novo nível do usuário (0 para admin, 1 para usuário normal e 2 para compliance).
    setor -- O novo setor do usuário.
    Retorna:
    None -- Atualiza as informações do usuário no banco de dados.
    '''
    auth = json.loads(require_auth(token,"ADMIN"))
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
            details=str(e),
            token=token)
        return json.dumps({
            "success": False,
            "message": "Erro interno ao atualizar usuário"
        })

def deletar_usuario(token: str, target_user_id: int):
    '''
    Essa função deleta um usuário existente no banco de dados.

    Argumentos:
    token -- O token do usuário que está tentando deletar o outro usuário.
    target_user_id -- O ID do usuário a ser deletado.
    Retorna:
    None -- Deleta o usuário do banco de dados.
    '''
    auth = json.loads(require_auth(token,"ADMIN"))
    if not auth["success"]:
        return json.dumps(auth)
    
    try: 
        with connection.get_connection() as conn:
            total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if total_users <= 1:
                return json.dumps({
                    "success": False,
                    "message": "Deve existir ao menos um usuário no sistema"
                })
            user_role = conn.execute(
                "SELECT usuario FROM users WHERE id = ?",
                (target_user_id,)
            ).fetchone()
            if not user_role:
                return json.dumps({
                    "success": False,
                    "message": "Usuário não encontrado"
                })
            if user_role["usuario"] == 0:
                admin_count = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE usuario = 0"
                ).fetchone()[0]
                if admin_count <= 1:
                    return json.dumps({
                        "success": False,
                        "message": "Deve existir ao menos um administrador no sistema"
                    })
            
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
            details=str(e),
            token=token)
        return json.dumps({
            "success": False,
            "message": "Erro interno ao deletar usuário"
        })