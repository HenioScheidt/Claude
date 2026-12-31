"""Indicadores diários de mercado: valor mais recente e variação em 1 dia, 1 mês e 12 meses."""
import calendar
import csv
import datetime as dt
import io
import json
import os
import urllib.parse

import bcb
from comum import RAIZ, baixar, baixar_json, data_iso, ler_texto, num, salvar_json

DIAS_HISTORICO = 800
URL_FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={codigo}&cosd={inicio}"
URL_CBOE = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{codigo}_History.csv"
URL_STOOQ = "https://stooq.com/q/d/l/?s={codigo}&i=d&d1={d1}&d2={d2}"


def ler_csv_serie(texto, coluna_valor=None, sep=","):
    """CSV com data na 1ª coluna. Devolve [(aaaa-mm-dd, valor)] em ordem."""
    leitor = csv.reader(io.StringIO(texto), delimiter=sep)
    cab = [c.strip().lower() for c in next(leitor)]
    if not cab or not (cab[0].startswith("date") or cab[0].startswith("observation") or cab[0] == "data"):
        raise RuntimeError(f"cabeçalho inesperado: {cab[:4]}")
    i = cab.index(coluna_valor) if coluna_valor else len(cab) - 1
    pontos = []
    for lin in leitor:
        if len(lin) <= i:
            continue
        v = num(lin[i]) if lin[i].strip() != "." else None
        if v is None:
            continue
        d = lin[0].strip()
        if "/" in d:  # M/D/AAAA (Cboe)
            m, dia, a = d.split("/")
            d = f"{a}-{m.zfill(2)}-{dia.zfill(2)}"
        pontos.append((d[:10], v))
    return sorted(pontos)


def ler_manual(codigo):
    caminho = os.path.join(RAIZ, "dados_manuais", "indicadores_diarios.csv")
    pontos = []
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8-sig", newline="") as f:
            for lin in csv.DictReader((l for l in f if not l.startswith("#")), delimiter=";"):
                if (lin.get("indicador") or "").strip() == codigo and num(lin.get("valor")) is not None:
                    pontos.append((data_iso(lin["data"]), num(lin["valor"])))
    return sorted(pontos)


def ler_exportacoes_xls(coluna):
    """Lê arquivos .xls exportados do site da S&P DJI (botão Exportar) colocados em dados_manuais/.

    Procura a coluna cujo título é o nome do índice; as datas ficam na 1ª coluna.
    """
    pasta = os.path.join(RAIZ, "dados_manuais")
    arquivos = sorted(a for a in os.listdir(pasta) if a.lower().endswith(".xls"))
    if not arquivos or not coluna:
        return []
    import xlrd  # só é necessário quando há arquivos .xls
    pontos = {}
    for nome in arquivos:
        livro = xlrd.open_workbook(os.path.join(pasta, nome))
        for aba in livro.sheets():
            col = None
            for r in range(aba.nrows):
                linha = aba.row(r)
                if col is None:
                    col = next((i for i, c in enumerate(linha) if str(c.value).strip().lower() == coluna.lower()), None)
                elif linha[0].ctype == xlrd.XL_CELL_DATE and linha[col].ctype == xlrd.XL_CELL_NUMBER:
                    pontos[xlrd.xldate_as_datetime(linha[0].value, livro.datemode).date().isoformat()] = float(linha[col].value)
    return sorted(pontos.items())


def serie(ind, hoje):
    inicio = hoje - dt.timedelta(days=DIAS_HISTORICO)
    fonte, codigo = ind["fonte"], ind["codigo"]
    if fonte == "bcb":
        url = bcb.API.format(codigo=codigo, ini=inicio.strftime("%d/%m/%Y"), fim=hoje.strftime("%d/%m/%Y"))
        return bcb.interpretar(baixar_json(url, cabecalhos={"Accept": "application/json"}))
    if fonte == "fred":
        return ler_csv_serie(ler_texto(baixar(URL_FRED.format(codigo=codigo, inicio=inicio.isoformat()))))
    if fonte == "cboe":
        return ler_csv_serie(ler_texto(baixar(URL_CBOE.format(codigo=codigo))), "close")
    if fonte == "stooq":
        url = URL_STOOQ.format(codigo=urllib.parse.quote(codigo), d1=inicio.strftime("%Y%m%d"), d2=hoje.strftime("%Y%m%d"))
        return ler_csv_serie(ler_texto(baixar(url)), "close")
    if fonte == "manual":
        pontos = dict(ler_manual(codigo))
        pontos.update(dict(ler_exportacoes_xls(ind.get("coluna_exportacao"))))
        return sorted(pontos.items())
    raise RuntimeError(f"fonte desconhecida: {fonte}")


def recuar(data, meses):
    """Mesma data 'meses' antes; se o dia não existir, usa o último dia do mês."""
    d = dt.date.fromisoformat(data)
    total = d.year * 12 + d.month - 1 - meses
    a, m = divmod(total, 12)
    m += 1
    return dt.date(a, m, min(d.day, calendar.monthrange(a, m)[1])).isoformat()


def variacoes(pontos):
    """Último valor e variação % contra o dia anterior, 1 mês e 12 meses antes."""
    data, valor = pontos[-1]

    def contra(limite):
        base = [p for p in pontos[:-1] if p[0] <= limite]
        if not base or not base[-1][1]:
            return None
        return {"var": round((valor / base[-1][1] - 1) * 100, 2), "base": base[-1][0]}

    return {"data": data, "valor": valor, "dia": contra(data), "mes": contra(recuar(data, 1)),
            "ano": contra(recuar(data, 12)), "ytd": contra(f"{int(data[:4]) - 1}-12-31")}


def _coletar(arquivo_cfg, chave, campos, saida, hoje=None):
    hoje = hoje or dt.date.today()
    with open(os.path.join(RAIZ, "config", arquivo_cfg), encoding="utf-8") as f:
        cfg = json.load(f)[chave]
    itens, avisos, ok = [], [], 0
    limite = (hoje - dt.timedelta(days=DIAS_HISTORICO)).isoformat()
    for ind in cfg:
        item = {k: ind.get(k) for k in campos}
        if ind["fonte"] == "pendente":
            item["pendente"] = True
            itens.append(item)
            continue
        try:
            pontos = [p for p in serie(ind, hoje) if p[0] >= limite]
            if not pontos:
                raise RuntimeError("sem dados" if ind["fonte"] != "manual" else "sem fonte automática; planilha manual vazia")
            item.update(variacoes(pontos))
            ok += 1
        except Exception as e:
            item["erro"] = str(e)[:200]
            avisos.append(f"{ind['id']}: {str(e)[:200]}")
        itens.append(item)
    if not ok:
        raise RuntimeError("; ".join(avisos))
    salvar_json(saida, {chave: itens})
    pend = sum(1 for i in itens if i.get("pendente"))
    if pend:
        avisos.append(f"{pend} índices sem fonte automática")
    return {"referencia": max(i["data"] for i in itens if i.get("data")), "avisos": avisos, "itens": ok}


def coletar(hoje=None):
    return _coletar("indicadores_mercado.json", "indicadores", ("id", "nome", "detalhe", "prefixo", "casas", "origem", "link"), "mercado.json", hoje)


def coletar_indices(hoje=None):
    return _coletar("indices_acoes.json", "indices", ("id", "pais", "nome", "origem"), "indices.json", hoje)
