"""
Aplicação GUI principal da ferramenta de comunicação em rede (APS).

Gerencia navegação entre telas (Login → Chat/Transferência),
instancia o NetworkClient e processa mensagens recebidas do servidor.
Tema visual: monitoramento ambiental do Rio Tietê.
"""

import logging
import threading
from datetime import datetime

try:
    import customtkinter as ctk
    HAS_CTK = True
except ImportError:
    HAS_CTK = False
    print(
        "ERRO: customtkinter não está instalado.\n"
        "Instale com: pip install customtkinter\n"
        "Ou: pip install -r requirements.txt"
    )

from client.gui.login_screen import LoginScreen
from client.gui.chat_screen import ChatScreen
from client.gui.file_screen import FileScreen
from client.network import NetworkClient
from shared.protocol import (
    Message,
    MessageType,
    format_message_for_display,
    validate_input,
)

logger = logging.getLogger(__name__)


class App(ctk.CTk):
    """Aplicação principal que gerencia navegação entre telas.

    Herda de CTk (janela principal do customtkinter).
    Gerencia o ciclo de vida: Login → Chat/Transferência → Logout.
    """

    def __init__(self):
        """Inicializa a aplicação GUI."""
        super().__init__()

        self.title("Monitor Tietê — Chat de Fiscalização Ambiental")
        self.geometry("900x600")
        self.minsize(800, 500)

        # Configurar tema escuro
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")

        # Estado da aplicação
        self.network_client: NetworkClient | None = None
        self.username: str = ""
        self._receive_thread: threading.Thread | None = None
        self._file_chunks: dict = {}  # transfer_id -> list[bytes]
        self._last_user_list: list = []  # última lista recebida do servidor

        # Telas
        self._current_screen = None
        self._login_screen: LoginScreen | None = None
        self._chat_screen: ChatScreen | None = None
        self._file_screen: FileScreen | None = None
        self._tabview: ctk.CTkTabview | None = None

        # Mostrar tela de login
        self._show_login_screen()

        # Tratar fechamento da janela
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _show_login_screen(self):
        """Exibe a tela de login."""
        self._clear_screen()

        self._login_screen = LoginScreen(
            self,
            on_login=self._handle_login,
            on_register=self._handle_register,
        )
        self._login_screen.pack(fill="both", expand=True)
        self._current_screen = self._login_screen

    def _show_chat_screen(self):
        """Exibe a tela de chat com abas (Chat e Transferência)."""
        self._clear_screen()

        # Criar tabview para alternar entre Chat e Transferência
        self._tabview = ctk.CTkTabview(
            self,
            fg_color="#1a1a2e",
            segmented_button_fg_color="#16213e",
            segmented_button_selected_color="#4a7c23",
            segmented_button_unselected_color="#1a5276",
            text_color="#ecf0f1",
        )
        self._tabview.pack(fill="both", expand=True, padx=5, pady=5)

        # Aba de Chat
        chat_tab = self._tabview.add("💬 Chat")
        self._chat_screen = ChatScreen(
            chat_tab,
            username=self.username,
            on_send=self._handle_send_message,
            on_logout=self._handle_logout,
        )
        self._chat_screen.pack(fill="both", expand=True)

        # Aba de Transferência de Arquivos
        file_tab = self._tabview.add("📁 Arquivos")
        self._file_screen = FileScreen(
            file_tab,
            on_send_file=self._handle_send_file,
        )
        self._file_screen.pack(fill="both", expand=True)

        # Aplicar lista de usuários já recebida (pode ter chegado antes da tela ser criada)
        if self._last_user_list:
            recipients = [u for u in self._last_user_list if u != self.username]
            self._file_screen.update_user_list(recipients)
            self._chat_screen.update_user_list(self._last_user_list)

        self._current_screen = self._tabview

    def _clear_screen(self):
        """Remove a tela atual."""
        if self._current_screen:
            self._current_screen.pack_forget()
            self._current_screen.destroy()
            self._current_screen = None
        self._login_screen = None
        self._chat_screen = None
        self._file_screen = None
        self._tabview = None

    # === Handlers de Login/Registro ===

    def _handle_login(self, host: str, port: int, username: str, password: str):
        """Processa tentativa de login em thread separada para não travar a GUI."""
        if self._login_screen:
            self._login_screen.set_buttons_state("disabled")
            self._login_screen.show_error("Conectando...")

        def _do_login():
            client = NetworkClient(host=host, port=port)
            if not client.connect():
                self.after(0, self._on_connect_failed,
                           "Não foi possível conectar ao servidor. Verifique IP e porta.")
                return

            client.username = username
            login_msg = Message(
                type=MessageType.LOGIN,
                sender=username,
                timestamp=datetime.now().isoformat(),
                payload={"username": username, "password": password},
            )
            if not client.send(login_msg):
                client.disconnect()
                self.after(0, self._on_connect_failed, "Falha ao enviar credenciais.")
                return

            self.network_client = client
            self.username = username
            self.after(0, self._start_receive_loop)

        threading.Thread(target=_do_login, daemon=True).start()

    def _handle_register(
        self, host: str, port: int, username: str, password: str, full_name: str
    ):
        """Processa tentativa de cadastro em thread separada para não travar a GUI."""
        if self._login_screen:
            self._login_screen.set_buttons_state("disabled")
            self._login_screen.show_error("Conectando...")

        def _do_register():
            client = NetworkClient(host=host, port=port)
            if not client.connect():
                self.after(0, self._on_connect_failed,
                           "Não foi possível conectar ao servidor. Verifique IP e porta.")
                return

            client.username = username
            register_msg = Message(
                type=MessageType.REGISTER,
                sender=username,
                timestamp=datetime.now().isoformat(),
                payload={
                    "username": username,
                    "password": password,
                    "full_name": full_name,
                },
            )
            if not client.send(register_msg):
                client.disconnect()
                self.after(0, self._on_connect_failed, "Falha ao enviar cadastro.")
                return

            self.network_client = client
            self.username = username
            self.after(0, self._start_receive_loop)

        threading.Thread(target=_do_register, daemon=True).start()

    def _on_connect_failed(self, error_msg: str):
        """Chamado na main thread quando a conexão falha."""
        if self._login_screen:
            self._login_screen.set_buttons_state("normal")
            self._login_screen.show_error(error_msg)

    # === Handlers de Chat ===

    def _handle_send_message(self, text: str):
        """Envia mensagem de chat ao servidor e exibe localmente.

        Args:
            text: Texto da mensagem.
        """
        if not validate_input(text):
            return

        if not self.network_client or not self.network_client.connected:
            return

        now = datetime.now().isoformat()
        msg = Message(
            type=MessageType.CHAT_MESSAGE,
            sender=self.username,
            timestamp=now,
            payload={"content": text},
        )

        if self.network_client.send(msg):
            # Exibir a própria mensagem localmente (servidor só faz broadcast para os outros)
            if self._chat_screen:
                from shared.protocol import format_message_for_display
                self._chat_screen.add_message(format_message_for_display(msg))
        else:
            if self._chat_screen:
                self._chat_screen.add_message(
                    "⚠️ Falha ao enviar mensagem. Conexão perdida."
                )

    def _handle_send_file(self, filepath: str, recipient: str):
        """Envia arquivo ao servidor em thread separada.

        Args:
            filepath: Caminho do arquivo.
            recipient: Nome do destinatário.
        """
        if not self.network_client or not self.network_client.connected:
            return

        def _send_in_thread():
            def progress_cb(value):
                # Atualizar progresso via after() (thread-safe)
                if self._file_screen:
                    self.after(0, self._file_screen.update_progress, value)

            success = self.network_client.send_file(
                filepath, recipient, progress_callback=progress_cb
            )

            # Registrar resultado
            import os
            filename = os.path.basename(filepath)
            file_size = os.path.getsize(filepath) if os.path.exists(filepath) else 0
            status = "success" if success else "failed"

            if self._file_screen:
                self.after(
                    0,
                    self._file_screen.add_transfer_record,
                    filename,
                    file_size,
                    status,
                )

        thread = threading.Thread(target=_send_in_thread, daemon=True)
        thread.start()

    def _handle_logout(self):
        """Processa logout do usuário."""
        if self.network_client:
            self.network_client.disconnect()
            self.network_client = None

        self.username = ""
        self._show_login_screen()

    # === Recebimento de Mensagens ===

    def _start_receive_loop(self):
        """Inicia thread daemon para receber mensagens do servidor."""
        if not self.network_client:
            return

        self._receive_thread = threading.Thread(
            target=self.network_client.receive_loop,
            args=(self._on_message_received,),
            daemon=True,
        )
        self._receive_thread.start()

    def _on_message_received(self, message: Message):
        """Callback chamado pela thread de recebimento para cada mensagem.

        Despacha o processamento para a main thread via after().

        Args:
            message: Mensagem recebida do servidor.
        """
        self.after(0, self._process_message, message)

    def _process_message(self, message: Message):
        """Processa mensagem recebida na main thread (thread-safe para GUI).

        Args:
            message: Mensagem recebida do servidor.
        """
        msg_type = message.type

        if msg_type == MessageType.LOGIN_OK:
            self._on_login_ok(message)

        elif msg_type == MessageType.REGISTER_OK:
            self._on_register_ok(message)

        elif msg_type == MessageType.CHAT_MESSAGE:
            self._on_chat_message(message)

        elif msg_type == MessageType.USER_LIST:
            self._on_user_list(message)

        elif msg_type == MessageType.FILE_TRANSFER_START:
            self._on_file_transfer_start(message)

        elif msg_type == MessageType.FILE_TRANSFER_CHUNK:
            self._on_file_transfer_chunk(message)

        elif msg_type == MessageType.FILE_TRANSFER_END:
            self._on_file_transfer_end(message)

        elif msg_type == MessageType.ERROR:
            self._on_error(message)

        else:
            logger.warning("Tipo de mensagem não tratado: %s", msg_type)

    def _on_login_ok(self, message: Message):
        """Processa LOGIN_OK — transição para tela de chat."""
        logger.info("Login bem-sucedido para %s", self.username)
        self._show_chat_screen()

    def _on_register_ok(self, message: Message):
        """Processa REGISTER_OK — exibe mensagem de sucesso."""
        if self._login_screen:
            self._login_screen.set_buttons_state("normal")
            self._login_screen.show_success(
                "Cadastro realizado com sucesso! Faça login."
            )
        # Desconectar após cadastro (usuário precisa fazer login)
        if self.network_client:
            self.network_client.disconnect()
            self.network_client = None

    def _on_chat_message(self, message: Message):
        """Processa CHAT_MESSAGE — adiciona ao histórico."""
        if self._chat_screen:
            formatted = format_message_for_display(message)
            self._chat_screen.add_message(formatted)

    def _on_user_list(self, message: Message):
        """Processa USER_LIST — atualiza listas de usuários."""
        users = message.payload.get("users", [])

        if self._chat_screen:
            self._chat_screen.update_user_list(users)

        if self._file_screen:
            # Filtrar o próprio usuário da lista de destinatários
            recipients = [u for u in users if u != self.username]
            self._file_screen.update_user_list(recipients)

        # Guardar lista para quando a aba de arquivos for aberta depois
        self._last_user_list = users

    def _on_file_transfer_start(self, message: Message):
        """Processa FILE_TRANSFER_START — inicia recebimento de arquivo."""
        transfer_id = message.payload.get("transfer_id", "")
        filename = message.payload.get("filename", "")
        sender = message.sender

        self._file_chunks[transfer_id] = {
            "chunks": [],
            "filename": filename,
            "sender": sender,
            "file_size": message.payload.get("file_size", 0),
        }

        if self._chat_screen:
            self._chat_screen.add_message(
                f"📥 {sender} está enviando o arquivo '{filename}'..."
            )

    def _on_file_transfer_chunk(self, message: Message):
        """Processa FILE_TRANSFER_CHUNK — acumula chunk recebido."""
        import base64

        transfer_id = message.payload.get("transfer_id", "")
        data_b64 = message.payload.get("data", "")

        if transfer_id in self._file_chunks:
            chunk_bytes = base64.b64decode(data_b64)
            self._file_chunks[transfer_id]["chunks"].append(chunk_bytes)

    def _on_file_transfer_end(self, message: Message):
        """Processa FILE_TRANSFER_END — salva arquivo recebido."""
        from client.file_handler import reassemble_chunks, save_received_file

        transfer_id = message.payload.get("transfer_id", "")
        filename = message.payload.get("filename", "arquivo")

        if transfer_id in self._file_chunks:
            transfer_data = self._file_chunks.pop(transfer_id)
            chunks = transfer_data["chunks"]
            sender = transfer_data["sender"]
            file_size = transfer_data["file_size"]

            # Reagrupar e salvar
            data = reassemble_chunks(chunks)
            saved_path = save_received_file(data, filename)

            if self._chat_screen:
                self._chat_screen.add_message(
                    f"✅ Arquivo '{filename}' recebido de {sender} "
                    f"e salvo em: {saved_path}"
                )

            if self._file_screen:
                self._file_screen.add_transfer_record(
                    filename, file_size, "success", filepath=saved_path
                )

    def _on_error(self, message: Message):
        """Processa ERROR — exibe mensagem de erro."""
        error_msg = message.payload.get("message", "Erro desconhecido")
        error_code = message.payload.get("code", "")

        logger.error("Erro do servidor: [%s] %s", error_code, error_msg)

        # Se ainda na tela de login, mostrar erro e reabilitar botões
        if self._login_screen:
            self._login_screen.set_buttons_state("normal")
            self._login_screen.show_error(error_msg)
        elif self._chat_screen:
            self._chat_screen.add_message(f"⚠️ Erro: {error_msg}")

    # === Lifecycle ===

    def _on_close(self):
        """Trata fechamento da janela."""
        if self.network_client:
            self.network_client.disconnect()
        self.destroy()
