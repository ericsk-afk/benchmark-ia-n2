"""Aliquotas de imposto por categoria de produto."""

ALIQUOTA_PADRAO = 0.05
_ALIQUOTAS = {
    "eletronico": 0.10,
    "livro": 0.0,
    "alimento": 0.02,
}


def aliquota(categoria):
    return _ALIQUOTAS.get(categoria, ALIQUOTA_PADRAO)


def calcular_imposto(categoria, valor):
    return valor * aliquota(categoria)
