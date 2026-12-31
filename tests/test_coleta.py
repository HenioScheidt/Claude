"""Testes das conversões, com amostras no formato documentado de cada fonte."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "coleta"))

import bcb  # noqa: E402
import comum  # noqa: E402
import cvm_fundos  # noqa: E402
import mercado  # noqa: E402
import tesouro  # noqa: E402


class Comum(unittest.TestCase):
    def test_num(self):
        self.assertEqual(comum.num("1.234,56"), 1234.56)
        self.assertEqual(comum.num("1234.56"), 1234.56)
        self.assertEqual(comum.num("-10,5"), -10.5)
        self.assertIsNone(comum.num(""))

    def test_data(self):
        self.assertEqual(comum.data_iso("05/11/2026"), "2026-11-05")
        self.assertEqual(comum.data_iso("2026-11-05"), "2026-11-05")
        self.assertEqual(comum.data_iso("11/2026"), "2026-11-01")


class Bcb(unittest.TestCase):
    def test_mensal(self):
        pontos = bcb.interpretar([
            {"data": "02/11/2026", "valor": "100"}, {"data": "30/11/2026", "valor": "-40"},
            {"data": "01/12/2026", "valor": "7.5"}])
        self.assertEqual(bcb.para_mensal(pontos, "soma", 0.001), [["2026-11", 0.06], ["2026-12", 0.0075]])
        self.assertEqual(bcb.para_mensal(pontos, "ultimo"), [["2026-11", -40.0], ["2026-12", 7.5]])

    def test_janelas_cobrem_periodo_sem_passar_de_dez_anos(self):
        import datetime as dt
        js = list(bcb.janelas(dt.date(2016, 1, 1), dt.date(2026, 12, 30)))
        self.assertEqual(js[0][0], dt.date(2016, 1, 1))
        self.assertEqual(js[-1][1], dt.date(2026, 12, 30))
        for a, b in js:
            self.assertLess((b - a).days, 3653)
        for (_, b), (a2, _) in zip(js, js[1:]):
            self.assertEqual((a2 - b).days, 1)


class Tesouro(unittest.TestCase):
    def test_soma_por_mes_e_indexador(self):
        csv_txt = ("Tipo Titulo;Vencimento do Titulo;Data Venda;PU;Quantidade;Valor\n"
                   "Tesouro Selic;01/03/2029;03/11/2026;15000,00;2,0;30.000,00\n"
                   "Tesouro IPCA+;15/05/2035;04/11/2026;3000,00;1,0;3.000,00\n"
                   "Tesouro Prefixado;01/01/2029;01/12/2026;800,00;1,0;800,00\n")
        m = tesouro.somar_csv(csv_txt)
        self.assertEqual(m["2026-11"], {"total": 33000.0, "selic": 30000.0, "inflacao": 3000.0})
        self.assertEqual(m["2026-12"]["prefixado"], 800.0)

    def test_tipo_de_resgate(self):
        self.assertEqual(tesouro.tipo_resgate("Pagamento de Cupom"), "cupons")
        self.assertEqual(tesouro.tipo_resgate("Vencimentos.csv"), "vencimentos")
        self.assertEqual(tesouro.tipo_resgate("RecomprasTesouroDireto.csv"), "recompras")


class Fundos(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(cvm_fundos.classe_painel("Fundo de Renda Fixa"), "Renda Fixa")
        self.assertEqual(cvm_fundos.classe_painel("Fundo de Ações"), "Ações")
        self.assertEqual(cvm_fundos.classe_painel("Fundo Multimercado", "Previdência Multimercado Livre"), "Previdência")
        self.assertEqual(cvm_fundos.classe_painel("", ""), "Outros e não classificados")

    def test_agrega_mes_sem_contar_fundo_de_cotas_duas_vezes(self):
        mapa = {}
        cvm_fundos.ler_cadastro(
            "CNPJ_FUNDO;CLASSE;CLASSE_ANBIMA;FUNDO_COTAS\n"
            "11.111.111/0001-11;Fundo de Renda Fixa;Renda Fixa Duração Baixa;N\n"
            "22.222.222/0001-22;Fundo de Renda Fixa;Renda Fixa Simples;S\n", mapa)
        linhas = iter([
            ["TP_FUNDO_CLASSE", "CNPJ_FUNDO_CLASSE", "ID_SUBCLASSE", "DT_COMPTC", "VL_TOTAL", "VL_QUOTA",
             "VL_PATRIM_LIQ", "CAPTC_DIA", "RESG_DIA", "NR_COTST"],
            ["FI", "11.111.111/0001-11", "", "2026-11-03", "0", "1", "1000000.00", "200.00", "50.00", "10"],
            ["FI", "11.111.111/0001-11", "", "2026-11-28", "0", "1", "1500000.00", "100.00", "0.00", "12"],
            ["FI", "22.222.222/0001-22", "", "2026-11-28", "0", "1", "400000.00", "30.00", "80.00", "5"],
            ["FI", "33.333.333/0001-33", "", "2026-11-28", "0", "1", "9.00", "0.00", "0.00", "1"],
        ])
        tot = cvm_fundos.agregar_informe(linhas, mapa)
        rf = tot["Renda Fixa"]
        self.assertEqual(rf["pl"], 1900000.0)            # último PL de cada fundo
        self.assertEqual(rf["pl_sem_cotas"], 1500000.0)  # sem o fundo de cotas
        self.assertEqual(rf["liquido"], 200.0)           # (300-50) + (30-80)
        self.assertEqual(rf["liquido_sem_cotas"], 250.0)
        self.assertEqual(rf["cotistas"], 17)
        self.assertEqual(tot["Outros e não classificados"]["fundos"], 1)

    def test_meses(self):
        import datetime as dt
        self.assertEqual(cvm_fundos.meses_ate(dt.date(2026, 2, 10), 3), ["2025-12", "2026-01", "2026-02"])


class Mercado(unittest.TestCase):
    def test_csv_fred_e_cboe(self):
        fred = "observation_date,SP500\n2026-12-28,6000.5\n2026-12-29,.\n2026-12-30,6060.5\n"
        self.assertEqual(mercado.ler_csv_serie(fred), [("2026-12-28", 6000.5), ("2026-12-30", 6060.5)])
        cboe = "DATE,OPEN,HIGH,LOW,CLOSE\n12/29/2026,15.1,16,15,15.5\n1/2/2026,14,15,13,14.5\n"
        self.assertEqual(mercado.ler_csv_serie(cboe, "close"), [("2026-01-02", 14.5), ("2026-12-29", 15.5)])
        with self.assertRaises(RuntimeError):
            mercado.ler_csv_serie("<html>bloqueado</html>")

    def test_recuar(self):
        self.assertEqual(mercado.recuar("2026-03-31", 1), "2026-02-28")
        self.assertEqual(mercado.recuar("2026-01-15", 1), "2025-12-15")
        self.assertEqual(mercado.recuar("2024-02-29", 12), "2023-02-28")

    def test_variacoes(self):
        pontos = [("2025-12-30", 80.0), ("2026-11-27", 95.0), ("2026-11-30", 100.0), ("2026-12-29", 110.0), ("2026-12-30", 121.0)]
        v = mercado.variacoes(pontos)
        self.assertEqual((v["data"], v["valor"]), ("2026-12-30", 121.0))
        self.assertEqual(v["dia"], {"var": 10.0, "base": "2026-12-29"})
        self.assertEqual(v["mes"], {"var": 21.0, "base": "2026-11-30"})
        self.assertEqual(v["ano"], {"var": 51.25, "base": "2025-12-30"})
        self.assertEqual(v["ytd"], {"var": 51.25, "base": "2025-12-30"})
        jan = mercado.variacoes([("2025-12-31", 100.0), ("2026-01-02", 101.0), ("2026-01-05", 103.0)])
        self.assertEqual(jan["ytd"], {"var": 3.0, "base": "2025-12-31"})
        self.assertIsNone(mercado.variacoes([("2026-12-30", 5.0)])["dia"])


if __name__ == "__main__":
    unittest.main()
