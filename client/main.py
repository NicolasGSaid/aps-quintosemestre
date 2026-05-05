"""
Entry point do cliente da ferramenta de comunicação em rede (APS).

Inicia a aplicação GUI (customtkinter) para chat e transferência de arquivos
entre inspetores ambientais do Rio Tietê.
"""

import sys


def main():
    """Inicia a aplicação cliente."""
    try:
        import customtkinter  # noqa: F401
    except ImportError:
        print(
            "ERRO: customtkinter não está instalado.\n"
            "Instale com: pip install customtkinter\n"
            "Ou: pip install -r requirements.txt"
        )
        sys.exit(1)

    from client.gui.app import App

    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
