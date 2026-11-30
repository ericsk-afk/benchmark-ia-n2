"""Excecoes do dominio da loja."""


class ErroValidacao(ValueError):
    """Dado de entrada invalido (levantado pela API publica de cadastro/consulta)."""


class ErroNegocio(Exception):
    """Regra de negocio violada durante o processamento de um pedido.

    A mensagem e devolvida ao chamador como ``{'erro': mensagem}``.
    """
