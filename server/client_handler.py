"""
Módulo de handler de cliente para o servidor de chat.

Implementa a classe ClientHandler que executa como thread dedicada
para cada cliente conectado. Gerencia o ciclo de vida da conexão:
recebimento de mensagens, despacho por tipo, autenticação, chat,
transferência de arquivos e desconexão.
"""

import threading
import logging
from datetime import datetime
from shared.protocol import Message, MessageType, read_message, send_message, MessageReader
from server.auth import authenticate, register_user

logger = logging.getLogger(__name__)


class ClientHandler(threading.Thread):
    """Thread dedicada para gerenciar a comunicação com um cliente conectado.

    Cada instância executa um loop de recebimento de mensagens,
    despacha para o handler apropriado conforme o tipo, e trata
    desconexões abruptas com limpeza de recursos.
    """

    def __init__(self, client_socket, address, server):
        """Inicializa o handler com socket do cliente e referência ao servidor.

        Parâmetros:
            client_socket: Socket TCP da conexão com o cliente.
            address: Tupla (IP, porta) do endereço do cliente.
            server: Referência à instância de ChatServer para acesso
                    a broadcast, lista de clientes e banco de dados.
        """
        super().__init__()
        self.client_socket = client_socket
        self.address = address
        self.server = server
        self.username = None
        self.authenticated = False

    def run(self) -> None:
        """Loop principal: recebe mensagens do cliente e despacha por tipo.

        Usa MessageReader para buffer persistente — resolve perda de dados
        em mensagens grandes (chunks de arquivo) e coalescing de pacotes TCP.
        """
        reader = MessageReader(self.client_socket)
        try:
            while self.server.running:
                message = reader.read()
                if message is None:
                    break  # Conexão fechada ou erro de leitura
                self.dispatch(message)
        except Exception as e:
            logger.error("🔥 Erro não tratado no handler de %s: %s", self.username or self.address, e)
        finally:
            self.server.remove_client(self.client_socket)

    def dispatch(self, message: Message) -> None:
        """Roteia mensagem para o handler apropriado conforme o tipo.

        Parâmetros:
            message: Objeto Message recebido do cliente.
        """
        handlers = {
            MessageType.LOGIN: self.handle_login,
            MessageType.REGISTER: self.handle_register,
            MessageType.LOGOUT: self.handle_logout,
            MessageType.CHAT_MESSAGE: self.handle_chat,
            MessageType.FILE_TRANSFER_START: self.handle_file_start,
            MessageType.FILE_TRANSFER_CHUNK: self.handle_file_chunk,
            MessageType.FILE_TRANSFER_END: self.handle_file_end,
        }
        handler = handlers.get(message.type)
        if handler:
            handler(message)
        else:
            logger.warning("⚠️ Tipo de mensagem desconhecido: %s", message.type)

    def handle_login(self, message: Message) -> None:
        """Valida credenciais de login e responde com LOGIN_OK ou ERROR.

        Verifica se o usuário já está ativo (rejeita login duplicado),
        autentica contra o banco de dados, e em caso de sucesso registra
        o cliente na lista de conexões ativas e envia a lista de usuários
        atualizada para todos.

        Parâmetros:
            message: Mensagem do tipo LOGIN com payload contendo username e password.
        """
        username = message.payload.get("username", "")
        password = message.payload.get("password", "")

        if self.server.is_user_active(username):
            self.send_error("USER_ALREADY_ACTIVE", "Usuário já está conectado")
            return

        if authenticate(self.server.db, username, password):
            self.username = username
            self.authenticated = True
            self.server.add_client(self.client_socket, username, self.address)

            user = self.server.db.get_user(username)
            response = Message(
                type=MessageType.LOGIN_OK,
                sender="server",
                timestamp=datetime.now().isoformat(),
                payload={"message": "Login realizado com sucesso", "full_name": user["full_name"]}
            )
            send_message(self.client_socket, response)
            self.server.send_user_list()
            logger.info("✅ Login: %s (%s:%d)", username, self.address[0], self.address[1])
        else:
            self.send_error("AUTH_FAILED", "Credenciais inválidas")

    def handle_register(self, message: Message) -> None:
        """Cadastra novo usuário no sistema.

        Valida que todos os campos obrigatórios estão presentes (username,
        password, full_name), chama register_user() para persistir no banco,
        e responde com REGISTER_OK ou ERROR conforme o resultado.

        Parâmetros:
            message: Mensagem do tipo REGISTER com payload contendo
                     username, password e full_name.
        """
        username = message.payload.get("username", "")
        password = message.payload.get("password", "")
        full_name = message.payload.get("full_name", "")

        if not username or not password or not full_name:
            self.send_error("INVALID_DATA", "Dados de cadastro incompletos")
            return

        if register_user(self.server.db, username, password, full_name):
            response = Message(
                type=MessageType.REGISTER_OK,
                sender="server",
                timestamp=datetime.now().isoformat(),
                payload={"message": "Cadastro realizado com sucesso"}
            )
            send_message(self.client_socket, response)
            logger.info("✅ Cadastro: %s", username)
        else:
            self.send_error("USER_EXISTS", "Login já cadastrado")

    def handle_logout(self, message: Message) -> None:
        """Trata solicitação de logout do cliente.

        Loga a desconexão voluntária. A conexão será fechada e os recursos
        limpos no bloco finally do método run().

        Parâmetros:
            message: Mensagem do tipo LOGOUT.
        """
        logger.info("🔄 Logout: %s", self.username)
        # Conexão será fechada no finally do run()

    def handle_chat(self, message: Message) -> None:
        """Encaminha mensagem de chat para todos os outros clientes via broadcast.

        Verifica se o cliente está autenticado antes de permitir o envio.
        Reconstrói a mensagem com o sender correto (username autenticado)
        e timestamp atual antes de fazer broadcast.

        Parâmetros:
            message: Mensagem do tipo CHAT_MESSAGE com payload contendo content.
        """
        if not self.authenticated:
            self.send_error("NOT_AUTHENTICATED", "Faça login primeiro")
            return
        # Garante que o sender é o username autenticado
        msg = Message(
            type=MessageType.CHAT_MESSAGE,
            sender=self.username,
            timestamp=datetime.now().isoformat(),
            payload=message.payload
        )
        self.server.broadcast(msg, exclude=self.client_socket)
        logger.info("📨 Mensagem de %s", self.username)

    def handle_file_start(self, message: Message) -> None:
        """Encaminha FILE_TRANSFER_START ao destinatário para iniciar transferência.

        Verifica autenticação, localiza o socket do destinatário pelo username,
        e encaminha a mensagem de início de transferência. Se o destinatário
        não estiver conectado, envia erro ao remetente.

        Parâmetros:
            message: Mensagem do tipo FILE_TRANSFER_START com payload contendo
                     filename, file_size, recipient e transfer_id.
        """
        if not self.authenticated:
            self.send_error("NOT_AUTHENTICATED", "Faça login primeiro")
            return
        recipient = message.payload.get("recipient")
        recipient_socket = self.server.get_client_socket_by_username(recipient)
        if recipient_socket:
            msg = Message(
                type=MessageType.FILE_TRANSFER_START,
                sender=self.username,
                timestamp=datetime.now().isoformat(),
                payload=message.payload
            )
            send_message(recipient_socket, msg)
            logger.info("📁 Transferência iniciada: %s → %s (%s)",
                        self.username, recipient, message.payload.get("filename"))
        else:
            self.send_error("USER_NOT_FOUND", f"Destinatário '{recipient}' não encontrado")

    def handle_file_chunk(self, message: Message) -> None:
        """Encaminha FILE_TRANSFER_CHUNK ao destinatário.

        Verifica autenticação e encaminha o chunk de dados ao socket
        do destinatário. Operação silenciosa (sem log por chunk para
        não sobrecarregar o log durante transferências grandes).

        Parâmetros:
            message: Mensagem do tipo FILE_TRANSFER_CHUNK com payload contendo
                     transfer_id, chunk_index, data (base64) e recipient.
        """
        if not self.authenticated:
            return
        recipient = message.payload.get("recipient")
        recipient_socket = self.server.get_client_socket_by_username(recipient)
        if recipient_socket:
            msg = Message(
                type=MessageType.FILE_TRANSFER_CHUNK,
                sender=self.username,
                timestamp=datetime.now().isoformat(),
                payload=message.payload
            )
            send_message(recipient_socket, msg)

    def handle_file_end(self, message: Message) -> None:
        """Encaminha FILE_TRANSFER_END ao destinatário e registra a transferência.

        Encaminha a mensagem de finalização ao destinatário e registra
        a transferência no banco de dados (transfer_log) com status
        e metadados do arquivo.

        Parâmetros:
            message: Mensagem do tipo FILE_TRANSFER_END com payload contendo
                     transfer_id, recipient, total_chunks, status e filename.
        """
        if not self.authenticated:
            return
        recipient = message.payload.get("recipient")
        recipient_socket = self.server.get_client_socket_by_username(recipient)
        if recipient_socket:
            msg = Message(
                type=MessageType.FILE_TRANSFER_END,
                sender=self.username,
                timestamp=datetime.now().isoformat(),
                payload=message.payload
            )
            send_message(recipient_socket, msg)

        # Registra transferência no banco de dados
        status = message.payload.get("status", "success")
        filename = message.payload.get("filename", "unknown")
        self.server.db.log_transfer(self.username, recipient or "unknown", filename, 0, status)
        logger.info("📁 Transferência concluída: %s → %s (%s)", self.username, recipient, status)

    def send_error(self, code: str, message_text: str) -> None:
        """Envia mensagem de erro para este cliente.

        Parâmetros:
            code: Código do erro (ex: AUTH_FAILED, USER_EXISTS, NOT_AUTHENTICATED).
            message_text: Descrição legível do erro em português.
        """
        msg = Message(
            type=MessageType.ERROR,
            sender="server",
            timestamp=datetime.now().isoformat(),
            payload={"code": code, "message": message_text}
        )
        send_message(self.client_socket, msg)
