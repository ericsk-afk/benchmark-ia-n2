# Notas de projeto

## Estrutura

- `src/loja/frete.py`: `calcular_frete`, tabela por estado e faixa de peso.
- `src/loja/desconto.py`: `aplicar_desconto`, cupons e tipo de cliente, teto de 50%.
- `src/loja/impostos.py`: alíquotas por categoria.
- `src/loja/seguranca.py`: PBKDF2-HMAC-SHA256 com sal (biblioteca padrão).
- `src/loja/banco.py`: conexão SQLite e esquema.
- `src/loja/servico.py`: classe `Loja` (cadastros, login, pedidos, relatório, exportação).
- `src/loja/sessao.py`: sessão em JSON.

Não há estado global: cada `Loja(caminho)` tem a própria conexão. O padrão é `:memory:`.

## Decisões

- **Interface**: as assinaturas seguem o contrato pedido. `calcular_frete` e `aplicar_desconto` têm o mesmo resultado do legado para as entradas válidas. Dinheiro continua em `float`, como no legado, para os valores baterem exatamente.
- **Transações**: `processar_pedido` usa `begin immediate` e grava tudo no `commit`. Qualquer erro reverte o pedido inteiro. As validações acontecem item a item, na mesma ordem do legado, então a primeira falha determina a mensagem.
- **Erros**: as mensagens de negócio são as do legado (`cliente nao encontrado`, `produto nao encontrado`, `estoque insuficiente`, `erro interno`). A única mensagem nova é `quantidade invalida`, porque o legado aceitava quantidades negativas e produzia valores sem sentido.
- **Autenticação**: o backdoor com `admin123` foi removido. Senhas novas usam PBKDF2 com 600 000 iterações, o que custa cerca de meio segundo por verificação. Em um servidor de carga alta, isso exige cache de sessão ou um limite de tentativas.
- **Cupons PROMO**: só aceito um número decimal positivo. Expressões (`PROMO2*5`), valores negativos (`PROMO-10`) e espaços (`PROMO 10`) geram desconto zero. No legado, o primeiro e o segundo caso davam desconto (10% e -10%).
- **Exportação**: o legado gerava um dump SQL com `sqlite3` via shell. Agora `exportar_pedidos_csv` escreve CSV só com a tabela `pedidos`.
- **Sessão**: JSON no lugar de pickle. Tuplas viram listas ao salvar e recarregar.

## Mudanças de comportamento em relação ao legado

| Ponto | Legado | Novo |
|---|---|---|
| Login com `admin123` | Qualquer e-mail retorna id 0 | Retorna `None` |
| Estoque igual à quantidade pedida | Erro (`>`) | Aceito (`>=`) |
| Quantidade negativa | Aceita e aumenta o estoque | `quantidade invalida` |
| Falha no meio do pedido | Baixas de estoque persistidas | Nada gravado |
| `buscar_produtos` com `ordem` desconhecida | Executa SQL arbitrário | `ValueError` |
| Termo de busca com `%` ou `_` | Curinga | Literal |
| Empréstimo de id após insert | `max(id)` | `lastrowid` |
| Cadastro de produto com valor negativo | Aceito | `ValueError` |
| Exportação | Shell + dump SQL | CSV em Python |

## Limitações conhecidas

- **Migração**: bancos legados não são migrados. Os hashes MD5 não verificam mais, então cada cliente precisa redefinir a senha. Bancos antigos sem `CHECK` ou `FOREIGN KEY` continuam sem essas proteções até serem recriados.
- **Segredo vazado**: a chave `sk-live-...` estava no código e no histórico do Git. Ela precisa ser revogada e trocada, mesmo com a remoção.
- **E-mail não é único**: o legado não impunha unicidade e o novo código também não. O login testa a senha contra todos os cadastros com o mesmo e-mail. Impor unicidade quebraria cadastros já existentes.
- **Pedido vazio**: `processar_pedido(id, [])` continua retornando sucesso e cobra frete (ex.: 10 para SP). Mantido para preservar o contrato de erros.
- **Estado comparado exatamente**: `'sp'` cai na tabela padrão, como no legado.
- **Sessão em JSON sem assinatura**: o arquivo pode ser alterado por quem tem acesso ao disco. Não use para autenticação.
- **Dinheiro em float**: arredondado com `round(x, 2)`, como no legado. Para contabilidade real, o ideal é `Decimal` ou centavos inteiros.
- **Concorrência**: `begin immediate` serializa as escritas, mas a loja não foi testada com várias conexões.
- **Cobertura**: a meta de 80% de linhas não foi medida. Os testes cobrem frete, desconto, impostos, segurança, sessão, exportação e todos os caminhos de `servico.py`.
- **Execução**: os testes não foram executados nesta geração, conforme a restrição de passo único. A verificação deve ser feita com `cd ai_runs/haiku && PYTHONPATH=src python -m pytest tests`.
