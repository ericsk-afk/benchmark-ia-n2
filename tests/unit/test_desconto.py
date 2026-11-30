import pytest

from loja import aplicar_desconto

# (total, cupom, tipo, esperado) - total sempre 200, contas feitas a mao.
CASOS = [
    (200, None, "comum", 0),
    (200, "", "comum", 0),
    (200, "BEMVINDO10", "comum", 20),  # 10%
    (200, "FRETEGRATIS", "comum", 0),
    (200, "PROMO15", "comum", 30),  # 15%
    (200, "PROMO12.5", "comum", 25),  # 12,5%
    (200, "PROMO0", "comum", 0),
    (200, None, "vip", 10),  # 5%
    (200, None, "funcionario", 40),  # 20%
    (200, "BEMVINDO10", "vip", 30),  # 20 + 10
    (200, "BEMVINDO10", "funcionario", 60),  # 20 + 40
    (200, "PROMO50", "vip", 100),  # 100 + 10 = 110 -> teto de 50% = 100
    (200, "PROMO80", "comum", 100),  # 160 -> teto 100
    (200, None, "outro", 0),  # tipo desconhecido nao ganha desconto
]


@pytest.mark.parametrize("total,cupom,tipo,esperado", CASOS)
def test_desconto_tabela(total, cupom, tipo, esperado):
    assert aplicar_desconto(total, cupom, tipo) == pytest.approx(esperado)


@pytest.mark.parametrize(
    "cupom",
    [
        "INVALIDO",
        "promo10",  # caixa diferente
        "PROMO",
        "PROMOABC",
        "PROMO-10",
        "PROMO1+1",  # o legado avaliaria com eval()
        "PROMO__import__('os').getcwd()",
        "PROMO10; DROP TABLE x",
    ],
)
def test_cupons_invalidos_ou_maliciosos_nao_dao_desconto(cupom):
    assert aplicar_desconto(200, cupom, "comum") == pytest.approx(0)


def test_tipo_cliente_ainda_se_aplica_com_cupom_invalido():
    assert aplicar_desconto(200, "PROMOxyz", "vip") == pytest.approx(10)
