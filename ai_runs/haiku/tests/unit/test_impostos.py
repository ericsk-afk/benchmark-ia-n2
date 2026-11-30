import pytest

from loja.impostos import aliquota, calcular_imposto


@pytest.mark.parametrize(
    "categoria, valor, esperado",
    [
        ("eletronico", 1000, 100.0),  # 10%
        ("livro", 200, 0),            # isento
        ("alimento", 50, 1.0),        # 2%
        ("roupa", 100, 5.0),          # padrao 5%
        ("qualquer", 0, 0),
    ],
)
def test_imposto_por_categoria(categoria, valor, esperado):
    assert calcular_imposto(categoria, valor) == pytest.approx(esperado)


def test_aliquota_padrao_para_categoria_desconhecida():
    assert aliquota("outra") == 0.05
