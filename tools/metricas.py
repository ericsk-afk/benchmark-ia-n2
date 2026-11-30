"""Métricas estáticas: complexidade ciclomática (McCabe), achados de segurança e LOC.

Usa o ruff (regras C901 = mccabe e S = flake8-bandit).

Uso:
    python tools/metricas.py legacy/loja.py src/loja --json evidencias/metricas.json
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess  # nosec - argumentos fixos, sem shell
import sys
from collections import Counter
from pathlib import Path

RE_CC = re.compile(r"`(?P<nome>[^`]+)` is too complex \((?P<cc>\d+) > 0\)")


def ruff(alvo: str, regras: str) -> list[dict]:
    cmd = ["ruff", "check", alvo, "--no-cache", "--isolated", "--select", regras, "--output-format", "json",
           "--config", "lint.mccabe.max-complexity = 0"]
    saida = subprocess.run(cmd, capture_output=True, text=True, check=False).stdout  # noqa: S603
    return json.loads(saida or "[]")


def loc(alvo: Path) -> int:
    arquivos = [alvo] if alvo.is_file() else sorted(alvo.rglob("*.py"))
    total = 0
    for arq in arquivos:
        for linha in arq.read_text(encoding="utf-8").splitlines():
            s = linha.strip()
            if s and not s.startswith("#"):
                total += 1
    return total


def analisar(alvo: str) -> dict:
    ccs = []
    for item in ruff(alvo, "C901"):
        m = RE_CC.search(item["message"])
        if m:
            ccs.append({"funcao": m["nome"], "cc": int(m["cc"]),
                        "arquivo": Path(item["filename"]).name})
    seg = ruff(alvo, "S")
    valores = [c["cc"] for c in ccs] or [0]
    return {
        "alvo": alvo,
        "loc": loc(Path(alvo)),
        "funcoes": len(ccs),
        "cc_max": max(valores),
        "cc_media": round(sum(valores) / len(valores), 2),
        "cc_total": sum(valores),
        "funcoes_cc_maior_10": sum(v > 10 for v in valores),
        "seguranca_total": len(seg),
        "seguranca_por_regra": dict(Counter(s["code"] for s in seg)),
        "complexidade": sorted(ccs, key=lambda c: -c["cc"]),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("alvos", nargs="+")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    res = [analisar(x) for x in a.alvos]
    print(f"{'Alvo':<34}{'LOC':>6}{'Funç.':>7}{'CCmax':>7}{'CCméd':>7}{'CC>10':>7}{'Seg.':>6}")
    for r in res:
        print(f"{r['alvo']:<34}{r['loc']:>6}{r['funcoes']:>7}{r['cc_max']:>7}{r['cc_media']:>7}"
              f"{r['funcoes_cc_maior_10']:>7}{r['seguranca_total']:>6}")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
