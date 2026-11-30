"""Medidor de cobertura de linhas (stdlib, Python >= 3.12).

Alternativa ao pytest-cov para ambientes sem acesso ao PyPI. Usa
sys.monitoring (PEP 669) para registrar as linhas executadas e os
code objects compilados (co_lines) para definir as linhas executáveis,
a mesma base usada pelo coverage.py.

Uso:
    python tools/cobertura.py --fonte src/loja --min 80 -- tests -q
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TOOL = sys.monitoring.COVERAGE_ID


def linhas_executaveis(caminho: Path) -> set[int]:
    codigo = compile(caminho.read_text(encoding="utf-8"), str(caminho), "exec")
    linhas: set[int] = set()
    pilha = [codigo]
    while pilha:
        co = pilha.pop()
        linhas.update(ln for _, _, ln in co.co_lines() if ln is not None and ln > 0)
        pilha.extend(c for c in co.co_consts if hasattr(c, "co_lines"))
    # docstrings de módulo/classe/função não são instruções de negócio
    linhas.discard(0)
    return linhas


def medir(fonte: Path, pytest_args: list[str]) -> tuple[int, dict]:
    import pytest

    alvos = {str(p.resolve()): p for p in sorted(fonte.rglob("*.py"))}
    executadas: dict[str, set[int]] = {k: set() for k in alvos}

    def on_line(code, line):
        conjunto = executadas.get(code.co_filename)
        if conjunto is not None:
            conjunto.add(line)
        return sys.monitoring.DISABLE

    sys.monitoring.use_tool_id(TOOL, "cobertura-n2")
    sys.monitoring.register_callback(TOOL, sys.monitoring.events.LINE, on_line)
    sys.monitoring.set_events(TOOL, sys.monitoring.events.LINE)
    try:
        rc = pytest.main(pytest_args)
    finally:
        sys.monitoring.set_events(TOOL, 0)
        sys.monitoring.free_tool_id(TOOL)

    relatorio = {"arquivos": {}, "total": {}}
    tot_exec = tot_cob = 0
    for absoluto, rel in alvos.items():
        exe = linhas_executaveis(rel)
        cob = exe & executadas[absoluto]
        tot_exec += len(exe)
        tot_cob += len(cob)
        relatorio["arquivos"][str(rel)] = {
            "linhas": len(exe),
            "cobertas": len(cob),
            "percentual": round(100 * len(cob) / len(exe), 1) if exe else 100.0,
            "faltando": sorted(exe - cob),
        }
    relatorio["total"] = {
        "linhas": tot_exec,
        "cobertas": tot_cob,
        "percentual": round(100 * tot_cob / tot_exec, 1) if tot_exec else 100.0,
    }
    return int(rc), relatorio


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonte", required=True, type=Path)
    ap.add_argument("--min", type=float, default=0.0)
    ap.add_argument("--json", type=Path)
    ap.add_argument("pytest_args", nargs="*")
    a = ap.parse_args()

    rc, rel = medir(a.fonte, a.pytest_args)
    print(f"\n{'Arquivo':<48}{'Linhas':>8}{'Cobertas':>10}{'%':>8}  Faltando")
    for nome, d in rel["arquivos"].items():
        falt = ",".join(map(str, d["faltando"][:15])) + ("..." if len(d["faltando"]) > 15 else "")
        print(f"{nome:<48}{d['linhas']:>8}{d['cobertas']:>10}{d['percentual']:>8}  {falt}")
    t = rel["total"]
    print(f"{'TOTAL':<48}{t['linhas']:>8}{t['cobertas']:>10}{t['percentual']:>8}")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(rel, indent=2, ensure_ascii=False), encoding="utf-8")
    if rc != 0:
        return rc
    if t["percentual"] < a.min:
        print(f"FALHA: cobertura {t['percentual']}% < mínimo {a.min}%")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
