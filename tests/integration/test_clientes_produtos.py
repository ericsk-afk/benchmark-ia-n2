import sqlite3
import pytest

from loja import ErroValidacao


def test_cadastro_retorna_ids_sequenciais(loja):
    assert loja.cadastrar_cliente("Ana", "ana@x.com", "senha123") == 1
    assert loja.cadastrar_cliente("Bia", "bia@x.com", "senha456", tipo="vip", estado="RJ") == 2


def test_login_com_senha_correta(loja):
    cid = loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    assert loja.login("ana@x.com", "senha123") == cid


def test_login_ignora_caixa_do_email(loja):
    cid = loja.cadastrar_cliente("Ana", "Ana@X.com", "senha123")
    assert loja.login("ANA@x.COM", "senha123") == cid


def test_login_senha_errada_ou_email_desconhecido(loja):
    loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    assert loja.login("ana@x.com", "errada") is None
    assert loja.login("nao@existe.com", "senha123") is None


def test_senha_admin_do_legado_nao_e_mais_backdoor(loja):
    loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    assert loja.login("ana@x.com", "admin123") is None
    assert loja.login("qualquer@x.com", "admin123") is None


@pytest.mark.parametrize("email", ["' OR '1'='1' --", "ana@x.com' OR '1'='1", "x' --"])
def test_login_resiste_a_sql_injection(loja, email):
    loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    assert loja.login(email, "qualquer") is None


def test_login_com_tipos_invalidos(loja):
    assert loja.login(None, "x") is None
    assert loja.login("a@x.com", None) is None


def test_senha_nao_e_armazenada_em_claro(loja):
    loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    armazenado = loja._conn.execute("SELECT senha FROM clientes").fetchone()[0]
    assert armazenado.startswith("scrypt$")
    assert "senha123" not in armazenado


def test_email_duplicado_e_rejeitado(loja):
    loja.cadastrar_cliente("Ana", "ana@x.com", "senha123")
    with pytest.raises(ErroValidacao, match="email ja cadastrado"):
        loja.cadastrar_cliente("Outra", "ANA@x.com", "outra")


def test_nome_com_aspas_e_armazenado_literalmente(loja):
    cid = loja.cadastrar_cliente("Robert'); DROP TABLE clientes;--", "r@x.com", "s")
    assert loja.login("r@x.com", "s") == cid


@pytest.mark.parametrize(
    "kwargs",
    [
        {"tipo": "admin"},
        {"estado": "SPP"},
        {"email": "invalido"},
        {"nome": ""},
        {"senha": ""},
    ],
)
def test_cadastro_cliente_invalido(loja, kwargs):
    dados = {"nome": "Ana", "email": "ana@x.com", "senha": "senha123"}
    dados.update(kwargs)
    with pytest.raises(ErroValidacao):
        loja.cadastrar_cliente(**dados)


def test_cadastrar_e_buscar_produto_colunas_do_legado(loja):
    pid = loja.cadastrar_produto("Notebook", 3000.0, 5, "eletronico", peso=2.5)
    assert loja.buscar_produtos("note") == [(pid, "Notebook", 3000.0, 5, "eletronico", 2.5)]


def test_peso_padrao_e_meio_quilo(loja):
    loja.cadastrar_produto("Caneta", 2.0, 10, "papelaria")
    assert loja.buscar_produtos("Caneta")[0][5] == 0.5


@pytest.fixture
def catalogo(loja):
    loja.cadastrar_produto("Banana", 5.0, 30, "alimento")
    loja.cadastrar_produto("Abacate", 9.0, 10, "alimento")
    loja.cadastrar_produto("Cacau 100% puro", 20.0, 20, "alimento")
    return loja


def test_ordenacao_padrao_por_nome(catalogo):
    nomes = [p[1] for p in catalogo.buscar_produtos("")]
    assert nomes == ["Abacate", "Banana", "Cacau 100% puro"]


def test_ordenacao_por_preco_desc(catalogo):
    precos = [p[2] for p in catalogo.buscar_produtos("", ordem="preco desc")]
    assert precos == [20.0, 9.0, 5.0]


def test_ordenacao_por_estoque_asc_explicito(catalogo):
    estoques = [p[3] for p in catalogo.buscar_produtos("", ordem="estoque ASC")]
    assert estoques == [10, 20, 30]


def test_busca_e_case_insensitive(catalogo):
    assert [p[1] for p in catalogo.buscar_produtos("banana")] == ["Banana"]


def test_curinga_like_e_tratado_como_literal(catalogo):
    assert [p[1] for p in catalogo.buscar_produtos("%")] == ["Cacau 100% puro"]
    assert catalogo.buscar_produtos("_") == []


@pytest.mark.parametrize(
    "ordem",
    ["nome; DROP TABLE produtos", "senha", "nome, (select 1)", "preco sideways", "", "a b c"],
)
def test_ordem_fora_da_whitelist_e_rejeitada(catalogo, ordem):
    with pytest.raises(ErroValidacao):
        catalogo.buscar_produtos("", ordem=ordem)


def test_ordem_nao_string_e_rejeitada(catalogo):
    with pytest.raises(ErroValidacao):
        catalogo.buscar_produtos("", ordem=None)


def test_termo_com_sql_injection_nao_afeta_a_tabela(catalogo):
    assert catalogo.buscar_produtos("'; DROP TABLE produtos; --") == []
    assert len(catalogo.buscar_produtos("")) == 3


def test_termo_nao_string_e_rejeitado(catalogo):
    with pytest.raises(ErroValidacao):
        catalogo.buscar_produtos(None)


@pytest.mark.parametrize(
    "kwargs",
    [{"preco": -1}, {"estoque": -1}, {"peso": -2}, {"nome": ""}, {"categoria": ""}, {"preco": "1; DROP"}],
)
def test_cadastro_produto_invalido(loja, kwargs):
    dados = {"nome": "X", "preco": 1.0, "estoque": 1, "categoria": "c"}
    dados.update(kwargs)
    with pytest.raises(ErroValidacao):
        loja.cadastrar_produto(**dados)


def test_context_manager_fecha_conexao():
    from loja import Loja

    with Loja(":memory:") as instancia:
        instancia.cadastrar_produto("X", 1.0, 1, "c")
    with pytest.raises(sqlite3.ProgrammingError):  # [revisão humana] exceção específica
        instancia.buscar_produtos("")
