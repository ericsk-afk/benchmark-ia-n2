"""Regras de frete por estado, peso e valor (mesmos resultados do legado)."""

ESTADOS_NORTE = frozenset({"AM", "PA", "RR", "AP", "AC", "RO", "TO"})

# Estado -> (faixa ate 1 kg, faixa ate 5 kg, valor extra por kg acima de 5 kg).
# Para peso > 5 kg: faixa_ate_5kg + (peso - 5) * extra_por_kg.
_TABELA_PADRAO = (20, 30, 4)
_TABELAS = {
    "SP": (10, 15, 2),
    "RJ": (15, 22, 3),
    "MG": (15, 22, 3),
    "ES": (15, 22, 3),
    "RS": (18, 25, 3),
    "SC": (18, 25, 3),
    "PR": (18, 25, 3),
    "AM": (30, 45, 5),
    "PA": (30, 45, 5),
    "RR": (30, 45, 5),
    "AP": (30, 45, 5),
    "AC": (30, 45, 5),
    "RO": (30, 45, 5),
    "TO": (30, 45, 5),
}


def calcular_frete(estado, peso, valor, expresso=False):
    """Retorna o valor do frete.

    Regras: tabela por faixa de peso; expresso cobra 50% a mais; pedidos acima
    de 300 tem frete gratis em SP e metade do valor nos demais estados que nao
    sao da regiao Norte. Comparacao de estado e exata (case-sensitive), como no legado.
    """
    faixa_ate_1kg, faixa_ate_5kg, extra_por_kg = _TABELAS.get(estado, _TABELA_PADRAO)
    if peso <= 1:
        f = faixa_ate_1kg
    elif peso <= 5:
        f = faixa_ate_5kg
    else:
        f = faixa_ate_5kg + (peso - 5) * extra_por_kg
    if expresso:
        f = f * 1.5
    if valor > 300:
        if estado == "SP":
            f = 0
        elif estado not in ESTADOS_NORTE:
            f = f / 2
    return f
