"""Composicao dos totais de um pedido (funcao pura, sem banco de dados)."""

from dataclasses import dataclass

from .desconto import CUPOM_FRETE_GRATIS, aplicar_desconto
from .frete import calcular_frete
from .impostos import calcular_imposto

LIMITE_FRETE_GRATIS_CUPOM = 100


@dataclass(frozen=True)
class Totais:
    subtotal: float
    impostos: float
    desconto: float
    frete: float
    total: float


def calcular_totais(linhas, tipo_cliente, estado, cupom=None, expresso=False):
    """Calcula os totais do pedido.

    ``linhas``: iteravel de ``(preco, quantidade, categoria, peso_unitario)``.
    Todos os valores do resultado vem arredondados a 2 casas.
    """
    subtotal = 0
    impostos = 0
    peso = 0
    for preco, quantidade, categoria, peso_unitario in linhas:
        valor = preco * quantidade
        subtotal = subtotal + valor
        peso = peso + peso_unitario * quantidade
        impostos = impostos + calcular_imposto(categoria, valor)

    desconto = aplicar_desconto(subtotal, cupom, tipo_cliente)
    frete = calcular_frete(estado, peso, subtotal, expresso)
    if cupom == CUPOM_FRETE_GRATIS and subtotal > LIMITE_FRETE_GRATIS_CUPOM:
        frete = 0

    total = round(subtotal + impostos - desconto + frete, 2)
    return Totais(
        subtotal=round(subtotal, 2),
        impostos=round(impostos, 2),
        desconto=round(desconto, 2),
        frete=round(frete, 2),
        total=total,
    )
