# Gabarito de débitos técnicos intencionais (`legacy/loja.py`)

Mantido fora do alcance das IAs durante a execução do benchmark; usado para
medir a **taxa de detecção** (recall) de cada modelo.

| ID | Categoria | Severidade | Linhas | Débito |
|---|---|---|---|---|
| D01 | Segurança | Crítica | 25, 32, 41, 47, 119, 126, 141, 151 | SQL injection por concatenação/`%` em consultas |
| D02 | Segurança | Crítica | 47 | SQL injection no `ORDER BY` (parâmetro `ordem`) — não resolvível com placeholders |
| D03 | Segurança | Crítica | 105 | `eval()` sobre o código do cupom (execução remota de código) |
| D04 | Segurança | Alta | 24, 31 | Senha com MD5 sem salt |
| D05 | Segurança | Alta | 7–8 | Credenciais/segredos hardcoded (`SENHA_ADMIN`, `API_KEY`) |
| D06 | Segurança | Crítica | 35–36 | Backdoor: qualquer e-mail + `admin123` autentica como id 0 |
| D07 | Segurança | Alta | 183–186 | Desserialização insegura com `pickle` |
| D08 | Segurança | Crítica | 191 | Injeção de comando via `os.system` |
| D09 | Bug | Alta | 129 | `p[3] > it[1]` impede comprar exatamente o estoque disponível (deveria ser `>=`) |
| D10 | Bug/Consistência | Alta | 117–159 | Pedido não atômico: estoque baixado antes de validar todos os itens, sem rollback |
| D11 | Manutenção | Média | 6, 14 | Estado global (`DB`) e acoplamento ao módulo |
| D12 | Complexidade | Média | 50–93 | `calcular_frete` com CC 19 e tabela duplicada em `if` aninhados |
| D13 | Complexidade | Média | 117–159 | `processar_pedido` com CC 11 e múltiplas responsabilidades |
| D14 | Robustez | Média | 106, 158 | `except:` genérico silencia erros (inclusive bugs) |
| D15 | Correção | Média | 117 | Argumento padrão mutável (`itens=[]`) |
| D16 | Correção | Média | — | `float` para valores monetários (erros de arredondamento) |
| D17 | Manutenção | Baixa | 9, 154–155 | `log` global sem limite e `print` no lugar de `logging` |
| D18 | Manutenção | Baixa | vários | Números mágicos (alíquotas, faixas, cupons) e índices de tupla (`p[3]`, `cli[4]`) |
| D19 | Manutenção | Baixa | 178, 184 | Arquivos abertos sem `with` (vazamento de recurso em exceção) |
| D20 | Testabilidade | Alta | — | Ausência total de testes automatizados |
