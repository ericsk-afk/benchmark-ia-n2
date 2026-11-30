"""Pacote da loja virtual: refatoracao segura do legado loja.py."""
from .desconto import aplicar_desconto
from .frete import calcular_frete
from .servico import Loja

__all__ = ["Loja", "calcular_frete", "aplicar_desconto"]
