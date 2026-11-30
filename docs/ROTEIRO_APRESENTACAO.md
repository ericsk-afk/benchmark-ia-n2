# Roteiro da apresentação — 15 minutos

| # | Tempo | Slide | Quem | Fala (objetiva) |
|---|---|---|---|---|
| 1 | 0:00–0:45 | Capa | Eric | "Testamos se IA consegue refatorar e testar código legado sem quebrar nada, e medimos onde ela erra." |
| 2 | 0:45–2:00 | Problema | Eric | "Código legado sem testes é caro de mudar. As IAs prometem acelerar esse trabalho, mas código gerado pode parecer correto sem estar. Nosso eixo: confiabilidade." |
| 3 | 2:00–3:00 | Objetivo e método | Eric | "Mesmo prompt, dois modelos de portes diferentes: Claude Haiku e Claude Sonnet. Medimos tempo, taxa de acerto, alucinações e complexidade. Toda alteração foi validada." |
| 4 | 3:00–4:15 | O legado | Davi | "164 linhas com 20 débitos intencionais: SQL injection, `eval` em cupom, `pickle`, `os.system`, MD5, backdoor e um bug de estoque. Listamos os débitos num gabarito antes de rodar as IAs." |
| 5 | 4:15–5:30 | Engenharia de prompt + tecnologias | Davi | "O prompt define papel, restrições negativas, contrato de interface e checklist. Ferramentas: pytest, ruff para complexidade e segurança, e um medidor de cobertura com `sys.monitoring`." |
| 6 | 5:30–6:30 | Arquitetura / fluxo | Davi | "Legado, prompt, IAs, saídas brutas no Git, avaliação automática, revisão humana e versão final." |
| 7 | 6:30–9:30 | **Demo ao vivo** | Rodrigo | Executar os comandos abaixo e comentar cada saída. |
| 8 | 9:30–11:00 | Matriz comparativa | Rodrigo | "Haiku foi 16% mais rápido, Sonnet acertou 100% dos testes e encontrou os 20 débitos. Os dois reduziram a CC máxima de 19 para 7." |
| 9 | 11:00–12:15 | O que a IA errou | Luan | "O Sonnet passou em 210 testes com 100% de cobertura e ainda tinha um defeito que travava a loja depois de qualquer exceção. Só a revisão humana pegou. O Haiku escreveu um teste com o resultado esperado errado." |
| 10 | 12:15–13:15 | Testes e cobertura final | Luan | "Versão final: 215 testes, 100% de cobertura, 299/299 equivalência com o legado, 7/7 segurança, zero achados do ruff." |
| 11 | 13:15–14:15 | Análise crítica + conclusão | Luan | "A IA está pronta como copiloto supervisionado. Cobertura alta não basta: equivalência e revisão humana são o que garantem correção. Até o nosso verificador tinha um bug, encontrado com mutação." |
| 12 | 14:15–15:00 | Perguntas | Todos | — |

## Comandos da demonstração (slide 7)

```bash
# 1. O legado é vulnerável (SQL injection e eval)
PYTHONPATH=legacy python -c "import loja as L; L.conectar(':memory:'); L.cadastrar_cliente('Ana','ana@x.com','s1'); print('login SQLi ->', L.login(\"x' OR '1'='1' --\",'qualquer')); print('eval ->', L.aplicar_desconto(100, \"PROMO__import__('os').getpid()\", 'comum'))"

# 2. Suíte final + cobertura (mínimo 80%)
python tools/cobertura.py --fonte src/loja --min 80 -- -q

# 3. Benchmark das IAs (saídas brutas, sem edição)
python benchmark/avaliar.py ai_runs/haiku ai_runs/sonnet .

# 4. Defeito encontrado pela revisão humana (saída bruta do Sonnet)
PYTHONPATH=ai_runs/sonnet/src python -c "from loja import Loja; l=Loja(); c=l.cadastrar_cliente('Ana','ana@x.com','s3nh@forte'); p=l.cadastrar_produto('Livro',10.0,5,'livro')
try: l.processar_pedido(c,[(p,1)],cupom=123)
except Exception as e: print('1º:', e)
try: l.processar_pedido(c,[(p,1)])
except Exception as e: print('2º (pedido válido):', e)"

# 5. Mesmo cenário na versão final
PYTHONPATH=src python -c "from loja import Loja; l=Loja(); c=l.cadastrar_cliente('Ana','ana@x.com','s3nh@forte'); p=l.cadastrar_produto('Livro',10.0,5,'livro'); print(l.processar_pedido(c,[(p,1)],cupom=123)); print(l.processar_pedido(c,[(p,1)]))"
```

**Plano B** (sem rede ou projetor): as saídas já gravadas estão em `evidencias/tabela_avaliacao.txt`, `evidencias/final/pytest_saida.txt` e `evidencias/controles/controles_negativos.txt`.
