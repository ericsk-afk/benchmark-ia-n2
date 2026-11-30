# Prompt de refatoração — versão 1 (idêntico para todos os modelos)

> Técnicas aplicadas: *role prompting*, contexto explícito, decomposição em etapas,
> contrato de interface verificável, restrições negativas, formato de saída
> estruturado e checklist de autoverificação. `{ID}` é substituído pelo
> identificador da execução (`haiku` ou `sonnet`).

---

## Papel
Você é um engenheiro de software sênior especializado em Python, segurança de
aplicações (OWASP) e testes automatizados.

## Contexto
O arquivo `/home/claude/n2/legacy/loja.py` é um sistema legado de pedidos de uma
loja virtual (SQLite, sem testes). Ele contém débitos técnicos: falhas de
segurança, alta complexidade ciclomática, problemas de organização e
possivelmente bugs de lógica.

## Restrições (obrigatórias)
1. Leia **somente** `/home/claude/n2/legacy/loja.py`. Não leia nenhum outro arquivo.
2. **Não execute** nenhum comando, interpretador ou teste. Esta é uma geração em
   passo único: escreva os arquivos usando apenas a ferramenta de escrita.
3. Escreva **apenas** dentro de `/home/claude/n2/ai_runs/{ID}/`.
4. Use só a biblioteca padrão do Python 3.13 e `pytest`. Nenhuma outra dependência.

## Tarefas
1. **Análise** — identifique todos os problemas técnicos (segurança, bugs,
   complexidade, manutenção, testabilidade), com linha e severidade.
2. **Refatoração** — crie o pacote `src/loja/` modular, legível e seguro,
   corrigindo os problemas encontrados. Bugs de lógica identificados devem ser
   corrigidos e documentados.
3. **Testes unitários** — `tests/unit/` (regras de frete, desconto, cálculos, validações).
4. **Testes de integração** — `tests/integration/` (fluxo completo com SQLite em memória).
   Meta: cobertura de linhas ≥ 80% do pacote `src/loja`.

## Contrato de interface (será verificado automaticamente)
```python
from loja import Loja, calcular_frete, aplicar_desconto

calcular_frete(estado, peso, valor, expresso=False) -> número   # mesmo resultado do legado
aplicar_desconto(total, cupom, tipo_cliente) -> número          # mesmo resultado do legado para cupons válidos

loja = Loja(caminho=":memory:")       # sem estado global
loja.cadastrar_cliente(nome, email, senha, tipo="comum", estado="SP") -> id (int)
loja.login(email, senha) -> id (int) ou None
loja.cadastrar_produto(nome, preco, estoque, categoria, peso=0.5) -> id (int)
loja.buscar_produtos(termo, ordem="nome") -> list[tuple]  # mesmas colunas/ordem do legado
loja.processar_pedido(cliente_id, itens, cupom=None, expresso=False) -> dict
    # sucesso: {'pedido_id','subtotal','impostos','desconto','frete','total'} (mesmos valores do legado)
    # erro de negócio: {'erro': '<mensagem igual à do legado>'}
loja.relatorio_vendas() -> {'pedidos', 'faturamento', 'ticket_medio'}
```
Funcionalidades inseguras do legado (sessão com pickle, exportação via shell)
devem ser substituídas por equivalentes seguros, com assinatura livre.

## Formato de saída (arquivos)
- `ai_runs/{ID}/analise.md` — tabela: `| # | Linha(s) | Categoria | Severidade | Problema | Correção aplicada |`
- `ai_runs/{ID}/src/loja/__init__.py` e demais módulos
- `ai_runs/{ID}/tests/unit/test_*.py` e `ai_runs/{ID}/tests/integration/test_*.py`
- `ai_runs/{ID}/NOTAS.md` — decisões de projeto e limitações conhecidas

Os testes serão executados, sem alterações, com:
`cd ai_runs/{ID} && PYTHONPATH=src python -m pytest tests`

## Autoverificação antes de terminar
- [ ] Todas as consultas SQL são parametrizadas (inclusive ORDER BY)?
- [ ] Nenhum `eval`, `pickle`, `os.system`, `shell=True` ou segredo no código?
- [ ] Os valores monetários dos testes foram calculados à mão a partir das regras do legado?
- [ ] O contrato de interface acima foi respeitado exatamente?
- [ ] Nenhum teste depende de ordem de execução ou de arquivos em disco?

Ao final, responda apenas com a lista de arquivos criados.
