"""
Módulo de rede do cliente para a ferramenta de comunicação (APS).

Implementa a classe NetworkClient que gerencia a conexão TCP com o servidor,
envio e recebimento de mensagens, e transferência de arquivos em chunks
codificados em Base64.
"""

import base64
import logging
import os
import socket
import uuid
from datetime import datetime
from typing import Callable

from shared.constants import CHUNK_SIZE, DEFAULT_HOST, DEFAULT_PORT, MAX_FILE_SIZE
from shared.protocol import Message, MessageType, read_message, send_message, MessageReader

logger = logging.getLogger(__name__)


class NetworkClient:
    """Cliente de rede TCP para comunicação com o servidor de chat.

    Gerencia conexão, envio/recebimento de mensagens e transferência
    de arquivos entre inspetores ambientais via protocolo TCP/IP.

    Attributes:
        host: Endereço IP do servidor.
        port: Porta TCP do servidor.
        socket: Socket TCP da conexão.
        connected: Indica se o cliente está conectado ao servidor.
        username: Nome de usuário autenticado (None se não autenticado).
    """

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT):
        """Inicializa o cliente de rede com endereço e porta do servidor.

        Args:
            host: Endereço IP do servidor (padrão: 127.0.0.1).
            port: Porta TCP do servidor (padrão: 5000).
        """
        self.host = host
        self.port = port
        self.socket: socket.socket | None = None
        self.connected = False
        self.username: str | None = None

    def connect(self) -> bool:
        """Estabelece conexão TCP com o servidor.

        Cria um socket TCP, configura timeout de 10 segundos para a conexão,
        e tenta conectar ao servidor no endereço e porta configurados.
        Após conexão bem-sucedida, remove o timeout para operações normais.

        Returns:
            True se a conexão foi estabelecida com sucesso, False caso contrário.

        Trata:
            ConnectionRefusedError: Servidor indisponível ou recusando conexões.
            TimeoutError: Tempo de conexão esgotado.
            OSError: Outros erros de rede (endereço inválido, etc.).
        """
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(10)  # Timeout de 10s para conexão
            self.socket.connect((self.host, self.port))
            self.socket.settimeout(None)  # Remove timeout após conexão
            self.connected = True
            logger.info("Conectado ao servidor %s:%d", self.host, self.port)
            return True
        except (ConnectionRefusedError, TimeoutError, OSError) as e:
            logger.error("Falha na conexão com %s:%d — %s", self.host, self.port, e)
            self.connected = False
            if self.socket:
                try:
                    self.socket.close()
                except OSError:
                    pass
                self.socket = None
            return False

    def disconnect(self) -> None:
        """Envia mensagem de LOGOUT e encerra a conexão com o servidor.

        Tenta enviar uma mensagem LOGOUT ao servidor antes de fechar o socket.
        Em caso de erro no envio, fecha o socket silenciosamente.
        """
        if self.connected and self.socket:
            try:
                msg = Message(
                    type=MessageType.LOGOUT,
                    sender=self.username or "",
                    timestamp=datetime.now().isoformat(),
                    payload={},
                )
                send_message(self.socket, msg)
            except OSError:
                pass
            finally:
                try:
                    self.socket.close()
                except OSError:
                    pass
                self.connected = False
                self.socket = None
                logger.info("Desconectado do servidor")

    def send(self, message: Message) -> bool:
        """Envia uma mensagem ao servidor.

        Args:
            message: Objeto Message a ser enviado.

        Returns:
            True se a mensagem foi enviada com sucesso, False caso contrário
            (desconectado ou erro de envio).
        """
        if not self.connected or not self.socket:
            return False
        return send_message(self.socket, message)

    def receive_loop(self, callback: Callable[[Message], None]) -> None:
        """Loop bloqueante que recebe mensagens do servidor.

        Usa MessageReader com buffer persistente para não perder dados
        entre chamadas (resolve coalescing e mensagens grandes).

        Args:
            callback: Função chamada para cada mensagem recebida do servidor.
        """
        reader = MessageReader(self.socket)
        while self.connected:
            message = reader.read()
            if message is None:
                self.connected = False
                logger.warning("Conexão com o servidor perdida")
                break
            callback(message)

    def send_file(
        self,
        filepath: str,
        recipient: str,
        progress_callback: Callable[[float], None] | None = None,
    ) -> bool:
        """Envia um arquivo para outro inspetor via servidor.

        Lê o arquivo, divide em chunks de CHUNK_SIZE bytes, codifica cada
        chunk em Base64 e envia sequencialmente ao servidor com mensagens
        FILE_TRANSFER_START, FILE_TRANSFER_CHUNK e FILE_TRANSFER_END.

        Args:
            filepath: Caminho completo do arquivo a ser enviado.
            recipient: Nome de usuário do destinatário.
            progress_callback: Função opcional chamada a cada chunk enviado
                               com o percentual de progresso (0.0 a 1.0).

        Returns:
            True se o arquivo foi enviado com sucesso, False caso contrário
            (arquivo muito grande, erro de leitura ou erro de envio).
        """
        # Validar tamanho do arquivo (máximo 50 MB)
        try:
            file_size = os.path.getsize(filepath)
        except OSError as e:
            logger.error("Erro ao acessar arquivo '%s': %s", filepath, e)
            return False

        if file_size > MAX_FILE_SIZE:
            logger.error(
                "Arquivo muito grande: %d bytes (máximo: %d bytes)",
                file_size,
                MAX_FILE_SIZE,
            )
            return False

        filename = os.path.basename(filepath)
        transfer_id = str(uuid.uuid4())

        # Enviar FILE_TRANSFER_START com metadados
        start_msg = Message(
            type=MessageType.FILE_TRANSFER_START,
            sender=self.username or "",
            timestamp=datetime.now().isoformat(),
            payload={
                "filename": filename,
                "file_size": file_size,
                "recipient": recipient,
                "transfer_id": transfer_id,
            },
        )
        if not self.send(start_msg):
            return False

        # Calcular total de chunks para progresso
        total_chunks = (file_size + CHUNK_SIZE - 1) // CHUNK_SIZE if file_size > 0 else 1
        chunk_index = 0

        # Enviar arquivo em chunks codificados em Base64
        try:
            with open(filepath, "rb") as f:
                while True:
                    chunk_data = f.read(CHUNK_SIZE)
                    if not chunk_data:
                        break

                    chunk_b64 = base64.b64encode(chunk_data).decode("utf-8")
                    chunk_msg = Message(
                        type=MessageType.FILE_TRANSFER_CHUNK,
                        sender=self.username or "",
                        timestamp=datetime.now().isoformat(),
                        payload={
                            "transfer_id": transfer_id,
                            "chunk_index": chunk_index,
                            "data": chunk_b64,
                            "recipient": recipient,
                        },
                    )
                    if not self.send(chunk_msg):
                        return False

                    chunk_index += 1
                    if progress_callback:
                        progress_callback(chunk_index / total_chunks)
        except OSError as e:
            logger.error("Erro ao ler arquivo '%s': %s", filepath, e)
            return False

        # Enviar FILE_TRANSFER_END para finalizar transferência
        end_msg = Message(
            type=MessageType.FILE_TRANSFER_END,
            sender=self.username or "",
            timestamp=datetime.now().isoformat(),
            payload={
                "transfer_id": transfer_id,
                "recipient": recipient,
                "total_chunks": chunk_index,
                "status": "success",
                "filename": filename,
            },
        )
        return self.send(end_msg)
