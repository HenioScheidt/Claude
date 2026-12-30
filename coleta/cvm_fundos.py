"""Fundos de investimento (CVM): Informe Diário agregado por classe e mês.

Método (versão 1, a conferir contra o boletim mensal da ANBIMA):
- patrimônio do mês = último patrimônio informado por fundo no mês;
- captação e resgate = soma dos valores diários do mês;
- 'sem cotas' exclui fundos que aplicam em cotas de outros fundos, para
  não contar o mesmo dinheiro duas vezes;
- cotistas = soma das posições (quem tem três fundos conta três vezes).
"""
import csv
import datetime as dt
import io
import zipfile

from comum import SemDados, baixar, ler_json, salvar_json, sem_acento

BASE = "https://dados.cvm.gov.br/dados/FI"
URL_INFORME = BASE + "/DOC/INF_DIARIO/DADOS/inf_diario_fi_{aaaamm}.zip"
URL_CADASTRO = BASE + "/CAD/DADOS/cad_fi.csv"
URL_REGISTRO = BASE + "/CAD/DADOS/registro_fundo_classe.zip"
MESES_HISTORICO = 24
CLASSES = ["Renda Fixa", "Multimercado", "Ações", "Cambial", "Previdência", "Outros e não classificados"]

csv.field_size_limit(10_000_000)


def so_digitos(txt):
    return "".join(c for c in str(txt) if c.isdigit())


def classe_painel(classe, anbima=""):
    a, c = sem_acento(anbima), sem_acento(classe)
    if a.startswith("previd"):
        return "Previdência"
    for texto in (c, a):
        if "renda fixa" in texto:
            return "Renda Fixa"
        if "multimercado" in texto:
            return "Multimercado"
        if "acoes" in texto:
            return "Ações"
        if "cambial" in texto:
            return "Cambial"
    return "Outros e não classificados"


def achar(cab, *nomes):
    for n in nomes:
        if n in cab:
            return cab.index(n)
    return None


def ler_cadastro(texto, mapa):
    """Acrescenta ao mapa {cnpj: (classe do painel, é fundo de cotas)}."""
    leitor = csv.reader(io.StringIO(texto), delimiter=";")
    cab = [sem_acento(c) for c in next(leitor)]
    i_cnpj = achar(cab, "cnpj_classe", "cnpj_fundo_classe", "cnpj_fundo")
    i_classe = achar(cab, "classificacao", "classe")
    i_anbima = achar(cab, "classificacao_anbima", "classe_anbima")
    i_cotas = achar(cab, "classe_cotas", "fundo_cotas")
    if i_cnpj is None or (i_classe is None and i_anbima is None):
        return 0
    n = 0
    for lin in leitor:
        if len(lin) <= i_cnpj:
            continue
        pega = lambda i: lin[i] if i is not None and i < len(lin) else ""
        cnpj = so_digitos(lin[i_cnpj])
        if not cnpj:
            continue
        cl = classe_painel(pega(i_classe), pega(i_anbima))
        cotas = sem_acento(pega(i_cotas)).startswith("s")
        if cnpj not in mapa or mapa[cnpj][0] == CLASSES[-1]:
            mapa[cnpj] = (cl, cotas)
            n += 1
    return n


def carregar_cadastro():
    mapa, avisos = {}, []
    try:
        z = zipfile.ZipFile(io.BytesIO(baixar(URL_REGISTRO, timeout=300)))
        for nome in z.namelist():
            if "classe" in nome.lower() and "subclasse" not in nome.lower():
                ler_cadastro(z.read(nome).decode("latin-1"), mapa)
    except Exception as e:
        avisos.append(f"registro de classes indisponível: {e}")
    try:
        ler_cadastro(baixar(URL_CADASTRO, timeout=300).decode("latin-1"), mapa)
    except Exception as e:
        avisos.append(f"cadastro de fundos indisponível: {e}")
    if not mapa:
        raise RuntimeError("; ".join(avisos))
    return mapa, avisos


def agregar_informe(linhas, mapa):
    """linhas: iterador de listas (com cabeçalho). Devolve {classe: totais} do mês."""
    cab = [sem_acento(c) for c in next(linhas)]
    i_cnpj = achar(cab, "cnpj_fundo_classe", "cnpj_fundo")
    i_data, i_pl = cab.index("dt_comptc"), cab.index("vl_patrim_liq")
    i_cap, i_res, i_cot = cab.index("captc_dia"), cab.index("resg_dia"), cab.index("nr_cotst")
    fundos = {}  # cnpj -> [última data, pl, cotistas, captação, resgate]
    for lin in linhas:
        if len(lin) <= i_cot:
            continue
        f = fundos.setdefault(so_digitos(lin[i_cnpj]), ["", 0.0, 0, 0.0, 0.0])
        try:
            if lin[i_data] >= f[0]:
                f[0], f[1], f[2] = lin[i_data], float(lin[i_pl] or 0), int(float(lin[i_cot] or 0))
            f[3] += float(lin[i_cap] or 0)
            f[4] += float(lin[i_res] or 0)
        except ValueError:
            continue
    tot = {c: {"pl": 0.0, "pl_sem_cotas": 0.0, "captacao": 0.0, "resgate": 0.0,
               "liquido": 0.0, "liquido_sem_cotas": 0.0, "cotistas": 0, "fundos": 0} for c in CLASSES}
    for cnpj, (_, pl, cot, cap, res) in fundos.items():
        classe, cotas = mapa.get(cnpj, (CLASSES[-1], False))
        t = tot[classe]
        t["pl"] += pl; t["captacao"] += cap; t["resgate"] += res; t["liquido"] += cap - res
        t["cotistas"] += cot; t["fundos"] += 1
        if not cotas:
            t["pl_sem_cotas"] += pl; t["liquido_sem_cotas"] += cap - res
    return tot


def meses_ate(hoje, n):
    a, m, lista = hoje.year, hoje.month, []
    for _ in range(n):
        lista.append(f"{a}-{m:02d}")
        m -= 1
        if m == 0:
            a, m = a - 1, 12
    return lista[::-1]


def coletar(hoje=None):
    hoje = hoje or dt.date.today()
    anterior = ler_json("fundos.json", {"mensal": []})
    por_mes = {}
    for r in anterior.get("mensal", []):
        por_mes.setdefault(r["mes"], []).append(r)
    todos = meses_ate(hoje, MESES_HISTORICO)
    recentes = set(todos[-12:] if hoje.weekday() == 0 else todos[-2:])  # CVM reapresenta até 12 meses
    alvo = [m for m in todos if m in recentes or m not in por_mes]
    mapa, avisos = carregar_cadastro()
    mi = lambda v: round(v / 1e6, 3)
    for mes in alvo:
        try:
            z = zipfile.ZipFile(io.BytesIO(baixar(URL_INFORME.format(aaaamm=mes.replace("-", "")), timeout=300)))
        except SemDados:
            continue
        except Exception as e:
            avisos.append(f"{mes}: {e}")
            continue
        with z.open(z.namelist()[0]) as bruto:
            tot = agregar_informe(csv.reader(io.TextIOWrapper(bruto, encoding="latin-1"), delimiter=";"), mapa)
        por_mes[mes] = [{
            "mes": mes, "classe": c, "pl": mi(t["pl"]), "pl_sem_cotas": mi(t["pl_sem_cotas"]),
            "captacao": mi(t["captacao"]), "resgate": mi(t["resgate"]), "liquido": mi(t["liquido"]),
            "liquido_sem_cotas": mi(t["liquido_sem_cotas"]), "cotistas": t["cotistas"], "fundos": t["fundos"],
        } for c, t in tot.items() if t["fundos"]]
    mensal = [r for m in sorted(por_mes) if m in todos for r in por_mes[m]]
    if not mensal:
        raise RuntimeError("nenhum mês do Informe Diário disponível; " + "; ".join(avisos))
    ultimo = [r for r in mensal if r["mes"] == mensal[-1]["mes"]]
    total = sum(r["pl"] for r in ultimo) or 1
    sem_classe = sum(r["pl"] for r in ultimo if r["classe"] == CLASSES[-1])
    if sem_classe / total > 0.15:
        avisos.append(f"{sem_classe / total:.0%} do patrimônio ficou sem classe; revisar o cadastro")
    salvar_json("fundos.json", {"unidade": "R$ milhões", "classes": CLASSES, "mensal": mensal})
    return {"referencia": mensal[-1]["mes"], "avisos": avisos, "itens": len(mensal)}
