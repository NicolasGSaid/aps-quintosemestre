"""
Testes unitários para o módulo server/database.py.

Valida a criação de schema, operações CRUD de usuários,
registro de transferências e tratamento de erros.
"""

import os
import tempfile
import pytest
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from server.database import Database


@pytest.fixture
def db():
    """Cria um banco de dados temporário para cada teste."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    database = Database(path)
    yield database
    database.close()
    os.unlink(path)


class TestDatabaseCreation:
    """Testes de criação e inicialização do banco de dados."""

    def test_schema_created_automatically(self, db):
        """Verifica que as tabelas são criadas automaticamente na inicialização."""
        cursor = db.conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}
        assert "users" in tables
        assert "transfer_log" in tables

    def test_users_table_has_correct_columns(self, db):
        """Verifica que a tabela users tem as colunas corretas."""
        cursor = db.conn.cursor()
        cursor.execute("PRAGMA table_info(users)")
        columns = {row[1] for row in cursor.fetchall()}
        expected = {"id", "login", "password_hash", "salt", "full_name", "created_at"}
        assert columns == expected

    def test_transfer_log_table_has_correct_columns(self, db):
        """Verifica que a tabela transfer_log tem as colunas corretas."""
        cursor = db.conn.cursor()
        cursor.execute("PRAGMA table_info(transfer_log)")
        columns = {row[1] for row in cursor.fetchall()}
        expected = {"id", "sender", "receiver", "filename", "file_size", "status", "created_at"}
        assert columns == expected

    def test_inaccessible_database_exits(self):
        """Verifica que banco inacessível causa sys.exit(1)."""
        with pytest.raises(SystemExit) as exc_info:
            Database("/caminho/inexistente/impossivel/banco.db")
        assert exc_info.value.code == 1


class TestGetUser:
    """Testes do método get_user()."""

    def test_get_existing_user(self, db):
        """Verifica que get_user retorna dados corretos para usuário existente."""
        db.add_user("inspetor_joao", "hash123", "salt456", "João da Silva")
        user = db.get_user("inspetor_joao")

        assert user is not None
        assert user["login"] == "inspetor_joao"
        assert user["password_hash"] == "hash123"
        assert user["salt"] == "salt456"
        assert user["full_name"] == "João da Silva"
        assert user["id"] is not None
        assert user["created_at"] is not None

    def test_get_nonexistent_user(self, db):
        """Verifica que get_user retorna None para usuário inexistente."""
        user = db.get_user("usuario_fantasma")
        assert user is None

    def test_get_user_uses_parameterized_query(self, db):
        """Verifica que caracteres especiais de SQL não causam problemas."""
        db.add_user("user'; DROP TABLE users;--", "hash", "salt", "Hacker")
        user = db.get_user("user'; DROP TABLE users;--")
        assert user is not None
        assert user["login"] == "user'; DROP TABLE users;--"

        # Tabela users ainda existe
        cursor = db.conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        assert cursor.fetchone() is not None


class TestAddUser:
    """Testes do método add_user()."""

    def test_add_user_success(self, db):
        """Verifica que add_user insere usuário com sucesso."""
        result = db.add_user("inspetor_maria", "hash789", "saltabc", "Maria Santos")
        assert result is True

        user = db.get_user("inspetor_maria")
        assert user is not None
        assert user["full_name"] == "Maria Santos"

    def test_add_duplicate_user_returns_false(self, db):
        """Verifica que add_user retorna False para login duplicado."""
        db.add_user("inspetor_joao", "hash1", "salt1", "João")
        result = db.add_user("inspetor_joao", "hash2", "salt2", "João Duplicado")
        assert result is False

    def test_original_user_unchanged_after_duplicate_attempt(self, db):
        """Verifica que o registro original não é alterado após tentativa duplicada."""
        db.add_user("inspetor_joao", "hash_original", "salt_original", "João Original")
        db.add_user("inspetor_joao", "hash_novo", "salt_novo", "João Novo")

        user = db.get_user("inspetor_joao")
        assert user["password_hash"] == "hash_original"
        assert user["full_name"] == "João Original"


class TestLogTransfer:
    """Testes do método log_transfer()."""

    def test_log_transfer_success(self, db):
        """Verifica que log_transfer registra transferência corretamente."""
        db.log_transfer("joao", "maria", "relatorio.pdf", 1024, "success")

        cursor = db.conn.cursor()
        cursor.execute("SELECT * FROM transfer_log WHERE sender = ?", ("joao",))
        row = cursor.fetchone()

        assert row is not None
        assert row["sender"] == "joao"
        assert row["receiver"] == "maria"
        assert row["filename"] == "relatorio.pdf"
        assert row["file_size"] == 1024
        assert row["status"] == "success"
        assert row["created_at"] is not None

    def test_log_transfer_failed_status(self, db):
        """Verifica que status 'failed' é aceito."""
        db.log_transfer("joao", "maria", "foto.jpg", 2048, "failed")

        cursor = db.conn.cursor()
        cursor.execute("SELECT status FROM transfer_log WHERE filename = ?", ("foto.jpg",))
        row = cursor.fetchone()
        assert row["status"] == "failed"

    def test_log_transfer_interrupted_status(self, db):
        """Verifica que status 'interrupted' é aceito."""
        db.log_transfer("joao", "maria", "video.mp4", 5000000, "interrupted")

        cursor = db.conn.cursor()
        cursor.execute("SELECT status FROM transfer_log WHERE filename = ?", ("video.mp4",))
        row = cursor.fetchone()
        assert row["status"] == "interrupted"


class TestClose:
    """Testes do método close()."""

    def test_close_connection(self):
        """Verifica que close() fecha a conexão sem erro."""
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        database = Database(path)
        database.close()

        # Após fechar, operações devem falhar
        with pytest.raises(Exception):
            database.conn.cursor()

        os.unlink(path)
