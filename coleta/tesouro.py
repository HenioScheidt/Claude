"""Tesouro Direto: vendas e resgates (Tesouro Transparente, dados abertos)."""
import csv
import io

from comum import baixar, baixar_json, data_iso, ler_texto, num, salvar_json, sem_acento

CKAN = "https://www.tesourotransparente.gov.br/ckan/api/3/action/package_show?id={id}"
CONJ_VENDAS = "f0468ecc-ae97-4287-89c2-6d8139fb4343"
CONJ_RESGATES = "f30db6e4-6123-416c-b094-be8dfc823601"
BUSCA = "https://www.tesourotransparente.gov.br/ckan/api/3/action/package_search?q=estoque+tesouro+direto&rows=20"


def indexador(tipo):
    t = sem_acento(tipo)
    if "selic" in t or "lft" in t:
        return "selic"
    if "prefixado" in t or "ltn" in t or t.startswith("ntn-f") or "ntnf" in t:
        return "prefixado"
    return "inflacao"  # IPCA+, IGPM+, Renda+, Educa+


def tipo_resgate(nome):
    n = sem_acento(nome)
    if "cupom" in n:
        return "cupons"
    if "venciment" in n:
        return "vencimentos"
    return "recompras"


def somar_csv(texto):
    """Soma a coluna de valor por mês e por indexador. Devolve {mes: {chave: R$}}."""
    amostra = texto[:2000]
    sep = ";" if amostra.count(";") >= amostra.count(",") else ","
    leitor = csv.reader(io.StringIO(texto), delimiter=sep)
    cab = [sem_acento(c) for c in next(leitor)]
    i_data = next(i for i, c in enumerate(cab) if c.startswith("data") or c.startswith("mes"))
    i_valor = next(i for i, c in enumerate(cab) if c == "valor" or c.startswith("valor"))
    i_tipo = next((i for i, c in enumerate(cab) if "tipo" in c and "titulo" in c), None)
    meses = {}
    for lin in leitor:
        if len(lin) <= max(i_data, i_valor):
            continue
        v = num(lin[i_valor])
        if v is None:
            continue
        try:
            mes = data_iso(lin[i_data])[:7]
        except ValueError:
            continue
        m = meses.setdefault(mes, {"total": 0.0})
        m["total"] += v
        if i_tipo is not None:
            k = indexador(lin[i_tipo])
            m[k] = m.get(k, 0.0) + v
    return meses


def so_csv(pacote):
    return [r for r in pacote.get("resources", [])
            if str(r.get("format", "")).upper() == "CSV" or str(r.get("url", "")).lower().endswith(".csv")]


def recursos_csv(conjunto):
    return so_csv(baixar_json(CKAN.format(id=conjunto))["result"])


def estoque_mensal():
    """Estoque do Tesouro Direto; o conjunto é localizado pelo título no catálogo."""
    busca = baixar_json(BUSCA)["result"]["results"]
    pacote = next(p for p in busca if "estoque" in sem_acento(p.get("title", "")) and "tesouro direto" in sem_acento(p.get("title", "")))
    meses = {}
    for r in so_csv(pacote):
        for mes, d in somar_csv(ler_texto(baixar(r["url"], timeout=300))).items():
            meses[mes] = meses.get(mes, 0.0) + d["total"]
    return meses


def coletar():
    vendas = {}
    for r in recursos_csv(CONJ_VENDAS):
        for mes, d in somar_csv(ler_texto(baixar(r["url"], timeout=300))).items():
            alvo = vendas.setdefault(mes, {})
            for k, v in d.items():
                alvo[k] = alvo.get(k, 0.0) + v
    resgates = {}
    for r in recursos_csv(CONJ_RESGATES):
        chave = tipo_resgate(r.get("name", "") + " " + r.get("url", ""))
        for mes, d in somar_csv(ler_texto(baixar(r["url"], timeout=300))).items():
            alvo = resgates.setdefault(mes, {})
            alvo[chave] = alvo.get(chave, 0.0) + d["total"]
    if not vendas:
        raise RuntimeError("nenhum arquivo de vendas encontrado")
    mi = lambda v: round((v or 0.0) / 1e6, 3)  # R$ -> R$ milhões
    mensal = []
    for mes in sorted(vendas):
        if mes < "2016-01":
            continue
        v, r = vendas[mes], resgates.get(mes, {})
        saida = r.get("recompras", 0.0) + r.get("vencimentos", 0.0)
        mensal.append({
            "mes": mes, "vendas": mi(v["total"]), "recompras": mi(r.get("recompras")),
            "vencimentos": mi(r.get("vencimentos")), "cupons": mi(r.get("cupons")),
            "liquido": mi(v["total"] - saida) if r else None,
            "selic": mi(v.get("selic")), "prefixado": mi(v.get("prefixado")), "inflacao": mi(v.get("inflacao")),
        })
    avisos = [] if resgates else ["arquivos de resgates não encontrados; vendas líquidas indisponíveis"]
    estoque = []
    try:
        estoque = [[m, mi(v)] for m, v in sorted(estoque_mensal().items()) if m >= "2016-01"]
    except Exception as e:
        avisos.append(f"estoque não localizado: {e}")
    salvar_json("tesouro.json", {"unidade": "R$ milhões", "mensal": mensal, "estoque": estoque})
    return {"referencia": mensal[-1]["mes"], "avisos": avisos, "itens": len(mensal)}
