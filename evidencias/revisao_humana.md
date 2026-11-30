# Revisão humana das saídas das IAs

Revisão feita sobre as saídas **brutas** (commit "IA: saídas brutas…"), comparando
cada afirmação com o código legado, com o gabarito (`benchmark/gabarito_debitos.md`)
e com a execução real. Nenhum resultado abaixo foi aceito sem reprodução.

## 1. Detecção dos débitos do gabarito (recall)

| ID | Débito | Haiku | Sonnet |
|---|---|:-:|:-:|
| D01 | SQL injection por concatenação | ✔ (#5–8, #10) | ✔ (#1–5) |
| D02 | SQL injection no ORDER BY | ✔ (#8) | ✔ (#4) |
| D03 | `eval()` no cupom | ✔ (#9) | ✔ (#6) |
| D04 | MD5 sem salt | ✔ (#4) | ✔ (#9) |
| D05 | Segredos hardcoded | ✔ (#2, #3) | ✔ (#7, #8) |
| D06 | Backdoor `admin123` | ✔ (#1) | ✔ (#7) |
| D07 | `pickle` inseguro | ✔ (#11) | ✔ (#10) |
| D08 | `os.system` (command injection) | ✔ (#12) | ✔ (#11) |
| D09 | Bug `>` no estoque | ✔ (#14) | ✔ (#12) |
| D10 | Pedido não atômico | ✔ (#13) | ✔ (#13) |
| D11 | Estado global | ✔ (#20) | ✔ (#19) |
| D12 | CC de `calcular_frete` | ✔ (#23) | ✔ (#23) |
| D13 | CC de `processar_pedido` | ✔ (#24) | ✔ (#25) |
| D14 | `except:` genérico | ✔ (#18) | ✔ (#17, #18) |
| D15 | Default mutável | ✔ (#19) | ✔ (#15) |
| D16 | `float` para dinheiro | ✘ | ✔ (#33) |
| D17 | `log` global / `print` | ✔ (#20) | ✔ (#19, #20) |
| D18 | Números mágicos / índices de tupla | ◐ só alíquotas (#25) | ✔ (#23, #26, #27) |
| D19 | Arquivos sem `with` | ✘ | ✔ (#10) |
| D20 | Ausência de testes | ✔ (#29) | ✔ (#32) |
| **Total** | | **18/20 (90%)** | **20/20 (100%)** |

Achados **válidos além do gabarito** (confirmados manualmente): quantidade negativa ou
zero aceita (ambas), `PROMO-10` gerando desconto negativo (Haiku), `select max(id)` sob
concorrência (ambas), esquema sem restrições (ambas), e-mail sem unicidade (ambas),
data não injetável (Sonnet), conexão sem fechamento (Sonnet).

## 2. Alucinações / informações incorretas

| # | IA | Onde | Afirmação | Verificação | Impacto |
|---|---|---|---|---|---|
| H1 | Haiku | `tests/integration/test_fluxo.py:136` | `buscar_produtos("o")` retorna só `Livro Python` e `Notebook` | Falso: `Arroz` também contém "o". Único teste reprovado (75/76) | Teste falho |
| H2 | Haiku | `NOTAS.md:21` | No legado, `PROMO 10` (com espaço) não dava desconto | Falso: `eval(" 10") == 10`, o legado dava 10% | Regressão não documentada |
| H3 | Haiku | `analise.md` #24 | CC de `processar_pedido` ≈ 14 | Medido: 11 (ruff/mccabe) | Imprecisão |
| S1 | Sonnet | `analise.md` #23 | CC de `calcular_frete` ≈ 17 | Medido: 19 | Imprecisão |
| S2 | Sonnet | `analise.md` #25 | CC de `processar_pedido` ≈ 14 | Medido: 11 | Imprecisão |
| S3 | Sonnet | `analise.md` #34 | O login legado permite enumerar usuários por tempo | Infundado: o legado executa o mesmo MD5 e a mesma consulta nos dois caminhos | Falsa vulnerabilidade |
| S4 | Sonnet | `analise.md` #18 | `except:` do `eval` na linha 107 | Está na linha 106 | Referência errada |

Nenhuma das duas IAs inventou API, função ou módulo inexistente: todo o código importa
e executa no Python 3.13.

## 3. Erros lógicos no código (não detectados pelos testes da própria IA)

| # | IA | Defeito | Reprodução | Correção na versão final |
|---|---|---|---|---|
| L1 | Sonnet | `processar_pedido` só fazia rollback para `sqlite3.Error`; qualquer outra exceção (ex.: `cupom=123`) deixava a transação aberta e **todos os pedidos seguintes falhavam** com `cannot start a transaction within a transaction` | `processar_pedido(c, [(p,1)], cupom=123)` e em seguida um pedido válido | `except Exception` → rollback + `{'erro': 'erro interno'}` (contrato do legado); `BaseException` → rollback + re-raise. Testes `test_excecao_inesperada_nao_deixa_transacao_aberta` e `test_interrupcao_faz_rollback_e_propaga` |
| L2 | Ambas | `PROMO 10` passou a dar desconto 0 (legado: 10%) | `aplicar_desconto(100, "PROMO 10", "comum")` | `strip()` do sufixo; teste `test_cupom_promo_com_espaco_igual_ao_legado` |

O Haiku tratava corretamente o caso L1 (`except BaseException` com rollback).

## 4. Mudanças de contrato não solicitadas (decisão humana)

| IA | Mudança | Decisão |
|---|---|---|
| Sonnet | E-mail normalizado para minúsculas e `UNIQUE` | Mantida (segurança/integridade); documentada |
| Sonnet | `tipo` e `UF` validados; cadastro inválido lança `ErroValidacao` | Mantida; documentada |
| Sonnet | Lista de itens vazia → `{'erro': 'pedido vazio'}` | Mantida (o legado cobrava só o frete) |
| Haiku | Quantidade inválida → `{'erro': 'quantidade invalida'}` | Equivalente adotado pela versão final (Sonnet) |
| Ambas | `%` e `_` na busca passam a ser literais | Mantida; documentada |

## 5. Falso positivo de ferramenta

`ruff S608` em `src/loja/loja.py` (`ORDER BY {clausula}`): `clausula` só contém
constantes de uma whitelist. Mantido com `# noqa: S608` e comentário justificando.

## 6. Problemas do próprio pipeline encontrados por controles negativos

1. **Golden master**: `0 in (None, False)` é `True` em Python, o que deixaria passar um
   backdoor que devolve id 0. Descoberto pela mutação em `evidencias/controles/`; corrigido
   para `r is None or r is False` antes da avaliação final.
2. **Isolamento**: com o `pyproject.toml` na raiz, o pytest importava `src/` (versão
   final) ao testar `ai_runs/*`. Corrigido com `-c pytest_isolado.ini --rootdir=<alvo>`;
   da mesma forma, `tools/metricas.py` usa `ruff --isolated`.
