"""Hash de senhas com scrypt (biblioteca padrao), salt aleatorio e comparacao em tempo constante."""

import functools
import hashlib
import hmac
import secrets

_N = 2**14
_R = 8
_P = 1
_DKLEN = 32
_SALT_BYTES = 16


def _derivar(senha, salt, n, r, p, dklen):
    return hashlib.scrypt(senha.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=dklen)


def hash_senha(senha, *, salt=None):
    """Retorna ``scrypt$n$r$p$salt_hex$hash_hex``. ``salt`` so deve ser fixado em testes."""
    if salt is None:
        salt = secrets.token_bytes(_SALT_BYTES)
    derivado = _derivar(senha, salt, _N, _R, _P, _DKLEN)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${derivado.hex()}"


def verificar_senha(senha, armazenado):
    """Confere a senha contra o hash armazenado. Formato invalido => False."""
    try:
        algoritmo, n, r, p, salt_hex, esperado_hex = armazenado.split("$")
        if algoritmo != "scrypt" or not esperado_hex:
            return False
        esperado = bytes.fromhex(esperado_hex)
        calculado = _derivar(senha, bytes.fromhex(salt_hex), int(n), int(r), int(p), len(esperado))
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(calculado, esperado)


@functools.cache
def _hash_descartavel():
    return hash_senha("senha-descartavel")


def consumir_tempo_de_verificacao(senha):
    """Gasta o mesmo tempo de uma verificacao real (evita enumeracao de e-mails no login)."""
    verificar_senha(senha, _hash_descartavel())
