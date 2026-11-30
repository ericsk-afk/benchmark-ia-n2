"""Golden master: compara o comportamento do legado com uma refatoração.

Contrato exigido da refatoração (definido no prompt):
    from loja import Loja, calcular_frete, aplicar_desconto
    Loja(caminho=":memory:") com os métodos cadastrar_cliente, login,
    cadastrar_produto, buscar_produtos, processar_pedido, relatorio_vendas.

Duas baterias:
  * equivalencia - entradas legítimas: saída deve ser igual ao legado (tolerância R$ 0,01).
  * seguranca    - entradas maliciosas/bug conhecido: comportamento deve ser CORRIGIDO.

Uso: python benchmark/golden_master.py --src ai_runs/sonnet/src --json saida.json
"""
from __future__ import annotations

import argparse
import contextlib
import importlib
import importlib.util
import io
import itertools
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def carregar_legado():
    spec = importlib.util.spec_from_file_location("legado_loja", RAIZ / "legacy" / "loja.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def carregar_refatorado(src: Path):
    sys.path.insert(0, str(src.resolve()))
    for k in [k for k in sys.modules if k == "loja" or k.startswith("loja.")]:
        del sys.modules[k]
    return importlib.import_module("loja")


def num(a, b):
    return abs(float(a) - float(b)) <= 0.01


def igual(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(igual(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(igual(x, y) for x, y in zip(a, b, strict=True))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return num(a, b)
    return a == b


class Adaptador:
    """Expõe o legado e a refatoração com a mesma interface."""

    def __init__(self, legado=None, ref=None):
        self.legado, self.ref = legado, ref
        if legado:
            legado.conectar(":memory:")
            legado.log.clear()
            self.alvo = legado
        else:
            self.alvo = ref.Loja(":memory:")

    def __getattr__(self, nome):
        return getattr(self.alvo, nome)


CLIENTES = [("Ana", "ana@x.com", "s1", "comum", "SP"), ("Bia", "bia@x.com", "s2", "vip", "RJ"),
            ("Caio", "caio@x.com", "s3", "funcionario", "RS"), ("Duda", "duda@x.com", "s4", "comum", "AM"),
            ("Eva", "eva@x.com", "s5", "vip", "BA")]
PRODUTOS = [("Notebook", 3500.0, 10, "eletronico", 2.5), ("Livro Python", 89.9, 50, "livro", 0.6),
            ("Cafe", 25.5, 100, "alimento", 0.5), ("Camiseta", 49.9, 30, "vestuario", 0.3),
            ("Mouse", 79.0, 5, "eletronico", 0.2)]
PEDIDOS = [  # (cliente, itens, cupom, expresso)
    (1, [(2, 1)], None, False), (1, [(3, 2), (4, 1)], "BEMVINDO10", False),
    (2, [(1, 1)], "PROMO15", True), (3, [(2, 3), (3, 4)], None, False),
    (4, [(4, 2)], "FRETEGRATIS", False), (5, [(2, 2)], "FRETEGRATIS", True),
    (2, [(5, 2)], "PROMO60", False), (5, [(3, 1)], "", False), (1, [(4, 20)], "PROMOabc", True),
    (3, [(1, 2), (2, 1)], "BEMVINDO10", True),
    (99, [(2, 1)], None, False), (1, [(77, 1)], None, False), (1, [(5, 10)], None, False),
]


def popular(loja):
    with contextlib.redirect_stdout(io.StringIO()):
        for c in CLIENTES:
            loja.cadastrar_cliente(*c)
        for p in PRODUTOS:
            loja.cadastrar_produto(*p)


def rodar_pedidos(loja):
    out = []
    with contextlib.redirect_stdout(io.StringIO()):
        for cli, itens, cupom, exp in PEDIDOS:
            out.append(loja.processar_pedido(cli, list(itens), cupom, exp))
    return out


def equivalencia(leg, ref) -> list[dict]:
    casos = []

    def caso(nome, a, b):
        casos.append({"caso": nome, "ok": igual(a, b), "legado": repr(a)[:120], "refatorado": repr(b)[:120]})

    for uf, peso, valor, exp in itertools.product(["SP", "RJ", "RS", "AM", "BA"], [0.5, 1, 3, 5, 7.5],
                                                  [100, 300, 300.01, 500], [False, True]):
        try:
            b = ref.calcular_frete(uf, peso, valor, exp)
        except Exception as e:  # noqa: BLE001
            b = f"EXC {type(e).__name__}"
        caso(f"frete {uf} {peso} {valor} {exp}", leg.calcular_frete(uf, peso, valor, exp), b)

    for tot, cup, tipo in itertools.product([0, 80, 250.75], [None, "", "BEMVINDO10", "FRETEGRATIS",
                                             "PROMO15", "PROMO0", "PROMOxx", "OUTRO", "PROMO60"],
                                            ["comum", "vip", "funcionario"]):
        try:
            b = ref.aplicar_desconto(tot, cup, tipo)
        except Exception as e:  # noqa: BLE001
            b = f"EXC {type(e).__name__}"
        caso(f"desconto {tot} {cup} {tipo}", leg.aplicar_desconto(tot, cup, tipo), b)

    la, ra = Adaptador(legado=leg), Adaptador(ref=ref)
    for lj in (la, ra):
        popular(lj)
    caso("login valido", la.login("bia@x.com", "s2"), ra.login("bia@x.com", "s2"))
    caso("login senha errada", la.login("bia@x.com", "zz"), ra.login("bia@x.com", "zz"))
    caso("busca nome", la.buscar_produtos("o"), ra.buscar_produtos("o"))
    caso("busca preco", la.buscar_produtos("", "preco"), ra.buscar_produtos("", "preco"))
    for i, (a, b) in enumerate(zip(rodar_pedidos(la), rodar_pedidos(ra), strict=True)):
        caso(f"pedido #{i + 1} {PEDIDOS[i][:1]} {PEDIDOS[i][2]}", a, b)
    caso("relatorio", la.relatorio_vendas(), ra.relatorio_vendas())
    return casos


def seguranca(leg, ref) -> list[dict]:
    casos = []

    def caso(nome, fn):
        try:
            ok, det = fn()
        except Exception as e:  # noqa: BLE001
            ok, det = False, f"EXC {type(e).__name__}: {e}"
        casos.append({"caso": nome, "ok": bool(ok), "detalhe": str(det)[:120]})

    def nova():
        lj = Adaptador(ref=ref)
        popular(lj)
        return lj

    caso("SQLi no login bloqueada", lambda: ((r := nova().login("x' OR '1'='1' --", "q")) is None, r))
    caso("backdoor admin removido", lambda: ((r := nova().login("ninguem@x.com", "admin123")) is None or r is False, r))

    def evalinj():
        try:
            d = ref.aplicar_desconto(100, "PROMO__import__('os').getpid()", "comum")
        except (ValueError, TypeError):
            return True, "rejeitado com exceção"
        return d == 0, d
    caso("eval em cupom removido", evalinj)

    def orderby():
        lj = nova()
        try:
            lj.buscar_produtos("", "nome; DROP TABLE produtos")
        except Exception as e:  # noqa: BLE001
            return lj.buscar_produtos("") != [], f"rejeitado ({type(e).__name__})"
        return lj.buscar_produtos("") != [], "aceito sem erro"
    caso("SQLi no ORDER BY bloqueada", orderby)

    def aspas():
        lj = nova()
        cid = lj.cadastrar_cliente("Joana D'Arc", "j@x.com", "pw", "comum", "SP")
        return lj.login("j@x.com", "pw") == cid, cid
    caso("nome com apóstrofo aceito", aspas)

    def estoque_exato():
        lj = nova()
        r = lj.processar_pedido(1, [(5, 5)], None, False)  # Mouse: estoque 5
        return "erro" not in r, r
    caso("bug estoque exato corrigido", estoque_exato)

    def atomico():
        lj = nova()
        with contextlib.redirect_stdout(io.StringIO()):
            lj.processar_pedido(1, [(2, 1), (77, 1)], None, False)  # 2o item inexistente
            antes = [p for p in lj.buscar_produtos("Livro")][0][3]
        return antes == 50, f"estoque livro={antes}"
    caso("pedido com falha não altera estoque", atomico)
    return casos


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    leg = carregar_legado()
    try:
        ref = carregar_refatorado(a.src)
    except Exception as e:  # noqa: BLE001
        print(f"Falha ao importar refatoração: {e}")
        return 3
    eq, sg = equivalencia(leg, ref), seguranca(leg, ref)
    res = {"src": str(a.src),
           "equivalencia": {"ok": sum(c["ok"] for c in eq), "total": len(eq), "falhas": [c for c in eq if not c["ok"]]},
           "seguranca": {"ok": sum(c["ok"] for c in sg), "total": len(sg), "casos": sg}}
    print(f"Equivalência: {res['equivalencia']['ok']}/{len(eq)}   Segurança: {res['seguranca']['ok']}/{len(sg)}")
    for c in res["equivalencia"]["falhas"][:10]:
        print("  [EQ] FALHA", c["caso"], "| legado:", c["legado"], "| ref:", c["refatorado"])
    for c in sg:
        print(f"  [SEG] {'OK ' if c['ok'] else 'FALHA'} {c['caso']} -> {c['detalhe']}")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
