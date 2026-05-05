"""
Constantes compartilhadas para a ferramenta de comunicação em rede (APS).

Define valores padrão de configuração de rede, limites de tamanho para
mensagens e arquivos, e parâmetros do protocolo de comunicação utilizados
tanto pelo servidor quanto pelo cliente.
"""

# Configuração de rede padrão
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5050

# Tamanhos de buffer e limites
BUFFER_SIZE = 4096
MAX_MESSAGE_SIZE = 65536  # 64 KB para mensagens de texto
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
CHUNK_SIZE = 4096  # Tamanho de cada chunk de arquivo em bytes

# Protocolo de framing
DELIMITER = b'\n'  # Delimitador de fim de mensagem
