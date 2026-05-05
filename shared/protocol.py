"""
Protocolo de comunicação para a ferramenta de chat em rede (APS).

Define os tipos de mensagem (MessageType) e a estrutura de dados (Message)
utilizados na comunicação entre Cliente e Servidor via TCP/IP.
"""

import json
import socket
from dataclasses import dataclass
from enum import Enum

from shared.constants import BUFFER_SIZE, DELIMITER


class MessageType(str, Enum):
    """Tipos de mensagem suportados pelo protocolo de comunicação."""

    LOGIN = "LOGIN"
    LOGIN_OK = "LOGIN_OK"
    LOGOUT = "LOGOUT"
    CHAT_MESSAGE = "CHAT_MESSAGE"
    FILE_TRANSFER_START = "FILE_TRANSFER_START"
    FILE_TRANSFER_CHUNK = "FILE_TRANSFER_CHUNK"
    FILE_TRANSFER_END = "FILE_TRANSFER_END"
    USER_LIST = "USER_LIST"
    ERROR = "ERROR"
    REGISTER = "REGISTER"
    REGISTER_OK = "REGISTER_OK"


@dataclass
class Message:
    """Estrutura de uma mensagem do protocolo.

    Attributes:
        type: Tipo da mensagem (MessageType enum).
        sender: Identificador do remetente (username ou "server").
        timestamp: Data/hora no formato ISO 8601.
        payload: Conteúdo variável conforme o tipo de mensagem.
    """

    type: MessageType
    sender: str
    timestamp: str
    payload: dict


def serialize(message: Message) -> bytes:
    """Serializa Message para JSON + delimitador \\n, retorna bytes UTF-8.

    Converte a mensagem em um dicionário com chaves: type, sender, timestamp, payload.
    O campo type usa o valor string do enum (message.type.value).
    Serializa para JSON, adiciona o DELIMITER e retorna como bytes UTF-8.
    """
    data = {
        "type": message.type.value,
        "sender": message.sender,
        "timestamp": message.timestamp,
        "payload": message.payload,
    }
    json_str = json.dumps(data)
    return json_str.encode("utf-8") + DELIMITER


def deserialize(data: bytes) -> "Message | None":
    """Deserializa bytes UTF-8 (JSON + delimitador) para Message.

    Decodifica bytes para string UTF-8, remove o delimitador se presente,
    faz parsing do JSON e valida campos obrigatórios.
    Retorna Message se válido, None se inválido.
    Nunca lança exceções — captura json.JSONDecodeError, KeyError e ValueError.
    """
    try:
        text = data.decode("utf-8").strip()
        obj = json.loads(text)

        # Validar campos obrigatórios
        required_fields = ("type", "sender", "timestamp", "payload")
        for field in required_fields:
            if field not in obj:
                return None

        # Validar que type é um valor válido de MessageType
        msg_type = MessageType(obj["type"])

        return Message(
            type=msg_type,
            sender=obj["sender"],
            timestamp=obj["timestamp"],
            payload=obj["payload"],
        )
    except (json.JSONDecodeError, KeyError, ValueError):
        return None


def read_message(sock: socket.socket) -> "Message | None":
    """Lê bytes do socket até encontrar o delimitador, retorna Message ou None.

    ATENÇÃO: Esta função é adequada apenas para uso simples.
    Para conexões persistentes com múltiplas mensagens, use MessageReader.

    Acumula dados recebidos em um buffer interno até encontrar o DELIMITER.
    Quando encontrado, extrai os bytes da mensagem completa e chama deserialize().
    Retorna None se a conexão for fechada (recv retorna b'') ou em caso de erro de socket.
    """
    buffer = b""
    try:
        while True:
            data = sock.recv(BUFFER_SIZE)
            if data == b"":
                return None
            buffer += data
            if DELIMITER in buffer:
                message_bytes, _ = buffer.split(DELIMITER, 1)
                return deserialize(message_bytes)
    except (ConnectionResetError, OSError):
        return None


class MessageReader:
    """Buffer persistente por conexão para leitura correta de múltiplas mensagens.

    Resolve o problema de mensagens grandes (ex: chunks de arquivo em base64)
    que chegam em múltiplos pacotes TCP, e de múltiplas mensagens que chegam
    no mesmo pacote (coalescing). O buffer é mantido entre chamadas.

    Uso:
        reader = MessageReader(sock)
        while True:
            msg = reader.read()
            if msg is None:
                break  # conexão fechada
            process(msg)
    """

    def __init__(self, sock: socket.socket):
        self._sock = sock
        self._buffer = b""

    def read(self) -> "Message | None":
        """Lê a próxima mensagem completa do socket.

        Retorna None se a conexão for fechada ou ocorrer erro.
        Bloqueia até uma mensagem completa estar disponível.
        """
        try:
            while DELIMITER not in self._buffer:
                data = self._sock.recv(BUFFER_SIZE)
                if not data:
                    return None
                self._buffer += data

            # Extrair primeira mensagem completa, manter o resto no buffer
            message_bytes, self._buffer = self._buffer.split(DELIMITER, 1)
            return deserialize(message_bytes)
        except (ConnectionResetError, OSError):
            return None


def send_message(sock: socket.socket, message: Message) -> bool:
    """Serializa e envia Message pelo socket. Retorna True se sucesso.

    Chama serialize() para obter os bytes da mensagem (JSON + delimitador)
    e envia todos os bytes via sock.sendall().
    Retorna False em caso de erro de socket (BrokenPipeError, ConnectionResetError, OSError).
    """
    try:
        data = serialize(message)
        sock.sendall(data)
        return True
    except (BrokenPipeError, ConnectionResetError, OSError):
        return False


def validate_input(text: str) -> bool:
    """Valida texto de entrada do usuário antes de enviar ao servidor.

    Rejeita strings vazias ou compostas apenas de whitespace.
    Aceita strings com pelo menos um caractere não-whitespace.

    Args:
        text: Texto digitado pelo usuário.

    Returns:
        True se o texto é válido para envio, False caso contrário.
    """
    return bool(text and text.strip())


def format_message_for_display(message: Message) -> str:
    """Formata uma mensagem de chat para exibição na GUI.

    Inclui remetente e horário no formato: [HH:MM] sender: content

    Args:
        message: Objeto Message do tipo CHAT_MESSAGE.

    Returns:
        String formatada para exibição no histórico de chat.
    """
    content = message.payload.get("content", "")

    # Extrair horário do timestamp (formato ISO 8601: YYYY-MM-DDTHH:MM:SS)
    try:
        time_part = message.timestamp.split("T")[1][:5]  # Extrai HH:MM
    except (IndexError, AttributeError):
        time_part = message.timestamp  # Usa timestamp completo se parsing falhar

    return f"[{time_part}] {message.sender}: {content}"
