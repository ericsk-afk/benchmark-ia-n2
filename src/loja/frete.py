"""Regras de calculo de frete (equivalentes ao legado, sem duplicacao)."""

ESTADOS_NORTE = frozenset({"AM", "PA", "RR", "AP", "AC", "RO", "TO"})
ESTADOS_SUDESTE = frozenset({"RJ", "MG", "ES"})
ESTADOS_SUL = frozenset({"RS", "SC", "PR"})

LIMITE_FAIXA_1 = 1  # kg
LIMITE_FAIXA_2 = 5  # kg
LIMITE_FRETE_REDUZIDO = 300  # valor do pedido

# (frete ate 1 kg, frete ate 5 kg, adicional por kg acima de 5 kg)
TARIFA_SP = (10, 15, 2)
TARIFA_SUDESTE = (15, 22, 3)
TARIFA_SUL = (18, 25, 3)
TARIFA_NORTE = (30, 45, 5)
TARIFA_OUTROS = (20, 30, 4)

MULTIPLICADOR_EXPRESSO = 1.5


def _tarifa_do_estado(estado):
    if estado == "SP":
        return TARIFA_SP
    if estado in ESTADOS_SUDESTE:
        return TARIFA_SUDESTE
    if estado in ESTADOS_SUL:
        return TARIFA_SUL
    if estado in ESTADOS_NORTE:
        return TARIFA_NORTE
    return TARIFA_OUTROS


def calcular_frete(estado, peso, valor, expresso=False):
    """Calcula o frete.

    Mesmas regras do legado: tarifa por regiao e faixa de peso, +50% se
    expresso; para pedidos acima de 300, frete gratis em SP e 50% de desconto
    fora de SP e da regiao Norte (Norte nao tem beneficio).

    O estado e comparado exatamente (sem normalizar caixa), como no legado.
    """
    ate_1kg, ate_5kg, por_kg = _tarifa_do_estado(estado)
    if peso <= LIMITE_FAIXA_1:
        frete = ate_1kg
    elif peso <= LIMITE_FAIXA_2:
        frete = ate_5kg
    else:
        frete = ate_5kg + (peso - LIMITE_FAIXA_2) * por_kg

    if expresso:
        frete = frete * MULTIPLICADOR_EXPRESSO

    if valor > LIMITE_FRETE_REDUZIDO:
        if estado == "SP":
            frete = 0
        elif estado not in ESTADOS_NORTE:
            frete = frete / 2
    return frete
