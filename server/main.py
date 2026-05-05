"""
Entry point do servidor de chat TCP.

Configura logging, parseia argumentos de linha de comando,
instancia e inicia o ChatServer com tratamento de shutdown graceful.
"""

import argparse
import logging
import sys

from server.server import ChatServer


def configure_logging() -> None:
    """Configura logging com saída em console e arquivo server.log."""
    log_format = "%(asctime)s [%(levelname)s] %(message)s"

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # StreamHandler para console (demonstração)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter(log_format))
    root_logger.addHandler(console_handler)

    # FileHandler para arquivo persistente
    file_handler = logging.FileHandler("server.log")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter(log_format))
    root_logger.addHandler(file_handler)


def parse_args() -> argparse.Namespace:
    """Parseia argumentos de linha de comando."""
    parser = argparse.ArgumentParser(
        description="Servidor de chat TCP — Monitor Tietê"
    )
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="Endereço IP para bind do socket (padrão: 0.0.0.0)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=5050,
        help="Porta TCP para escuta (padrão: 5050)"
    )
    parser.add_argument(
        "--db",
        type=str,
        default="tiete_monitor.db",
        help="Caminho para o banco de dados SQLite (padrão: tiete_monitor.db)"
    )
    return parser.parse_args()


def main() -> None:
    """Função principal: configura logging, parseia args, inicia servidor."""
    configure_logging()
    args = parse_args()

    logger = logging.getLogger(__name__)
    logger.info("🔄 Iniciando servidor Monitor Tietê...")

    server = ChatServer(host=args.host, port=args.port, db_path=args.db)

    try:
        server.start()
    except KeyboardInterrupt:
        logger.info("⚠️ Ctrl+C recebido — encerrando servidor...")
        server.stop()
        print("\n🔄 Servidor encerrado com sucesso.")
        sys.exit(0)


if __name__ == "__main__":
    main()
