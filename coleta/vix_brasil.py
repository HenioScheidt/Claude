"""VIX Brasil (S&P/B3 Ibovespa VIX): lê a página pública da S&P DJI com um navegador.

A página monta os números por JavaScript, então é preciso um navegador de
verdade (Playwright). O navegador se identifica como automatizado e só abre a
página pública; se o site pedir verificação, a coleta para e registra o erro.
Uso dos dados: pessoal e não comercial, conforme os termos da S&P Global.

  python coleta/vix_brasil.py              -> grava site/data/vix_brasil.json
  python coleta/vix_brasil.py --diagnostico -> só mostra o que encontrou
"""
import datetime as dt
import re
import sys

from comum import ler_json, salvar_json

URL = "https://www.spglobal.com/spdji/pt/indices/indicators/sp-b3-ibovespa-vix/"
MESES_EN = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def para_data(v):
    """Aceita milissegundos desde 1970, 'aaaa-mm-dd...' ou 'Dec 30, 2026'."""
    if isinstance(v, (int, float)) and v > 1e11:
        return dt.datetime.fromtimestamp(v / 1000, dt.timezone.utc).date().isoformat()
    s = str(v).strip()
    if re.match(r"\d{4}-\d{2}-\d{2}", s):
        return s[:10]
    m = re.match(r"([A-Za-z]{3})[a-z]*\.? (\d{1,2}), (\d{4})", s)
    if m and m.group(1).lower() in MESES_EN:
        return f"{m.group(3)}-{MESES_EN[m.group(1).lower()]:02d}-{int(m.group(2)):02d}"
    return None


def achar_series(obj, achadas=None):
    """Procura, em qualquer nível do JSON, listas de {data, valor} com 5+ pontos."""
    achadas = [] if achadas is None else achadas
    if isinstance(obj, list):
        if len(obj) >= 5 and all(isinstance(x, dict) for x in obj):
            chaves = list(obj[0].keys())
            kd = next((k for k in chaves if re.search(r"date", k, re.I) and para_data(obj[0][k])), None)
            kv = next((k for k in chaves if re.search(r"value|level", k, re.I) and isinstance(obj[0][k], (int, float))), None)
            if kd and kv:
                pts = sorted({(para_data(x.get(kd)), float(x[kv])) for x in obj if para_data(x.get(kd)) and isinstance(x.get(kv), (int, float))})
                achadas.append(pts)
        for x in obj:
            achar_series(x, achadas)
    elif isinstance(obj, dict):
        for x in obj.values():
            achar_series(x, achadas)
    return achadas


def do_texto(texto):
    """Nível e data mostrados na página: '18,35 BRL' e 'Dados de Dec 30, 2026'."""
    n = re.search(r"(\d{1,3}(?:[.,]\d{3})*[.,]\d{2})\s*BRL", texto)
    d = re.search(r"(?:Dados de|As of|Data as of)\s+([A-Za-z]{3,9}\.? \d{1,2}, \d{4})", texto)
    if not (n and d and para_data(d.group(1))):
        return None
    bruto = n.group(1)
    valor = float(bruto.replace(".", "").replace(",", ".")) if "," in bruto else float(bruto)
    return (para_data(d.group(1)), valor)


def abrir_pagina():
    from playwright.sync_api import sync_playwright
    respostas = []
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page(locale="pt-BR")

        def ao_responder(r):
            try:
                if "spglobal.com" in r.url and "json" in (r.headers.get("content-type") or ""):
                    respostas.append((r.url.split("?")[0], r.json()))
            except Exception:
                pass

        pg.on("response", ao_responder)
        resp = pg.goto(URL, wait_until="domcontentloaded", timeout=90000)
        pg.wait_for_timeout(15000)
        situacao, titulo, texto = (resp.status if resp else None), pg.title(), pg.inner_text("body")
        nav.close()
    return situacao, titulo, texto, respostas


def coletar(diagnostico=False):
    situacao, titulo, texto, respostas = abrir_pagina()
    series = [s for _, j in respostas for s in achar_series(j)]
    serie = max(series, key=len) if series else []
    hoje = do_texto(texto)
    if diagnostico:
        print("situação HTTP:", situacao, "| título:", titulo[:80], "| texto:", len(texto), "caracteres")
        for url, j in respostas:
            print("  resposta:", url[-90:], "| chaves:", list(j.keys())[:6] if isinstance(j, dict) else type(j).__name__)
        print("séries encontradas:", [(len(s), s[0][0], s[-1][0]) for s in series])
        print("nível lido na página:", "encontrado" if hoje else "não encontrado", hoje[0] if hoje else "")
        return None
    if situacao and situacao >= 400:
        raise RuntimeError(f"página respondeu HTTP {situacao}")
    pontos = dict(ler_json("vix_brasil.json", {}).get("pontos", []))
    pontos.update(dict(serie))
    if hoje:
        pontos[hoje[0]] = hoje[1]
    if not pontos:
        raise RuntimeError("nenhum valor encontrado na página (pode ter pedido verificação de navegador)")
    limite = (dt.date.today() - dt.timedelta(days=800)).isoformat()
    lista = sorted([d, v] for d, v in pontos.items() if d >= limite)
    salvar_json("vix_brasil.json", {"fonte": "S&P Dow Jones Indices (página pública)", "pontos": lista})
    return {"referencia": lista[-1][0], "avisos": [], "itens": len(lista)}


if __name__ == "__main__":
    r = coletar(diagnostico="--diagnostico" in sys.argv)
    if r:
        print(r)
