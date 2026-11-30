# Analise tecnica de `legacy/loja.py`

Severidades: Critica, Alta, Media, Baixa. Linhas referem-se ao arquivo legado.

| # | Linha(s) | Categoria | Severidade | Problema | Correção aplicada |
|---|----------|-----------|------------|----------|-------------------|
| 1 | 32 | Seguranca (OWASP A03 Injection) | Critica | `login` concatena e-mail na SQL: bypass de autenticacao (`' OR '1'='1' --`). | Consulta parametrizada (`WHERE email = ?`) em `Loja.login`. |
| 2 | 25 | Seguranca (SQL Injection) | Critica | `cadastrar_cliente` monta INSERT com `%` de strings. | INSERT parametrizado. |
| 3 | 41 | Seguranca (SQL Injection) | Critica | `cadastrar_produto` interpola nome, categoria, preco, estoque e peso (numeros tambem injetaveis). | INSERT parametrizado + validacao de tipos/faixas (`validacao.py`) + CHECK no esquema. |
| 4 | 47 | Seguranca (SQL Injection) | Critica | `buscar_produtos` concatena `termo` no LIKE e `ordem` no ORDER BY (ORDER BY nao aceita parametros). | LIKE parametrizado com escape de `% _ \`; ORDER BY por whitelist (coluna + asc/desc) em `_montar_ordem`. |
| 5 | 119, 126, 141, 151 | Seguranca (SQL Injection) | Alta | `processar_pedido` concatena `cliente_id`, id do produto e quantidade em SELECT/UPDATE/INSERT. | Todas as consultas parametrizadas. |
| 6 | 105 | Seguranca (RCE) | Critica | `eval(cupom[5:])` executa codigo arbitrario informado no cupom. | Sufixo validado por regex `[0-9]+(\.[0-9]+)?` e convertido com `float`; qualquer outra coisa => desconto de cupom 0. |
| 7 | 35-36, 7 | Seguranca (auth quebrada / credencial fixa) | Critica | Backdoor: a senha `admin123` autentica qualquer e-mail e devolve id 0; segredo hardcoded. | Backdoor e constante removidos. |
| 8 | 8 | Seguranca (segredo no codigo) | Alta | `API_KEY` hardcoded no fonte. | Removida (nao usada); segredos devem vir de ambiente. |
| 9 | 24, 31 | Seguranca (criptografia fraca) | Alta | Senhas com MD5 sem salt (rainbow tables, comparacao nao constante). | `scrypt` (stdlib) com salt aleatorio, formato versionado e `hmac.compare_digest` (`seguranca.py`). |
| 10 | 177-187 | Seguranca (desserializacao insegura) | Critica | `pickle.load` de arquivo controlavel => execucao de codigo; arquivos sem `with`. | Removido. Substituto: `criar_sessao/validar_sessao/encerrar_sessao` com token aleatorio (`secrets`), hash SHA-256 no banco e expiracao. |
| 11 | 190-192 | Seguranca (command injection) | Critica | `os.system` com `destino` concatenado e dependencia do binario `sqlite3`. | Removido. Substituto: `exportar_pedidos_csv(destino)` com modulo `csv`, sem shell. |
| 12 | 129 | Bug de logica | Alta | `p[3] > it[1]` exige estoque estritamente maior: nao e possivel comprar todo o estoque. | `estoque < quantidade` => erro; igualdade permitida. Documentado em NOTAS.md. |
| 13 | 125-143, 152 | Bug de logica / integridade | Alta | Estoque e baixado item a item; erro no 2o item retorna sem rollback e a transacao aberta e confirmada pelo proximo `commit` (baixa fantasma). | Transacao `BEGIN IMMEDIATE ... COMMIT/ROLLBACK`: pedido atomico. |
| 14 | 125-141 | Bug de logica / validacao | Alta | Quantidade negativa ou zero: subtotal negativo, estoque aumenta, pedido com total absurdo. | `validar_item` rejeita (`quantidade invalida` / `item invalido`). |
| 15 | 117, 125 | Bug de logica / manutencao | Media | `itens=[]` (default mutavel) e lista vazia geram pedido sem itens, cobrando apenas frete. | Default `None`; lista vazia => `pedido vazio`. |
| 16 | 27, 43, 153 | Bug (concorrencia) | Media | `select max(id)` apos insert pode devolver id de outra insercao. | `cursor.lastrowid`. |
| 17 | 158-159 | Manutencao / observabilidade | Media | `except:` nu engole qualquer erro (inclusive KeyboardInterrupt) e devolve "erro interno" sem rastro. | Excecoes especificas; `sqlite3.Error` => rollback + `logging.exception` + mesma mensagem ao chamador. |
| 18 | 107 | Manutencao | Baixa | `except:` nu ao redor do eval. | Eliminado junto com o eval. |
| 19 | 6, 9, 14, 154 | Arquitetura / testabilidade | Alta | Estado global (`DB`, `log`); `log` cresce sem limite; impossivel instanciar duas lojas ou testar isoladamente. | Classe `Loja` com conexao propria; `logging` padrao. |
| 20 | 155 | Manutencao | Baixa | `print` em codigo de dominio. | Removido (log via `logging`). |
| 21 | 16-18 | Modelagem de dados | Media | Sem NOT NULL, UNIQUE (e-mails duplicados tornam o login ambiguo), CHECK nem FK; sem indice de e-mail. | Esquema com NOT NULL, `email UNIQUE`, CHECKs e FKs (`PRAGMA foreign_keys=ON`). |
| 22 | 23-27 | Validacao | Media | Sem validacao de e-mail, tipo (`comum/vip/funcionario`) ou UF; dados invalidos caem silenciosamente em regras padrao. | `validacao.py`; `ErroValidacao` (subclasse de `ValueError`); e-mail normalizado em minusculas. |
| 23 | 50-93 | Complexidade ciclomatica | Media | `calcular_frete`: CC ~ 17, cinco blocos if/elif quase identicos (numeros magicos duplicados). | Tabelas de tarifa por regiao + funcao unica de faixa de peso (`frete.py`); comportamento identico. |
| 24 | 96-114 | Complexidade / legibilidade | Baixa | `aplicar_desconto` com `!= None`, ifs aninhados e constantes magicas. | Separado em `_desconto_cupom` + tabela de descontos por tipo; `min()` para o teto. |
| 25 | 117-159 | Complexidade / SRP | Alta | `processar_pedido` mistura acesso a dados, impostos, frete, desconto, I/O e log (CC ~ 14). | Divisao: `precificacao.calcular_totais` (pura), `impostos`, `desconto`, `frete`, e `Loja._executar_pedido`. |
| 26 | 133-140 | Manutencao | Baixa | Aliquotas magicas em cadeia if/elif; `+ 0` redundante. | Dicionario `ALIQUOTAS` em `impostos.py`. |
| 27 | 119-145 | Manutencao | Media | `select *` com indices posicionais (`p[3]`, `cli[5]`) fragil a mudancas de esquema. | Colunas nomeadas explicitamente nas consultas. |
| 28 | 146-148 | Regra dispersa | Baixa | Regra de FRETEGRATIS dividida entre `aplicar_desconto` e `processar_pedido`. | Centralizada em `calcular_totais` (regra preservada). |
| 29 | 162-174 | Desempenho / legibilidade | Baixa | Relatorio carrega todos os pedidos e itera duas vezes para contar e somar. | `COUNT(*)` e `SUM(total)` em SQL. |
| 30 | 151 | Manutencao / testabilidade | Baixa | Data via `time.strftime` embutido, impossivel de controlar em testes. | Relogio injetavel (`Loja(relogio=...)`). |
| 31 | 12-20 | Operacao | Media | `conectar` sem fechamento, sem modo transacional definido. | `Loja.fechar()` e context manager; modo autocommit com transacoes explicitas. |
| 32 | todo | Testabilidade | Alta | Nenhum teste automatizado. | Suites `tests/unit` e `tests/integration`. |
| 33 | 129-130, 149 | Precisao numerica | Baixa | Valores monetarios em `float`/`REAL`. | Mantido para preservar valores identicos ao legado; arredondamento a 2 casas nas saidas (limitacao documentada). |
| 34 | 36 | Autenticacao | Media | Login diferencia "usuario inexistente" de "senha errada" por tempo (enumeracao). | Verificacao descartavel de mesmo custo quando o e-mail nao existe. |
