#!/usr/bin/env bash
# Publica o repositório no GitHub com as três branches e abre o Pull Request.
# Pré-requisito: GitHub CLI autenticado (gh auth login).
# Uso: ./scripts/publicar_github.sh <usuario>/<repositorio> [--private]
set -euo pipefail
REPO="${1:?informe <usuario>/<repositorio>}"
VIS="${2:---public}"

gh repo create "$REPO" "$VIS" --description "N2 - Benchmark de engenharia de prompt, refatoração e testes com IA (Claude Haiku x Sonnet)"
git remote remove origin 2>/dev/null || true
git remote add origin "https://github.com/$REPO.git"
git push -u origin main legado-original refatoracao
gh pr create --repo "$REPO" --base main --head refatoracao \
  --title "Refatoração do sistema legado com IA (Haiku × Sonnet) + suíte de testes" \
  --body-file docs/PULL_REQUEST.md
