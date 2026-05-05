"""
Módulo principal do servidor TCP de chat.

Implementa a classe ChatServer que gerencia o socket listener,
aceita conexões de clientes, mantém a lista de conexões ativas
protegida por Lock, e coordena broadcast de mensagens e
atualização da lista de usuários conectados.
"""

import socket
import threading
import logging
from server.database import Database
from server.client_handler import ClientHandler
from shared.protocol import Message, MessageType, send_message
from shared.constants import DEFAULT_HOST, DEFAULT_PORT
from datetime import datetime

logger = logging.getLogger(__name__)


class ChatServer:
    """Servidor TCP central para a ferramenta de comunicação em rede.

    Gerencia conexões de múltiplos clientes via threads dedicadas,
    coordena broadcast de mensagens de chat, atualiza lista de
    usuários conectados e roteia transferências de arquivos.
    """

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, db_path: str = "tiete_monitor.db"):
        """Inicializa o servidor com endereço, porta e caminho do banco de dados.

        Parâmetros:
            host: Endereço IP para bind do socket (padrão: 127.0.0.1).
            port: Porta TCP para escuta (padrão: 5000).
            db_path: Caminho para o arquivo SQLite do banco de dados.
        """
        self.host = host
        self.port = port
        self.db = Database(db_path)
        self.server_socket = None
        self.clients = {}  # {socket: {"username": str, "address": tuple, "handler": ClientHandler}}
        self.clients_lock = threading.Lock()
        self.running = False

    def start(self) -> None:
        """Inicia o servidor: cria socket TCP, bind, listen e aceita conexões em loop.

        Cria um socket TCP com opção SO_REUSEADDR, faz bind no endereço
        configurado, inicia escuta com backlog de 5 conexões, e entra
        em loop aceitando novas conexões. Para cada conexão aceita,
        cria uma thread ClientHandler dedicada.
        """
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.running = True
        logger.info("🔄 Servidor iniciado em %s:%d", self.host, self.port)

        while self.running:
            try:
                client_socket, address = self.server_socket.accept()
                handler = ClientHandler(client_socket, address, self)
                handler.daemon = True
                handler.start()
                logger.info("🔄 Nova conexão de %s:%d", address[0], address[1])
            except OSError:
                break  # Server socket closed

    def stop(self) -> None:
        """Encerra o servidor: fecha todas as conexões de clientes e o socket principal.

        Define running como False para interromper o loop de accept,
        fecha todos os sockets de clientes conectados, limpa a lista
        de clientes, fecha o socket do servidor e encerra a conexão
        com o banco de dados.
        """
        self.running = False
        with self.clients_lock:
            for client_socket in list(self.clients.keys()):
                try:
                    client_socket.close()
                except OSError:
                    pass
            self.clients.clear()
        if self.server_socket:
            self.server_socket.close()
        self.db.close()
        logger.info("🔄 Servidor encerrado")

    def broadcast(self, message: Message, exclude: socket.socket = None) -> None:
        """Envia mensagem para todos os clientes conectados, exceto 'exclude'.

        Itera sobre todos os sockets de clientes ativos e envia a mensagem.
        Se o envio falhar para algum cliente, captura a exceção e loga o erro
        sem interromper a entrega aos demais clientes.

        Parâmetros:
            message: Objeto Message a ser enviado.
            exclude: Socket do cliente que não deve receber (geralmente o remetente).
        """
        with self.clients_lock:
            for client_socket in list(self.clients.keys()):
                if client_socket != exclude:
                    try:
                        send_message(client_socket, message)
                    except Exception as e:
                        logger.error("❌ Erro ao enviar para %s: %s",
                                     self.clients[client_socket].get("username", "unknown"), e)

    def send_user_list(self) -> None:
        """Envia lista atualizada de usuários conectados para todos os clientes.

        Coleta os usernames de todos os clientes autenticados e envia
        uma mensagem USER_LIST via broadcast para que todos atualizem
        suas interfaces com a lista de inspetores online.
        """
        with self.clients_lock:
            usernames = [info["username"] for info in self.clients.values() if info.get("username")]

        msg = Message(
            type=MessageType.USER_LIST,
            sender="server",
            timestamp=datetime.now().isoformat(),
            payload={"users": usernames}
        )
        self.broadcast(msg)

    def remove_client(self, client_socket: socket.socket) -> None:
        """Remove cliente da lista de conexões ativas e notifica os demais.

        Remove o socket do dicionário de clientes, fecha a conexão,
        loga a desconexão e envia lista atualizada de usuários para
        os clientes restantes.

        Parâmetros:
            client_socket: Socket do cliente a ser removido.
        """
        username = "unknown"
        with self.clients_lock:
            if client_socket in self.clients:
                username = self.clients[client_socket].get("username", "unknown")
                del self.clients[client_socket]

        try:
            client_socket.close()
        except OSError:
            pass

        logger.info("🔄 Cliente desconectado: %s", username)
        self.send_user_list()

    def add_client(self, client_socket: socket.socket, username: str, address: tuple) -> None:
        """Registra cliente autenticado na lista de conexões ativas.

        Parâmetros:
            client_socket: Socket TCP do cliente.
            username: Login do usuário autenticado.
            address: Tupla (IP, porta) do endereço do cliente.
        """
        with self.clients_lock:
            self.clients[client_socket] = {"username": username, "address": address}

    def is_user_active(self, username: str) -> bool:
        """Verifica se um usuário já está conectado ao servidor.

        Parâmetros:
            username: Login do usuário a verificar.

        Retorna:
            True se o usuário já possui uma conexão ativa, False caso contrário.
        """
        with self.clients_lock:
            return any(info.get("username") == username for info in self.clients.values())

    def get_client_socket_by_username(self, username: str) -> socket.socket | None:
        """Busca o socket de um cliente pelo username.

        Parâmetros:
            username: Login do usuário cujo socket se deseja encontrar.

        Retorna:
            O socket do cliente se encontrado, ou None caso o usuário
            não esteja conectado.
        """
        with self.clients_lock:
            for sock, info in self.clients.items():
                if info.get("username") == username:
                    return sock
        return None
