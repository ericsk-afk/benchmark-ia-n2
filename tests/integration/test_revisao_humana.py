"""Regressões encontradas na revisão humana (não cobertas pelos testes gerados pela IA)."""
import sys
from pathlib import Path

import pytest

from loja import Loja, aplicar_desconto

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "benchmark"))
import golden_master  # noqa: E402


@pytest.fixture
def loja_com_dados():
    loja = Loja(":memory:")
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "s3nh@forte", "comum", "SP")
    pid = loja.cadastrar_produto("Livro", 10.0, 5, "livro")
    yield loja, cid, pid
    loja.fechar()


def test_excecao_inesperada_nao_deixa_transacao_aberta(loja_com_dados):
    loja, cid, pid = loja_com_dados
    assert loja.processar_pedido(cid, [(pid, 1)], cupom=123) == {"erro": "erro interno"}
    seguinte = loja.processar_pedido(cid, [(pid, 1)])
    assert "erro" not in seguinte
    assert loja.buscar_produtos("Livro")[0][3] == 4  # só o pedido válido baixou estoque


def test_interrupcao_faz_rollback_e_propaga(loja_com_dados, monkeypatch):
    loja, cid, pid = loja_com_dados

    def interromper(*_):
        raise KeyboardInterrupt

    monkeypatch.setattr(loja, "_executar_pedido", interromper)
    with pytest.raises(KeyboardInterrupt):
        loja.processar_pedido(cid, [(pid, 1)])
    monkeypatch.undo()
    assert "erro" not in loja.processar_pedido(cid, [(pid, 1)])


def test_cupom_promo_com_espaco_igual_ao_legado():
    assert aplicar_desconto(100, "PROMO 10", "comum") == pytest.approx(10.0)
    assert aplicar_desconto(100, "PROMO 1 0", "comum") == 0


def test_golden_master_equivalencia_com_legado():
    leg = golden_master.carregar_legado()
    import loja as ref
    falhas = [c for c in golden_master.equivalencia(leg, ref) if not c["ok"]]
    assert falhas == []


def test_golden_master_seguranca():
    leg = golden_master.carregar_legado()
    import loja as ref
    falhas = [c for c in golden_master.seguranca(leg, ref) if not c["ok"]]
    assert falhas == []
