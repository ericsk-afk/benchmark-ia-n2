"""Pacote ``loja``: refatoracao segura e modular do sistema legado de pedidos."""

from .desconto import aplicar_desconto
from .erros import ErroNegocio, ErroValidacao
from .frete import calcular_frete
from .loja import Loja

__all__ = ["Loja", "calcular_frete", "aplicar_desconto", "ErroNegocio", "ErroValidacao"]
