import pytest

from loja.impostos import calcular_imposto
from loja.precificacao import calcular_totais


@pytest.mark.parametrize(
    "categoria,esperado",
    [("eletronico", 10), ("livro", 0), ("alimento", 2), ("roupa", 5), ("qualquer", 5)],
)
def test_imposto_por_categoria(categoria, esperado):
    assert calcular_imposto(categoria, 100) == pytest.approx(esperado)


def test_totais_cliente_comum_sp():
    # 2 x 100 eletronico (0,5kg): subtotal 200, imposto 20, frete SP 1kg = 10 -> 230
    t = calcular_totais([(100.0, 2, "eletronico", 0.5)], "comum", "SP")
    assert (t.subtotal, t.impostos, t.desconto, t.frete, t.total) == pytest.approx(
        (200, 20, 0, 10, 230)
    )


def test_totais_vip_com_cupom_bemvindo():
    # 4 x 50 livro (0,5kg => 2kg): subtotal 200, imposto 0, desconto 20+10, frete SP 15 -> 185
    t = calcular_totais([(50.0, 4, "livro", 0.5)], "vip", "SP", "BEMVINDO10")
    assert (t.subtotal, t.impostos, t.desconto, t.frete, t.total) == pytest.approx(
        (200, 0, 30, 15, 185)
    )


def test_totais_funcionario_rj_acima_de_300():
    # 4 x 100 alimento (1kg => 4kg): subtotal 400, imposto 8, desconto 80, frete 22/2 = 11 -> 339
    t = calcular_totais([(100.0, 4, "alimento", 1.0)], "funcionario", "RJ")
    assert (t.subtotal, t.impostos, t.desconto, t.frete, t.total) == pytest.approx(
        (400, 8, 80, 11, 339)
    )


def test_fretegratis_zera_frete_acima_de_100():
    # 2 x 60 roupa (0,5kg): subtotal 120, imposto 6, frete PR 18 -> 0 -> total 126
    t = calcular_totais([(60.0, 2, "roupa", 0.5)], "comum", "PR", "FRETEGRATIS")
    assert (t.frete, t.total) == pytest.approx((0, 126))


def test_fretegratis_nao_vale_ate_100():
    # 2 x 40 roupa: subtotal 80, imposto 4, frete PR 18 -> total 102
    t = calcular_totais([(40.0, 2, "roupa", 0.5)], "comum", "PR", "FRETEGRATIS")
    assert (t.frete, t.total) == pytest.approx((18, 102))


def test_fretegratis_exatamente_100_nao_zera_frete():
    t = calcular_totais([(100.0, 1, "livro", 0.5)], "comum", "PR", "FRETEGRATIS")
    assert t.frete == pytest.approx(18)


def test_expresso_norte_com_peso_extra():
    # 1 x 100 roupa de 6kg: frete AM 45 + 1*5 = 50, expresso 75; imposto 5 -> 180
    t = calcular_totais([(100.0, 1, "roupa", 6.0)], "comum", "AM", expresso=True)
    assert (t.frete, t.total) == pytest.approx((75, 180))


def test_desconto_limitado_a_50_por_cento():
    # 1 x 100 roupa: PROMO80 -> teto 50; imposto 5; frete SP 10 -> 65
    t = calcular_totais([(100.0, 1, "roupa", 0.5)], "comum", "SP", "PROMO80")
    assert (t.desconto, t.total) == pytest.approx((50, 65))


def test_varias_linhas_somam_subtotal_e_peso():
    # 100 eletronico (0,5kg) + 50 livro (0,5kg): subtotal 150, imposto 10, peso 1 -> frete SP 10
    linhas = [(100.0, 1, "eletronico", 0.5), (50.0, 1, "livro", 0.5)]
    t = calcular_totais(linhas, "comum", "SP")
    assert (t.subtotal, t.impostos, t.frete, t.total) == pytest.approx((150, 10, 10, 170))
