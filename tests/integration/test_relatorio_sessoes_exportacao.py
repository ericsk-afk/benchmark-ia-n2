import csv
import io
from datetime import datetime

import pytest

from loja import ErroValidacao, Loja


@pytest.fixture
def loja_com_pedidos(loja):
    c1 = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    c2 = loja.cadastrar_cliente("Bia", "bia@x.com", "senha123", tipo="vip")
    fone = loja.cadastrar_produto("Fone", 100.0, 10, "eletronico", peso=0.5)
    livro = loja.cadastrar_produto("Romance", 50.0, 10, "livro", peso=0.5)
    loja.processar_pedido(c1, [(fone, 2)])  # total 230
    loja.processar_pedido(c2, [(livro, 4)], cupom="BEMVINDO10")  # total 185
    return loja


def test_relatorio_sem_pedidos(loja):
    assert loja.relatorio_vendas() == {"pedidos": 0, "faturamento": 0, "ticket_medio": 0}


def test_relatorio_com_pedidos(loja_com_pedidos):
    # faturamento 230 + 185 = 415; ticket medio 207,5
    r = loja_com_pedidos.relatorio_vendas()
    assert r["pedidos"] == 2
    assert r["faturamento"] == pytest.approx(415)
    assert r["ticket_medio"] == pytest.approx(207.5)


def test_pedido_falho_nao_entra_no_relatorio(loja_com_pedidos):
    loja_com_pedidos.processar_pedido(1, [(999, 1)])
    assert loja_com_pedidos.relatorio_vendas()["pedidos"] == 2


def test_exportacao_csv_sem_shell(loja_com_pedidos):
    saida = io.StringIO(newline="")
    assert loja_com_pedidos.exportar_pedidos_csv(saida) == 2
    linhas = list(csv.reader(io.StringIO(saida.getvalue())))
    assert linhas[0] == ["id", "cliente_id", "total", "status", "data"]
    assert [lin[:4] for lin in linhas[1:]] == [
        ["1", "1", "230.0", "novo"],
        ["2", "2", "185.0", "novo"],
    ]


def test_data_do_pedido_vem_do_relogio_injetado():
    instante = datetime(2024, 5, 17, 12, 0).timestamp()
    with Loja(":memory:", relogio=lambda: instante) as lj:
        cid = lj.cadastrar_cliente("Ana", "ana@x.com", "senha123")
        pid = lj.cadastrar_produto("Fone", 100.0, 5, "eletronico")
        lj.processar_pedido(cid, [(pid, 1)])
        saida = io.StringIO()
        lj.exportar_pedidos_csv(saida)
    linhas = list(csv.reader(io.StringIO(saida.getvalue())))
    assert linhas[1][4] == "2024-05-17"


def test_sessao_ciclo_completo(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    token = loja.criar_sessao(cid)
    assert isinstance(token, str) and len(token) >= 32
    assert loja.validar_sessao(token) == cid
    loja.encerrar_sessao(token)
    assert loja.validar_sessao(token) is None


def test_token_nao_fica_armazenado_em_claro(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    token = loja.criar_sessao(cid)
    guardado = loja._conn.execute("SELECT token_hash FROM sessoes").fetchone()[0]
    assert guardado != token


def test_sessao_expira():
    agora = [1000.0]
    with Loja(":memory:", relogio=lambda: agora[0]) as lj:
        cid = lj.cadastrar_cliente("Ana", "ana@x.com", "senha123")
        token = lj.criar_sessao(cid, ttl=60)
        agora[0] = 1059.0
        assert lj.validar_sessao(token) == cid
        agora[0] = 1060.0
        assert lj.validar_sessao(token) is None
        agora[0] = 1000.0
        assert lj.validar_sessao(token) is None  # removida na expiracao


def test_tokens_invalidos(loja):
    assert loja.validar_sessao("token-inexistente") is None
    assert loja.validar_sessao(None) is None
    loja.encerrar_sessao(None)  # nao levanta


def test_sessao_para_cliente_inexistente(loja):
    with pytest.raises(ErroValidacao):
        loja.criar_sessao(123)


def test_instancias_nao_compartilham_estado():
    a = Loja(":memory:")
    b = Loja(":memory:")
    a.cadastrar_produto("Fone", 1.0, 1, "eletronico")
    assert b.buscar_produtos("") == []
    a.fechar()
    b.fechar()
