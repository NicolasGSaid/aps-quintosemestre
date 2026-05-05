"""
Módulo de autenticação para o servidor de chat.

Fornece funções para hash de senhas com SHA-256 e salt aleatório,
verificação de senhas, autenticação de usuários contra o banco de dados
e cadastro de novos usuários com senha hasheada.
"""

import hashlib
import os
import logging

logger = logging.getLogger(__name__)


def hash_password(password: str, salt: bytes = None) -> tuple[str, str]:
    """Gera hash SHA-256 da senha com salt aleatório.

    Combina o salt com a senha em texto plano e aplica SHA-256
    para produzir um hash seguro. Se nenhum salt for fornecido,
    gera 16 bytes aleatórios como salt.

    Parâmetros:
        password: Senha em texto plano.
        salt: Bytes de salt opcionais. Se None, gera 16 bytes aleatórios.

    Retorna:
        Tupla (hash_hex, salt_hex) com o hash e o salt em formato hexadecimal.
    """
    if salt is None:
        salt = os.urandom(16)
    hash_obj = hashlib.sha256(salt + password.encode('utf-8'))
    return hash_obj.hexdigest(), salt.hex()


def verify_password(password: str, stored_hash: str, salt: str) -> bool:
    """Verifica se a senha corresponde ao hash armazenado.

    Reconstrói o hash a partir da senha fornecida e do salt armazenado,
    e compara com o hash armazenado no banco de dados.

    Parâmetros:
        password: Senha em texto plano a ser verificada.
        stored_hash: Hash hexadecimal armazenado no banco.
        salt: Salt hexadecimal armazenado no banco.

    Retorna:
        True se a senha corresponde ao hash, False caso contrário.
    """
    salt_bytes = bytes.fromhex(salt)
    hash_obj = hashlib.sha256(salt_bytes + password.encode('utf-8'))
    return hash_obj.hexdigest() == stored_hash


def authenticate(db, username: str, password: str) -> bool:
    """Valida credenciais de login contra o banco de dados.

    Busca o usuário pelo login no banco e verifica se a senha
    fornecida corresponde ao hash armazenado.

    Parâmetros:
        db: Instância da classe Database.
        username: Login do usuário a ser autenticado.
        password: Senha em texto plano para verificação.

    Retorna:
        True se as credenciais são válidas, False caso contrário
        (usuário não encontrado ou senha incorreta).
    """
    user = db.get_user(username)
    if user is None:
        logger.warning("❌ Tentativa de login com usuário inexistente: %s", username)
        return False
    result = verify_password(password, user["password_hash"], user["salt"])
    if result:
        logger.info("✅ Login bem-sucedido: %s", username)
    else:
        logger.warning("❌ Senha incorreta para usuário: %s", username)
    return result


def register_user(db, username: str, password: str, full_name: str) -> bool:
    """Cadastra novo usuário com senha hasheada no banco de dados.

    Gera hash SHA-256 da senha com salt aleatório e insere o registro
    no banco de dados. Retorna False se o login já existe.

    Parâmetros:
        db: Instância da classe Database.
        username: Login único para o novo usuário.
        password: Senha em texto plano (será hasheada antes de armazenar).
        full_name: Nome completo do inspetor.

    Retorna:
        True se o cadastro foi realizado com sucesso.
        False se o login já existe no banco de dados.
    """
    password_hash, salt = hash_password(password)
    return db.add_user(username, password_hash, salt, full_name)
