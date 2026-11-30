"""Aliquotas de imposto por categoria de produto."""

ALIQUOTAS = {"eletronico": 0.10, "livro": 0.0, "alimento": 0.02}
ALIQUOTA_PADRAO = 0.05


def calcular_imposto(categoria, valor):
    """Imposto sobre ``valor`` conforme a categoria (padrao 5%)."""
    return valor * ALIQUOTAS.get(categoria, ALIQUOTA_PADRAO)
