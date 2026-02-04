import bcrypt
from database import connection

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
    with connection.get_connection() as conn:
            cursor = conn.cursor()

            # 🔍 Verifica se o email já existe
            cursor.execute(
                "SELECT 1 FROM users WHERE email = ?",
                (email,)
            )
            if cursor.fetchone():
                return {
                    "success": False,
                    "message": "Usuário já está cadastrado"
                }

            hashed_password = hash_password(password)
            cursor.execute("""
                INSERT INTO users (email, password, usuario, setor)
                VALUES (?, ?, ?, ?)
            """, (email, hashed_password, usuario, setor))
            conn.commit()
            return {
                "success": True,
                "message": "Usuário criado com sucesso"
            }

def login(email: str, password: str):
    '''
    Essa função verifica as credenciais do usuário para login.

    Argumentos:
    email -- O email do usuário.
    password -- A senha em texto simples do usuário.
    Retorna:
    Um dicionário com os dados do usuário se as credenciais forem válidas, None caso contrário.
    '''
    with connection.get_connection() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

    # Não revela se foi email ou senha
    if not user:
        return None

    if not verificar_password(password, user["password"]):
        return None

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
        return None

    global current_user
    current_user = user["email"]
    return {
        "id": user["id"],
        "email": user["email"],
        "setor": user["setor"],
        "role": role,
        "can_write": can_write,
        "front": front
    }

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

    return {
        "id": user["id"],
        "email": user["email"],
        "setor": user["setor"],
        "usuario": user["usuario"]
    }