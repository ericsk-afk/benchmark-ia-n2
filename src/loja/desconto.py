"""Regras de desconto (cupons e tipo de cliente)."""

import re

# Apenas numeros decimais simples: substitui o eval() do legado (RCE).
_PERCENTUAL_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?")

PREFIXO_PROMO = "PROMO"
CUPOM_BEM_VINDO = "BEMVINDO10"
CUPOM_FRETE_GRATIS = "FRETEGRATIS"

DESCONTO_POR_TIPO = {"vip": 0.05, "funcionario": 0.20}
TETO_DESCONTO = 0.5  # desconto maximo: 50% do total


def _desconto_cupom(total, cupom):
    if not cupom:
        return 0
    if cupom == CUPOM_BEM_VINDO:
        return total * 0.10
    if cupom == CUPOM_FRETE_GRATIS:
        return 0
    if cupom.startswith(PREFIXO_PROMO):
        # [revisão humana] strip() preserva o legado: eval(" 10") aceitava espaços.
        sufixo = cupom[len(PREFIXO_PROMO):].strip()
        if _PERCENTUAL_RE.fullmatch(sufixo):
            return total * float(sufixo) / 100
    return 0


def aplicar_desconto(total, cupom, tipo_cliente):
    """Retorna o valor do desconto (nao o total com desconto).

    Cupons ``PROMO<n>`` aceitam somente numeros (``PROMO15``, ``PROMO12.5``);
    qualquer outro sufixo resulta em desconto de cupom zero.
    """
    desconto = _desconto_cupom(total, cupom)
    desconto = desconto + total * DESCONTO_POR_TIPO.get(tipo_cliente, 0)
    return min(desconto, total * TETO_DESCONTO)
