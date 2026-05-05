"""
Script para criar usuários de teste no banco de dados.
Execute: python3 seed_users.py

Cria 3 inspetores prontos para uso imediato.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from server.database import Database
from server.auth import register_user

USUARIOS = [
    ("nicolas",   "1234", "Nicolas Dias"),
    ("maria",     "1234", "Maria Santos"),
    ("joao",      "1234", "João Silva"),
]

def main():
    db = Database("tiete_monitor.db")
    print("Criando usuários de teste...\n")

    for username, password, full_name in USUARIOS:
        ok = register_user(db, username, password, full_name)
        if ok:
            print(f"  ✅ Criado:    {username} / senha: {password}  ({full_name})")
        else:
            print(f"  ⚠️  Já existe: {username}")

    db.close()
    print("\nPronto! Use qualquer um desses usuários para fazer login.")

if __name__ == "__main__":
    main()
