"""Dados preenchidos à mão em dados_manuais/ (ANBIMA e valor de mercado da B3)."""
import csv
import os

from comum import RAIZ, data_iso, num, salvar_json

PASTA = os.path.join(RAIZ, "dados_manuais")


def ler(nome, campos_numericos):
    caminho = os.path.join(PASTA, nome)
    linhas = []
    if not os.path.exists(caminho):
        return linhas
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        for lin in csv.DictReader((l for l in f if not l.startswith("#")), delimiter=";"):
            if not (lin.get("mes") or "").strip():
                continue
            item = {k: (v or "").strip() for k, v in lin.items() if k}
            m = item["mes"]
            item["mes"] = m[:7] if len(m) >= 7 and m[4] == "-" else data_iso(m)[:7]
            for c in campos_numericos:
                item[c] = num(item.get(c))
            linhas.append(item)
    return sorted(linhas, key=lambda r: r["mes"])


def coletar():
    acoes = ler("acoes_valor_mercado.csv", ["valor_mercado", "free_float"])
    bancarios = ler("titulos_bancarios.csv", ["estoque", "captacao_liquida"])
    salvar_json("manual.json", {"unidade": "R$ milhões", "acoes": acoes, "bancarios": bancarios})
    ref = max([r["mes"] for r in acoes + bancarios], default=None)
    avisos = []
    if not acoes:
        avisos.append("ações: planilha ainda sem linhas")
    if not bancarios:
        avisos.append("CDB, LCI e LCA: planilha ainda sem linhas")
    return {"referencia": ref, "avisos": avisos, "itens": len(acoes) + len(bancarios)}
