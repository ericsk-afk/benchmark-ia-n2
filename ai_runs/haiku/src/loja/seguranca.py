"""Hash e verificacao de senhas com PBKDF2-HMAC-SHA256 (somente biblioteca padrao)."""
import hashlib
import hmac
import secrets

ALGORITMO = "pbkdf2_sha256"
ITERACOES = 600_000
_TAMANHO_SAL = 16


def hash_senha(senha):
    """Gera o registro armazenado: pbkdf2_sha256$<iteracoes>$<sal hex>$<digest hex>."""
    if not isinstance(senha, str) or senha == "":
        raise ValueError("senha invalida")
    sal = secrets.token_bytes(_TAMANHO_SAL)
    digest = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, ITERACOES)
    return f"{ALGORITMO}${ITERACOES}${sal.hex()}${digest.hex()}"


def verificar_senha(senha, armazenado):
    """Retorna True se a senha confere com o registro. Registro invalido retorna False."""
    try:
        algoritmo, iteracoes, sal_hex, digest_hex = armazenado.split("$")
        if algoritmo != ALGORITMO:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", senha.encode("utf-8"), bytes.fromhex(sal_hex), int(iteracoes)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (AttributeError, TypeError, ValueError):
        return False
