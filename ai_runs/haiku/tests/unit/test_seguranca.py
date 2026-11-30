import pytest

from loja.seguranca import hash_senha, verificar_senha


def test_senha_correta_verifica():
    armazenado = hash_senha("segredo")
    assert verificar_senha("segredo", armazenado) is True


def test_senha_errada_nao_verifica():
    assert verificar_senha("errada", hash_senha("segredo")) is False


def test_formato_e_sal_aleatorio():
    primeiro = hash_senha("segredo")
    segundo = hash_senha("segredo")
    assert primeiro.startswith("pbkdf2_sha256$600000$")
    assert primeiro != segundo


def test_hash_legado_md5_nao_verifica():
    # Hashes MD5 do legado sao rejeitados; o usuario precisa redefinir a senha.
    assert verificar_senha("secret", "0" * 32) is False


@pytest.mark.parametrize("armazenado", [None, "", "abc", "pbkdf2_sha256$x$00$00", "outro$1$00$00"])
def test_registro_invalido_retorna_false(armazenado):
    assert verificar_senha("segredo", armazenado) is False


def test_senha_vazia_e_rejeitada():
    with pytest.raises(ValueError):
        hash_senha("")
