"""
Módulo auxiliar para operações de arquivo no cliente.

Fornece funções para dividir arquivos em chunks, reagrupar chunks
em dados originais e salvar arquivos recebidos em disco.
"""

import base64
import os
import logging
from shared.constants import CHUNK_SIZE, MAX_FILE_SIZE

logger = logging.getLogger(__name__)


def split_file_to_chunks(filepath: str) -> list[bytes]:
    """Divide um arquivo em chunks de CHUNK_SIZE bytes.

    Args:
        filepath: Caminho do arquivo a ser dividido.

    Returns:
        Lista de chunks (bytes) do arquivo.

    Raises:
        OSError: Se o arquivo não puder ser lido.
    """
    chunks = []
    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            chunks.append(chunk)
    return chunks


def reassemble_chunks(chunks: list[bytes]) -> bytes:
    """Reagrupa uma lista de chunks em bytes originais.

    Args:
        chunks: Lista de chunks (bytes) a serem reagrupados.

    Returns:
        Bytes completos do arquivo original.
    """
    return b"".join(chunks)


def decode_chunk(data_b64: str) -> bytes:
    """Decodifica um chunk de Base64 para bytes.

    Args:
        data_b64: String Base64 do chunk.

    Returns:
        Bytes decodificados.
    """
    return base64.b64decode(data_b64)


def save_received_file(data: bytes, filename: str, directory: str = "received_files") -> str:
    """Salva arquivo recebido em disco.

    Args:
        data: Bytes completos do arquivo.
        filename: Nome do arquivo a ser salvo.
        directory: Diretório onde salvar (criado se não existir).

    Returns:
        Caminho completo do arquivo salvo.
    """
    os.makedirs(directory, exist_ok=True)
    filepath = os.path.join(directory, filename)

    # Evitar sobrescrita: adicionar sufixo numérico se arquivo já existe
    base, ext = os.path.splitext(filepath)
    counter = 1
    while os.path.exists(filepath):
        filepath = f"{base}_{counter}{ext}"
        counter += 1

    with open(filepath, "wb") as f:
        f.write(data)

    logger.info("Arquivo salvo: %s (%d bytes)", filepath, len(data))
    return filepath


def validate_file_size(filepath: str) -> bool:
    """Valida que o tamanho do arquivo não excede MAX_FILE_SIZE (50 MB).

    Args:
        filepath: Caminho do arquivo a ser validado.

    Returns:
        True se o arquivo está dentro do limite, False caso contrário.
    """
    try:
        size = os.path.getsize(filepath)
        return size <= MAX_FILE_SIZE
    except OSError:
        return False
