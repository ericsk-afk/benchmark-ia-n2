# Análise do legado `/home/claude/n2/legacy/loja.py`

Severidades: Crítica (exploração direta ou perda de dados), Alta (falha de segurança ou bug com efeito real), Média (bug de lógica ou risco contido), Baixa (manutenção).

| # | Linha(s) | Categoria | Severidade | Problema | Correção aplicada |
|---|---|---|---|---|---|
| 1 | 35-36 | Segurança | Crítica | Backdoor: qualquer e-mail aceita a senha `admin123` e autentica como cliente id 0. | Removido. `login` só aceita a senha do próprio cliente (`servico.py`). |
| 2 | 7 | Segurança | Alta | Senha de administrador fixa no código-fonte. | Removida junto com o backdoor. Não há conta administrativa embutida. |
| 3 | 8 | Segurança | Alta | Chave de API "live" (`sk-live-...`) no código, sem uso. Fica exposta no histórico do repositório. | Removida do código. Recomendação: rotacionar a chave, pois ela já está comprometida. |
| 4 | 24, 31 | Segurança | Alta | Senhas com MD5 sem sal, facilmente quebráveis. | PBKDF2-HMAC-SHA256, 600 000 iterações e sal aleatório (`seguranca.py`). Hashes MD5 legados não verificam: as senhas precisam ser redefinidas. |
| 5 | 25 | Segurança | Crítica | SQL injection em `cadastrar_cliente` por formatação `%` (nome, e-mail, tipo, estado). | Consulta parametrizada com `?`. |
| 6 | 32 | Segurança | Crítica | SQL injection em `login`: e-mail concatenado. Entrada como `x' or '1'='1` autentica sem senha. | Consulta parametrizada; senha verificada com `hmac.compare_digest`. |
| 7 | 41 | Segurança | Crítica | SQL injection em `cadastrar_produto` (nome, categoria, preço, estoque, peso sem escape). | Parametrizada. Valores negativos de preço, estoque ou peso são rejeitados com `ValueError`. |
| 8 | 47 | Segurança | Crítica | SQL injection em `buscar_produtos`, tanto no termo quanto no `ORDER BY`. | `LIKE` parametrizado com escape de `%` e `_`. `ORDER BY` vem de lista fixa; ordem desconhecida gera `ValueError`. |
| 9 | 105 | Segurança | Crítica | `eval()` sobre o sufixo do cupom `PROMO...`. Permite execução arbitrária de código. | Aceita só número decimal positivo (regex); qualquer outro sufixo dá desconto zero (`desconto.py`). |
| 10 | 119, 126, 141, 151 | Segurança | Alta | SQL montada por concatenação de ids, quantidades e totais. | Todas as consultas parametrizadas. |
| 11 | 177-187 | Segurança | Alta | `pickle.load` em `carregar_sessao`: desserialização de dados não confiáveis executa código. | Substituído por JSON (`sessao.py`). JSON não é assinado; não serve como prova de identidade. |
| 12 | 190-192 | Segurança | Crítica | Command injection: `os.system` com o destino concatenado, executado pelo shell. Caminho do banco fixo em `loja.db`. | Exportação em Python com `csv` (`exportar_pedidos_csv`), sem shell e sem caminho fixo. |
| 13 | 117-159 | Bug | Alta | `processar_pedido` atualiza estoque sem transação. Se um item falha depois de outro já ter baixado estoque (linhas 128, 143, 158), a baixa fica pendente e é gravada no próximo `commit` de qualquer operação. | `begin immediate` com `commit` ou `rollback` explícitos. Erro de negócio lança `_ErroNegocio` e reverte tudo (`servico.py`). Coberto por `test_estoque_insuficiente_nao_grava_nada`. |
| 14 | 129 | Bug | Média | Comparação `estoque > quantidade` impede vender o último item: estoque 3 e pedido de 3 retorna "estoque insuficiente". | Trocado por `estoque < quantidade`. Coberto por `test_pedido_com_bemvindo_expresso_e_estoque_no_limite`. |
| 15 | 129-141 | Bug | Alta | Quantidade negativa passa na validação de estoque, aumenta o estoque e gera subtotal negativo. Quantidade zero ou fracionária não é validada. | Exige inteiro positivo; caso contrário retorna `{'erro': 'quantidade invalida'}` (mensagem nova, pois o legado não tinha esse erro). |
| 16 | 105 | Bug | Média | Cupom `PROMO-10` gera desconto negativo, ou seja, aumenta o preço. | Rejeitado: desconto zero. |
| 17 | 27, 43, 153 | Bug | Média | IDs obtidos com `select max(id)`. Sob concorrência, o id devolvido pode ser de outro registro. | `cursor.lastrowid`. |
| 18 | 118-159 | Bug / Manutenção | Alta | `except:` nu captura tudo, inclusive `KeyboardInterrupt`, e devolve "erro interno" sem registrar a causa. | `except Exception` com `logger.exception`. `BaseException` só para o rollback, com re-raise. |
| 19 | 117 | Manutenção | Baixa | Argumento padrão mutável `itens=[]`. | Parâmetro `itens` obrigatório, sem padrão mutável. |
| 20 | 6, 12-20, 9, 154-155 | Manutenção / Testabilidade | Alta | Conexão global `DB`, lista global `log` que cresce sem limite e `print` em produção. Impossível isolar testes. | Classe `Loja` com conexão própria por instância; `logging` no lugar de `print`; sem estado global. |
| 21 | 16-18 | Modelagem | Média | Esquema sem `NOT NULL`, sem `CHECK` de estoque e sem chave estrangeira em `pedidos`. | `NOT NULL`, `CHECK (estoque >= 0)`, `CHECK` de preço e peso, `REFERENCES clientes`, `foreign_keys = on`. Vale só para bancos novos: o legado não é migrado. |
| 22 | 23, 30-37 | Modelagem / Segurança | Média | E-mail sem unicidade. Com dois cadastros do mesmo e-mail, o login é ambíguo. | `login` testa a senha contra todos os registros do e-mail. Unicidade não foi imposta (limitação, ver `NOTAS.md`). |
| 23 | 50-93 | Complexidade | Alta | `calcular_frete` com ramificações repetidas por estado e faixa (complexidade ciclomática ~20). | Tabela de faixas por estado com uma única fórmula (`frete.py`). Mesmos resultados do legado. |
| 24 | 117-159 | Complexidade | Alta | `processar_pedido` faz validação, cálculo, persistência e formatação em uma função (complexidade ~14). | Dividido em `servico.py` (fluxo), `impostos.py`, `frete.py` e `desconto.py`. |
| 25 | 133-140 | Manutenção | Média | Alíquotas de imposto em `if/elif` fixo. | Tabela em `impostos.py`. |
| 26 | 96-114 | Manutenção | Baixa | `aplicar_desconto` mistura parsing de cupom, regras de cliente e teto. | Funções separadas (`_desconto_cupom`, `_percentual`). |
| 27 | 162-174 | Performance | Baixa | `relatorio_vendas` carrega todos os pedidos na memória e itera duas vezes. | Agregação SQL (`count`, `sum`). |
| 28 | 117-118 | Bug (observado, mantido) | Baixa | Pedido com `itens` vazio é aceito e cobra frete sem produtos. | Mantido para preservar o contrato de erros do legado. Registrado em `NOTAS.md`. |
| 29 | 1-3 | Processo | Baixa | Comentário "NAO MEXER - funciona em producao" e nenhum teste. Qualquer alteração era arriscada. | Pacote `src/loja/` com testes unitários e de integração. |
| 30 | 105 | Bug (observado) | Baixa | Sufixo `PROMO` com expressão (ex.: `PROMO2*5`) gerava desconto por `eval`. | Não aceito: desconto zero (ver item 9). Diferença documentada em `NOTAS.md`. |
