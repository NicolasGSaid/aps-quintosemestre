"""
Tela de transferência de arquivos da ferramenta de comunicação em rede (APS).

Implementa a interface para envio de arquivos entre inspetores,
com seleção de arquivo, escolha de destinatário, barra de progresso
e histórico de transferências.
Tema visual: monitoramento ambiental do Rio Tietê.
"""

import os
import logging
from datetime import datetime
from tkinter import filedialog

try:
    import customtkinter as ctk
    from PIL import Image
    HAS_CTK = True
except ImportError:
    HAS_CTK = False

from shared.constants import MAX_FILE_SIZE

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
    "success_green": "#27ae60",
    "warning_yellow": "#f39c12",
}


class FileScreen(ctk.CTkFrame):
    """Tela de transferência de arquivos com seleção, progresso e histórico.

    Attributes:
        on_send_file: Callback chamado ao enviar arquivo.
        selected_filepath: Caminho do arquivo selecionado.
    """

    def __init__(
        self,
        master,
        on_send_file=None,
        **kwargs,
    ):
        """Inicializa a tela de transferência de arquivos.

        Args:
            master: Widget pai.
            on_send_file: Callback(filepath: str, recipient: str) chamado ao enviar.
        """
        super().__init__(master, **kwargs)

        self.on_send_file = on_send_file
        self.selected_filepath = None

        self.configure(fg_color=COLORS["bg_dark"])

        self._create_widgets()

    def _create_widgets(self):
        """Cria todos os widgets da tela de transferência."""
        # === Título ===
        title_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_frame"], height=45)
        title_frame.pack(fill="x", padx=5, pady=(5, 0))
        title_frame.pack_propagate(False)

        ctk.CTkLabel(
            title_frame,
            text="📁 Transferência de Arquivos",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["green_light"],
        ).pack(side="left", padx=15, pady=10)

        # === Painel de envio ===
        send_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_frame"], corner_radius=10
        )
        send_frame.pack(fill="x", padx=5, pady=5)

        # Linha 1: Seleção de arquivo
        file_row = ctk.CTkFrame(send_frame, fg_color="transparent")
        file_row.pack(fill="x", padx=15, pady=(15, 5))

        self.btn_select = ctk.CTkButton(
            file_row,
            text="Selecionar Arquivo",
            command=self._select_file,
            fg_color=COLORS["blue_mid"],
            hover_color=COLORS["blue_dark"],
            text_color=COLORS["text_light"],
            font=ctk.CTkFont(size=12),
            width=150,
        )
        self.btn_select.pack(side="left", padx=(0, 10))

        self.label_filename = ctk.CTkLabel(
            file_row,
            text="Nenhum arquivo selecionado",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.label_filename.pack(side="left", fill="x", expand=True)

        # Linha 2: Destinatário e botão enviar
        dest_row = ctk.CTkFrame(send_frame, fg_color="transparent")
        dest_row.pack(fill="x", padx=15, pady=5)

        ctk.CTkLabel(
            dest_row,
            text="Destinatário:",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_light"],
        ).pack(side="left", padx=(0, 10))

        self.recipient_var = ctk.StringVar(value="Selecione...")
        self.recipient_menu = ctk.CTkOptionMenu(
            dest_row,
            variable=self.recipient_var,
            values=["Selecione..."],
            fg_color=COLORS["bg_dark"],
            button_color=COLORS["blue_mid"],
            button_hover_color=COLORS["blue_dark"],
            text_color=COLORS["text_light"],
            font=ctk.CTkFont(size=12),
            width=180,
        )
        self.recipient_menu.pack(side="left", padx=(0, 10))

        self.btn_send = ctk.CTkButton(
            dest_row,
            text="Enviar Arquivo",
            command=self._handle_send,
            fg_color=COLORS["green_mid"],
            hover_color=COLORS["green_dark"],
            text_color=COLORS["text_light"],
            font=ctk.CTkFont(size=12, weight="bold"),
            width=130,
        )
        self.btn_send.pack(side="left")

        # Linha 3: Barra de progresso
        progress_row = ctk.CTkFrame(send_frame, fg_color="transparent")
        progress_row.pack(fill="x", padx=15, pady=(5, 5))

        self.progress_bar = ctk.CTkProgressBar(
            progress_row,
            fg_color=COLORS["bg_dark"],
            progress_color=COLORS["green_mid"],
            height=12,
        )
        self.progress_bar.pack(fill="x")
        self.progress_bar.set(0)

        self.label_progress = ctk.CTkLabel(
            progress_row,
            text="",
            font=ctk.CTkFont(size=10),
            text_color=COLORS["text_muted"],
        )
        self.label_progress.pack(anchor="w", pady=(2, 0))

        # Mensagem de status/erro
        self.label_status = ctk.CTkLabel(
            send_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["error_red"],
            wraplength=500,
        )
        self.label_status.pack(padx=15, pady=(0, 10))

        # === Histórico de transferências ===
        history_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_frame"], corner_radius=10
        )
        history_frame.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        ctk.CTkLabel(
            history_frame,
            text="📋 Histórico de Transferências",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text_light"],
        ).pack(anchor="w", padx=15, pady=(10, 5))

        self.history_list = ctk.CTkScrollableFrame(
            history_frame,
            fg_color=COLORS["bg_dark"],
            corner_radius=5,
        )
        self.history_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _select_file(self):
        """Abre diálogo de seleção de arquivo."""
        filepath = filedialog.askopenfilename(
            title="Selecionar arquivo para envio",
            filetypes=[
                ("Todos os arquivos", "*.*"),
                ("Imagens", "*.png *.jpg *.jpeg *.gif *.bmp"),
                ("Documentos", "*.pdf *.doc *.docx *.txt"),
            ],
        )

        if not filepath:
            return

        # Validar tamanho do arquivo (≤ 50 MB)
        try:
            file_size = os.path.getsize(filepath)
        except OSError as e:
            self._show_error(f"Erro ao acessar arquivo: {e}")
            return

        if file_size > MAX_FILE_SIZE:
            size_mb = file_size / (1024 * 1024)
            self._show_error(
                f"Arquivo muito grande ({size_mb:.1f} MB). Máximo permitido: 50 MB."
            )
            return

        self.selected_filepath = filepath
        filename = os.path.basename(filepath)
        size_str = self._format_size(file_size)
        self.label_filename.configure(
            text=f"{filename} ({size_str})",
            text_color=COLORS["text_light"],
        )
        self._show_error("")  # Limpar erro anterior

    def _handle_send(self):
        """Processa envio de arquivo."""
        if not self.selected_filepath:
            self._show_error("Selecione um arquivo primeiro.")
            return

        if not os.path.exists(self.selected_filepath):
            self._show_error("Arquivo não encontrado. Selecione novamente.")
            self.selected_filepath = None
            return

        recipient = self.recipient_var.get()
        if recipient == "Selecione..." or not recipient:
            self._show_error("Selecione um destinatário.")
            return

        self._show_error("")  # Limpar erro
        self.progress_bar.set(0)
        self.label_progress.configure(text="Enviando...")

        if self.on_send_file:
            self.on_send_file(self.selected_filepath, recipient)

    def update_user_list(self, users: list[str]):
        """Atualiza a lista de destinatários disponíveis.

        Args:
            users: Lista de nomes de usuários conectados (sem o próprio usuário).
        """
        if users:
            self.recipient_menu.configure(values=users)
            current = self.recipient_var.get()
            if current not in users:
                self.recipient_var.set(users[0])
                self.recipient_menu.set(users[0])
        else:
            self.recipient_menu.configure(values=["Selecione..."])
            self.recipient_var.set("Selecione...")
            self.recipient_menu.set("Selecione...")

    def update_progress(self, value: float):
        """Atualiza a barra de progresso.

        Thread-safe: deve ser chamado via after() se invocado de outra thread.

        Args:
            value: Valor de progresso entre 0.0 e 1.0.
        """
        clamped = max(0.0, min(1.0, value))
        self.progress_bar.set(clamped)
        percent = int(clamped * 100)
        self.label_progress.configure(text=f"{percent}%")

        if clamped >= 1.0:
            self.label_progress.configure(text="Concluído ✅")

    def add_transfer_record(self, filename: str, size: int, status: str, filepath: str = None):
        """Adiciona registro ao histórico de transferências.

        Args:
            filename: Nome do arquivo transferido.
            size: Tamanho em bytes.
            status: Status da transferência (success, failed, etc.).
            filepath: Caminho completo do arquivo salvo (para botão Abrir).
        """
        import subprocess
        import sys as _sys

        now = datetime.now().strftime("%d/%m %H:%M")
        size_str = self._format_size(size)

        # Cor do status
        if status == "success":
            status_text = "✅ Sucesso"
            status_color = COLORS["success_green"]
        elif status == "failed":
            status_text = "❌ Falhou"
            status_color = COLORS["error_red"]
        else:
            status_text = f"⚠️ {status}"
            status_color = COLORS["warning_yellow"]

        # Frame do registro
        record_frame = ctk.CTkFrame(
            self.history_list, fg_color=COLORS["bg_frame"], corner_radius=5
        )
        record_frame.pack(fill="x", pady=2)

        info_text = f"📄 {filename}  |  {size_str}  |  {now}"
        ctk.CTkLabel(
            record_frame,
            text=info_text,
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_light"],
            anchor="w",
        ).pack(side="left", padx=10, pady=5)

        ctk.CTkLabel(
            record_frame,
            text=status_text,
            font=ctk.CTkFont(size=11),
            text_color=status_color,
        ).pack(side="right", padx=10, pady=5)

        # Botão "Abrir" para arquivos recebidos com sucesso
        if filepath and status == "success" and os.path.exists(filepath):
            def _open_file(path=filepath):
                try:
                    if _sys.platform == "darwin":
                        subprocess.Popen(["open", path])
                    elif _sys.platform == "win32":
                        os.startfile(path)
                    else:
                        subprocess.Popen(["xdg-open", path])
                except Exception:
                    pass

            ctk.CTkButton(
                record_frame,
                text="Abrir",
                command=_open_file,
                fg_color=COLORS["blue_mid"],
                hover_color=COLORS["blue_dark"],
                text_color=COLORS["text_light"],
                font=ctk.CTkFont(size=11),
                width=60,
                height=24,
            ).pack(side="right", padx=(0, 5), pady=5)

    def _show_error(self, message: str):
        """Exibe mensagem de erro."""
        self.label_status.configure(text=message, text_color=COLORS["error_red"])

    def _show_success(self, message: str):
        """Exibe mensagem de sucesso."""
        self.label_status.configure(
            text=message, text_color=COLORS["success_green"]
        )

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """Formata tamanho em bytes para exibição legível.

        Args:
            size_bytes: Tamanho em bytes.

        Returns:
            String formatada (ex: "2.5 MB", "340 KB").
        """
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        else:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
