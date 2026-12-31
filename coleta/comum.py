"""Funções compartilhadas pelas rotinas de coleta (só biblioteca padrão)."""
import json
import os
import time
import unicodedata
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_DADOS = os.path.join(RAIZ, "site", "data")
CABECALHOS = {"User-Agent": "painel-fluxo-investimentos/1.0", "Accept": "*/*"}


class SemDados(Exception):
    """A fonte respondeu que não há dados para o pedido (ex.: 404)."""


def baixar(url, tentativas=4, espera=6, timeout=180, cabecalhos=None):
    """Baixa uma URL e devolve os bytes. Repete em erros temporários."""
    ultimo = None
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers=cabecalhos or CABECALHOS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise SemDados(url) from e
            ultimo = e
        except Exception as e:  # rede, tempo esgotado etc.
            ultimo = e
        time.sleep(espera * (i + 1))
    raise RuntimeError(f"falha ao baixar {url}: {ultimo}")


def baixar_json(url, **kw):
    texto = baixar(url, **kw).decode("utf-8-sig", errors="replace")
    try:
        return json.loads(texto)
    except ValueError:
        trecho = " ".join(texto[:200].split())
        raise RuntimeError(f"resposta não é JSON ({len(texto)} caracteres): {trecho!r}")


def salvar_json(nome, obj):
    os.makedirs(PASTA_DADOS, exist_ok=True)
    caminho = os.path.join(PASTA_DADOS, nome)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    return caminho


def ler_json(nome, padrao=None):
    caminho = os.path.join(PASTA_DADOS, nome)
    if not os.path.exists(caminho):
        return padrao
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def num(txt):
    """Converte '1.234,56', '1234.56' ou '' em número (None se vazio)."""
    if txt is None:
        return None
    s = str(txt).strip().replace("\xa0", "").replace(" ", "")
    if s in ("", "-", "nan", "NaN"):
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def sem_acento(txt):
    t = unicodedata.normalize("NFKD", str(txt))
    return "".join(c for c in t if not unicodedata.combining(c)).lower().strip()


def data_iso(txt):
    """Aceita 'dd/mm/aaaa', 'aaaa-mm-dd' ou 'mm/aaaa'; devolve 'aaaa-mm-dd'."""
    s = str(txt).strip()[:10]
    if len(s) >= 10 and s[4] == "-":
        return s
    p = s.split("/")
    if len(p) == 3:
        return f"{p[2]}-{p[1].zfill(2)}-{p[0].zfill(2)}"
    if len(p) == 2:
        return f"{p[1]}-{p[0].zfill(2)}-01"
    raise ValueError(f"data não reconhecida: {txt!r}")


def ler_texto(dados):
    """Decodifica bytes de CSV público (UTF-8 com ou sem BOM, ou Latin-1)."""
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        return dados.decode("latin-1")
