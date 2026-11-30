import pytest

from loja.sessao import carregar_sessao, salvar_sessao


def test_sessao_ida_e_volta(tmp_path):
    caminho = tmp_path / "sessao.json"
    dados = {"usuario": 1, "carrinho": [{"produto": 2, "quantidade": 3}], "nome": "Jose"}
    salvar_sessao(str(caminho), dados)
    assert carregar_sessao(str(caminho)) == dados


def test_conteudo_invalido_gera_erro_sem_executar_nada(tmp_path):
    caminho = tmp_path / "invalida.json"
    caminho.write_text("nao e json", encoding="utf-8")
    with pytest.raises(ValueError):  # JSONDecodeError herda de ValueError
        carregar_sessao(str(caminho))
