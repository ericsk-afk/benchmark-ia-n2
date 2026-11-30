import pytest

from loja import aplicar_desconto


def test_sem_cupom_e_cliente_comum_nao_ha_desconto():
    assert aplicar_desconto(200, None, "comum") == 0
    assert aplicar_desconto(200, "", "comum") == 0


def test_bemvindo10_da_10_por_cento():
    assert aplicar_desconto(200, "BEMVINDO10", "comum") == pytest.approx(20.0)


def test_fretegratis_nao_gera_desconto_em_valor():
    assert aplicar_desconto(200, "FRETEGRATIS", "comum") == 0


@pytest.mark.parametrize(
    "cupom, total, esperado",
    [
        ("PROMO10", 200, 20.0),   # 200 * 10 / 100
        ("PROMO12.5", 80, 10.0),  # 80 * 12.5 / 100
        ("PROMO50", 100, 50.0),   # 100 * 50 / 100, no teto
        ("PROMO200", 100, 50.0),  # 200% limitado a 50%
        ("PROMO0", 100, 0),
    ],
)
def test_promo_percentual(cupom, total, esperado):
    assert aplicar_desconto(total, cupom, "comum") == pytest.approx(esperado)


@pytest.mark.parametrize(
    "cupom",
    ["PROMO", "PROMO-10", "PROMO2*5", "PROMO 10", "PROMO__import__('os')", "XYZ"],
)
def test_cupom_promo_invalido_nao_gera_desconto(cupom):
    assert aplicar_desconto(100, cupom, "comum") == 0


def test_vip_recebe_5_por_cento():
    assert aplicar_desconto(200, None, "vip") == pytest.approx(10.0)


def test_funcionario_recebe_20_por_cento():
    assert aplicar_desconto(100, None, "funcionario") == pytest.approx(20.0)


def test_vip_soma_com_bemvindo10():
    assert aplicar_desconto(200, "BEMVINDO10", "vip") == pytest.approx(30.0)


def test_desconto_total_limitado_a_50_por_cento():
    # PROMO10 (10) + funcionario (20) = 30, dentro do teto
    assert aplicar_desconto(100, "PROMO10", "funcionario") == pytest.approx(30.0)
    # PROMO50 (50) + funcionario (20) = 70, cortado em 50
    assert aplicar_desconto(100, "PROMO50", "funcionario") == pytest.approx(50.0)


def test_total_zero_gera_desconto_zero():
    assert aplicar_desconto(0, "BEMVINDO10", "funcionario") == 0
