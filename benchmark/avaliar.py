"""Avalia uma implementação (saída bruta de IA ou versão final) de forma reprodutível.

Para cada alvo executa, sem alterar nada:
  1. a suíte de testes do próprio alvo (taxa de acerto) + cobertura de linhas;
  2. métricas estáticas (complexidade McCabe e achados de segurança via ruff);
  3. o golden master (equivalência com o legado e correção das falhas de segurança).

Uso:
    python benchmark/avaliar.py ai_runs/haiku ai_runs/sonnet .
"""

from __future__ import annotations

import json
import os
import subprocess  # nosec - argumentos fixos, sem shell
import sys
import xml.etree.ElementTree as ET  # nosec - XML gerado localmente pelo pytest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PY = sys.executable


def rodar(cmd: list[str], cwd: Path, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, check=False)  # noqa: S603


def _razao(golden: dict, chave: str) -> str:
    bloco = golden.get(chave, {})
    return f"{bloco.get('ok', 0)}/{bloco.get('total', 0)}"


def avaliar(alvo: Path, nome: str) -> dict:
    ev = RAIZ / "evidencias" / nome
    ev.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONPATH": str(alvo / "src"), "PYTHONDONTWRITEBYTECODE": "1"}

    junit = ev / "junit.xml"
    # Configuração vazia e rootdir no próprio alvo: impede que o pyproject.toml da raiz
    # (pythonpath = src) faça o pytest importar a versão final no lugar da saída da IA.
    ini = ev / "pytest_isolado.ini"
    ini.write_text("[pytest]\n", encoding="utf-8")
    cov = rodar(
        [
            PY,
            str(RAIZ / "tools" / "cobertura.py"),
            "--fonte",
            "src/loja",
            "--json",
            str(ev / "cobertura.json"),
            "--",
            "tests",
            "-q",
            "-p",
            "no:cacheprovider",
            "-c",
            str(ini),
            f"--rootdir={alvo}",
            f"--junitxml={junit}",
        ],
        alvo,
        env,
    )
    (ev / "pytest_saida.txt").write_text(cov.stdout + cov.stderr, encoding="utf-8")

    testes = {"total": 0, "falhas": 0, "erros": 0, "ignorados": 0}
    if junit.exists():
        for s in ET.parse(junit).getroot().iter("testsuite"):  # noqa: S314
            testes["total"] += int(s.get("tests", 0))
            testes["falhas"] += int(s.get("failures", 0))
            testes["erros"] += int(s.get("errors", 0))
            testes["ignorados"] += int(s.get("skipped", 0))
    aprovados = testes["total"] - testes["falhas"] - testes["erros"] - testes["ignorados"]
    testes["aprovados"] = aprovados
    testes["taxa_acerto"] = round(100 * aprovados / testes["total"], 1) if testes["total"] else 0.0

    cobertura = json.loads((ev / "cobertura.json").read_text()) if (ev / "cobertura.json").exists() else {}
    rodar(
        [PY, str(RAIZ / "tools" / "metricas.py"), str(alvo / "src" / "loja"), "--json", str(ev / "metricas.json")], RAIZ
    )
    gm = rodar(
        [
            PY,
            str(RAIZ / "benchmark" / "golden_master.py"),
            "--src",
            str(alvo / "src"),
            "--json",
            str(ev / "golden_master.json"),
        ],
        RAIZ,
    )
    (ev / "golden_master_saida.txt").write_text(gm.stdout + gm.stderr, encoding="utf-8")

    met = json.loads((ev / "metricas.json").read_text())[0]
    golden = json.loads((ev / "golden_master.json").read_text()) if (ev / "golden_master.json").exists() else {}
    resumo = {
        "alvo": nome,
        "testes": testes,
        "cobertura_pct": cobertura.get("total", {}).get("percentual"),
        "loc": met["loc"],
        "cc_max": met["cc_max"],
        "cc_media": met["cc_media"],
        "funcoes_cc_maior_10": met["funcoes_cc_maior_10"],
        "seguranca_ruff": met["seguranca_total"],
        "equivalencia": _razao(golden, "equivalencia"),
        "seguranca_golden": _razao(golden, "seguranca"),
    }
    (ev / "resumo.json").write_text(json.dumps(resumo, indent=2, ensure_ascii=False), encoding="utf-8")
    return resumo


def main() -> int:
    resultados = []
    for arg in sys.argv[1:]:
        alvo = (RAIZ / arg).resolve()
        nome = "final" if alvo == RAIZ else alvo.name
        resultados.append(avaliar(alvo, nome))
    cab = (f"{'Alvo':<10}{'Testes':>9}{'Acerto%':>9}{'Cob%':>7}{'LOC':>6}{'CCmax':>7}"
           f"{'CCméd':>7}{'Seg':>5}{'Equiv.':>9}{'SegGM':>7}")
    print(cab)
    for r in resultados:
        t = r["testes"]
        print(
            f"{r['alvo']:<10}{t['aprovados']:>4}/{t['total']:<4}{t['taxa_acerto']:>9}{str(r['cobertura_pct']):>7}"
            f"{r['loc']:>6}{r['cc_max']:>7}{r['cc_media']:>7}{r['seguranca_ruff']:>5}{r['equivalencia']:>9}{r['seguranca_golden']:>7}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
