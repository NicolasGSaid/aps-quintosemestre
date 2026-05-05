"""
Módulo de acesso ao banco de dados SQLite para o servidor de chat.

Gerencia a conexão com o banco de dados, criação automática do schema,
operações CRUD de usuários e registro de transferências de arquivos.
Utiliza queries parametrizadas para prevenir injeção de SQL.
"""

import sqlite3
import logging
import sys

logger = logging.getLogger(__name__)


class Database:
    """Classe responsável pela interação com o banco de dados SQLite.

    Gerencia conexão, criação de tabelas, operações de usuários
    e registro de transferências de arquivos.
    """

    def __init__(self, db_path: str):
        """Conecta ao banco de dados SQLite e cria o schema se não existir.

        Parâmetros:
            db_path: Caminho para o arquivo do banco de dados SQLite.

        Se o banco de dados estiver inacessível, registra o erro no log
        e encerra a aplicação de forma controlada (sys.exit(1)).
        """
        try:
            self.conn = sqlite3.connect(db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            self.create_tables()
            logger.info("✅ Banco de dados conectado: %s", db_path)
        except sqlite3.OperationalError as e:
            logger.error("❌ Erro ao acessar banco de dados '%s': %s", db_path, e)
            sys.exit(1)

    def create_tables(self) -> None:
        """Cria as tabelas 'users' e 'transfer_log' caso não existam.

        A tabela 'users' armazena credenciais dos inspetores com login único.
        A tabela 'transfer_log' registra o histórico de transferências de arquivos.
        """
        cursor = self.conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                login TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                full_name TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transfer_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                receiver TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('success', 'failed', 'interrupted')),
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)

        self.conn.commit()
        logger.info("✅ Schema do banco de dados verificado/criado com sucesso")

    def get_user(self, username: str) -> dict | None:
        """Busca um usuário pelo login no banco de dados.

        Parâmetros:
            username: Login do usuário a ser buscado.

        Retorna:
            Dicionário com as chaves (id, login, password_hash, salt,
            full_name, created_at) se o usuário existir, ou None caso contrário.
            Utiliza query parametrizada para prevenir injeção de SQL.
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, login, password_hash, salt, full_name, created_at FROM users WHERE login = ?",
            (username,)
        )
        row = cursor.fetchone()

        if row is None:
            return None

        return {
            "id": row["id"],
            "login": row["login"],
            "password_hash": row["password_hash"],
            "salt": row["salt"],
            "full_name": row["full_name"],
            "created_at": row["created_at"],
        }

    def add_user(self, username: str, password_hash: str, salt: str, full_name: str) -> bool:
        """Insere um novo usuário no banco de dados.

        Parâmetros:
            username: Login único do novo usuário.
            password_hash: Hash SHA-256 da senha.
            salt: Salt utilizado na geração do hash.
            full_name: Nome completo do inspetor.

        Retorna:
            True se o usuário foi inserido com sucesso.
            False se o login já existe (captura IntegrityError).
            Utiliza query parametrizada para prevenir injeção de SQL.
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO users (login, password_hash, salt, full_name) VALUES (?, ?, ?, ?)",
                (username, password_hash, salt, full_name)
            )
            self.conn.commit()
            logger.info("✅ Usuário cadastrado: %s", username)
            return True
        except sqlite3.IntegrityError:
            logger.warning("⚠️ Tentativa de cadastro duplicado: %s", username)
            return False

    def log_transfer(self, sender: str, receiver: str, filename: str, size: int, status: str) -> None:
        """Registra uma transferência de arquivo no log do banco de dados.

        Parâmetros:
            sender: Login do remetente.
            receiver: Login do destinatário.
            filename: Nome do arquivo transferido.
            size: Tamanho do arquivo em bytes.
            status: Status da transferência ('success', 'failed' ou 'interrupted').
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO transfer_log (sender, receiver, filename, file_size, status) VALUES (?, ?, ?, ?, ?)",
            (sender, receiver, filename, size, status)
        )
        self.conn.commit()
        logger.info("📁 Transferência registrada: %s → %s (%s, %d bytes, %s)",
                    sender, receiver, filename, size, status)

    def close(self) -> None:
        """Fecha a conexão com o banco de dados."""
        if self.conn:
            self.conn.close()
            logger.info("🔄 Conexão com banco de dados encerrada")
