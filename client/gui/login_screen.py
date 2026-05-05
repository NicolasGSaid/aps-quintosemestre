"""
Tela de login da ferramenta de comunicação em rede (APS).

Implementa a interface de autenticação com campos para IP do servidor,
porta, login e senha. Tema visual: monitoramento ambiental do Rio Tietê.
"""

import os
import logging

try:
    import customtkinter as ctk
    from PIL import Image, ImageTk
    HAS_CTK = True
except ImportError:
    HAS_CTK = False

logger = logging.getLogger(__name__)

# Cores do tema ambiental (natureza/água)
COLORS = {
    "bg_dark": "#1a1a2e",
    "bg_frame": "#16213e",
    "green_dark": "#2d5016",
    "green_mid": "#4a7c23",
    "green_light": "#6ba33e",
    "blue_dark": "#1a5276",
    "blue_mid": "#2980b9",
    "text_light": "#ecf0f1",
    "text_muted": "#bdc3c7",
    "error_red": "#e74c3c",
    "success_green": "#27ae60",
}


class LoginScreen(ctk.CTkFrame):
    """Tela de login com campos de conexão e autenticação.

    Attributes:
        on_login: Callback chamado ao clicar em "Entrar".
        on_register: Callback chamado ao clicar em "Cadastrar".
    """

    def __init__(
        self,
        master,
        on_login=None,
        on_register=None,
        **kwargs,
    ):
        """Inicializa a tela de login.

        Args:
            master: Widget pai (CTk ou CTkFrame).
            on_login: Callback(host, port, username, password).
            on_register: Callback(host, port, username, password, full_name).
        """
        super().__init__(master, **kwargs)

        self.on_login = on_login
        self.on_register = on_register
        self._bg_image = None

        self.configure(fg_color=COLORS["bg_dark"])

        self._setup_background()
        self._create_widgets()

    def _setup_background(self):
        """Carrega imagem de fundo se disponível, senão usa cor sólida."""
        assets_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "assets",
        )
        bg_path = os.path.join(assets_dir, "bg_login.png")

        if os.path.exists(bg_path):
            try:
                img = Image.open(bg_path)
                self._bg_image = ctk.CTkImage(
                    light_image=img, dark_image=img, size=(900, 600)
                )
                bg_label = ctk.CTkLabel(self, image=self._bg_image, text="")
                bg_label.place(relx=0, rely=0, relwidth=1, relheight=1)
            except Exception as e:
                logger.warning("Não foi possível carregar bg_login.png: %s", e)

    def _create_widgets(self):
        """Cria todos os widgets da tela de login."""
        # Frame central semi-transparente
        center_frame = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_frame"],
            corner_radius=15,
            border_width=2,
            border_color=COLORS["green_mid"],
        )
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Título
        title_label = ctk.CTkLabel(
            center_frame,
            text="🌊 Monitor Tietê",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLORS["green_light"],
        )
        title_label.pack(pady=(25, 5))

        subtitle_label = ctk.CTkLabel(
            center_frame,
            text="Fiscalização Ambiental — Login",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_muted"],
        )
        subtitle_label.pack(pady=(0, 20))

        # Campos de conexão (IP e Porta)
        conn_frame = ctk.CTkFrame(center_frame, fg_color="transparent")
        conn_frame.pack(padx=30, pady=5, fill="x")

        ctk.CTkLabel(
            conn_frame,
            text="Servidor:",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_light"],
        ).pack(anchor="w")

        ip_port_frame = ctk.CTkFrame(conn_frame, fg_color="transparent")
        ip_port_frame.pack(fill="x", pady=(2, 0))

        self.entry_host = ctk.CTkEntry(
            ip_port_frame,
            placeholder_text="IP do servidor",
            width=200,
            fg_color=COLORS["bg_dark"],
            border_color=COLORS["blue_mid"],
            text_color=COLORS["text_light"],
        )
        self.entry_host.pack(side="left", padx=(0, 5))
        self.entry_host.insert(0, "127.0.0.1")

        self.entry_port = ctk.CTkEntry(
            ip_port_frame,
            placeholder_text="Porta",
            width=80,
            fg_color=COLORS["bg_dark"],
            border_color=COLORS["blue_mid"],
            text_color=COLORS["text_light"],
        )
        self.entry_port.pack(side="left")
        self.entry_port.insert(0, "5050")

        # Campo de usuário
        ctk.CTkLabel(
            center_frame,
            text="Usuário:",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_light"],
        ).pack(anchor="w", padx=30, pady=(10, 0))

        self.entry_username = ctk.CTkEntry(
            center_frame,
            placeholder_text="Nome de usuário",
            width=290,
            fg_color=COLORS["bg_dark"],
            border_color=COLORS["blue_mid"],
            text_color=COLORS["text_light"],
        )
        self.entry_username.pack(padx=30, pady=(2, 0))

        # Campo de senha
        ctk.CTkLabel(
            center_frame,
            text="Senha:",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_light"],
        ).pack(anchor="w", padx=30, pady=(10, 0))

        self.entry_password = ctk.CTkEntry(
            center_frame,
            placeholder_text="Senha",
            show="•",
            width=290,
            fg_color=COLORS["bg_dark"],
            border_color=COLORS["blue_mid"],
            text_color=COLORS["text_light"],
        )
        self.entry_password.pack(padx=30, pady=(2, 0))

        # Campo de nome completo (para cadastro)
        ctk.CTkLabel(
            center_frame,
            text="Nome completo (apenas para cadastro):",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=30, pady=(10, 0))

        self.entry_full_name = ctk.CTkEntry(
            center_frame,
            placeholder_text="Nome completo",
            width=290,
            fg_color=COLORS["bg_dark"],
            border_color=COLORS["blue_mid"],
            text_color=COLORS["text_light"],
        )
        self.entry_full_name.pack(padx=30, pady=(2, 0))

        # Botões
        btn_frame = ctk.CTkFrame(center_frame, fg_color="transparent")
        btn_frame.pack(pady=20, padx=30, fill="x")

        self.btn_login = ctk.CTkButton(
            btn_frame,
            text="Entrar",
            command=self._handle_login,
            fg_color=COLORS["green_mid"],
            hover_color=COLORS["green_dark"],
            text_color=COLORS["text_light"],
            font=ctk.CTkFont(size=13, weight="bold"),
            width=135,
        )
        self.btn_login.pack(side="left", padx=(0, 10))

        self.btn_register = ctk.CTkButton(
            btn_frame,
            text="Cadastrar",
            command=self._handle_register,
            fg_color=COLORS["blue_mid"],
            hover_color=COLORS["blue_dark"],
            text_color=COLORS["text_light"],
            font=ctk.CTkFont(size=13, weight="bold"),
            width=135,
        )
        self.btn_register.pack(side="left")

        # Área de mensagem de erro/status
        self.label_status = ctk.CTkLabel(
            center_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["error_red"],
            wraplength=280,
        )
        self.label_status.pack(pady=(0, 15), padx=30)

    def _get_connection_info(self):
        """Retorna host e port dos campos de entrada.

        Returns:
            Tuple (host: str, port: int) ou None se porta inválida.
        """
        host = self.entry_host.get().strip()
        port_str = self.entry_port.get().strip()

        if not host:
            self.show_error("Informe o IP do servidor.")
            return None

        try:
            port = int(port_str)
            if port < 1 or port > 65535:
                raise ValueError
        except ValueError:
            self.show_error("Porta inválida (1-65535).")
            return None

        return host, port

    def _handle_login(self):
        """Processa clique no botão Entrar."""
        conn = self._get_connection_info()
        if conn is None:
            return

        host, port = conn
        username = self.entry_username.get().strip()
        password = self.entry_password.get()

        if not username:
            self.show_error("Informe o nome de usuário.")
            return
        if not password:
            self.show_error("Informe a senha.")
            return

        self.show_error("")  # Limpar mensagem anterior
        if self.on_login:
            self.on_login(host, port, username, password)

    def _handle_register(self):
        """Processa clique no botão Cadastrar."""
        conn = self._get_connection_info()
        if conn is None:
            return

        host, port = conn
        username = self.entry_username.get().strip()
        password = self.entry_password.get()
        full_name = self.entry_full_name.get().strip()

        if not username:
            self.show_error("Informe o nome de usuário.")
            return
        if not password:
            self.show_error("Informe a senha.")
            return
        if not full_name:
            self.show_error("Informe o nome completo para cadastro.")
            return

        self.show_error("")  # Limpar mensagem anterior
        if self.on_register:
            self.on_register(host, port, username, password, full_name)

    def show_error(self, message: str):
        """Exibe mensagem de erro na tela de login.

        Args:
            message: Texto do erro (string vazia para limpar).
        """
        self.label_status.configure(
            text=message, text_color=COLORS["error_red"]
        )

    def show_success(self, message: str):
        """Exibe mensagem de sucesso na tela de login.

        Args:
            message: Texto de sucesso.
        """
        self.label_status.configure(
            text=message, text_color=COLORS["success_green"]
        )

    def set_buttons_state(self, state: str):
        """Habilita ou desabilita os botões de login/cadastro.

        Args:
            state: "normal" para habilitar, "disabled" para desabilitar.
        """
        self.btn_login.configure(state=state)
        self.btn_register.configure(state=state)
