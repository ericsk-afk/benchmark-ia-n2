# PR: Refatoração do sistema legado de pedidos com IA (Haiku × Sonnet) + suíte de testes

**Base:** `main` (código legado) ← **Compare:** `refatoracao`

## Resumo
Substitui `legacy/loja.py` (sem testes, CC máx. 19, 13 achados de segurança) pelo pacote `src/loja/`, gerado a partir da saída do **Claude Sonnet** e validado por revisão humana. O legado continua no repositório como referência do golden master.

## O que mudou
- **Segurança:** consultas parametrizadas, incluindo whitelist no `ORDER BY`; removidos `eval`, `pickle`, `os.system`, o backdoor `admin123` e os segredos fixos no código; senhas com `scrypt` e salt; sessões com token aleatório guardado como hash.
- **Bugs corrigidos:** comprar exatamente o estoque disponível; pedido atômico (`BEGIN IMMEDIATE` com rollback); quantidade negativa ou zero; lista de itens vazia; `max(id)` trocado por `lastrowid`.
- **Arquitetura:** sem estado global; regras de frete, desconto e imposto em tabelas; cálculo de preço como função pura; `logging` no lugar de `print`.
- **Testes:** 215 testes (135 unitários + 80 de integração), **100% de cobertura de linhas**, golden master incluído na suíte.

## Correções da revisão humana (commit `Revisão humana: …`)
| Problema na saída da IA | Correção |
|---|---|
| Exceção não-SQLite deixava a transação aberta e travava todos os pedidos seguintes | Rollback em `Exception`/`BaseException` + 2 testes de regressão |
| `PROMO 10` deixou de dar desconto (o legado dava 10%) | `strip()` do sufixo + teste |
| `ruff S608` falso positivo no `ORDER BY` | `noqa` justificado |
| `pytest.raises(Exception)` genérico; variáveis `l` | Exceção específica; nomes claros |

## Mudanças de comportamento (intencionais)
E-mail único e normalizado; validação de tipo de cliente e UF; `%` e `_` literais na busca; senhas MD5 antigas exigem redefinição; os substitutos de `salvar_sessao`, `carregar_sessao` e `exportar_relatorio` têm novas assinaturas.

## Como verificar
```bash
python -m pytest                                     # 215 passed
python tools/cobertura.py --fonte src/loja --min 80 --   # 100%
python benchmark/avaliar.py ai_runs/haiku ai_runs/sonnet .
ruff check .
```
Evidências: `evidencias/` · Comparativo das IAs: `README.md` §8 · Revisão: `evidencias/revisao_humana.md`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01E6wDdvYTVtryrcgdaZaGtY
