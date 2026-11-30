"""Operacoes da loja sobre um banco SQLite isolado por instancia (sem estado global)."""
import csv
import logging
from datetime import date

from .banco import conectar
from .desconto import aplicar_desconto
from .frete import calcular_frete
from .impostos import calcular_imposto
from .seguranca import hash_senha, verificar_senha

logger = logging.getLogger(__name__)

# ORDER BY nao aceita parametros; o nome da coluna vem apenas desta lista fixa.
_ORDENACOES = {
    "nome": "order by nome, id",
    "preco": "order by preco, id",
    "estoque": "order by estoque, id",
    "categoria": "order by categoria, id",
    "id": "order by id",
}
_CONSULTA_PRODUTOS = (
    "select id, nome, preco, estoque, categoria, peso from produtos "
    "where nome like ? escape '\\' "
)


class _ErroNegocio(Exception):
    """Regra de negocio violada: a transacao e revertida e a mensagem volta ao chamador."""


def _escapar_like(texto):
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _quantidade_valida(quantidade):
    return isinstance(quantidade, int) and not isinstance(quantidade, bool) and quantidade > 0


class Loja:
    def __init__(self, caminho=":memory:"):
        self._conn = conectar(caminho)

    def fechar(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.fechar()

    def cadastrar_cliente(self, nome, email, senha, tipo="comum", estado="SP"):
        cur = self._conn.execute(
            "insert into clientes (nome, email, senha, tipo, estado) values (?, ?, ?, ?, ?)",
            (nome, email, hash_senha(senha), tipo, estado),
        )
        return cur.lastrowid

    def login(self, email, senha):
        """Retorna o id do cliente se a senha confere, senao None."""
        candidatos = self._conn.execute(
            "select id, senha from clientes where email = ?", (email,)
        ).fetchall()
        for cliente_id, armazenado in candidatos:
            if verificar_senha(senha, armazenado):
                return cliente_id
        return None

    def cadastrar_produto(self, nome, preco, estoque, categoria, peso=0.5):
        if preco < 0 or estoque < 0 or peso < 0:
            raise ValueError("preco, estoque e peso nao podem ser negativos")
        cur = self._conn.execute(
            "insert into produtos (nome, preco, estoque, categoria, peso) values (?, ?, ?, ?, ?)",
            (nome, preco, estoque, categoria, peso),
        )
        return cur.lastrowid

    def buscar_produtos(self, termo, ordem="nome"):
        ordenacao = _ORDENACOES.get(ordem)
        if ordenacao is None:
            raise ValueError("ordem invalida")
        padrao = "%" + _escapar_like(termo) + "%"
        return self._conn.execute(_CONSULTA_PRODUTOS + ordenacao, (padrao,)).fetchall()

    def processar_pedido(self, cliente_id, itens, cupom=None, expresso=False):
        """Registra um pedido atomicamente.

        itens: sequencia de (produto_id, quantidade inteira positiva).
        Retorna {'pedido_id', 'subtotal', 'impostos', 'desconto', 'frete', 'total'}
        ou {'erro': mensagem}. Em caso de erro nada e gravado.
        """
        try:
            return self._processar_pedido(cliente_id, itens, cupom, expresso)
        except _ErroNegocio as exc:
            return {"erro": str(exc)}
        except Exception:
            logger.exception("falha ao processar pedido do cliente %r", cliente_id)
            return {"erro": "erro interno"}

    def _processar_pedido(self, cliente_id, itens, cupom, expresso):
        conn = self._conn
        conn.execute("begin immediate")
        try:
            resultado = self._calcular_e_gravar(cliente_id, itens, cupom, expresso)
            conn.execute("commit")
        except BaseException:
            if conn.in_transaction:
                conn.execute("rollback")
            raise
        logger.info("pedido %s processado, total %s", resultado["pedido_id"], resultado["total"])
        return resultado

    def _calcular_e_gravar(self, cliente_id, itens, cupom, expresso):
        conn = self._conn
        cliente = conn.execute(
            "select tipo, estado from clientes where id = ?", (cliente_id,)
        ).fetchone()
        if cliente is None:
            raise _ErroNegocio("cliente nao encontrado")
        tipo_cliente, estado = cliente

        subtotal = 0
        impostos = 0
        peso = 0
        for produto_id, quantidade in itens:
            produto = conn.execute(
                "select preco, estoque, categoria, peso from produtos where id = ?",
                (produto_id,),
            ).fetchone()
            if produto is None:
                raise _ErroNegocio("produto nao encontrado")
            if not _quantidade_valida(quantidade):
                raise _ErroNegocio("quantidade invalida")
            preco, estoque, categoria, peso_unitario = produto
            if estoque < quantidade:
                raise _ErroNegocio("estoque insuficiente")
            valor = preco * quantidade
            subtotal = subtotal + valor
            peso = peso + peso_unitario * quantidade
            impostos = impostos + calcular_imposto(categoria, valor)
            conn.execute(
                "update produtos set estoque = estoque - ? where id = ?",
                (quantidade, produto_id),
            )

        desconto = aplicar_desconto(subtotal, cupom, tipo_cliente)
        frete = calcular_frete(estado, peso, subtotal, expresso)
        if cupom == "FRETEGRATIS" and subtotal > 100:
            frete = 0
        total = round(subtotal + impostos - desconto + frete, 2)

        cur = conn.execute(
            "insert into pedidos (cliente_id, total, status, data) values (?, ?, 'novo', ?)",
            (cliente_id, total, date.today().isoformat()),
        )
        return {
            "pedido_id": cur.lastrowid,
            "subtotal": round(subtotal, 2),
            "impostos": round(impostos, 2),
            "desconto": round(desconto, 2),
            "frete": round(frete, 2),
            "total": total,
        }

    def relatorio_vendas(self):
        n, fat = self._conn.execute(
            "select count(*), coalesce(sum(total), 0) from pedidos"
        ).fetchone()
        ticket = fat / n if n > 0 else 0
        return {"pedidos": n, "faturamento": round(fat, 2), "ticket_medio": round(ticket, 2)}

    def exportar_pedidos_csv(self, destino):
        """Grava os pedidos em CSV no caminho indicado e retorna o proprio caminho."""
        consulta = self._conn.execute(
            "select id, cliente_id, total, status, data from pedidos order by id"
        )
        with open(destino, "w", newline="", encoding="utf-8") as arquivo:
            escritor = csv.writer(arquivo)
            escritor.writerow(["id", "cliente_id", "total", "status", "data"])
            escritor.writerows(consulta)
        return destino
