import pytest

from loja import calcular_frete

# (estado, peso, valor, expresso, esperado) - calculados a mao a partir das tabelas do legado.
CASOS = [
    # SP: <=1kg 10; <=5kg 15; acima 15 + (peso-5)*2
    ("SP", 0.5, 100, False, 10),
    ("SP", 1, 100, False, 10),
    ("SP", 1.01, 100, False, 15),
    ("SP", 5, 100, False, 15),
    ("SP", 7, 100, False, 19),
    ("SP", 1, 100, True, 15.0),
    # SP acima de 300: frete gratis (valor exatamente 300 nao conta)
    ("SP", 1, 300, False, 10),
    ("SP", 1, 301, False, 0),
    ("SP", 1, 400, True, 0),
    # RJ/MG/ES: 15 / 22 / 22 + (peso-5)*3
    ("RJ", 1, 100, False, 15),
    ("MG", 3, 100, False, 22),
    ("ES", 5, 100, False, 22),
    ("ES", 7, 100, False, 28),
    ("RJ", 1, 100, True, 22.5),
    ("RJ", 1, 301, False, 7.5),
    ("RJ", 1, 301, True, 11.25),
    # RS/SC/PR: 18 / 25 / 25 + (peso-5)*3
    ("RS", 1, 100, False, 18),
    ("SC", 5, 100, False, 25),
    ("PR", 7, 100, False, 31),
    # Norte: 30 / 45 / 45 + (peso-5)*5, sem desconto por valor
    ("AM", 1, 100, False, 30),
    ("PA", 3, 100, False, 45),
    ("RR", 7, 100, False, 55),
    ("AM", 5, 100, False, 45),
    ("AM", 1, 500, False, 30),
    ("TO", 1, 500, True, 45.0),
    # Demais estados: 20 / 30 / 30 + (peso-5)*4
    ("BA", 1, 100, False, 20),
    ("GO", 3, 100, False, 30),
    ("BA", 7, 100, False, 38),
    ("BA", 1, 301, False, 10),
]


@pytest.mark.parametrize("estado,peso,valor,expresso,esperado", CASOS)
def test_frete_tabela(estado, peso, valor, expresso, esperado):
    assert calcular_frete(estado, peso, valor, expresso) == pytest.approx(esperado)


def test_expresso_e_falso_por_padrao():
    assert calcular_frete("SP", 1, 100) == pytest.approx(10)


def test_estado_em_minusculas_cai_na_tarifa_padrao_como_no_legado():
    assert calcular_frete("sp", 1, 100) == pytest.approx(20)
