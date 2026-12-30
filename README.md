# Para onde vai o dinheiro dos brasileiros

Painel de fluxo de investimentos: saldo e captação líquida de fundos, poupança e Tesouro Direto, mais o capital externo, a partir de fontes públicas.

## Como funciona

1. **Coleta** (`coleta/`): programas em Python, só com a biblioteca padrão, baixam os dados das fontes e somam por mês.
2. **Rotina automática** (`.github/workflows/coleta.yml`): o GitHub Actions roda a coleta todo dia às 06h17 (Brasília) e grava o resultado em `site/data/`.
3. **Site** (`site/`): página estática que lê os arquivos de `site/data/`. Não precisa de servidor nem de banco de dados.

## Abas e fontes

| Aba | Fonte | Situação |
| --- | --- | --- |
| Painel macro | Todas as abaixo | Automática |
| Poupança | Banco Central, SGS | Automática |
| Fundos | CVM, Informe Diário e cadastro | Automática; método a validar contra a ANBIMA |
| CDB, LCI e LCA | Publicações públicas da ANBIMA | Manual: `dados_manuais/titulos_bancarios.csv` |
| Tesouro Direto | Tesouro Transparente | Automática |
| Ações | Planilha pública de valor de mercado da B3 | Manual: `dados_manuais/acoes_valor_mercado.csv` |
| Quem recebe mais e menos | Calculada | Automática |
| Capital externo | Banco Central, SGS (balanço de pagamentos) | Automática |

As séries do Banco Central ficam em `config/series_bcb.json`. As marcadas com `"conferido": false` aparecem no site com o selo "código da série a validar".

## Rodar no computador

```
python -m unittest discover -s tests
python coleta/executar.py
python -m http.server --directory site 8000
```

Depois abra `http://localhost:8000`.

## Publicar na Cloudflare Pages

1. No painel da Cloudflare: Workers & Pages, Create, Pages, Connect to Git.
2. Escolha este repositório. Sem comando de build; diretório de saída: `site`.
3. Antes de divulgar o link, ative o Cloudflare Access para restringir quem entra.

## Limites conhecidos

- Fundos: FIIs, FIDCs e FIPs têm informes próprios e ainda não entram.
- Poupança: sem recorte por município (ESTBAN) e sem abertura entre depósitos e retiradas.
- Capital externo: só fluxos mensais; a posição do relatório CBE ainda não entra.
- Os saldos das classes não devem ser somados: fundos compram títulos públicos e bancários.
