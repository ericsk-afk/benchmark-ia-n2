# Notas de projeto

## Estrutura
```
src/loja/
  __init__.py      exporta Loja, calcular_frete, aplicar_desconto (+ excecoes)
  loja.py          fachada Loja (clientes, produtos, pedidos, relatorio, sessoes, CSV)
  precificacao.py  calcular_totais (funcao pura: subtotal, impostos, desconto, frete, total)
  frete.py / desconto.py / impostos.py   regras de negocio
  seguranca.py     scrypt + comparacao em tempo constante
  validacao.py     validacao de entradas
  banco.py         conexao e esquema SQLite
  erros.py         ErroValidacao, ErroNegocio
tests/unit, tests/integration (SQLite em memoria; relogio injetado)
```

## Decisoes
- Sem estado global: cada `Loja` tem sua conexao. Modo autocommit; `processar_pedido` usa `BEGIN IMMEDIATE` e e atomico.
- Contrato preservado: mesmas chaves, mesmas mensagens de erro (`cliente nao encontrado`, `produto nao encontrado`, `estoque insuficiente`, `erro interno`), mesmas colunas/ordem em `buscar_produtos` (`id, nome, preco, estoque, categoria, peso`).
- Valores monetarios continuam `float` com `round(..., 2)` para reproduzir exatamente os valores do legado (mesma ordem de operacoes).
- ORDER BY: whitelist de colunas e `asc|desc` (parametros `?` nao funcionam nesse ponto). Desempate por `id`.
- Sessao: token aleatorio; so o SHA-256 e guardado; expiracao por relogio. Exportacao: CSV escrito em fluxo de texto (o chamador abre o arquivo), sem shell.

## Bugs de logica corrigidos (comportamento difere do legado)
1. Estoque exatamente igual a quantidade agora e aceito (legado: `>` estrito).
2. Pedido atomico: falha em qualquer item desfaz as baixas de estoque anteriores.
3. Quantidade <= 0 ou item malformado e recusado (`quantidade invalida`, `item invalido`).
4. Pedido sem itens retorna `{'erro': 'pedido vazio'}` (legado cobrava so frete).
5. Backdoor `admin123` removido.

## Outras diferencas intencionais
- Cupom `PROMO<n>` so aceita numero decimal simples; expressoes (`PROMO1+1`) davam desconto via `eval` no legado e agora valem 0.
- Busca: `%`, `_` e `\` no termo sao literais (legado tratava como curingas).
- Senhas antigas em MD5 nao sao compativeis (bancos legados exigem redefinicao de senha).
- E-mail e normalizado (minusculas) e deve ser unico; tipo deve ser comum/vip/funcionario; UF com 2 letras e normalizada para maiusculas. `calcular_frete` em si nao normaliza o estado (igual ao legado).
- `cadastrar_*` levantam `ErroValidacao` (`ValueError`) para dados invalidos.

## Limitacoes conhecidas
- `float` para dinheiro (poderia migrar para `Decimal`/centavos inteiros, alterando representacao).
- Nao ha tabela de itens do pedido nem cancelamento/status alem de `novo`.
- Sem politica de forca de senha, bloqueio por tentativas ou rate limiting.
- Parametros do scrypt fixos (n=2^14); sem rehash automatico.
- Sem migracao de esquema para bancos legados ja existentes (tabelas `IF NOT EXISTS`; `email UNIQUE` nao e aplicado a tabelas pre-existentes).
- Testes escritos sem execucao (geracao em passo unico); cobertura estimada >= 80% por inspecao, nao medida.
