"""Gera docs/relatorio_tecnico.pdf a partir dos números em evidencias/ (reprodutível).

Uso: python docs/gerar_relatorio.py   (requer reportlab)
"""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

RAIZ = Path(__file__).resolve().parents[1]
EV = RAIZ / "evidencias"
FONTES = Path("/usr/share/fonts/truetype/dejavu")

try:
    for nome, arq in [
        ("Serif", "DejaVuSerif.ttf"),
        ("Serif-B", "DejaVuSerif-Bold.ttf"),
        ("Serif-I", "DejaVuSerif-Italic.ttf"),
        ("Sans", "DejaVuSans.ttf"),
        ("Sans-B", "DejaVuSans-Bold.ttf"),
    ]:
        pdfmetrics.registerFont(TTFont(nome, str(FONTES / arq)))
    pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-B", italic="Serif-I", boldItalic="Serif-B")
    pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-B", italic="Sans", boldItalic="Sans-B")
    SERIF, SANS, SANS_B = "Serif", "Sans", "Sans-B"
except Exception:  # noqa: BLE001 - fallback para sistemas sem DejaVu
    SERIF, SANS, SANS_B = "Times-Roman", "Helvetica", "Helvetica-Bold"

AZUL = colors.HexColor("#1F3A5F")
CINZA = colors.HexColor("#EEF1F5")

corpo = ParagraphStyle("corpo", fontName=SERIF, fontSize=10.5, leading=14.2, alignment=TA_JUSTIFY, spaceAfter=5)
h1 = ParagraphStyle("h1", fontName=SANS_B, fontSize=12, leading=15, textColor=AZUL, spaceBefore=8, spaceAfter=4)
titulo = ParagraphStyle("t", fontName=SANS_B, fontSize=15, leading=19, alignment=TA_CENTER, textColor=AZUL)
sub = ParagraphStyle(
    "s", fontName=SANS, fontSize=10, leading=13, alignment=TA_CENTER, textColor=colors.HexColor("#444444")
)
cel = ParagraphStyle("cel", fontName=SANS, fontSize=8.6, leading=10.6)
cel_b = ParagraphStyle("celb", parent=cel, fontName=SANS_B)
legenda = ParagraphStyle(
    "leg",
    fontName=SANS,
    fontSize=8.5,
    leading=11,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#444444"),
    spaceAfter=6,
)


def P(t, s=corpo):
    return Paragraph(t, s)


def tabela(linhas, larguras, cabecalho=True):
    dados = [
        [Paragraph(str(c), cel_b if (i == 0 and cabecalho) else cel) for c in linha] for i, linha in enumerate(linhas)
    ]
    t = Table(dados, colWidths=larguras, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), CINZA),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C0CC")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ]
        )
    )
    return t


def diagrama() -> Drawing:
    d = Drawing(17 * cm * 0.86, 6.4 * cm * 0.86)
    d.scale(0.86, 0.86)

    def caixa(x, y, w, h, texto, cor="#DCE6F2"):
        d.add(Rect(x, y, w, h, rx=4, ry=4, fillColor=colors.HexColor(cor), strokeColor=AZUL, strokeWidth=0.8))
        linhas = texto.split("\n")
        for i, lin in enumerate(linhas):
            yy = y + h / 2 + (len(linhas) / 2 - i - 0.75) * 9.5
            d.add(String(x + w / 2, yy, lin, fontName=SANS, fontSize=7.6, textAnchor="middle"))

    def seta(x1, y1, x2, y2):
        d.add(Line(x1, y1, x2, y2, strokeColor=AZUL, strokeWidth=0.9))
        import math

        a = math.atan2(y2 - y1, x2 - x1)
        p1 = (x2 - 6 * math.cos(a - 0.4), y2 - 6 * math.sin(a - 0.4))
        p2 = (x2 - 6 * math.cos(a + 0.4), y2 - 6 * math.sin(a + 0.4))
        d.add(Polygon([x2, y2, *p1, *p2], fillColor=AZUL, strokeColor=AZUL))

    caixa(0, 118, 80, 46, "legacy/loja.py\n164 LOC\n20 débitos", "#F6E3D4")
    caixa(104, 118, 80, 46, "Prompt único\nestruturado\n(contrato)")
    caixa(208, 140, 80, 30, "Claude Haiku")
    caixa(208, 102, 80, 30, "Claude Sonnet")
    caixa(312, 118, 80, 46, "ai_runs/*\nsaídas brutas\n(commit)")
    caixa(410, 104, 72, 74, "avaliar.py\npytest\ncobertura\nruff C901/S\ngolden master", "#E3F0E0")
    caixa(0, 18, 80, 46, "Gabarito\n(oculto das IAs)", "#F6E3D4")
    caixa(176, 18, 112, 46, "Revisão humana\nalucinações\nerros lógicos", "#FFF3C4")
    caixa(330, 18, 152, 46, "src/ + tests/ (final)\n215 testes, cobertura 100%\nevidencias/", "#D4EDDA")
    seta(80, 141, 104, 141)
    seta(184, 141, 208, 155)
    seta(184, 141, 208, 117)
    seta(288, 155, 312, 145)
    seta(288, 117, 312, 137)
    seta(392, 141, 410, 141)
    seta(446, 104, 288, 50)
    seta(80, 41, 176, 41)
    seta(40, 118, 40, 64)
    seta(288, 41, 330, 41)
    d.add(String(44, 88, "define", fontName=SANS, fontSize=7))
    d.add(String(300, 84, "métricas + JSON", fontName=SANS, fontSize=7))
    return d


def main() -> None:
    ia = json.loads((EV / "execucao_ias.json").read_text())
    met = {
        Path(m["alvo"]).parts[1] if m["alvo"].startswith("ai_runs") else m["alvo"]: m
        for m in json.loads((EV / "metricas_comparacao.json").read_text())
    }
    res = {n: json.loads((EV / n / "resumo.json").read_text()) for n in ("haiku", "sonnet", "final")}
    leg, hk, sn = met["legacy/loja.py"], met["haiku"], met["sonnet"]
    th, ts, tf = res["haiku"]["testes"], res["sonnet"]["testes"], res["final"]["testes"]

    def pct(a, b):
        return f"{100 * (b - a) / a:+.0f}%".replace(".", ",")

    s = [
        P("Benchmark de Engenharia de Prompt, Refatoração e Testes Automatizados com IA", titulo),
        Spacer(1, 3),
        P("Relatório Técnico de Engenharia — Avaliação N2, Proposta 2", sub),
        P("Eric Skowronski · Davi Marques · Rodrigo Machado · Luan Silva", sub),
        Spacer(1, 8),
    ]

    s += [
        P("1. Introdução e contextualização", h1),
        P(
            "Assistentes de programação baseados em grandes modelos de linguagem (LLMs) passaram de "
            "autocompletar linhas para executar, como <i>agentes</i>, tarefas inteiras de engenharia: ler código, "
            "propor refatorações e escrever suítes de testes. A promessa é reduzir o custo de manter sistemas "
            "legados. O risco é que o código gerado pareça correto sem ser: alucinações, testes que confirmam o "
            "próprio erro e mudanças silenciosas de comportamento. Este trabalho mede esse trade-off "
            "empiricamente. Construímos um sistema legado de pedidos (Python/SQLite, 164 LOC) com 20 débitos "
            "técnicos intencionais, catalogados antes do experimento, e aplicamos o mesmo prompt a dois modelos "
            "da mesma família e de portes diferentes, <b>Claude Haiku</b> e <b>Claude Sonnet</b>. Cada saída foi "
            "avaliada por testes, cobertura, métricas estáticas, um <i>golden master</i> de equivalência com o "
            "legado e revisão humana. Nenhum código gerado foi tomado como correto sem verificação."
        ),
    ]

    s += [
        P("2. Arquitetura da solução implementada", h1),
        P(
            "A solução tem três partes. (i) <b>Base legada</b> (<font face='%s'>legacy/loja.py</font>): SQL "
            "concatenado, <font face='%s'>eval</font> sobre cupons, <font face='%s'>pickle</font>, "
            "<font face='%s'>os.system</font>, MD5, um <i>backdoor</i> de administrador, estado global, um bug "
            "de limite no estoque e funções com complexidade ciclomática (CC) de até 19. (ii) <b>Pipeline de "
            "benchmark</b>: o prompt estruturado define papel, restrições negativas (ler só o legado e não "
            "executar código), um contrato de interface verificável e um checklist de autoverificação. Os modelos "
            "rodaram como agentes em geração de passo único, e as saídas brutas foram versionadas sem edição. "
            "<font face='%s'>benchmark/avaliar.py</font> executa, para cada alvo, a suíte da própria IA sem "
            "alterações, a cobertura de linhas (medidor próprio com <font face='%s'>sys.monitoring</font>, "
            "PEP 669), as métricas do <font face='%s'>ruff</font> (C901/McCabe e S/flake8-bandit) e o golden "
            "master, com 299 casos de equivalência e 7 de segurança. (iii) <b>Versão final</b> "
            "(<font face='%s'>src/loja</font>): fachada <font face='%s'>Loja</font> sem estado global, regras de "
            "frete, desconto e imposto em tabelas, precificação como função pura, <font face='%s'>scrypt</font> "
            "com salt, consultas parametrizadas com <i>whitelist</i> no ORDER BY e pedidos atômicos "
            "(<font face='%s'>BEGIN IMMEDIATE</font>/ROLLBACK)." % ((SANS,) * 11)
        ),
    ]

    s += [
        KeepTogether(
            [
                P("3. Diagrama do fluxo de dados", h1),
                diagrama(),
                P(
                    "Figura 1 — Fluxo de dados do benchmark: do legado ao prompt, às IAs, à avaliação "
                    "automatizada, à revisão humana e à versão final.",
                    legenda,
                ),
            ]
        )
    ]

    s += [
        P("4. Análise de trade-offs", h1),
        P(
            "<b>Vantagens.</b> As duas IAs reduziram a CC máxima de %d para %d (%s) e a CC média de %s para "
            "%s/%s, zeraram as funções com CC acima de 10 e eliminaram os %d achados de segurança do ruff. Em "
            "4 a 5 minutos produziram suítes com 100%% de cobertura de linhas, trabalho que levaria horas se "
            "feito manualmente. O Sonnet identificou os 20 débitos do gabarito."
            % (
                leg["cc_max"],
                hk["cc_max"],
                pct(leg["cc_max"], hk["cc_max"]),
                str(leg["cc_media"]).replace(".", ","),
                str(hk["cc_media"]).replace(".", ","),
                str(sn["cc_media"]).replace(".", ","),
                leg["seguranca_total"],
            )
        ),
        P(
            "<b>Gargalos de infraestrutura.</b> Os modelos rodam por API, então há latência variável, custo "
            "por token (cerca de 104 a 120 mil tokens por execução) e dependência de rede e de um fornecedor. "
            "Um modelo local (por exemplo, via Ollama e quantização) eliminaria a dependência externa, mas exige "
            "GPU ou muita memória RAM e tende a reduzir a qualidade. O ambiente usado também não tinha acesso ao "
            "PyPI, o que nos obrigou a implementar o medidor de cobertura com a biblioteca padrão."
        ),
        P(
            "<b>Limitações.</b> Foi uma execução por modelo (n = 1), sem medir variância. O gabarito foi escrito "
            "pelo próprio grupo. O sistema é pequeno (164 LOC) e os dois modelos são do mesmo fornecedor. Os "
            "resultados não se generalizam a bases grandes nem a outras linguagens sem replicação."
        ),
        P(
            "<b>Riscos de segurança.</b> O código-fonte é enviado a um serviço externo, o que exige política "
            "de dados para código proprietário. Uma IA pode introduzir vulnerabilidades com aparência segura, e "
            "o defeito transacional do Sonnet mostra como uma correção bem-intencionada cria uma negação de "
            "serviço. Há também risco de <i>prompt injection</i> por comentários no código analisado e de "
            "segredos legados (a <font face='%s'>API_KEY</font>) serem expostos ao modelo." % SANS
        ),
        P(
            "<b>Riscos éticos.</b> Há o risco de atribuir autoria e responsabilidade a código não revisado, de "
            "o time perder competência por confiar demais na ferramenta (<i>automation bias</i>) e de questões "
            'de licença sobre trechos reproduzidos. Métricas como "100% de cobertura" podem passar uma '
            "segurança que não existe para quem decide."
        ),
    ]

    linhas = [
        ["Métrica", "Claude Haiku", "Claude Sonnet"],
        [
            "Tempo (análise + refatoração + testes)",
            f"{ia['haiku']['duracao_s']:.1f} s".replace(".", ","),
            f"{ia['sonnet']['duracao_s']:.1f} s".replace(".", ","),
        ],
        [
            "Tokens consumidos",
            f"{ia['haiku']['tokens']:,}".replace(",", "."),
            f"{ia['sonnet']['tokens']:,}".replace(",", "."),
        ],
        [
            "Taxa de acerto (testes aprovados sem intervenção)",
            f"{th['taxa_acerto']}% ({th['aprovados']}/{th['total']})".replace(".", ",", 1),
            f"{ts['taxa_acerto']}% ({ts['aprovados']}/{ts['total']})".replace(".", ",", 1),
        ],
        [
            "Cobertura de linhas da própria suíte",
            f"{res['haiku']['cobertura_pct']}%".replace(".", ","),
            f"{res['sonnet']['cobertura_pct']}%".replace(".", ","),
        ],
        ["Alucinações / informações incorretas", "3", "4"],
        ["Erros lógicos no código (revisão humana)", "1", "2 (1 grave)"],
        ["Débitos do gabarito detectados", "18/20 (90%)", "20/20 (100%)"],
        [
            "CC máxima / média (legado: 19 / 4,42)",
            f"{hk['cc_max']} / {hk['cc_media']}".replace(".", ","),
            f"{sn['cc_max']} / {sn['cc_media']}".replace(".", ","),
        ],
        ["Achados ruff S (legado: 13)", str(hk["seguranca_total"]), f"{sn['seguranca_total']} (falso positivo)"],
        [
            "Golden master: equivalência / segurança",
            f"{res['haiku']['equivalencia']} / {res['haiku']['seguranca_golden']}",
            f"{res['sonnet']['equivalencia']} / {res['sonnet']['seguranca_golden']}",
        ],
    ]
    s += [
        KeepTogether(
            [
                P("5. Comparação entre as abordagens de IA", h1),
                tabela(linhas, [7.6 * cm, 4.4 * cm, 4.4 * cm]),
                P(
                    "Tabela 1 — Matriz comparativa. Todos os valores foram medidos; os arquivos de "
                    "origem estão em <font face='%s'>evidencias/</font>." % SANS,
                    legenda,
                ),
            ]
        ),
        P(
            "O Haiku foi 16%% mais rápido, mas consumiu 15%% mais tokens e entregou %d testes contra %d do "
            "Sonnet. Um dos testes do Haiku falhou porque a própria IA calculou errado o resultado esperado: a "
            'busca por "o" também retorna "Arroz". O Sonnet foi mais completo e teve 100%% dos testes '
            "aprovados, mas cometeu o defeito mais grave do benchmark: tratava apenas "
            "<font face='%s'>sqlite3.Error</font>, de modo que qualquer outra exceção deixava a transação aberta "
            "e travava todos os pedidos seguintes. Esse defeito passou pelos 210 testes do próprio Sonnet, por "
            "100%% de cobertura e pelos 299 casos do golden master. Só a revisão humana o encontrou. As "
            "alucinações dos dois modelos ficaram no texto de análise: estimativas erradas de CC, uma "
            "vulnerabilidade inexistente de enumeração por tempo atribuída ao legado e uma afirmação falsa sobre "
            "o comportamento de <font face='%s'>eval</font>. Nenhum dos dois inventou API ou função inexistente."
            % (th["total"], ts["total"], SANS, SANS)
        ),
        P(
            "A versão final adota o Sonnet como base, com três correções humanas registradas em commits "
            "separados. Resultado: %d testes (%d aprovados), cobertura de %s%% e golden master %s / %s."
            % (
                tf["total"],
                tf["aprovados"],
                str(res["final"]["cobertura_pct"]).replace(".", ","),
                res["final"]["equivalencia"],
                res["final"]["seguranca_golden"],
            )
        ),
    ]

    s += [
        P("6. Conclusões do grupo", h1),
        P(
            "As IAs avaliadas são eficazes para o trabalho mecânico da refatoração (decompor funções, "
            "parametrizar SQL, substituir primitivas inseguras) e para gerar testes em volume, com ganhos "
            "objetivos de complexidade e segurança. O modelo maior trouxe análise e suíte mais completas, mas não "
            "menos erros graves. A validação não pode depender apenas dos testes gerados pela mesma IA, porque "
            "eles herdam os pontos cegos do código. Os controles negativos confirmaram isso também para o nosso "
            "próprio pipeline: uma mutação revelou que o golden master aceitava um <i>backdoor</i> que devolvia o "
            "id 0, já que <font face='%s'>0 in (None, False)</font> é verdadeiro em Python. Verificar o "
            "verificador faz parte do método." % SANS
        ),
    ]

    s += [
        P("7. Lições aprendidas sobre a prontidão da tecnologia para o mercado", h1),
        P(
            "(i) A tecnologia está pronta como <b>copiloto supervisionado</b>, não como substituta da revisão: "
            "o ganho de produtividade é real, mas cada saída exigiu reprodução e análise humana. (ii) Prompts com "
            "contrato de interface explícito tornam a saída verificável por máquina; sem eles, o golden master "
            "seria inviável. (iii) Cobertura alta é necessária, mas não suficiente; a equivalência com o legado "
            "e os testes de propriedades e de falhas são o que separa o código que parece correto do código "
            "correto. (iv) Métricas devem ser medidas por ferramenta, nunca aceitas da IA. (v) Para adoção em "
            "empresas, ainda faltam governança de dados do código enviado, rastreabilidade (separar no Git o que "
            "a IA gerou do que o humano corrigiu, como fizemos) e avaliação com repetições para estimar a "
            "variância entre execuções."
        ),
    ]

    doc = SimpleDocTemplate(
        str(RAIZ / "docs" / "relatorio_tecnico.pdf"),
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Relatório Técnico — Benchmark de IA (N2)",
        author="Eric Skowronski, Davi Marques, Rodrigo Machado, Luan Silva",
    )

    def rodape(c, d):
        c.saveState()
        c.setFont(SANS, 8)
        c.setFillColor(colors.HexColor("#666666"))
        c.drawRightString(A4[0] - 2.2 * cm, 1.2 * cm, f"{d.page}")
        c.drawString(2.2 * cm, 1.2 * cm, "Avaliação N2 — Benchmark de IA na engenharia de software")
        c.restoreState()

    doc.build(s, onFirstPage=rodape, onLaterPages=rodape)


if __name__ == "__main__":
    main()
