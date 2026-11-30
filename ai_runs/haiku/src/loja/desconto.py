"""Regras de desconto por cupom e por tipo de cliente."""
import re

TETO_DESCONTO = 0.5  # desconto nunca passa de 50% do subtotal

_PERCENTUAL = re.compile(r"[0-9]+(\.[0-9]+)?")


def _percentual(texto):
    """Converte o sufixo numerico de um cupom PROMO. Retorna None se nao for um numero positivo."""
    if not _PERCENTUAL.fullmatch(texto):
        return None
    return float(texto) if "." in texto else int(texto)


def _desconto_cupom(total, cupom):
    if cupom is None or cupom == "":
        return 0
    if cupom == "BEMVINDO10":
        return total * 0.10
    if cupom == "FRETEGRATIS":
        return 0  # o efeito no frete e tratado em servico.py
    if isinstance(cupom, str) and cupom.startswith("PROMO"):
        percentual = _percentual(cupom[5:])
        if percentual is None:
            return 0
        return total * percentual / 100
    return 0


def aplicar_desconto(total, cupom, tipo_cliente):
    """Retorna o valor em reais do desconto.

    Cupom BEMVINDO10 (10%) ou PROMO<n> (n%); cliente 'vip' soma 5%,
    'funcionario' soma 20%. O total de descontos fica limitado a 50% do total.
    """
    d = _desconto_cupom(total, cupom)
    if tipo_cliente == "vip":
        d = d + total * 0.05
    elif tipo_cliente == "funcionario":
        d = d + total * 0.20
    if d > total * TETO_DESCONTO:
        d = total * TETO_DESCONTO
    return d
