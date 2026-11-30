import pytest

from loja import Loja


@pytest.fixture
def loja():
    """Loja nova em SQLite em memoria para cada teste (sem estado compartilhado)."""
    instancia = Loja(caminho=":memory:")
    yield instancia
    instancia.fechar()
