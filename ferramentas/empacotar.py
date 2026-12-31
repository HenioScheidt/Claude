"""Gera publicar/index.html: o site em um único arquivo, com os dados embutidos.

Serve para pré-visualizar o painel sem servidor (por exemplo, como página
privada). Uso: python ferramentas/empacotar.py
"""
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(RAIZ, "site")


def ler(*partes):
    with open(os.path.join(SITE, *partes), encoding="utf-8") as f:
        return f.read()


def main():
    dados = {}
    for nome in ("bcb", "mercado", "indices", "tesouro", "fundos", "manual", "meta"):
        caminho = os.path.join(SITE, "data", nome + ".json")
        dados[nome] = json.load(open(caminho, encoding="utf-8")) if os.path.exists(caminho) else None
    embutido = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = ler("index.html")
    html = html.replace('<link rel="stylesheet" href="estilo.css">', "<style>\n" + ler("estilo.css") + "</style>")
    html = html.replace('<script src="app.js"></script>',
                        "<script>window.DADOS=" + embutido + ";</script>\n<script>\n" + ler("app.js") + "</script>")
    html = html.replace("</title>", '</title>\n<meta name="claude:search" content="Painel de fluxo de investimentos no Brasil, com abas para fundos, poupança, Tesouro Direto, ranking de captação e capital externo. Mostra saldos e captação líquida por mês em gráficos e tabelas, a partir de dados públicos da CVM, do Banco Central e do Tesouro Nacional.">', 1)
    os.makedirs(os.path.join(RAIZ, "publicar"), exist_ok=True)
    destino = os.path.join(RAIZ, "publicar", "index.html")
    with open(destino, "w", encoding="utf-8") as f:
        f.write(html)
    print(destino, len(html), "bytes")


if __name__ == "__main__":
    main()
