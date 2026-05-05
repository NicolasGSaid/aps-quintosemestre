"""
Tela de chat da ferramenta de comunicação em rede (APS).

Implementa a interface de chat com lista de usuários conectados,
histórico de mensagens e campo de entrada de texto.
Tema visual: monitoramento ambiental do Rio Tietê.
"""

import os
import logging

try:
    import customtkinter as ctk
    from PIL import Image
    HAS_CTK = True
except ImportError:
    HAS_CTK = False

logger = logging.getLogger(__name__)

# Cores do tema ambiental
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
    "online_green": "#2ecc71",
}


class ChatScreen(ctk.CTkFrame):
    """Tela principal de chat com lista de usuários e histórico de mensagens.

    Attributes:
        on_send: Callback chamado ao enviar mensagem.
        on_logout: Callback chamado ao clicar em logout.
        username: Nome do usuário logado.
    """

    def __init__(
        self,
        master,
        username: str = "",
        on_send=None,
        on_logout=None,
        **kwargs,
    ):
        """Inicializa a tela de chat.

        Args:
            master: Widget pai.
            username: Nome do usuário logado.
            on_send: Callback(text: str) chamado ao enviar mensagem.
            on_logout: Callback() chamado ao clicar em logout.
        """
        super().__init__(master, **kwargs)

        self.username = username
        self.on_send = on_send
        self.on_logout = on_logout

        self.configure(fg_color=COLORS["bg_dark"])

        self._create_widgets()

    def _create_widgets(self):
        """Cria todos os widgets da tela de chat."""
        # === Barra superior ===
        top_bar = ctk.CTkFrame(self, fg_color=COLORS["bg_frame"], height=45)
        top_bar.pack(fill="x", padx=5, pady=(5, 0))
        top_bar.pack_propagate(False)

        ctk.CTkLabel(
            top_bar,
            text=f"🌿 Logado como: {self.username}",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["green_light"],
        ).pack(side="left", padx=15, pady=10)

        btn_logout = ctk.CTkButton(
            top_bar,
            text="Sair",
            command=self._handle_logout,
            fg_color=COLORS["error_red"],
            hover_color="#c0392b",
            text_color=COLORS["text_light"],
            font=ctk.CTkFont(size=12),
            width=70,
            height=28,
        )
        btn_logout.pack(side="right", padx=15, pady=8)

        # === Corpo principal ===
        body_frame = ctk.CTkFrame(self, fg_color="transparent")
        body_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # --- Painel esquerdo: lista de usuários ---
        left_panel = ctk.CTkFrame(
            body_frame,
            fg_color=COLORS["bg_frame"],
            width=180,
            corner_radius=10,
        )
        left_panel.pack(side="left", fill="y", padx=(0, 5))
        left_panel.pack_propagate(False)

        ctk.CTkLabel(
            left_panel,
            text="👥 Inspetores Online",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text_light"],
        ).pack(pady=(10, 5), padx=10)

        self.user_list_frame = ctk.CTkScrollableFrame(
            left_panel,
            fg_color=COLORS["bg_dark"],
            corner_radius=5,
        )
        self.user_list_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # --- Painel central: mensagens ---
        center_panel = ctk.CTkFrame(
            body_frame, fg_color=COLORS["bg_frame"], corner_radius=10
        )
        center_panel.pack(side="left", fill="both", expand=True)

        # Área de mensagens (textbox scrollável)
        self.message_area = ctk.CTkTextbox(
            center_panel,
            fg_color=COLORS["bg_dark"],
            text_color=COLORS["text_light"],
            font=ctk.CTkFont(size=12),
            corner_radius=5,
            state="disabled",
            wrap="word",
        )
        self.message_area.pack(fill="both", expand=True, padx=8, pady=(8, 5))

        # --- Barra inferior: entrada de texto ---
        input_frame = ctk.CTkFrame(center_panel, fg_color="transparent")
        input_frame.pack(fill="x", padx=8, pady=(0, 8))

        self.entry_message = ctk.CTkEntry(
            input_frame,
            placeholder_text="Digite sua mensagem...",
            fg_color=COLORS["bg_dark"],
            border_color=COLORS["blue_mid"],
            text_color=COLORS["text_light"],
            font=ctk.CTkFont(size=12),
        )
        self.entry_message.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.entry_message.bind("<Return>", self._handle_send_event)

        btn_send = ctk.CTkButton(
            input_frame,
            text="Enviar",
            command=self._handle_send,
            fg_color=COLORS["green_mid"],
            hover_color=COLORS["green_dark"],
            text_color=COLORS["text_light"],
            font=ctk.CTkFont(size=12, weight="bold"),
            width=80,
        )
        btn_send.pack(side="right")

    def _handle_send_event(self, event):
        """Handler para tecla Enter no campo de mensagem."""
        self._handle_send()

    def _handle_send(self):
        """Processa envio de mensagem."""
        text = self.entry_message.get()

        # Validação: não enviar mensagens vazias ou só whitespace
        if not text or not text.strip():
            return

        self.entry_message.delete(0, "end")

        if self.on_send:
            self.on_send(text.strip())

    def _handle_logout(self):
        """Processa clique no botão de logout."""
        if self.on_logout:
            self.on_logout()

    def add_message(self, formatted_text: str):
        """Adiciona mensagem formatada ao histórico de chat.

        Thread-safe: deve ser chamado via after() se invocado de outra thread.

        Args:
            formatted_text: Texto formatado (ex: "[14:30] user: mensagem").
        """
        self.message_area.configure(state="normal")
        self.message_area.insert("end", formatted_text + "\n")
        self.message_area.configure(state="disabled")
        self.message_area.see("end")

    def update_user_list(self, users: list[str]):
        """Atualiza a lista de usuários conectados.

        Thread-safe: deve ser chamado via after() se invocado de outra thread.

        Args:
            users: Lista de nomes de usuários conectados.
        """
        # Limpar lista atual
        for widget in self.user_list_frame.winfo_children():
            widget.destroy()

        # Adicionar cada usuário
        for user in users:
            user_label = ctk.CTkLabel(
                self.user_list_frame,
                text=f"● {user}",
                font=ctk.CTkFont(size=11),
                text_color=COLORS["online_green"],
                anchor="w",
            )
            user_label.pack(fill="x", padx=5, pady=2)
