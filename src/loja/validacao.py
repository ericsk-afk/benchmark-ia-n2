"""Validacao de entradas da API publica."""

import math
import re

from .erros import ErroValidacao

TIPOS_CLIENTE = ("comum", "vip", "funcionario")
_EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_TAMANHO_MAX_TEXTO = 254


def validar_texto(valor, campo):
    if not isinstance(valor, str) or not valor.strip() or len(valor) > _TAMANHO_MAX_TEXTO:
        raise ErroValidacao(f"{campo} invalido")
    return valor.strip()


def validar_email(email):
    email = validar_texto(email, "email").lower()
    if not _EMAIL_RE.fullmatch(email):
        raise ErroValidacao("email invalido")
    return email


def validar_senha(senha):
    if not isinstance(senha, str) or senha == "":
        raise ErroValidacao("senha invalida")
    return senha


def validar_tipo(tipo):
    if tipo not in TIPOS_CLIENTE:
        raise ErroValidacao("tipo de cliente invalido")
    return tipo


def validar_estado(estado):
    if not (isinstance(estado, str) and len(estado) == 2 and estado.isascii() and estado.isalpha()):
        raise ErroValidacao("estado invalido")
    return estado.upper()


def _validar_numero(valor, campo, *, estrito=False):
    ok = isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)
    if not ok or valor < 0 or (estrito and valor == 0):
        raise ErroValidacao(f"{campo} invalido")
    return valor


def validar_preco(preco):
    return _validar_numero(preco, "preco")


def validar_peso(peso):
    return _validar_numero(peso, "peso")


def validar_estoque(estoque):
    if not isinstance(estoque, int) or isinstance(estoque, bool) or estoque < 0:
        raise ErroValidacao("estoque invalido")
    return estoque


def _inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def validar_item(item):
    """Valida ``(produto_id, quantidade)`` e devolve a tupla."""
    if not isinstance(item, (tuple, list)) or len(item) != 2 or not _inteiro(item[0]):
        raise ErroValidacao("item invalido")
    produto_id, quantidade = item
    if not _inteiro(quantidade) or quantidade <= 0:
        raise ErroValidacao("quantidade invalida")
    return produto_id, quantidade
