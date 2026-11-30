import pytest

from loja.erros import ErroValidacao
from loja.seguranca import (
    consumir_tempo_de_verificacao,
    hash_senha,
    verificar_senha,
)
from loja.validacao import (
    validar_email,
    validar_estado,
    validar_estoque,
    validar_item,
    validar_peso,
    validar_preco,
    validar_senha,
    validar_texto,
    validar_tipo,
)


# ------------------------------------------------------------ validacao
def test_texto_valido_e_aparado():
    assert validar_texto("  Ana ", "nome") == "Ana"


@pytest.mark.parametrize("valor", ["", "   ", None, 5, "x" * 300])
def test_texto_invalido(valor):
    with pytest.raises(ErroValidacao):
        validar_texto(valor, "nome")


def test_email_normalizado():
    assert validar_email(" Ana@Exemplo.COM ") == "ana@exemplo.com"


@pytest.mark.parametrize("valor", ["semarroba", "a@b", "a b@c.com", "", None])
def test_email_invalido(valor):
    with pytest.raises(ErroValidacao):
        validar_email(valor)


@pytest.mark.parametrize("valor", ["", None, 123])
def test_senha_invalida(valor):
    with pytest.raises(ErroValidacao):
        validar_senha(valor)


def test_senha_valida():
    assert validar_senha("segredo") == "segredo"


@pytest.mark.parametrize("tipo", ["comum", "vip", "funcionario"])
def test_tipo_valido(tipo):
    assert validar_tipo(tipo) == tipo


def test_tipo_invalido():
    with pytest.raises(ErroValidacao):
        validar_tipo("admin")


def test_estado_normalizado():
    assert validar_estado("sp") == "SP"


@pytest.mark.parametrize("valor", ["SPP", "S", "1A", "", None, "É1"])
def test_estado_invalido(valor):
    with pytest.raises(ErroValidacao):
        validar_estado(valor)


@pytest.mark.parametrize("valor", [0, 10, 9.99])
def test_preco_valido(valor):
    assert validar_preco(valor) == valor


@pytest.mark.parametrize("valor", [-1, float("nan"), float("inf"), "10", None, True])
def test_preco_invalido(valor):
    with pytest.raises(ErroValidacao):
        validar_preco(valor)


def test_peso_valido_e_invalido():
    assert validar_peso(0.5) == 0.5
    with pytest.raises(ErroValidacao):
        validar_peso(-0.1)


@pytest.mark.parametrize("valor", [0, 1, 100])
def test_estoque_valido(valor):
    assert validar_estoque(valor) == valor


@pytest.mark.parametrize("valor", [-1, 1.5, "3", True, None])
def test_estoque_invalido(valor):
    with pytest.raises(ErroValidacao):
        validar_estoque(valor)


def test_item_valido():
    assert validar_item((1, 3)) == (1, 3)
    assert validar_item([2, 1]) == (2, 1)


@pytest.mark.parametrize("item", [(1,), (1, 2, 3), "ab", None, ("1", 2), (True, 2)])
def test_item_malformado(item):
    with pytest.raises(ErroValidacao, match="item invalido"):
        validar_item(item)


@pytest.mark.parametrize("qtd", [0, -1, 1.5, "2", True])
def test_quantidade_invalida(qtd):
    with pytest.raises(ErroValidacao, match="quantidade invalida"):
        validar_item((1, qtd))


# ------------------------------------------------------------ seguranca
def test_hash_usa_scrypt_com_salt_aleatorio():
    h1 = hash_senha("segredo")
    h2 = hash_senha("segredo")
    assert h1.startswith("scrypt$")
    assert h1 != h2
    assert "segredo" not in h1


def test_hash_com_salt_fixo_e_deterministico():
    assert hash_senha("x", salt=b"0" * 16) == hash_senha("x", salt=b"0" * 16)


def test_verificar_senha_correta_e_incorreta():
    h = hash_senha("segredo")
    assert verificar_senha("segredo", h) is True
    assert verificar_senha("outra", h) is False


@pytest.mark.parametrize(
    "armazenado",
    ["", "md5$abc", "scrypt$x$y$z$zz$zz", "scrypt$16384$8$1$00$", None, "a$b$c$d$e$f"],
)
def test_hash_armazenado_malformado_nao_valida(armazenado):
    assert verificar_senha("qualquer", armazenado) is False


def test_consumir_tempo_nao_levanta():
    assert consumir_tempo_de_verificacao("qualquer") is None
