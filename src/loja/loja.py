"""Fachada principal: a classe ``Loja`` (sem estado global)."""

import csv
import hashlib
import logging
import secrets
import sqlite3
import time
from datetime import date

from .banco import conectar
from .erros import ErroNegocio, ErroValidacao
from .precificacao import calcular_totais
from .seguranca import consumir_tempo_de_verificacao, hash_senha, verificar_senha
from .validacao import (
    validar_email,
    validar_estado,
    validar_estoque,
    validar_item,
    validar_peso,
    validar_preco,
    validar_senha,
    validar_texto,
    validar_tipo,
)

logger = logging.getLogger(__name__)

# Whitelist de colunas/direcoes: ORDER BY nao aceita parametros "?".
_COLUNAS_ORDEM = {
    "id": "id",
    "nome": "nome",
    "preco": "preco",
    "estoque": "estoque",
    "categoria": "categoria",
    "peso": "peso",
}
_DIRECOES = {"asc": "ASC", "desc": "DESC"}
_COLUNAS_PRODUTO = "id, nome, preco, estoque, categoria, peso"
_TTL_SESSAO_PADRAO = 3600


def _escapar_like(termo):
    return termo.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _montar_ordem(ordem):
    if not isinstance(ordem, str):
        raise ErroValidacao("ordem invalida")
    partes = ordem.lower().split()
    if len(partes) not in (1, 2) or partes[0] not in _COLUNAS_ORDEM:
        raise ErroValidacao("ordem invalida")
    direcao = "ASC"
    if len(partes) == 2:
        if partes[1] not in _DIRECOES:
            raise ErroValidacao("ordem invalida")
        direcao = _DIRECOES[partes[1]]
    return f"{_COLUNAS_ORDEM[partes[0]]} {direcao}, id ASC"


class Loja:
    """Loja virtual sobre SQLite. Cada instancia tem sua propria conexao."""

    def __init__(self, caminho=":memory:", *, relogio=time.time):
        self._conn = conectar(caminho)
        self._relogio = relogio

    def fechar(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.fechar()
        return False

    # ------------------------------------------------------------ clientes
    def cadastrar_cliente(self, nome, email, senha, tipo="comum", estado="SP"):
        nome = validar_texto(nome, "nome")
        email = validar_email(email)
        validar_senha(senha)
        tipo = validar_tipo(tipo)
        estado = validar_estado(estado)
        try:
            cur = self._conn.execute(
                "INSERT INTO clientes (nome, email, senha, tipo, estado) VALUES (?, ?, ?, ?, ?)",
                (nome, email, hash_senha(senha), tipo, estado),
            )
        except sqlite3.IntegrityError as exc:
            raise ErroValidacao("email ja cadastrado") from exc
        return cur.lastrowid

    def login(self, email, senha):
        if not isinstance(email, str) or not isinstance(senha, str):
            return None
        linha = self._conn.execute(
            "SELECT id, senha FROM clientes WHERE email = ?", (email.strip().lower(),)
        ).fetchone()
        if linha is None:
            consumir_tempo_de_verificacao(senha)
            return None
        return linha[0] if verificar_senha(senha, linha[1]) else None

    # ------------------------------------------------------------ produtos
    def cadastrar_produto(self, nome, preco, estoque, categoria, peso=0.5):
        nome = validar_texto(nome, "nome")
        categoria = validar_texto(categoria, "categoria")
        validar_preco(preco)
        validar_estoque(estoque)
        validar_peso(peso)
        cur = self._conn.execute(
            "INSERT INTO produtos (nome, preco, estoque, categoria, peso) VALUES (?, ?, ?, ?, ?)",
            (nome, preco, estoque, categoria, peso),
        )
        return cur.lastrowid

    def buscar_produtos(self, termo, ordem="nome"):
        if not isinstance(termo, str):
            raise ErroValidacao("termo invalido")
        clausula = _montar_ordem(ordem)  # somente constantes da whitelist
        # [revisão humana] S608 é falso positivo: `clausula` só contém constantes da whitelist.
        sql = (
            f"SELECT {_COLUNAS_PRODUTO} FROM produtos "  # noqa: S608
            f"WHERE nome LIKE ? ESCAPE '\\' ORDER BY {clausula}"
        )
        return self._conn.execute(sql, (f"%{_escapar_like(termo)}%",)).fetchall()

    # ------------------------------------------------------------- pedidos
    def processar_pedido(self, cliente_id, itens=None, cupom=None, expresso=False):
        """Processa um pedido de forma atomica (tudo ou nada)."""
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            resposta = self._executar_pedido(cliente_id, itens, cupom, expresso)
            self._conn.execute("COMMIT")
            return resposta
        except (ErroNegocio, ErroValidacao) as exc:
            self._conn.execute("ROLLBACK")
            return {"erro": str(exc)}
        except Exception:
            # [revisão humana] a versão da IA só tratava sqlite3.Error: qualquer outra
            # exceção deixava a transação aberta e todos os pedidos seguintes falhavam
            # com "cannot start a transaction within a transaction".
            self._conn.execute("ROLLBACK")
            logger.exception("falha ao processar pedido")
            return {"erro": "erro interno"}
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise

    def _executar_pedido(self, cliente_id, itens, cupom, expresso):
        cliente = self._conn.execute(
            "SELECT tipo, estado FROM clientes WHERE id = ?", (cliente_id,)
        ).fetchone()
        if cliente is None:
            raise ErroNegocio("cliente nao encontrado")
        tipo_cliente, estado = cliente

        itens = list(itens or ())
        if not itens:
            raise ErroNegocio("pedido vazio")

        linhas = []
        for item in itens:
            produto_id, quantidade = validar_item(item)
            produto = self._conn.execute(
                "SELECT preco, estoque, categoria, peso FROM produtos WHERE id = ?",
                (produto_id,),
            ).fetchone()
            if produto is None:
                raise ErroNegocio("produto nao encontrado")
            preco, estoque, categoria, peso = produto
            if estoque < quantidade:  # legado usava '>' e recusava comprar todo o estoque
                raise ErroNegocio("estoque insuficiente")
            self._conn.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                (quantidade, produto_id),
            )
            linhas.append((preco, quantidade, categoria, peso))

        totais = calcular_totais(linhas, tipo_cliente, estado, cupom, expresso)
        hoje = date.fromtimestamp(self._relogio()).isoformat()
        cur = self._conn.execute(
            "INSERT INTO pedidos (cliente_id, total, status, data) VALUES (?, ?, 'novo', ?)",
            (cliente_id, totais.total, hoje),
        )
        logger.info("pedido %s total %s", cur.lastrowid, totais.total)
        return {
            "pedido_id": cur.lastrowid,
            "subtotal": totais.subtotal,
            "impostos": totais.impostos,
            "desconto": totais.desconto,
            "frete": totais.frete,
            "total": totais.total,
        }

    def relatorio_vendas(self):
        n, faturamento = self._conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(total), 0) FROM pedidos"
        ).fetchone()
        ticket = faturamento / n if n else 0
        return {
            "pedidos": n,
            "faturamento": round(faturamento, 2),
            "ticket_medio": round(ticket, 2),
        }

    # ------------------------------------- substitutos seguros do legado
    def criar_sessao(self, cliente_id, ttl=_TTL_SESSAO_PADRAO):
        """Substitui salvar_sessao/pickle: token aleatorio; so o hash fica no banco."""
        existe = self._conn.execute(
            "SELECT 1 FROM clientes WHERE id = ?", (cliente_id,)
        ).fetchone()
        if existe is None:
            raise ErroValidacao("cliente nao encontrado")
        token = secrets.token_urlsafe(32)
        self._conn.execute(
            "INSERT INTO sessoes (token_hash, cliente_id, expira_em) VALUES (?, ?, ?)",
            (self._hash_token(token), cliente_id, self._relogio() + ttl),
        )
        return token

    def validar_sessao(self, token):
        """Substitui carregar_sessao: devolve o cliente_id ou None (invalida/expirada)."""
        if not isinstance(token, str):
            return None
        chave = self._hash_token(token)
        linha = self._conn.execute(
            "SELECT cliente_id, expira_em FROM sessoes WHERE token_hash = ?", (chave,)
        ).fetchone()
        if linha is None:
            return None
        if linha[1] <= self._relogio():
            self._conn.execute("DELETE FROM sessoes WHERE token_hash = ?", (chave,))
            return None
        return linha[0]

    def encerrar_sessao(self, token):
        if isinstance(token, str):
            self._conn.execute(
                "DELETE FROM sessoes WHERE token_hash = ?", (self._hash_token(token),)
            )

    @staticmethod
    def _hash_token(token):
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def exportar_pedidos_csv(self, destino):
        """Substitui exportar_relatorio/os.system: escreve CSV em um fluxo de texto.

        ``destino`` e qualquer objeto com ``write`` (abra o arquivo com ``newline=''``).
        """
        escritor = csv.writer(destino)
        escritor.writerow(["id", "cliente_id", "total", "status", "data"])
        linhas = self._conn.execute(
            "SELECT id, cliente_id, total, status, data FROM pedidos ORDER BY id"
        ).fetchall()
        escritor.writerows(linhas)
        return len(linhas)
