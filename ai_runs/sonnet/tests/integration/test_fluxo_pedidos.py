import sqlite3

import pytest


def estoque(loja, produto_nome):
    return loja.buscar_produtos(produto_nome)[0][3]


def esperar(resposta, pedido_id, subtotal, impostos, desconto, frete, total):
    assert resposta["pedido_id"] == pedido_id
    assert (
        resposta["subtotal"],
        resposta["impostos"],
        resposta["desconto"],
        resposta["frete"],
        resposta["total"],
    ) == pytest.approx((subtotal, impostos, desconto, frete, total))


def test_pedido_simples_cliente_comum_sp(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    pid = loja.cadastrar_produto("Fone", 100.0, 10, "eletronico", peso=0.5)
    r = loja.processar_pedido(cid, [(pid, 2)])
    # subtotal 200; imposto 10% = 20; peso 1kg em SP = 10; total 230
    esperar(r, 1, 200, 20, 0, 10, 230)
    assert estoque(loja, "Fone") == 8


def test_pedido_vip_com_cupom_bemvindo(loja):
    cid = loja.cadastrar_cliente("Bia", "bia@x.com", "senha123", tipo="vip")
    pid = loja.cadastrar_produto("Romance", 50.0, 10, "livro", peso=0.5)
    r = loja.processar_pedido(cid, [(pid, 4)], cupom="BEMVINDO10")
    # subtotal 200; imposto 0; desconto 20 + 10; peso 2kg SP = 15; total 185
    esperar(r, 1, 200, 0, 30, 15, 185)


def test_pedido_funcionario_rj_frete_reduzido(loja):
    cid = loja.cadastrar_cliente("Caio", "caio@x.com", "senha123", tipo="funcionario", estado="RJ")
    pid = loja.cadastrar_produto("Arroz", 100.0, 10, "alimento", peso=1.0)
    r = loja.processar_pedido(cid, [(pid, 4)])
    # subtotal 400; imposto 8; desconto 80; frete RJ 4kg = 22 -> 11; total 339
    esperar(r, 1, 400, 8, 80, 11, 339)


def test_pedido_fretegratis_acima_de_100(loja):
    cid = loja.cadastrar_cliente("Davi", "davi@x.com", "senha123", estado="PR")
    pid = loja.cadastrar_produto("Camisa", 60.0, 10, "roupa", peso=0.5)
    r = loja.processar_pedido(cid, [(pid, 2)], cupom="FRETEGRATIS")
    # subtotal 120; imposto 6; frete PR 18 -> 0; total 126
    esperar(r, 1, 120, 6, 0, 0, 126)


def test_pedido_fretegratis_ate_100_paga_frete(loja):
    cid = loja.cadastrar_cliente("Davi", "davi@x.com", "senha123", estado="PR")
    pid = loja.cadastrar_produto("Meia", 40.0, 10, "roupa", peso=0.5)
    r = loja.processar_pedido(cid, [(pid, 2)], cupom="FRETEGRATIS")
    # subtotal 80; imposto 4; frete 18; total 102
    esperar(r, 1, 80, 4, 0, 18, 102)


def test_pedido_expresso_norte(loja):
    cid = loja.cadastrar_cliente("Eva", "eva@x.com", "senha123", estado="AM")
    pid = loja.cadastrar_produto("Mesa", 100.0, 3, "movel", peso=6.0)
    r = loja.processar_pedido(cid, [(pid, 1)], expresso=True)
    # subtotal 100; imposto 5; frete (45 + 5) * 1.5 = 75; total 180
    esperar(r, 1, 100, 5, 0, 75, 180)


def test_cupom_promo_com_teto_de_50_por_cento(loja):
    cid = loja.cadastrar_cliente("Fabio", "fabio@x.com", "senha123")
    pid = loja.cadastrar_produto("Boné", 100.0, 5, "roupa", peso=0.5)
    r = loja.processar_pedido(cid, [(pid, 1)], cupom="PROMO80")
    # subtotal 100; imposto 5; desconto 80 -> 50; frete SP 10; total 65
    esperar(r, 1, 100, 5, 50, 10, 65)


def test_cupom_malicioso_e_ignorado(loja):
    cid = loja.cadastrar_cliente("Gil", "gil@x.com", "senha123")
    pid = loja.cadastrar_produto("Boné", 100.0, 5, "roupa", peso=0.5)
    r = loja.processar_pedido(cid, [(pid, 1)], cupom="PROMO__import__('os').system('id')")
    # sem desconto: 100 + 5 + 10 = 115
    esperar(r, 1, 100, 5, 0, 10, 115)


def test_pedido_com_varios_itens(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    a = loja.cadastrar_produto("Fone", 100.0, 10, "eletronico", peso=0.5)
    b = loja.cadastrar_produto("Romance", 50.0, 10, "livro", peso=0.5)
    r = loja.processar_pedido(cid, [(a, 1), (b, 1)])
    # subtotal 150; imposto 10; peso 1kg = 10; total 170
    esperar(r, 1, 150, 10, 0, 10, 170)


def test_pedidos_tem_ids_sequenciais(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    pid = loja.cadastrar_produto("Fone", 100.0, 10, "eletronico")
    assert loja.processar_pedido(cid, [(pid, 1)])["pedido_id"] == 1
    assert loja.processar_pedido(cid, [(pid, 1)])["pedido_id"] == 2


def test_comprar_todo_o_estoque_e_permitido(loja):
    # Bug do legado: usava 'estoque > quantidade' e recusava comprar exatamente o estoque.
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    pid = loja.cadastrar_produto("Raro", 10.0, 3, "livro", peso=0.2)
    r = loja.processar_pedido(cid, [(pid, 3)])
    assert "erro" not in r
    assert estoque(loja, "Raro") == 0
    assert loja.processar_pedido(cid, [(pid, 1)]) == {"erro": "estoque insuficiente"}


def test_estoque_insuficiente(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    pid = loja.cadastrar_produto("Raro", 10.0, 3, "livro")
    assert loja.processar_pedido(cid, [(pid, 4)]) == {"erro": "estoque insuficiente"}
    assert estoque(loja, "Raro") == 3


def test_falha_no_segundo_item_desfaz_baixa_do_primeiro(loja):
    # Bug do legado: baixa de estoque do 1o item permanecia apos erro no 2o.
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    a = loja.cadastrar_produto("Fone", 100.0, 5, "eletronico")
    b = loja.cadastrar_produto("Raro", 10.0, 1, "livro")
    assert loja.processar_pedido(cid, [(a, 2), (b, 5)]) == {"erro": "estoque insuficiente"}
    assert estoque(loja, "Fone") == 5
    assert loja.relatorio_vendas()["pedidos"] == 0


def test_mesmo_produto_repetido_respeita_estoque_total(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    pid = loja.cadastrar_produto("Fone", 100.0, 5, "eletronico")
    assert loja.processar_pedido(cid, [(pid, 3), (pid, 3)]) == {"erro": "estoque insuficiente"}
    assert estoque(loja, "Fone") == 5


def test_estoque_apos_erro_nao_vaza_para_proximo_pedido(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    a = loja.cadastrar_produto("Fone", 100.0, 5, "eletronico")
    loja.processar_pedido(cid, [(a, 2), (999, 1)])
    r = loja.processar_pedido(cid, [(a, 5)])
    assert "erro" not in r
    assert estoque(loja, "Fone") == 0


def test_cliente_inexistente(loja):
    pid = loja.cadastrar_produto("Fone", 100.0, 5, "eletronico")
    assert loja.processar_pedido(999, [(pid, 1)]) == {"erro": "cliente nao encontrado"}


def test_produto_inexistente(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    assert loja.processar_pedido(cid, [(999, 1)]) == {"erro": "produto nao encontrado"}


@pytest.mark.parametrize("itens", [None, []])
def test_pedido_vazio(loja, itens):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    assert loja.processar_pedido(cid, itens) == {"erro": "pedido vazio"}


@pytest.mark.parametrize("quantidade", [0, -5])
def test_quantidade_nao_positiva_e_rejeitada(loja, quantidade):
    # Bug do legado: quantidade negativa gerava subtotal negativo e aumentava o estoque.
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    pid = loja.cadastrar_produto("Fone", 100.0, 5, "eletronico")
    assert loja.processar_pedido(cid, [(pid, quantidade)]) == {"erro": "quantidade invalida"}
    assert estoque(loja, "Fone") == 5


def test_item_malformado(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    assert loja.processar_pedido(cid, [(1,)]) == {"erro": "item invalido"}


def test_erro_interno_de_banco_faz_rollback_e_loja_continua_utilizavel(loja, monkeypatch):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    pid = loja.cadastrar_produto("Fone", 100.0, 5, "eletronico")

    def falha(*args, **kwargs):
        raise sqlite3.OperationalError("disco cheio")

    monkeypatch.setattr(loja, "_executar_pedido", falha)
    assert loja.processar_pedido(cid, [(pid, 1)]) == {"erro": "erro interno"}
    monkeypatch.undo()
    assert "erro" not in loja.processar_pedido(cid, [(pid, 1)])


def test_sql_injection_via_cliente_id_nao_executa(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    pid = loja.cadastrar_produto("Fone", 100.0, 5, "eletronico")
    r = loja.processar_pedido("1 OR 1=1", [(pid, 1)])
    assert "erro" in r
    assert cid == 1
    assert estoque(loja, "Fone") == 5
