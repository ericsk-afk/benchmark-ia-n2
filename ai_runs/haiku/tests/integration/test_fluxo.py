import pytest

from loja import Loja


@pytest.fixture
def ambiente():
    """Loja em memoria com produtos e clientes cadastrados do zero a cada teste."""
    loja = Loja(caminho=":memory:")
    ids = {
        "notebook": loja.cadastrar_produto("Notebook", 1000.0, 5, "eletronico", 2.0),
        "livro": loja.cadastrar_produto("Livro Python", 100.0, 10, "livro", 0.5),
        "arroz": loja.cadastrar_produto("Arroz", 20.0, 3, "alimento", 1.0),
        "ana": loja.cadastrar_cliente("Ana", "ana@example.com", "segredo", "comum", "SP"),
        "bruno": loja.cadastrar_cliente("Bruno", "bruno@example.com", "outra-senha", "vip", "RJ"),
    }
    yield loja, ids
    loja.fechar()


def test_pedido_eletronico_sp_com_frete_gratis_acima_de_300(ambiente):
    loja, ids = ambiente
    r = loja.processar_pedido(ids["ana"], [(ids["notebook"], 1)])
    assert set(r) == {"pedido_id", "subtotal", "impostos", "desconto", "frete", "total"}
    assert isinstance(r["pedido_id"], int)
    assert r["subtotal"] == pytest.approx(1000.0)
    assert r["impostos"] == pytest.approx(100.0)   # 1000 * 10%
    assert r["desconto"] == 0
    assert r["frete"] == 0                          # SP acima de 300
    assert r["total"] == pytest.approx(1100.0)      # 1000 + 100


def test_pedido_com_bemvindo_expresso_e_estoque_no_limite(ambiente):
    loja, ids = ambiente
    r = loja.processar_pedido(
        ids["ana"], [(ids["livro"], 2), (ids["arroz"], 3)], cupom="BEMVINDO10", expresso=True
    )
    assert r["subtotal"] == pytest.approx(260.0)    # 200 + 60
    assert r["impostos"] == pytest.approx(1.2)      # livro isento; 60 * 2%
    assert r["desconto"] == pytest.approx(26.0)     # 260 * 10%
    assert r["frete"] == pytest.approx(22.5)        # SP, 4 kg: 15 * 1.5
    assert r["total"] == pytest.approx(257.7)       # 260 + 1.2 - 26 + 22.5
    # Comprar exatamente o estoque disponivel (3 unidades) deve funcionar.
    assert loja.buscar_produtos("Arroz")[0][3] == 0


def test_fretegratis_acima_de_100_zera_frete_e_vip_recebe_5_por_cento(ambiente):
    loja, ids = ambiente
    r = loja.processar_pedido(ids["bruno"], [(ids["livro"], 2)], cupom="FRETEGRATIS")
    assert r["subtotal"] == pytest.approx(200.0)
    assert r["impostos"] == pytest.approx(0)
    assert r["desconto"] == pytest.approx(10.0)     # vip 5% de 200
    assert r["frete"] == 0
    assert r["total"] == pytest.approx(190.0)


def test_relatorio_reflete_os_pedidos(ambiente):
    loja, ids = ambiente
    loja.processar_pedido(ids["ana"], [(ids["notebook"], 1)])                       # 1100.0
    loja.processar_pedido(ids["bruno"], [(ids["livro"], 2)], cupom="FRETEGRATIS")   # 190.0
    rel = loja.relatorio_vendas()
    assert rel["pedidos"] == 2
    assert rel["faturamento"] == pytest.approx(1290.0)
    assert rel["ticket_medio"] == pytest.approx(645.0)


def test_relatorio_sem_pedidos():
    with Loja() as loja:
        assert loja.relatorio_vendas() == {"pedidos": 0, "faturamento": 0, "ticket_medio": 0}


def test_cliente_inexistente(ambiente):
    loja, ids = ambiente
    assert loja.processar_pedido(999, [(ids["notebook"], 1)]) == {"erro": "cliente nao encontrado"}


def test_produto_inexistente(ambiente):
    loja, ids = ambiente
    assert loja.processar_pedido(ids["ana"], [(999, 1)]) == {"erro": "produto nao encontrado"}


def test_id_de_produto_malicioso_nao_injeta_sql(ambiente):
    loja, ids = ambiente
    assert loja.processar_pedido(ids["ana"], [("1 or 1=1", 1)]) == {"erro": "produto nao encontrado"}


def test_estoque_insuficiente_nao_grava_nada(ambiente):
    loja, ids = ambiente
    # O livro e processado primeiro; o notebook falha. Nada pode ficar gravado.
    r = loja.processar_pedido(ids["ana"], [(ids["livro"], 1), (ids["notebook"], 6)])
    assert r == {"erro": "estoque insuficiente"}
    assert loja.buscar_produtos("Livro")[0][3] == 10
    assert loja.relatorio_vendas()["pedidos"] == 0


def test_quantidade_invalida(ambiente):
    loja, ids = ambiente
    assert loja.processar_pedido(ids["ana"], [(ids["livro"], -1)]) == {"erro": "quantidade invalida"}
    assert loja.buscar_produtos("Livro")[0][3] == 10


def test_erro_interno_quando_banco_esta_fechado(ambiente):
    loja, ids = ambiente
    loja.fechar()
    assert loja.processar_pedido(ids["ana"], [(ids["notebook"], 1)]) == {"erro": "erro interno"}


def test_login_com_senha_correta_e_errada(ambiente):
    loja, ids = ambiente
    assert loja.login("ana@example.com", "segredo") == ids["ana"]
    assert loja.login("ana@example.com", "errada") is None
    assert loja.login("desconhecido@example.com", "segredo") is None


def test_senha_de_admin_nao_da_acesso(ambiente):
    loja, _ = ambiente
    assert loja.login("ana@example.com", "admin123") is None


def test_injecao_no_login_nao_autentica(ambiente):
    loja, _ = ambiente
    assert loja.login("x' or '1'='1", "qualquer") is None


def test_nome_com_apostrofo_e_cadastro_depois_do_login(ambiente):
    loja, ids = ambiente
    cid = loja.cadastrar_cliente("D'Avila", "davila@example.com", "s3nha", "comum", "MG")
    assert loja.login("davila@example.com", "s3nha") == cid
    r = loja.processar_pedido(cid, [(ids["livro"], 1)])
    assert r["frete"] == pytest.approx(15)          # MG, 0.5 kg
    assert r["total"] == pytest.approx(115.0)


def test_buscar_produtos_ordenacao_e_escape(ambiente):
    loja, ids = ambiente
    assert [p[1] for p in loja.buscar_produtos("o")] == ["Livro Python", "Notebook"]
    assert [p[1] for p in loja.buscar_produtos("o", ordem="preco")] == ["Livro Python", "Notebook"]
    assert loja.buscar_produtos("Arroz")[0] == (ids["arroz"], "Arroz", 20.0, 3, "alimento", 1.0)
    assert loja.buscar_produtos("%") == []
    assert loja.buscar_produtos("_") == []
    assert loja.buscar_produtos("x' or 1=1 --") == []


def test_ordem_invalida_e_rejeitada(ambiente):
    loja, _ = ambiente
    with pytest.raises(ValueError):
        loja.buscar_produtos("o", ordem="nome; drop table pedidos")


def test_cadastro_de_produto_negativo_e_rejeitado(ambiente):
    loja, _ = ambiente
    with pytest.raises(ValueError):
        loja.cadastrar_produto("X", -1, 1, "livro")


def test_exportar_pedidos_csv(ambiente, tmp_path):
    loja, ids = ambiente
    loja.processar_pedido(ids["ana"], [(ids["notebook"], 1)])
    destino = tmp_path / "pedidos.csv"
    assert loja.exportar_pedidos_csv(str(destino)) == str(destino)
    linhas = destino.read_text(encoding="utf-8").splitlines()
    assert linhas[0] == "id,cliente_id,total,status,data"
    assert linhas[1].split(",")[1:4] == [str(ids["ana"]), "1100.0", "novo"]
