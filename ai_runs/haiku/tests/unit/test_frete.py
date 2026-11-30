import pytest

from loja import calcular_frete


@pytest.mark.parametrize(
    "estado, peso, esperado",
    [
        ("SP", 1, 10),
        ("SP", 3, 15),
        ("SP", 7, 19),   # 15 + (7 - 5) * 2
        ("RJ", 0.5, 15),
        ("RJ", 5, 22),
        ("RJ", 6, 25),   # 22 + (6 - 5) * 3
        ("RS", 2, 25),
        ("RS", 8, 34),   # 25 + (8 - 5) * 3
        ("AM", 1, 30),
        ("AM", 4, 45),
        ("AM", 6, 50),   # 45 + (6 - 5) * 5
        ("BA", 2, 30),
        ("BA", 6, 34),   # 30 + (6 - 5) * 4
        ("BA", 10, 50),  # 30 + (10 - 5) * 4
    ],
)
def test_tabela_por_estado_e_faixa_de_peso(estado, peso, esperado):
    assert calcular_frete(estado, peso, 100) == pytest.approx(esperado)


def test_expresso_multiplica_por_1_5():
    assert calcular_frete("SP", 3, 100, expresso=True) == pytest.approx(22.5)


def test_sp_frete_gratis_acima_de_300():
    assert calcular_frete("SP", 3, 301) == 0
    assert calcular_frete("SP", 3, 301, expresso=True) == 0


def test_valor_exatamente_300_nao_ganha_beneficio():
    assert calcular_frete("SP", 3, 300) == 15


def test_demais_estados_pagam_metade_acima_de_300():
    assert calcular_frete("RJ", 1, 301) == pytest.approx(7.5)
    assert calcular_frete("BA", 6, 400) == pytest.approx(17.0)
    # 25 * 1.5 = 37.5, depois metade: 18.75
    assert calcular_frete("RS", 2, 400, expresso=True) == pytest.approx(18.75)


def test_regiao_norte_nao_recebe_metade_por_valor():
    assert calcular_frete("AM", 1, 1000) == 30


def test_estado_e_comparado_exatamente():
    # Comportamento do legado: 'sp' em minusculo usa a tabela padrao (20).
    assert calcular_frete("sp", 1, 100) == 20
