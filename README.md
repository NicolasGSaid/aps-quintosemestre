# Monitor Tietê — Chat de Fiscalização Ambiental

Ferramenta de comunicação em rede desenvolvida para a disciplina de **Atividades Práticas Supervisionadas (APS)** — 4º/5º semestre de Ciência da Computação (UNIP).

**Tema:** Monitoramento de poluição industrial no Rio Tietê  
**Disciplina vinculada:** Arquitetura de Redes de Computadores (ARC)

---

## O que o sistema faz

- **Chat em tempo real** entre inspetores ambientais via TCP/IP
- **Transferência de arquivos** (fotos, relatórios) entre usuários conectados
- **Autenticação** com login e senha (banco de dados SQLite)
- **Interface gráfica** com tema ambiental do Rio Tietê
- **Arquitetura Cliente/Servidor** usando sockets de Berkeley

---

## Pré-requisitos

- **Python 3.10 ou superior** — verifique com:
  ```bash
  python3 --version
  ```
- **pip3** — gerenciador de pacotes (já vem com o Python)

---

## Instalação (faça isso uma vez)

```bash
# 1. Clone o repositório
git clone git@github.com:NicolasGSaid/aps-quintosemestre.git
cd aps-quintosemestre/aps-network-chat

# 2. Instale as dependências
pip3 install -r requirements.txt

# 3. Crie os usuários de teste no banco
python3 seed_users.py
```

Após o passo 3 você verá:
```
✅ Criado:    nicolas / senha: 1234  (Nicolas Dias)
✅ Criado:    maria   / senha: 1234  (Maria Santos)
✅ Criado:    joao    / senha: 1234  (João Silva)
```

---

## Como executar (precisa de 3 terminais)

> ⚠️ **Importante:** sempre execute os comandos de dentro da pasta `aps-network-chat/`

### Terminal 1 — Servidor (deixe rodando)

```bash
cd aps-quintosemestre/aps-network-chat
python3 -m server.main --host 0.0.0.0 --port 5050
```

Você verá:
```
[INFO] 🔄 Servidor iniciado em 0.0.0.0:5050
```

### Terminal 2 — Cliente A

```bash
cd aps-quintosemestre/aps-network-chat
python3 -m client.main
```

Na tela de login:
- **IP:** `127.0.0.1`
- **Porta:** `5050`
- **Usuário:** `nicolas`
- **Senha:** `1234`
- Clique **Entrar**

### Terminal 3 — Cliente B

```bash
cd aps-quintosemestre/aps-network-chat
python3 -m client.main
```

Na tela de login:
- **IP:** `127.0.0.1`
- **Porta:** `5050`
- **Usuário:** `maria`
- **Senha:** `1234`
- Clique **Entrar**

---

## Como testar as funcionalidades

### Chat
1. Com os dois clientes abertos e logados, digite uma mensagem em um e clique **Enviar**
2. A mensagem aparece nos dois clientes em tempo real

### Transferência de arquivos
1. Clique na aba **📁 Arquivos**
2. Clique em **Selecionar Arquivo** e escolha qualquer arquivo (máx. 50 MB)
3. No dropdown **Destinatário**, selecione o outro usuário
4. Clique **Enviar Arquivo**
5. No cliente do destinatário, aparece a mensagem no chat e um botão **Abrir** no histórico

### Arquivos recebidos
Os arquivos ficam salvos automaticamente em:
```
aps-network-chat/received_files/
```

---

## Como rodar os testes automatizados

```bash
cd aps-quintosemestre/aps-network-chat
python3 -m pytest tests/ -v
```

Resultado esperado: **28 testes passando**

---

## Demonstração com 3 máquinas (apresentação)

Para apresentar no laboratório com 1 servidor e 2 computadores clientes:

**Máquina 1 (Servidor) — descubra o IP dela:**
```bash
ipconfig getifaddr en0   # macOS
# ou
hostname -I              # Linux
```

**Máquina 1 — inicie o servidor:**
```bash
python3 -m server.main --host 0.0.0.0 --port 5050
```

**Máquinas 2 e 3 — inicie os clientes:**
```bash
python3 -m client.main
# No campo IP, coloque o IP da Máquina 1 (ex: 192.168.1.10)
# Porta: 5050
```

---

## Resetar tudo do zero

Se quiser apagar o banco e recomeçar:

```bash
cd aps-quintosemestre/aps-network-chat
rm -f tiete_monitor.db server.log
python3 seed_users.py
```

---

## Estrutura do projeto

```
aps-network-chat/
├── server/              # Servidor TCP
│   ├── main.py          # Inicia o servidor (entry point)
│   ├── server.py        # Gerencia conexões e broadcast
│   ├── client_handler.py # Thread dedicada por cliente
│   ├── auth.py          # Autenticação (SHA-256 + salt)
│   └── database.py      # Banco de dados SQLite
├── client/              # Cliente
│   ├── main.py          # Inicia o cliente (entry point)
│   ├── network.py       # Conexão TCP e transferência de arquivos
│   ├── file_handler.py  # Operações de arquivo (chunks, Base64)
│   └── gui/             # Interface gráfica (customtkinter)
│       ├── app.py       # Aplicação principal
│       ├── login_screen.py
│       ├── chat_screen.py
│       └── file_screen.py
├── shared/              # Código compartilhado
│   ├── protocol.py      # Protocolo de mensagens JSON
│   └── constants.py     # Constantes (porta, limites)
├── tests/               # Testes automatizados
├── assets/              # Imagens de fundo
├── seed_users.py        # Cria usuários de teste
└── requirements.txt     # Dependências Python
```

---

## Tecnologias utilizadas

| Componente       | Tecnologia                        |
|------------------|-----------------------------------|
| Linguagem        | Python 3.x                        |
| Sockets          | `socket` (stdlib) — Berkeley      |
| Concorrência     | `threading`                       |
| Interface gráfica| `customtkinter`                   |
| Banco de dados   | SQLite3                           |
| Protocolo        | JSON com delimitador `\n`         |
| Hash de senhas   | SHA-256 com salt (`hashlib`)      |
| Testes           | `pytest` + `hypothesis`           |
