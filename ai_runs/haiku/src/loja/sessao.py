"""Persistencia de sessao em JSON.

Substitui o pickle do legado, que executa codigo arbitrario ao desserializar.
JSON nao assinado: o conteudo nao prova identidade e nao deve ser tratado como autenticacao.
"""
import json


def salvar_sessao(caminho, dados):
    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False)


def carregar_sessao(caminho):
    with open(caminho, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)
