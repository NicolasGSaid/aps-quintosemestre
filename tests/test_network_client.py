"""
Testes unitários para o módulo client/network.py.

Valida conexão TCP, envio/recebimento de mensagens e transferência de arquivos
da classe NetworkClient.
"""

import base64
import os
import socket
import tempfile
import threading
import time

import pytest

from client.network import NetworkClient
from shared.constants import CHUNK_SIZE, MAX_FILE_SIZE
from shared.protocol import Message, MessageType, read_message, send_message


class TestNetworkClientInit:
    """Testes de inicialização do NetworkClient."""

    def test_default_values(self):
        """Verifica valores padrão de host e port."""
        client = NetworkClient()
        assert client.host == "127.0.0.1"
        assert client.port == 5050
        assert client.socket is None
        assert client.connected is False
        assert client.username is None

    def test_custom_values(self):
        """Verifica inicialização com valores customizados."""
        client = NetworkClient(host="192.168.1.100", port=8080)
        assert client.host == "192.168.1.100"
        assert client.port == 8080


class TestNetworkClientConnect:
    """Testes de conexão TCP."""

    def test_connect_success(self):
        """Verifica conexão bem-sucedida com servidor local."""
        # Criar servidor TCP temporário
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("127.0.0.1", 0))
        port = server_sock.getsockname()[1]
        server_sock.listen(1)

        try:
            client = NetworkClient(host="127.0.0.1", port=port)
            result = client.connect()
            assert result is True
            assert client.connected is True
            assert client.socket is not None
            client.disconnect()
        finally:
            server_sock.close()

    def test_connect_refused(self):
        """Verifica falha quando servidor não está disponível."""
        client = NetworkClient(host="127.0.0.1", port=59999)
        result = client.connect()
        assert result is False
        assert client.connected is False

    def test_disconnect_when_connected(self):
        """Verifica desconexão limpa após conexão."""
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("127.0.0.1", 0))
        port = server_sock.getsockname()[1]
        server_sock.listen(1)

        try:
            client = NetworkClient(host="127.0.0.1", port=port)
            client.connect()
            # Aceitar conexão no servidor para evitar RST
            conn, _ = server_sock.accept()
            client.username = "inspetor_teste"
            client.disconnect()
            assert client.connected is False
            assert client.socket is None
            conn.close()
        finally:
            server_sock.close()

    def test_disconnect_when_not_connected(self):
        """Verifica que disconnect não falha se não conectado."""
        client = NetworkClient()
        client.disconnect()  # Não deve lançar exceção
        assert client.connected is False


class TestNetworkClientSend:
    """Testes de envio de mensagens."""

    def test_send_when_not_connected(self):
        """Verifica que send retorna False quando desconectado."""
        client = NetworkClient()
        msg = Message(
            type=MessageType.CHAT_MESSAGE,
            sender="teste",
            timestamp="2025-01-01T00:00:00",
            payload={"content": "Olá"},
        )
        assert client.send(msg) is False

    def test_send_message_success(self):
        """Verifica envio de mensagem com sucesso."""
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("127.0.0.1", 0))
        port = server_sock.getsockname()[1]
        server_sock.listen(1)

        try:
            client = NetworkClient(host="127.0.0.1", port=port)
            client.connect()
            conn, _ = server_sock.accept()

            msg = Message(
                type=MessageType.CHAT_MESSAGE,
                sender="inspetor_joao",
                timestamp="2025-06-01T14:35:00",
                payload={"content": "Teste de envio"},
            )
            result = client.send(msg)
            assert result is True

            # Verificar que o servidor recebeu a mensagem
            received = read_message(conn)
            assert received is not None
            assert received.type == MessageType.CHAT_MESSAGE
            assert received.sender == "inspetor_joao"
            assert received.payload["content"] == "Teste de envio"

            conn.close()
            client.disconnect()
        finally:
            server_sock.close()


class TestNetworkClientReceiveLoop:
    """Testes do loop de recebimento."""

    def test_receive_loop_receives_messages(self):
        """Verifica que receive_loop chama callback para mensagens recebidas."""
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("127.0.0.1", 0))
        port = server_sock.getsockname()[1]
        server_sock.listen(1)

        received_messages = []

        try:
            client = NetworkClient(host="127.0.0.1", port=port)
            client.connect()
            conn, _ = server_sock.accept()

            # Iniciar receive_loop em thread
            recv_thread = threading.Thread(
                target=client.receive_loop, args=(received_messages.append,), daemon=True
            )
            recv_thread.start()

            # Enviar mensagem do "servidor" para o cliente
            msg = Message(
                type=MessageType.CHAT_MESSAGE,
                sender="inspetor_maria",
                timestamp="2025-06-01T15:00:00",
                payload={"content": "Mensagem de teste"},
            )
            send_message(conn, msg)

            # Aguardar recebimento
            time.sleep(0.3)

            assert len(received_messages) == 1
            assert received_messages[0].sender == "inspetor_maria"
            assert received_messages[0].payload["content"] == "Mensagem de teste"

            conn.close()
            recv_thread.join(timeout=2)
        finally:
            server_sock.close()

    def test_receive_loop_exits_on_disconnect(self):
        """Verifica que receive_loop encerra quando conexão é perdida."""
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("127.0.0.1", 0))
        port = server_sock.getsockname()[1]
        server_sock.listen(1)

        try:
            client = NetworkClient(host="127.0.0.1", port=port)
            client.connect()
            conn, _ = server_sock.accept()

            recv_thread = threading.Thread(
                target=client.receive_loop, args=(lambda m: None,), daemon=True
            )
            recv_thread.start()

            # Fechar conexão do lado do servidor
            conn.close()
            recv_thread.join(timeout=3)

            assert client.connected is False
        finally:
            server_sock.close()


class TestNetworkClientSendFile:
    """Testes de transferência de arquivos."""

    def test_send_file_too_large(self):
        """Verifica rejeição de arquivo maior que 50 MB."""
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("127.0.0.1", 0))
        port = server_sock.getsockname()[1]
        server_sock.listen(1)

        try:
            client = NetworkClient(host="127.0.0.1", port=port)
            client.connect()
            conn, _ = server_sock.accept()
            client.username = "inspetor_teste"

            # Criar arquivo temporário "grande" usando truncate (não aloca espaço real)
            with tempfile.NamedTemporaryFile(delete=False) as f:
                f.truncate(MAX_FILE_SIZE + 1)
                filepath = f.name

            try:
                result = client.send_file(filepath, "destinatario")
                assert result is False
            finally:
                os.unlink(filepath)

            conn.close()
            client.disconnect()
        finally:
            server_sock.close()

    def test_send_file_success(self):
        """Verifica envio de arquivo pequeno com sucesso."""
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("127.0.0.1", 0))
        port = server_sock.getsockname()[1]
        server_sock.listen(1)

        try:
            client = NetworkClient(host="127.0.0.1", port=port)
            client.connect()
            conn, _ = server_sock.accept()
            client.username = "inspetor_joao"

            # Criar arquivo temporário com conteúdo
            test_content = b"Dados de teste para transferencia de arquivo"
            with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as f:
                f.write(test_content)
                filepath = f.name

            progress_values = []

            try:
                result = client.send_file(
                    filepath, "inspetor_maria", progress_callback=progress_values.append
                )
                assert result is True

                # Ler todas as mensagens recebidas no servidor
                # Nota: read_message() descarta o restante do buffer após o
                # primeiro delimitador, então lemos sequencialmente.
                conn.settimeout(2)
                messages = []
                try:
                    while True:
                        msg = read_message(conn)
                        if msg is None:
                            break
                        messages.append(msg)
                except socket.timeout:
                    pass

                # Verificar que recebemos pelo menos START e END
                types = [m.type for m in messages]
                assert MessageType.FILE_TRANSFER_START in types
                assert MessageType.FILE_TRANSFER_END in types

                # Verificar FILE_TRANSFER_START
                start_msg = next(m for m in messages if m.type == MessageType.FILE_TRANSFER_START)
                assert start_msg.payload["filename"] == os.path.basename(filepath)
                assert start_msg.payload["file_size"] == len(test_content)
                assert start_msg.payload["recipient"] == "inspetor_maria"

                # Verificar FILE_TRANSFER_END
                end_msg = next(m for m in messages if m.type == MessageType.FILE_TRANSFER_END)
                assert end_msg.payload["status"] == "success"

                # Verificar progresso
                assert len(progress_values) >= 1
                assert progress_values[-1] == 1.0
            finally:
                os.unlink(filepath)

            conn.close()
            client.disconnect()
        finally:
            server_sock.close()

    def test_send_file_nonexistent(self):
        """Verifica falha ao enviar arquivo inexistente."""
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind(("127.0.0.1", 0))
        port = server_sock.getsockname()[1]
        server_sock.listen(1)

        try:
            client = NetworkClient(host="127.0.0.1", port=port)
            client.connect()
            conn, _ = server_sock.accept()
            client.username = "inspetor_teste"

            result = client.send_file("/caminho/inexistente.txt", "destinatario")
            assert result is False

            conn.close()
            client.disconnect()
        finally:
            server_sock.close()

    def test_send_file_not_connected(self):
        """Verifica falha ao enviar arquivo sem conexão."""
        client = NetworkClient()
        client.username = "inspetor_teste"

        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"teste")
            filepath = f.name

        try:
            result = client.send_file(filepath, "destinatario")
            assert result is False
        finally:
            os.unlink(filepath)
