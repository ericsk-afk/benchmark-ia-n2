"""Conexao SQLite e criacao do esquema (mesmos nomes de tabelas e colunas do legado)."""
import sqlite3

_ESQUEMA = (
    """create table if not exists clientes (
        id integer primary key,
        nome text not null,
        email text not null,
        senha text not null,
        tipo text not null default 'comum',
        estado text not null default 'SP')""",
    """create table if not exists produtos (
        id integer primary key,
        nome text not null,
        preco real not null check (preco >= 0),
        estoque integer not null check (estoque >= 0),
        categoria text not null,
        peso real not null default 0.5 check (peso >= 0))""",
    """create table if not exists pedidos (
        id integer primary key,
        cliente_id integer not null references clientes (id),
        total real not null,
        status text not null,
        data text not null)""",
)


def conectar(caminho=":memory:"):
    """Abre a conexao em modo autocommit (transacoes explicitas) e garante o esquema."""
    conexao = sqlite3.connect(caminho, isolation_level=None)
    conexao.execute("pragma foreign_keys = on")
    for comando in _ESQUEMA:
        conexao.execute(comando)
    return conexao
