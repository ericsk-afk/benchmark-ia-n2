# -*- coding: utf-8 -*-
# loja.py - sistema de pedidos da loja (versao 2014)
# NAO MEXER - funciona em producao
import sqlite3, hashlib, os, pickle, time

DB = None
SENHA_ADMIN = "admin123"
API_KEY = "sk-live-9f8e7d6c5b4a3210"
log = []


def conectar(caminho='loja.db'):
    global DB
    DB = sqlite3.connect(caminho)
    c = DB.cursor()
    c.execute("create table if not exists clientes (id integer primary key, nome text, email text, senha text, tipo text, estado text)")
    c.execute("create table if not exists produtos (id integer primary key, nome text, preco real, estoque integer, categoria text, peso real)")
    c.execute("create table if not exists pedidos (id integer primary key, cliente_id integer, total real, status text, data text)")
    DB.commit()
    return DB


def cadastrar_cliente(nome, email, senha, tipo='comum', estado='SP'):
    h = hashlib.md5(senha.encode()).hexdigest()
    DB.execute("insert into clientes (nome,email,senha,tipo,estado) values ('%s','%s','%s','%s','%s')" % (nome, email, h, tipo, estado))
    DB.commit()
    return DB.execute("select max(id) from clientes").fetchone()[0]


def login(email, senha):
    h = hashlib.md5(senha.encode()).hexdigest()
    r = DB.execute("select * from clientes where email = '" + email + "' and senha = '" + h + "'").fetchone()
    if r:
        return r[0]
    if senha == SENHA_ADMIN:
        return 0
    return None


def cadastrar_produto(nome, preco, estoque, categoria, peso=0.5):
    DB.execute("insert into produtos (nome,preco,estoque,categoria,peso) values ('%s',%s,%s,'%s',%s)" % (nome, preco, estoque, categoria, peso))
    DB.commit()
    return DB.execute("select max(id) from produtos").fetchone()[0]


def buscar_produtos(termo, ordem='nome'):
    return DB.execute("select * from produtos where nome like '%" + termo + "%' order by " + ordem).fetchall()


def calcular_frete(estado, peso, valor, expresso=False):
    if estado == 'SP':
        if peso <= 1:
            f = 10
        elif peso <= 5:
            f = 15
        else:
            f = 15 + (peso - 5) * 2
    elif estado in ['RJ', 'MG', 'ES']:
        if peso <= 1:
            f = 15
        elif peso <= 5:
            f = 22
        else:
            f = 22 + (peso - 5) * 3
    elif estado in ['RS', 'SC', 'PR']:
        if peso <= 1:
            f = 18
        elif peso <= 5:
            f = 25
        else:
            f = 25 + (peso - 5) * 3
    elif estado in ['AM', 'PA', 'RR', 'AP', 'AC', 'RO', 'TO']:
        if peso <= 1:
            f = 30
        elif peso <= 5:
            f = 45
        else:
            f = 45 + (peso - 5) * 5
    else:
        if peso <= 1:
            f = 20
        elif peso <= 5:
            f = 30
        else:
            f = 30 + (peso - 5) * 4
    if expresso:
        f = f * 1.5
    if valor > 300:
        if estado == 'SP':
            f = 0
        elif estado not in ['AM', 'PA', 'RR', 'AP', 'AC', 'RO', 'TO']:
            f = f / 2
    return f


def aplicar_desconto(total, cupom, tipo_cliente):
    d = 0
    if cupom != None and cupom != '':
        if cupom == 'BEMVINDO10':
            d = total * 0.10
        elif cupom == 'FRETEGRATIS':
            d = 0
        elif cupom.startswith('PROMO'):
            try:
                d = total * eval(cupom[5:]) / 100
            except:
                d = 0
    if tipo_cliente == 'vip':
        d = d + total * 0.05
    elif tipo_cliente == 'funcionario':
        d = d + total * 0.20
    if d > total * 0.5:
        d = total * 0.5
    return d


def processar_pedido(cliente_id, itens=[], cupom=None, expresso=False):
    try:
        cli = DB.execute("select * from clientes where id = " + str(cliente_id)).fetchone()
        if cli == None:
            return {'erro': 'cliente nao encontrado'}
        subtotal = 0
        impostos = 0
        peso = 0
        for it in itens:
            p = DB.execute("select * from produtos where id = " + str(it[0])).fetchone()
            if p == None:
                return {'erro': 'produto nao encontrado'}
            if p[3] > it[1]:
                valor = p[2] * it[1]
                subtotal = subtotal + valor
                peso = peso + p[5] * it[1]
                if p[4] == 'eletronico':
                    impostos = impostos + valor * 0.10
                elif p[4] == 'livro':
                    impostos = impostos + 0
                elif p[4] == 'alimento':
                    impostos = impostos + valor * 0.02
                else:
                    impostos = impostos + valor * 0.05
                DB.execute("update produtos set estoque = estoque - " + str(it[1]) + " where id = " + str(it[0]))
            else:
                return {'erro': 'estoque insuficiente'}
        desconto = aplicar_desconto(subtotal, cupom, cli[4])
        frete = calcular_frete(cli[5], peso, subtotal, expresso)
        if cupom == 'FRETEGRATIS':
            if subtotal > 100:
                frete = 0
        total = subtotal + impostos - desconto + frete
        total = round(total, 2)
        DB.execute("insert into pedidos (cliente_id,total,status,data) values (" + str(cliente_id) + "," + str(total) + ",'novo','" + time.strftime('%Y-%m-%d') + "')")
        DB.commit()
        pid = DB.execute("select max(id) from pedidos").fetchone()[0]
        log.append('pedido ' + str(pid) + ' total ' + str(total))
        print('pedido processado', pid)
        return {'pedido_id': pid, 'subtotal': round(subtotal, 2), 'impostos': round(impostos, 2),
                'desconto': round(desconto, 2), 'frete': round(frete, 2), 'total': total}
    except:
        return {'erro': 'erro interno'}


def relatorio_vendas():
    rows = DB.execute("select * from pedidos").fetchall()
    n = 0
    for r in rows:
        n = n + 1
    fat = 0
    for r in rows:
        fat = fat + r[2]
    if n > 0:
        tm = fat / n
    else:
        tm = 0
    return {'pedidos': n, 'faturamento': round(fat, 2), 'ticket_medio': round(tm, 2)}


def salvar_sessao(caminho, dados):
    f = open(caminho, 'wb')
    pickle.dump(dados, f)
    f.close()


def carregar_sessao(caminho):
    f = open(caminho, 'rb')
    d = pickle.load(f)
    f.close()
    return d


def exportar_relatorio(destino):
    os.system("sqlite3 loja.db '.dump pedidos' > " + destino)
    return destino
