# Benchmark de Engenharia de Prompt, Refatoração e Testes Automatizados com IA

**Avaliação N2 — Proposta 2**
Integrantes: Eric Skowronski, Davi Marques, Rodrigo Machado e Luan Silva.

## 1. Visão geral

Partimos de um sistema legado de pedidos de uma loja virtual (`legacy/loja.py`, Python + SQLite), escrito com débitos técnicos intencionais. Aplicamos o **mesmo prompt** a dois modelos de IA, **Claude Haiku** e **Claude Sonnet**, para analisar, refatorar e gerar testes. Em seguida medimos e validamos as duas saídas com ferramentas automatizadas e revisão humana. A versão final (`src/`) é a saída do Sonnet com as correções da revisão humana; cada mudança está registrada no histórico Git.

## 2. Objetivos

- Medir, com dados reais, o quanto cada modelo acerta ao refatorar e testar código legado.
- Validar todas as alterações: testes, cobertura ≥ 80%, equivalência com o legado, segurança e revisão humana.
- Registrar alucinações e erros das IAs, em vez de presumir que o código gerado está correto.

## 3. Tecnologias

| Item | Uso | Justificativa |
|---|---|---|
| Python 3.12+ (testado no 3.13) | Linguagem do legado e da refatoração | `sys.monitoring` (PEP 669) para medir cobertura sem dependências |
| SQLite (stdlib) | Persistência | Roda em qualquer computador; banco em memória nos testes |
| pytest | Testes unitários e de integração | Padrão de mercado |
| ruff | Complexidade McCabe (C901), segurança (S/flake8-bandit), lint | Um binário cobre radon + bandit + flake8 |
| Claude Haiku / Claude Sonnet | IAs comparadas (via API, executadas como agentes) | Mesma família e mesmo prompt, porte diferente: isola o efeito do tamanho do modelo |
| `tools/cobertura.py` | Cobertura de linhas | O ambiente não tinha acesso ao PyPI. Se `pytest-cov` estiver instalado, também pode ser usado (seção 7) |

## 4. Arquitetura da solução

```
legacy/loja.py ──► prompt único (benchmark/prompts) ──► Claude Haiku  ──► ai_runs/haiku/  ─┐
       │                                          └──► Claude Sonnet ──► ai_runs/sonnet/ ─┤
       │                                                                                 ▼
       └──────────────► benchmark/golden_master.py ◄──── benchmark/avaliar.py ◄── tools/cobertura.py
                                                             │                       tools/metricas.py
                                                             ▼
                                            evidencias/ (JSON + logs) ──► revisão humana ──► src/ (final)
```

**Pacote final (`src/loja/`)**, em camadas sem estado global:

| Módulo | Responsabilidade |
|---|---|
| `loja.py` | Fachada `Loja`: transações, persistência, sessões, exportação CSV |
| `precificacao.py` | Cálculo puro de subtotal, impostos, desconto, frete e total |
| `frete.py` / `desconto.py` / `impostos.py` | Regras de negócio baseadas em tabelas (sem `if` aninhados) |
| `seguranca.py` | Hash de senha com `scrypt` e salt; comparação em tempo constante |
| `validacao.py` / `erros.py` | Validação de entrada e exceções de domínio |
| `banco.py` | Esquema com `NOT NULL`, `UNIQUE`, `CHECK` e chaves estrangeiras |

## 5. Estrutura do repositório

```
legacy/                  código original (também na branch legado-original)
benchmark/prompts/       prompt estruturado usado nas duas IAs
benchmark/golden_master.py   equivalência com o legado + bateria de segurança
benchmark/gabarito_debitos.md 20 débitos intencionais (escondido das IAs durante a execução)
benchmark/avaliar.py     pipeline de avaliação reprodutível
ai_runs/haiku|sonnet/    saídas BRUTAS das IAs (sem edição humana)
src/loja/  tests/        versão final validada (unit + integration)
tools/                   medidores de cobertura e métricas
evidencias/              resultados das execuções e revisão humana
docs/                    relatório técnico (PDF), texto do PR e roteiro da apresentação
```

## 6. Pré-requisitos e instalação

- Python ≥ 3.12, Git.

```bash
git clone <url-do-repositorio> && cd <repositorio>
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

## 7. Execução passo a passo

```bash
# 1) Testes da versão final (215 testes, unitários + integração)
python -m pytest

# 2) Cobertura com limite mínimo de 80% (falha se ficar abaixo)
python tools/cobertura.py --fonte src/loja --min 80 --
#    alternativa com pytest-cov:
python -m pytest --cov=src/loja --cov-fail-under=80

# 3) Métricas estáticas: legado × IAs × final
python tools/metricas.py legacy/loja.py ai_runs/haiku/src/loja ai_runs/sonnet/src/loja src/loja

# 4) Benchmark completo (testes das IAs sem alteração, cobertura, métricas, golden master)
python benchmark/avaliar.py ai_runs/haiku ai_runs/sonnet .

# 5) Golden master isolado
python benchmark/golden_master.py --src src

# 6) Lint e segurança
ruff check .

# Demonstração rápida
PYTHONPATH=src python -c "from loja import Loja; l=Loja(); c=l.cadastrar_cliente('Ana','ana@x.com','s3nh@forte'); p=l.cadastrar_produto('Livro',89.9,5,'livro'); print(l.processar_pedido(c,[(p,1)],'BEMVINDO10'))"
```

## 8. Resultados (medidos; arquivos em `evidencias/`)

### 8.1 Matriz comparativa das IAs

| Métrica | Claude Haiku | Claude Sonnet | Fonte |
|---|---|---|---|
| **Tempo de execução** (análise + refatoração + testes) | **242,0 s** | 289,0 s | `execucao_ias.json` |
| Tokens consumidos | 119.767 | **103.842** | `execucao_ias.json` |
| **Taxa de acerto** (testes aprovados sem intervenção) | 98,7% (75/76) | **100% (210/210)** | `*/junit.xml` |
| Testes gerados (unit / integração) | 57 / 19 | 135 / 75 | pytest `--collect-only` |
| Cobertura de linhas da própria suíte | 100% | 100% | `*/cobertura.json` |
| **Alucinações / informações incorretas** | 3 (1 teste errado, 1 afirmação falsa sobre o legado, 1 estimativa de CC) | 4 (2 estimativas de CC, 1 vulnerabilidade inexistente, 1 linha errada) | `revisao_humana.md` §2 |
| Erros lógicos no código (revisão humana) | 1 (`PROMO 10`) | 2 (transação aberta após exceção; `PROMO 10`) | `revisao_humana.md` §3 |
| Débitos do gabarito detectados | 18/20 (90%) | **20/20 (100%)** | `revisao_humana.md` §1 |
| **Complexidade**: CC máx. (legado 19) | 7 (−63%) | 7 (−63%) | `metricas_comparacao.json` |
| CC média por função (legado 4,42) | 2,27 (−49%) | 2,22 (−50%) | idem |
| Funções com CC > 10 (legado 2) | 0 | 0 | idem |
| Achados de segurança ruff `S` (legado 13) | 0 | 1 (falso positivo) | idem |
| Equivalência com o legado (golden master) | 299/299 | 299/299 | `*/golden_master.json` |
| Correções de segurança (golden master) | 7/7 | 7/7 | idem |
| LOC (legado 164) | 313 | 472 | idem |

**Análise crítica.** O Haiku foi 16% mais rápido, mas consumiu 15% mais tokens, entregou um terço dos testes e deixou passar dois débitos (`float` monetário e arquivos sem `with`). O Sonnet produziu uma suíte mais ampla e uma análise mais completa, mas cometeu o defeito mais grave do benchmark: depois de qualquer exceção não prevista, a instância da loja passava a recusar todos os pedidos seguintes. Nem os 210 testes do próprio Sonnet nem os 299 casos do golden master pegaram esse defeito; só a revisão humana o encontrou. Os dois modelos erraram ao estimar a complexidade ciclomática "de cabeça", o que mostra que métricas precisam ser medidas por ferramenta. Cobertura de 100% também não garantiu correção: o defeito do Sonnet estava em linhas que as duas suítes executavam.

**Limitações.** Houve uma execução por modelo (n = 1), sem repetição para medir variância. O tempo depende da carga da API naquele momento. Os dois modelos são do mesmo fornecedor. O gabarito foi escrito pelo próprio grupo.

### 8.2 Versão final

| Métrica | Legado | Final |
|---|---|---|
| Testes automatizados | 0 | 215 (135 unit + 80 integração), 100% aprovados |
| Cobertura de linhas | 0% | **100%** (396/396 linhas) |
| CC máxima / média | 19 / 4,42 | 7 / 2,24 |
| Achados ruff `S` | 13 | 0 |
| Golden master | — | 299/299 equivalência, 7/7 segurança |

## 9. Decisões técnicas

1. **Mesma família de modelos, portes diferentes**: isola o efeito do tamanho do modelo. Os dois foram executados como agentes, em geração de passo único e **sem executar código**, para medir a taxa de acerto "sem intervenção".
2. **Prompt estruturado** (`benchmark/prompts/prompt_refatoracao.md`): papel, restrições negativas, contrato de interface verificável, formato de saída e checklist de autoverificação.
3. **Contrato de interface + golden master**: permite comparar automaticamente as duas refatorações com o legado (299 casos) e confirmar 7 correções de segurança.
4. **Gabarito escondido**: o grupo listou os 20 débitos antes da execução e só depois mediu o *recall* de cada IA.
5. **Controles negativos**: as ferramentas de medição também foram testadas. Mutações provaram que o golden master detecta regressões, e uma suíte parcial provou que o medidor de cobertura não marca 100% sempre. Esses controles revelaram dois defeitos no próprio pipeline, já corrigidos (`revisao_humana.md` §6).
6. **Base final = Sonnet**: teve maior recall, 100% dos testes aprovados e suíte mais ampla. Os defeitos encontrados foram corrigidos com testes de regressão (`tests/integration/test_revisao_humana.py`).
7. **`float` mantido** para os valores monetários, para preservar a equivalência exata com o legado. A migração para `Decimal` fica registrada como trabalho futuro.
8. **Senhas MD5 do legado não são migradas**: quem tiver conta antiga precisa redefinir a senha (documentado).

## 10. Git e Pull Request

- `legado-original`: código original intocado.
- `refatoracao`: histórico passo a passo. Commits separam a saída bruta das IAs, a cópia sem alterações do Sonnet e as correções humanas.
- O PR `refatoracao → main` documenta as mudanças (texto em `docs/PULL_REQUEST.md`).

## 11. Observação sobre a matriz de avaliação

A matriz da N2 informa um total de 10,0 pontos, mas os três critérios listados somam 8,5 (4,0 + 2,5 + 2,0). Mantivemos os critérios como foram apresentados e registramos a diferença aqui, sem atribuir os 1,5 pontos restantes.
