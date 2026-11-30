"""Conexao e esquema do SQLite."""

import sqlite3

ESQUEMA = (
    """CREATE TABLE IF NOT EXISTS clientes (
        id INTEGER PRIMARY KEY,
        nome TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        senha TEXT NOT NULL,
        tipo TEXT NOT NULL,
        estado TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY,
        nome TEXT NOT NULL,
        preco REAL NOT NULL CHECK (preco >= 0),
        estoque INTEGER NOT NULL CHECK (estoque >= 0),
        categoria TEXT NOT NULL,
        peso REAL NOT NULL CHECK (peso >= 0)
    )""",
    """CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY,
        cliente_id INTEGER NOT NULL REFERENCES clientes(id),
        total REAL NOT NULL,
        status TEXT NOT NULL,
        data TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS sessoes (
        token_hash TEXT PRIMARY KEY,
        cliente_id INTEGER NOT NULL REFERENCES clientes(id),
        expira_em REAL NOT NULL
    )""",
)


def conectar(caminho=":memory:"):
    """Abre a conexao (modo autocommit; transacoes sao explicitas) e cria o esquema."""
    conn = sqlite3.connect(caminho, isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON")
    for ddl in ESQUEMA:
        conn.execute(ddl)
    return conn
