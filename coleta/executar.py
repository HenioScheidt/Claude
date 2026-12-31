"""Roda todas as coletas. Uma fonte com erro não derruba as demais."""
import datetime as dt
import sys
import traceback

import bcb
import cvm_fundos
import manual
import mercado
import tesouro
from comum import ler_json, salvar_json

FONTES = [
    ("bcb", "Banco Central (SGS)", bcb.coletar),
    ("mercado", "Câmbio, petróleo e volatilidade (BCB, FRED, Cboe)", mercado.coletar),
    ("indices", "Índices de ações (FRED, BCB)", mercado.coletar_indices),
    ("tesouro", "Tesouro Direto (Tesouro Transparente)", tesouro.coletar),
    ("fundos", "Fundos de investimento (CVM)", cvm_fundos.coletar),
    ("manual", "Planilhas manuais (ANBIMA e B3)", manual.coletar),
]


def main():
    agora = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    antigo = {f["id"]: f for f in (ler_json("meta.json", {}) or {}).get("fontes", [])}
    fontes, ok_total = [], 0
    for ident, nome, funcao in FONTES:
        reg = {"id": ident, "nome": nome}
        try:
            reg.update(funcao())
            reg.update(ok=True, atualizado_em=agora)
            ok_total += 1
            print(f"[ok] {nome}: referência {reg.get('referencia')}, {reg.get('itens')} itens")
            for a in reg.get("avisos", []):
                print(f"     aviso: {a}")
        except Exception as e:
            traceback.print_exc()
            velho = antigo.get(ident, {})
            reg.update(ok=False, erro=str(e)[:400], referencia=velho.get("referencia"),
                       atualizado_em=velho.get("atualizado_em"), avisos=[])
            print(f"[erro] {nome}: {e}")
        fontes.append(reg)
    salvar_json("meta.json", {"gerado_em": agora, "fontes": fontes})
    return 0 if ok_total else 1


if __name__ == "__main__":
    sys.exit(main())
