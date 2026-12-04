"""Testes dos cálculos do painel (analise.py e insights.py). Não precisa de banco nem do Java.

Rodar dentro da pasta analytics-python:   python -m unittest -v
"""
import datetime
import unittest

import pandas as pd

from analise import montar_painel, montar_paineis
from insights import contar, moeda, moeda_compacta, percentual


def clientes(*linhas) -> pd.DataFrame:
    """Monta clientes no formato do limpeza.py: (segmento, nível, faturamento, serviços, data aaaa-mm-dd)."""
    return pd.DataFrame([
        {"nome_cliente": f"Cliente {i}", "consultor": "Ana Souza", "segmento": s, "nivel_cliente": n, "faturamento_anual": f,
         "servicos": serv.split(";"), "data_contratacao": datetime.date.fromisoformat(d)}
        for i, (s, n, f, serv, d) in enumerate(linhas)
    ])


# Os mesmos valores do antigo teste do front (estatistica.test.js), agora como faturamento.
VALORES = [2, 4, 4, 4, 5, 5, 7, 9]
CARTEIRA = clientes(*[("Saúde" if i < 4 else "Indústria", "A" if i % 2 else "B", v * 100_000, "MPLS", "2024-01-15")
                      for i, v in enumerate(VALORES)])


class TestEstatisticas(unittest.TestCase):
    def test_media_mediana_e_desvio_padrao_amostral(self):
        i = montar_painel(CARTEIRA)["indicadores"]
        self.assertEqual(i["faturamentoMedio"], 500_000)
        self.assertEqual(i["faturamentoMediana"], 450_000)
        self.assertAlmostEqual(i["desvioPadrao"], 213_808.99, places=2)  # std() amostral (n - 1)

    def test_quartis_amplitude_e_coeficiente_de_variacao(self):
        t = montar_painel(CARTEIRA)["resumo"]["total"]
        self.assertEqual((t["minimo"], t["q1"], t["q3"], t["maximo"]), (200_000, 400_000, 550_000, 900_000))  # = QUARTIL.INC
        self.assertEqual(t["amplitude"], 700_000)
        self.assertEqual(t["iqr"], 150_000)
        self.assertEqual(t["coeficienteVariacao"], 42.8)  # 213.808,99 / 500.000

    def test_atipicos_pela_regra_de_tukey(self):
        t = montar_painel(CARTEIRA)["resumo"]["total"]
        # Limites: 400.000 - 1,5 x 150.000 = 175.000 e 550.000 + 1,5 x 150.000 = 775.000. Só 900.000 fica de fora.
        self.assertEqual(t["atipicos"], [{"rotulo": "Cliente 7", "valor": 900_000}])
        self.assertEqual((t["limiteInferior"], t["limiteSuperior"]), (175_000, 775_000))
        # Bigodes do boxplot: param no maior e no menor valor que não é atípico.
        self.assertEqual((t["bigodeInferior"], t["bigodeSuperior"]), (200_000, 700_000))

    def test_comparacao_entre_grupos_para_o_boxplot(self):
        valores = {"Indústria": [3, 4, 5, 6, 7], "Saúde": [1, 1.1, 1.2, 1.3, 1.4], "Educação": [2, 9]}
        linhas = [(seg, "A", v * 1_000_000, "MPLS", "2024-01-15") for seg, lista in valores.items() for v in lista]
        frases = " ".join(montar_painel(clientes(*linhas))["resumo"]["comparacaoSegmento"])
        self.assertIn("Maior valor típico: Indústria", frases)
        self.assertIn("Mais previsível: Saúde", frases)     # CV menor: clientes parecidos entre si.
        self.assertIn("Grupos pequenos: Educação tem menos de 5 clientes", frases)  # Só 2 clientes: sem caixa.

    def test_limite_inferior_negativo_e_explicado_na_leitura(self):
        # Faturamentos espalhados com um cliente muito acima: o limite inferior fica negativo.
        valores = [390_000, 700_000, 862_500, 900_000, 1_200_000, 1_470_000, 2_000_000, 3_000_000, 3_175_000,
                   3_500_000, 9_900_000]
        painel = montar_painel(clientes(*[("Saúde", "A", v, "MPLS", "2024-01-15") for v in valores]))
        t = painel["resumo"]["total"]
        self.assertLess(t["limiteInferior"], 0)
        self.assertIn("ultrapassa o limite superior", painel["resumo"]["leitura"])
        self.assertIn("nenhum cliente pode ser atípico para baixo", painel["resumo"]["leitura"])
        self.assertTrue(any(i["titulo"] == "Clientes muito acima da curva" for i in painel["insights"]))

    def test_grupo_com_um_cliente_tem_desvio_zero(self):
        painel = montar_painel(clientes(("Saúde", "A", 1000, "MPLS", "2024-01-01")))
        self.assertEqual(painel["resumo"]["total"]["desvioPadrao"], 0)

    def test_contagem_do_mais_frequente_para_o_menos(self):
        self.assertEqual(contar(pd.Series(["A", "B", "B"])),
                         [{"nome": "B", "quantidade": 2}, {"nome": "A", "quantidade": 1}])

    def test_percentual_arredonda_meio_para_cima(self):
        self.assertEqual(percentual(1, 8), 13)  # 12,5% -> 13 (como o Math.round do front)
        self.assertEqual(percentual(1, 0), 0)


class TestPainel(unittest.TestCase):
    def test_contratacoes_incluem_meses_sem_nenhuma(self):
        painel = montar_painel(clientes(("Saúde", "A", 1, "MPLS", "2024-01-10"),
                                        ("Saúde", "A", 1, "MPLS", "2024-03-05")))
        self.assertEqual(painel["contratacoesPorMes"], [
            {"rotulo": "jan/24", "quantidade": 1}, {"rotulo": "fev/24", "quantidade": 0},
            {"rotulo": "mar/24", "quantidade": 1}])

    def test_histograma_usa_regra_de_sturges_e_conta_todos(self):
        faixas = montar_painel(CARTEIRA)["histograma"]
        self.assertEqual(len(faixas), 4)  # ceil(log2(8) + 1) = 4
        self.assertEqual(sum(f["quantidade"] for f in faixas), len(VALORES))

    def test_nivel_sempre_tem_a_b_c(self):
        niveis = montar_painel(clientes(("Saúde", "A", 1, "MPLS", "2024-01-01")))["porNivel"]
        self.assertEqual([(n["nivel"], n["quantidade"], n["percentual"]) for n in niveis],
                         [("A", 1, 100), ("B", 0, 0), ("C", 0, 0)])

    def test_um_painel_por_filtro_so_com_clientes(self):
        paineis = montar_paineis(CARTEIRA)
        self.assertEqual(paineis[("", "")]["quantidade"], 8)
        self.assertEqual(paineis[("Saúde", "")]["quantidade"], 4)
        self.assertEqual(paineis[("Saúde", "A")]["quantidade"], 2)
        self.assertNotIn(("Saúde", "C"), paineis)  # Sem clientes nível C: o Java responde quantidade 0.


class TestInsights(unittest.TestCase):
    def test_moeda_compacta_igual_ao_front(self):
        self.assertEqual(moeda_compacta(2_373_500), "R$ 2,4 mi")
        self.assertEqual(moeda_compacta(350_000), "R$ 350,0 mil")
        self.assertEqual(moeda_compacta(1_000_000), "R$ 1,0 mi")

    def test_insight_de_media_puxada_por_clientes_grandes(self):
        # Mediana 1 mi, média 2,6 mi: um cliente de 9 mi puxa a média para cima.
        valores = [0.5, 0.8, 1, 1.2, 1.5, 9]
        painel = montar_painel(clientes(*[("Saúde", "A", v * 1_000_000, "MPLS", "2024-01-15") for v in valores]))
        self.assertTrue(any(i["titulo"] == "Média puxada por clientes grandes" for i in painel["insights"]))

    def test_moeda_exata_com_negativo(self):
        self.assertEqual(moeda(6_643_750), "R$ 6.643.750,00")
        self.assertEqual(moeda(-2_606_250), "-R$ 2.606.250,00")

    def test_insights_em_ordem_de_prioridade(self):
        insights = montar_painel(CARTEIRA)["insights"]
        ordem = {"Alta": 0, "Média": 1, "Baixa": 2}
        prioridades = [ordem[i["prioridade"]] for i in insights]
        self.assertEqual(prioridades, sorted(prioridades))
        self.assertIn("Base pequena", [i["titulo"] for i in insights])  # Menos de 30 clientes.

    def test_toda_conclusao_tem_as_tres_partes_do_diagnostico(self):
        # Carteira variada, para gerar o máximo de conclusões (inclusive os clientes fora da curva).
        carteira = clientes(*[("Indústria" if i % 2 else "Comércio", "ABC"[i % 3], v * 100_000,
                               "MPLS;Cloud" if i % 4 == 0 else "MPLS", "2024-01-15")
                              for i, v in enumerate([1, 2, 2, 3, 3, 3, 4, 4, 5, 60])])
        insights = montar_painel(carteira)["insights"]
        self.assertGreaterEqual(len(insights), 6)
        for insight in insights:
            for parte in ("descricao", "significado", "acao"):
                self.assertTrue(insight[parte].strip(), f"{insight['titulo']} sem {parte}")


class TestNormalidade(unittest.TestCase):
    def test_valores_equilibrados_sao_normais(self):
        n = montar_painel(CARTEIRA)["normalidade"]  # 2, 4, 4, 4, 5, 5, 7, 9: p-valor ≈ 0,40
        self.assertEqual(n["teste"], "Shapiro-Wilk")
        self.assertTrue(n["normal"])

    def test_um_cliente_muito_maior_nao_e_normal(self):
        linhas = [("Saúde", "A", v * 1000, "MPLS", "2024-01-01") for v in [1, 1, 1, 1, 1, 1, 1, 2, 3, 100]]
        n = montar_painel(clientes(*linhas))["normalidade"]  # p-valor ≈ 0,0000001
        self.assertFalse(n["normal"])
        self.assertIn("mediana", n["conclusao"])

    def test_menos_de_tres_clientes_nao_tem_teste(self):
        painel = montar_painel(clientes(("Saúde", "A", 1000, "MPLS", "2024-01-01")))
        self.assertIsNone(painel["normalidade"])


class TestConsultor(unittest.TestCase):
    def test_carteira_de_cada_consultor_do_maior_para_o_menor(self):
        linhas = [("Saúde", "A", 100, "MPLS", "2024-01-01"), ("Saúde", "B", 200, "MPLS", "2024-01-01"),
                  ("Saúde", "C", 50, "MPLS", "2024-01-01")]
        tabela = clientes(*linhas)
        tabela["consultor"] = ["Bruno", "Ana", "Ana"]  # Ana atende 2 clientes; Bruno, 1.
        por_consultor = montar_painel(tabela)["porConsultor"]
        self.assertEqual(por_consultor[0], {"nome": "Ana", "quantidade": 2, "faturamento": 250,
                                           "porNivel": {"A": 0, "B": 1, "C": 1}})
        self.assertEqual(por_consultor[1], {"nome": "Bruno", "quantidade": 1, "faturamento": 100,
                                           "porNivel": {"A": 1, "B": 0, "C": 0}})

    def test_carteira_de_cada_consultor_por_nivel_sempre_com_a_b_c(self):
        carteira = CARTEIRA.assign(consultor=["Ana Souza"] * 6 + ["Marcos Reis"] * 2)
        por_consultor = {c["nome"]: c for c in montar_painel(carteira)["porConsultor"]}
        self.assertEqual(por_consultor["Ana Souza"]["porNivel"], {"A": 3, "B": 3, "C": 0})
        self.assertEqual(por_consultor["Marcos Reis"]["porNivel"], {"A": 1, "B": 1, "C": 0})
        self.assertEqual(por_consultor["Ana Souza"]["quantidade"], sum(por_consultor["Ana Souza"]["porNivel"].values()))


class TestQuiQuadrado(unittest.TestCase):
    def test_cada_segmento_com_um_nivel_depende(self):
        # Saúde só nível A e Indústria só nível C: o nível claramente depende do segmento.
        linhas = [("Saúde", "A", 1000 + i, "MPLS", "2024-01-01") for i in range(10)] + \
                 [("Indústria", "C", 1000 + i, "MPLS", "2024-01-01") for i in range(10)]
        q = montar_painel(clientes(*linhas))["quiQuadrado"]
        self.assertEqual(q["teste"], "Qui-quadrado")
        self.assertTrue(q["depende"])
        self.assertEqual(q["grausLiberdade"], 1)  # (2 segmentos - 1) x (2 níveis - 1)

    def test_mesma_proporcao_nos_segmentos_nao_depende(self):
        linhas = [(s, n, 1000, "MPLS", "2024-01-01") for s in ["Saúde", "Indústria"] for n in "AABBCC"]
        q = montar_painel(clientes(*linhas))["quiQuadrado"]
        self.assertFalse(q["depende"])
        self.assertFalse(q["confiavel"])  # Só 2 clientes esperados por casa (menos de 5): usa a permutação.
        self.assertEqual(q["resposta"], "Sem evidência")
        self.assertIn("(teste de permutação, 10.000 sorteios), que não depende", q["conclusao"])
        self.assertGreater(q["pValorPermutacao"], 0.9)  # Proporções idênticas: quase todo sorteio dá χ² maior ou igual.

    def test_permutacao_detecta_associacao_em_base_pequena(self):
        # 4 clientes por casa esperada (menos de 5), mas Saúde é toda A e Indústria toda C: a associação é clara.
        linhas = [("Saúde", "A", 1000, "MPLS", "2024-01-01")] * 8 + [("Indústria", "C", 1000, "MPLS", "2024-01-01")] * 8
        q = montar_painel(clientes(*linhas))["quiQuadrado"]
        self.assertFalse(q["confiavel"])
        self.assertTrue(q["depende"])
        self.assertLess(q["pValorPermutacao"], 0.001)

    def test_permutacao_e_sempre_igual_para_a_mesma_planilha(self):
        linhas = [(s, n, 1000, "MPLS", "2024-01-01") for s in ["Saúde", "Indústria", "Comércio"] for n in "AABC"]
        p1 = montar_painel(clientes(*linhas))["quiQuadrado"]["pValorPermutacao"]
        p2 = montar_painel(clientes(*linhas))["quiQuadrado"]["pValorPermutacao"]
        self.assertEqual(p1, p2)  # Semente fixa: recarregar a mesma planilha não muda a conclusão.

    def test_um_segmento_so_nao_tem_teste(self):
        paineis = montar_paineis(CARTEIRA)
        self.assertIsNone(paineis[("Saúde", "")]["quiQuadrado"])  # Filtro de um segmento: nada a comparar.


class TestCorrelacao(unittest.TestCase):
    def test_mais_servicos_mais_faturamento(self):
        servicos = ["MPLS", "MPLS;SD-WAN", "MPLS;SD-WAN;Cloud", "MPLS;SD-WAN;Cloud;VoIP", "MPLS;SD-WAN;Cloud;VoIP;Wi-Fi"]
        linhas = [("Saúde", "A", (i + 1) * 100_000, s, "2024-01-01") for i, s in enumerate(servicos)]
        c = montar_painel(clientes(*linhas))["correlacao"]
        self.assertEqual(c["resposta"], "Sim")
        self.assertEqual(c["forca"], "forte")
        self.assertAlmostEqual(c["r"], 1.0, places=4)
        self.assertIn("associação, não causa", c["conclusao"])

    def test_todos_com_os_mesmos_servicos_nao_tem_teste(self):
        self.assertIsNone(montar_painel(CARTEIRA)["correlacao"])  # Todos com 1 serviço: não dá para medir.


class TestLimpezaServicos(unittest.TestCase):
    def test_virgula_separa_servicos_e_maiusculas_viram_a_grafia_mais_usada(self):
        from limpeza import preparar_clientes
        base = {"codigo_cliente": "CTI001", "nome_cliente": "A", "consultor": "Ana Souza", "segmento": "Indústria",
                "nivel_cliente": "A", "faturamento_anual": "100.00", "data_contratacao": "2025-01-15"}
        tabela = preparar_clientes([
            {**base, "servicos_contratados": "Link Empresarial;MPLS"},
            {**base, "codigo_cliente": "CTI002", "servicos_contratados": "Link Empresarial"},
            {**base, "codigo_cliente": "CTI003", "servicos_contratados": "internet dedicada, link empresarial"},
            {**base, "codigo_cliente": "CTI004", "servicos_contratados": "Internet Dedicada;Internet Dedicada"},
        ])
        self.assertEqual(tabela["servicos"].tolist(), [
            ["Link Empresarial", "MPLS"],
            ["Link Empresarial"],
            ["Internet Dedicada", "Link Empresarial"],
            ["Internet Dedicada"],  # Repetido no mesmo cliente conta uma vez só.
        ])


if __name__ == "__main__":
    unittest.main()
