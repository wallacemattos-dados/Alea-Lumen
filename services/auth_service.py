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
    Essa função cria um novo usuário no banco de dados com a senha
    hasheada.

    Argumentos:
    email -- O email do usuário.
    password -- A senha em texto simples do usuário.
    usuario -- O nível do usuário (0 para admin, 1 para usuário normal e 2 para compliance).
    setor -- O setor do usuário.
    Retorna:
    None -- Insere o novo usuário no banco de dados.
    '''
    hashed_password = hash_password(password)
    with connection.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO users (email, password, usuario, setor)
            VALUES (?, ?, ?, ?)
        ''', (email, hashed_password, usuario, setor))
        conn.commit()
