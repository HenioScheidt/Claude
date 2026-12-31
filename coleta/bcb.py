"""Séries do Banco Central (SGS): poupança, macro e setor externo."""
import datetime as dt
import json
import os

from comum import RAIZ, SemDados, baixar_json, data_iso, num, salvar_json

API = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial={ini}&dataFinal={fim}"
JANELA_ANOS = 9  # a API limita consultas de séries diárias a 10 anos


def janelas(inicio, fim):
    a = inicio
    while a <= fim:
        b = min(dt.date(a.year + JANELA_ANOS, a.month, 1) - dt.timedelta(days=1), fim)
        yield a, b
        a = b + dt.timedelta(days=1)


def interpretar(resposta):
    """Lista de {'data','valor'} da API -> lista de (aaaa-mm-dd, número)."""
    pontos = []
    for item in resposta or []:
        v = num(item.get("valor"))
        if v is not None:
            pontos.append((data_iso(item["data"]), v))
    return sorted(pontos)


def para_mensal(pontos, regra, fator=1.0):
    """Agrupa por mês: 'soma', 'ultimo' ou None (já mensal)."""
    meses = {}
    for data, valor in pontos:
        mes = data[:7]
        if regra == "soma":
            meses[mes] = meses.get(mes, 0.0) + valor
        else:
            meses[mes] = valor  # pontos estão em ordem: fica o último do mês
    return [[m, round(v * fator, 4)] for m, v in sorted(meses.items())]


def coletar(hoje=None):
    hoje = hoje or dt.date.today()
    with open(os.path.join(RAIZ, "config", "series_bcb.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    inicio = dt.date.fromisoformat(cfg["inicio"])
    saida, erros = {}, []
    for s in cfg["series"]:
        try:
            pontos = []
            for a, b in janelas(inicio, hoje):
                url = API.format(codigo=s["codigo"], ini=a.strftime("%d/%m/%Y"), fim=b.strftime("%d/%m/%Y"))
                try:
                    pontos += interpretar(baixar_json(url, cabecalhos={"Accept": "application/json"}))
                except SemDados:
                    pass
            if not pontos:
                raise RuntimeError("série sem pontos no período")
            saida[s["id"]] = {
                "nome": s["nome"], "unidade": s["unidade"], "grupo": s["grupo"],
                "codigo": s["codigo"], "conferido": bool(s.get("conferido")),
                "pontos": para_mensal(pontos, s.get("mensal"), s.get("fator", 1.0)),
            }
        except Exception as e:
            erros.append(f"{s['id']} (SGS {s['codigo']}): {e}")
    if not saida:
        raise RuntimeError("; ".join(erros) or "nenhuma série")
    salvar_json("bcb.json", {"series": saida})
    ref = max(v["pontos"][-1][0] for v in saida.values())
    return {"referencia": ref, "avisos": erros, "itens": len(saida)}
